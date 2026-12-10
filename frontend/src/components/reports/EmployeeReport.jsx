import { Users } from 'lucide-react'
import { Link } from 'react-router'
import { TYPE_BY_VALUE } from '../../utils/constants'
import { formatDate } from '../../utils/format'
import { StatusBadge } from '../common/Badge'
import BarList from '../common/BarList'
import EmptyState from '../common/EmptyState'
import StatStrip from '../common/StatStrip'

const th = 'px-4 py-2.5 text-left text-xs font-medium whitespace-nowrap text-ink-secondary'
const td = 'tabular px-4 py-2.5 whitespace-nowrap'
const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

/**
 * Reports > Employee tab. Data: GET /api/reports/employees (read-only).
 * Status is the current status, and "deactivated" is the current count:
 * the database doesn't store exit dates or status history yet.
 */
export default function EmployeeReport({ data, scope }) {
  const s = data.summary

  return (
    <div className="space-y-4">
      <p className="text-[13px] text-ink-secondary">
        {scope} · {formatDate(data.start)} – {formatDate(data.end)}
      </p>

      <StatStrip
        stats={[
          { label: 'Headcount', value: s.headcount, note: `On ${formatDate(data.end)} · ${s.deactivated} deactivated not counted` },
          { label: 'Joined in range', value: s.joined, noteTone: s.joined ? 'success' : 'muted', note: s.joined ? 'Listed below' : 'No new joiners' },
          { label: 'On probation', value: s.probation, noteTone: 'muted', note: 'Current status' },
          { label: 'On notice', value: s.notice, noteTone: s.notice ? 'warning' : 'muted', note: 'Current status' },
        ]}
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        {/* By department */}
        <section className="rounded-panel border border-line bg-surface">
          <div className="px-5 py-4">
            <h2 className="text-[15px] font-semibold">By department</h2>
          </div>
          {data.departments.length === 0 ? (
            <EmptyState icon={Users} title="No employees in this range" />
          ) : (
            <div className="relative overflow-x-auto">
              <table className="w-full min-w-140 text-[13px]">
                <thead className="bg-page">
                  <tr className="border-y border-line">
                    <th className={th}>Department</th>
                    <th className={th}>Headcount</th>
                    <th className={th}>Joined</th>
                    <th className={th}>Probation</th>
                    <th className={th}>Notice</th>
                    <th className={th}>Deactivated</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {data.departments.map((d) => (
                    <tr key={d.department_id} className="h-11">
                      <td className="px-4 py-2.5 text-sm font-medium whitespace-nowrap">{d.department}</td>
                      <td className={td}>{d.headcount}</td>
                      <td className={`${td} ${d.joined ? 'text-success' : ''}`}>{d.joined}</td>
                      <td className={td}>{d.probation}</td>
                      <td className={`${td} ${d.notice ? 'text-warning' : ''}`}>{d.notice}</td>
                      <td className={`${td} text-ink-secondary`}>{d.deactivated}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* Employment type */}
        <section className="rounded-panel border border-line bg-surface p-5">
          <h2 className="mb-4 text-[15px] font-semibold">Employment type</h2>
          <BarList
            items={data.by_type.map((t) => ({
              key: t.employment_type,
              label: TYPE_BY_VALUE[t.employment_type]?.label ?? t.employment_type,
              value: t.headcount,
            }))}
          />
          <p className="mt-4 text-xs text-muted">Counted among the headcount.</p>
        </section>
      </div>

      {/* New joiners */}
      <section className="rounded-panel border border-line bg-surface">
        <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 py-4">
          <h2 className="text-[15px] font-semibold">New joiners</h2>
          <span className="text-[13px] text-ink-secondary">{plural(data.joiners.length, 'person')} · oldest first</span>
        </div>
        {data.joiners.length === 0 ? (
          <EmptyState icon={Users} title="Nobody joined in this range" />
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-180 text-[13px]">
              <thead className="bg-page">
                <tr className="border-y border-line">
                  <th className={th}>Employee</th>
                  <th className={th}>ID</th>
                  <th className={th}>Department</th>
                  <th className={th}>Designation</th>
                  <th className={th}>Joined</th>
                  <th className={th}>Type</th>
                  <th className={th}>Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.joiners.map((j) => (
                  <tr key={j.employee_id} className="h-11">
                    <td className="px-4 py-2.5 whitespace-nowrap">
                      <Link to={`/employees/${j.employee_id}`} className="text-sm font-medium text-primary hover:underline">
                        {j.full_name}
                      </Link>
                    </td>
                    <td className={`${td} text-ink-secondary`}>{j.employee_code}</td>
                    <td className="px-4 py-2.5 whitespace-nowrap">{j.department}</td>
                    <td className="px-4 py-2.5 whitespace-nowrap">{j.designation}</td>
                    <td className={td}>{formatDate(j.joining_date)}</td>
                    <td className="px-4 py-2.5 whitespace-nowrap">{TYPE_BY_VALUE[j.employment_type]?.label ?? j.employment_type}</td>
                    <td className="px-4 py-2.5"><StatusBadge status={j.employment_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <p className="text-xs text-muted">
        Status is the current status. "Deactivated" is today's count: exit dates aren't stored yet, so people who
        left in this range can't be listed.
      </p>
    </div>
  )
}
