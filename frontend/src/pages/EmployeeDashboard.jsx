import { Link } from 'react-router'
import { MonthSummary, RecentAttendance, ThisWeek } from '../components/attendance/AttendanceWidgets'
import CheckInCard from '../components/attendance/CheckInCard'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import LeaveBalances from '../components/leave/LeaveBalances'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import useMyAttendance from '../hooks/useMyAttendance'
import { getMyHistory } from '../services/attendanceService'
import { getEmployeeDashboard } from '../services/dashboardService'
import { getMyBalances } from '../services/leaveService'
import { fullDay, monthName } from '../utils/attendance'

/** Employee home (design pages 17-19): check-in card, this week, recent days, leave balance, monthly summary. */
export default function EmployeeDashboard() {
  usePageTitle('My Dashboard')
  const profile = useApi(getEmployeeDashboard)
  const { today, history, onChange } = useMyAttendance()
  const date = today.data?.date
  const leave = useApi(getMyBalances)
  const month = useApi(() => (date ? getMyHistory({ month: date.slice(0, 7) }) : Promise.resolve(null)), [date, history.data])

  if (profile.loading || (today.loading && !today.data)) return <FullPageSpinner />
  if (profile.error) return <LoadError message={profile.error} onRetry={profile.reload} />
  if (today.error) return <LoadError message={today.error} onRetry={today.reload} />

  const days = history.data?.days ?? []

  return (
    <>
      <PageHeader title={`Hello, ${profile.data.greeting_name}`} subtitle={fullDay(date)} />
      <div className="space-y-8">
        <CheckInCard day={today.data} onChange={onChange} />

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
          <div className="space-y-8">
            <ThisWeek days={days} today={date} />
            <RecentAttendance days={days} today={date} />
          </div>
          <div className="space-y-6">
            {leave.data && (
              <LeaveBalances
                balances={leave.data.balances}
                action={<Link to="/me/leave/apply" className="text-[13px] font-medium text-primary hover:underline">Apply for leave</Link>}
              />
            )}
            {month.data && (
              <MonthSummary
                summary={month.data.summary}
                monthLabel={monthName(date).split(' ')[0]}
                action={<Link to="/me/attendance" className="text-[13px] font-medium text-primary hover:underline">My attendance</Link>}
              />
            )}
          </div>
        </div>
      </div>
    </>
  )
}
