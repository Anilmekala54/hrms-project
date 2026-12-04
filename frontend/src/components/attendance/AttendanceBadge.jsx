import { ATTENDANCE_STATUS } from '../../utils/attendance'
import Badge from '../common/Badge'

export default function AttendanceBadge({ status }) {
  const meta = ATTENDANCE_STATUS[status] ?? { label: status, tone: 'neutral' }
  return <Badge tone={meta.tone}>{meta.label}</Badge>
}
