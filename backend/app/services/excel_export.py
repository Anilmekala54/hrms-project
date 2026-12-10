"""Excel (.xlsx) attendance exports.

No attendance or leave calculations happen in this file. The numbers come from
attendance_service and leave_service (the same functions the API and screens use);
this file only lays them out in worksheets with openpyxl.
"""

from datetime import date, datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from sqlalchemy.orm import Session

from app.models import Department, Employee
from app.services import attendance_service, leave_service

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Look: bold white headings on the app's blue, as in the HRMS design
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="3B54D9")
TITLE_FONT = Font(bold=True, size=14)
LABEL_FONT = Font(bold=True)

# Excel number formats
DATE_FORMAT = "dd-mmm-yyyy"     # 07-Dec-2026
TIME_FORMAT = "hh:mm"           # 09:02
DURATION_FORMAT = "[h]:mm"      # 9:08 (hours can go above 24 when added up)

STATUS_LABELS = {
    "present": "Present",
    "late": "Late",
    "early_departure": "Early departure",
    "missing_checkout": "Missing check-out",
    "absent": "Absent",
    "working": "Working (today)",
    "on_break": "On break (today)",
    "not_checked_in": "Not checked in yet",
    "on_leave": "On leave",
    "holiday": "Holiday",
    "weekly_off": "Weekly off",
}
LEAVE_STATUS_LABELS = {"pending": "Pending", "approved": "Approved", "rejected": "Rejected", "cancelled": "Cancelled"}


# ------------------------------------------------------------------ small helpers

def _clock(moment: datetime | None):
    """Office-time datetime from the API -> Excel time of day (or empty)."""
    return moment.replace(tzinfo=None).time() if moment else None


def _duration(minutes: int | float | None):
    """Minutes -> Excel duration (a fraction of a day), shown as h:mm."""
    return minutes / (24 * 60) if minutes is not None else None


def _remarks(day: dict) -> str:
    """Extra notes for a day, so HR doesn't need to decode statuses."""
    notes = []
    if day["holiday"]:
        notes.append(f"Public holiday: {day['holiday']}")
    if day["leave"] == "half":
        notes.append("Approved half-day leave")
    elif day["leave"]:
        notes.append("Approved leave")
    if day["is_late"]:
        notes.append("Late arrival")
    if day["is_early_departure"]:
        notes.append("Left early")
    if day["status"] == "missing_checkout":
        notes.append("No check-out recorded")
    return "; ".join(notes)


def _title(ws: Worksheet, text: str) -> None:
    ws["A1"] = text
    ws["A1"].font = TITLE_FONT


def _details_table(ws: Worksheet, title: str, rows: list[tuple]) -> None:
    """Two-column "Field | Value" sheet. rows = [(label, value, number_format or None)].
    A row of just (heading,) starts a new section with a blue heading bar; () is an empty row."""
    _title(ws, title)
    for i, row in enumerate(rows, start=3):
        if len(row) < 3:
            for col in (1, 2):
                cell = ws.cell(row=i, column=col, value=row[0] if row and col == 1 else None)
                if row:
                    cell.font, cell.fill = HEADER_FONT, HEADER_FILL
            continue
        label, value, number_format = row
        ws.cell(row=i, column=1, value=label).font = LABEL_FONT
        cell = ws.cell(row=i, column=2, value=value)
        cell.alignment = Alignment(horizontal="left")
        if number_format:
            cell.number_format = number_format
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 40


def _list_table(ws: Worksheet, title: str, columns: list[tuple], rows: list[list], empty_text: str,
                subtitle: str | None = None) -> None:
    """A table with a heading row. columns = [(heading, width, number_format or None)].
    An optional subtitle goes on row 2, under the title."""
    _title(ws, title)
    if subtitle:
        ws["A2"] = subtitle
        ws["A2"].font = Font(italic=True, color="5B6472")
    header_row = 3
    for col, (heading, width, _fmt) in enumerate(columns, start=1):
        cell = ws.cell(row=header_row, column=col, value=heading)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center")
        # bold text + the filter arrow need room, so never narrower than the heading
        ws.column_dimensions[get_column_letter(col)].width = max(width, len(heading) + 5)
    if not rows:
        ws.cell(row=header_row + 1, column=1, value=empty_text)
        return
    for r, values in enumerate(rows, start=header_row + 1):
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row=r, column=col, value=value)
            number_format = columns[col - 1][2]
            if number_format:
                cell.number_format = number_format
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)   # heading stays visible when scrolling
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(columns))}{header_row + len(rows)}"


