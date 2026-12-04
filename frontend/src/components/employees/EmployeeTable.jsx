import { Link, useNavigate } from 'react-router'
import { formatDate } from '../../utils/format'
import Avatar from '../common/Avatar'
import { StatusBadge } from '../common/Badge'
import RowActions from './RowActions'

/**
 * Employee table per the design's table rule: 44px rows, hairline dividers,
 * sticky header. Less important columns hide on smaller screens, and on
 * phones rows stack as name + status + one key value.
 */
export default function EmployeeTable({ employees, onToggleStatus }) {
  return (
    <>
      <MobileList employees={employees} onToggleStatus={onToggleStatus} />
      <DesktopTable employees={employees} onToggleStatus={onToggleStatus} />
    </>
  )
}

function MobileList({ employees, onToggleStatus }) {
  return (
    <ul className="divide-y divide-line md:hidden">
      {employees.map((e) => (
        <li key={e.id} className="flex items-center gap-3 py-2 pl-4 pr-2">
          <Link to={`/employees/${e.id}`} className="flex min-w-0 flex-1 items-center gap-3 py-1">
            <Avatar name={e.full_name} size="sm" />
            <span className="min-w-0">
              <span className="block truncate text-sm font-medium">{e.full_name}</span>
              <span className="block truncate text-[13px] text-ink-secondary">
                {e.employee_code} · {e.department.name}
              </span>
            </span>
          </Link>
          <StatusBadge status={e.employment_status} />
          <RowActions employee={e} onToggleStatus={onToggleStatus} />
        </li>
      ))}
    </ul>
  )
}

function DesktopTable({ employees, onToggleStatus }) {
  const navigate = useNavigate()
  const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'

  return (
    <div className="hidden md:block">
      <table className="w-full text-[13px]">
        <thead className="sticky top-0 bg-page">
          <tr className="border-b border-line">
            <th className={th}>Employee</th>
            <th className={th}>ID</th>
            <th className={th}>Department</th>
            <th className={`${th} hidden md:table-cell`}>Designation</th>
            <th className={`${th} hidden xl:table-cell`}>Email</th>
            <th className={`${th} hidden lg:table-cell`}>Joined</th>
            <th className={th}>Status</th>
            <th className={th}><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {employees.map((e) => (
            <tr
              key={e.id}
              onClick={(event) => {
                // Row opens details, except when clicking the actions menu
                if (!event.target.closest('button, a')) navigate(`/employees/${e.id}`)
              }}
              className="cursor-pointer hover:bg-page"
            >
              <td className="px-4 py-2.5">
                <div className="flex items-center gap-2.5">
                  <Avatar name={e.full_name} size="sm" />
                  <span className="font-medium text-sm">{e.full_name}</span>
                </div>
              </td>
              <td className="tabular px-4 py-2.5 text-ink-secondary">{e.employee_code}</td>
              <td className="px-4 py-2.5">{e.department.name}</td>
              <td className="hidden px-4 py-2.5 md:table-cell">{e.designation}</td>
              <td className="hidden px-4 py-2.5 text-ink-secondary xl:table-cell">{e.email}</td>
              <td className="tabular hidden px-4 py-2.5 text-ink-secondary lg:table-cell">{formatDate(e.joining_date)}</td>
              <td className="px-4 py-2.5"><StatusBadge status={e.employment_status} /></td>
              <td className="px-2 py-1 text-right">
                <RowActions employee={e} onToggleStatus={onToggleStatus} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