# ------------------------------------------------------------------ individual employee, one month

def employee_month_workbook(db: Session, employee: Employee, start: date, end: date) -> tuple[str, bytes]:
    """Build the 4-sheet workbook. Returns (file name, file bytes)."""
    # 1. Gather the numbers from the existing services (no new calculations)
    data = attendance_service.employee_month(db, employee, start, end)
    holidays = attendance_service.public_holidays(db, start, end)
    total_working_days = attendance_service.working_days(max(start, employee.joining_date), end, holidays)
    leaves = [r for r in leave_service.my_requests(db, employee) if r.start_date <= end and r.end_date >= start]
    person, summary = data["employee"], data["summary"]
    month_label = start.strftime("%B %Y")

    wb = Workbook()

    summary_rows = [
        ("Total working days", total_working_days, None),
        ("Present days", summary["present"], None),
        ("Absent days", summary["absent"], None),
        ("Leave days", summary["leave"], "General"),
        ("Late arrivals", summary["late"], None),
        ("Early departures", summary["early_departure"], None),
        ("Missing check-out", summary["missing_checkout"], None),
        ("Average working hours", _duration(summary["avg_worked_minutes"]), DURATION_FORMAT),
    ]

    # Sheet 1: Employee Details, with the month's numbers underneath so they are
    # visible as soon as the file opens
    ws = wb.active
    ws.title = "Employee Details"
    _details_table(ws, f"Attendance report · {month_label}", [
        ("Report month", month_label, None),
        ("Employee ID", person["employee_id"], None),
        ("Employee code", person["employee_code"], None),
        ("Employee name", person["full_name"], None),
        ("Department", person["department"], None),
        ("Designation", person["designation"], None),
        ("Joining date", employee.joining_date, DATE_FORMAT),
        ("Employment status", person["employment_status"].capitalize(), None),
        ("Generated on", attendance_service.local_now().strftime("%d %b %Y, %H:%M ") + data["timezone"], None),
        (),
        ("Attendance summary",),
        *summary_rows,
        (),
        ("Day by day: see the Daily Attendance sheet (tabs at the bottom).", None, None),
        ("Leave requests: see the Leave Details sheet.", None, None),
    ])
    for row in ws.iter_rows(min_row=ws.max_row - 1, max_row=ws.max_row, max_col=1):
        row[0].font = Font(italic=True, color="5B6472")

    # Sheet 2: Monthly Summary
    ws = wb.create_sheet("Monthly Summary")
    _details_table(ws, f"Monthly summary · {month_label}", summary_rows)
    ws.cell(row=12, column=1, value=(
        "Working days: weekdays up to today, excluding weekly offs and public holidays, "
        "from the joining date. Breaks are not counted as working time."
    )).font = Font(italic=True, color="5B6472")

    # Sheet 3: Daily Attendance (oldest day first)
    ws = wb.create_sheet("Daily Attendance")
    days = sorted(data["days"], key=lambda d: d["date"])
    _list_table(ws, f"Daily attendance · {month_label}", [
        ("Date", 14, DATE_FORMAT),
        ("Day", 12, None),
        ("Check-in", 11, TIME_FORMAT),
        ("Check-out", 11, TIME_FORMAT),
        ("Break duration", 15, DURATION_FORMAT),
        ("Worked hours", 14, DURATION_FORMAT),
        ("Status", 20, None),
        ("Remarks", 45, None),
    ], [
        [
            d["date"],
            d["date"].strftime("%A"),
            _clock(d["check_in_at"]),
            _clock(d["check_out_at"]),
            _duration(d["break_minutes"]) if d["check_in_at"] else None,
            _duration(d["worked_minutes"]),
            STATUS_LABELS.get(d["status"], d["status"]),
            _remarks(d),
        ]
        for d in days
    ], "No working days in this month for this employee.")

    # Sheet 4: Leave Details (every request overlapping the month, any status)
    ws = wb.create_sheet("Leave Details")
    _list_table(ws, f"Leave requests · {month_label}", [
        ("Leave type", 16, None),
        ("Start date", 14, DATE_FORMAT),
        ("End date", 14, DATE_FORMAT),
        ("Number of days", 16, "General"),
        ("Reason", 40, None),
        ("Approval status", 17, None),
    ], [
        [
            r.leave_type.name,
            r.start_date,
            r.end_date,
            float(r.days),
            r.reason,
            LEAVE_STATUS_LABELS.get(r.status.value, r.status.value),
        ]
        for r in sorted(leaves, key=lambda r: r.start_date)
    ], "No leave requests in this month.")

    buffer = BytesIO()
    wb.save(buffer)
    filename = f"attendance_{employee.employee_code}_{data['month']}.xlsx"
    return filename, buffer.getvalue()


# ------------------------------------------------------------------ all employees, one month

def all_employees_month_workbook(db: Session, start: date, end: date, department: Department | None) -> tuple[str, bytes]:
    """Build the 3-sheet workbook for everyone (or one department). Returns (file name, file bytes)."""
    department_id = department.id if department else None
    # 1. Gather the numbers from the existing services (no new calculations)
    people = attendance_service.monthly_days(db, start, end, department_id)     # same rows as the Monthly report
    holidays = attendance_service.public_holidays(db, start, end)
    leaves = leave_service.requests_in_range(db, start, end, department_id)
    month_label = start.strftime("%B %Y")
    scope = department.name if department else "All departments"
    working_note = (
        f"{scope} · Working days so far: {attendance_service.working_days(start, end, holidays)} "
        "(weekly offs and public holidays not counted) · Generated "
        + attendance_service.local_now().strftime("%d %b %Y, %H:%M")
    )

    wb = Workbook()

    # Sheet 1: Monthly Summary (one row per employee; same totals as the Monthly report)
    ws = wb.active
    ws.title = "Monthly Summary"
    summary_rows = []
    for employee, days in people:
        person = attendance_service.person_info(employee)
        totals = attendance_service.summarize_days(days)
        summary_rows.append([
            person["employee_code"], person["full_name"], person["department"], person["designation"],
            totals["present"], totals["absent"], totals["leave"], totals["late"],
            totals["early_departure"], totals["missing_checkout"], _duration(totals["avg_worked_minutes"]),
        ])
    _list_table(ws, f"Monthly attendance · {month_label}", [
        ("Employee code", 15, None),
        ("Employee name", 24, None),
        ("Department", 20, None),
        ("Designation", 22, None),
        ("Present", 10, None),
        ("Absent", 10, None),
        ("Leave", 9, "General"),
        ("Late", 9, None),
        ("Early departure", 16, None),
        ("Missing check-out", 18, None),
        ("Average working hours", 22, DURATION_FORMAT),
    ], summary_rows, "No employees for this month.", subtitle=working_note)

    # Sheet 2: Daily Attendance (one row per employee per day, oldest day first)
    ws = wb.create_sheet("Daily Attendance")
    daily_rows = [
        [
            employee.employee_code,
            employee.full_name,
            d["date"],
            d["date"].strftime("%A"),
            _clock(d["check_in_at"]),
            _clock(d["check_out_at"]),
            _duration(d["worked_minutes"]),
            _duration(d["break_minutes"]) if d["check_in_at"] else None,
            STATUS_LABELS.get(d["status"], d["status"]),
            _remarks(d),
        ]
        for employee, days in people
        for d in days
    ]
    _list_table(ws, f"Daily attendance · {month_label}", [
        ("Employee code", 15, None),
        ("Employee name", 24, None),
        ("Date", 14, DATE_FORMAT),
        ("Day", 12, None),
        ("Check-in", 11, TIME_FORMAT),
        ("Check-out", 11, TIME_FORMAT),
        ("Worked hours", 14, DURATION_FORMAT),
        ("Break duration", 15, DURATION_FORMAT),
        ("Status", 20, None),
        ("Remarks", 40, None),
    ], daily_rows, "No working days in this month.", subtitle=scope)

    # Sheet 3: Leave Details (every request overlapping the month, any status)
    ws = wb.create_sheet("Leave Details")
    _list_table(ws, f"Leave requests · {month_label}", [
        ("Employee code", 15, None),
        ("Employee name", 24, None),
        ("Department", 20, None),
        ("Leave type", 16, None),
        ("Start date", 14, DATE_FORMAT),
        ("End date", 14, DATE_FORMAT),
        ("Number of days", 16, "General"),
        ("Status", 14, None),
    ], [
        [
            r.employee.employee_code,
            r.employee.full_name,
            r.employee.department.name,
            r.leave_type.name,
            r.start_date,
            r.end_date,
            float(r.days),
            LEAVE_STATUS_LABELS.get(r.status.value, r.status.value),
        ]
        for r in leaves
    ], "No leave requests in this month.", subtitle=scope)

    buffer = BytesIO()
    wb.save(buffer)
    name_part = f"dept-{department.code or department.id}" if department else "all"
    return f"attendance_{name_part}_{start:%Y-%m}.xlsx", buffer.getvalue()
