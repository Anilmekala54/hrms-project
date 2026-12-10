import { Pencil, Plus, Star } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import Alert from '../components/common/Alert'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import DesignationDialog from '../components/designations/DesignationDialog'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { listDepartments } from '../services/departmentService'
import { listDesignations } from '../services/designationService'

const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'
const selectClass =
  'h-11 rounded-control border border-line-strong bg-surface px-3 pr-8 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'

export default function Designations() {
  usePageTitle('Designations')
  const [departmentId, setDepartmentId] = useState('')
  const designations = useApi(() => listDesignations({ department_id: departmentId }), [departmentId])
  const departments = useApi(listDepartments)
  const [dialog, setDialog] = useState(null) // null | { designation?: object }
  const [notice, setNotice] = useState('')

  const rows = designations.data ?? []
  const activeDepartments = (departments.data ?? []).filter((d) => d.is_active)

  return (
    <>
      <PageHeader
        title="Designations"
        subtitle="Job titles and levels"
        actions={<Button icon={Plus} onClick={() => setDialog({})} disabled={!activeDepartments.length}>Add designation</Button>}
      />
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}
      {departments.data && !activeDepartments.length && (
        <Alert tone="info" className="mb-4">
          Every designation belongs to a department. <Link to="/departments" className="font-medium underline">Add a department</Link> first.
        </Alert>
      )}

      <div className="mb-4">
        <select aria-label="Filter by department" value={departmentId}
          onChange={(e) => setDepartmentId(e.target.value)} className={selectClass}>
          <option value="">All departments</option>
          {(departments.data ?? []).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
      </div>

      <div className="rounded-panel border border-line bg-surface">
        {designations.loading && !designations.data ? (
          <FullPageSpinner />
        ) : designations.error ? (
          <div className="p-4"><LoadError message={designations.error} onRetry={designations.reload} /></div>
        ) : rows.length === 0 ? (
          <EmptyState icon={Star} title={departmentId ? 'No designations in this department' : 'No designations yet'}
            action={activeDepartments.length > 0 && <Button icon={Plus} onClick={() => setDialog({})}>Add designation</Button>}>
            Designations are the job titles you choose from when adding an employee.
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-140 text-[13px]">
              <thead className="bg-page">
                <tr className="border-b border-line">
                  <th className={th}>Designation</th>
                  <th className={th}>Department</th>
                  <th className={th}>Level</th>
                  <th className={th}>Employees</th>
                  <th className={th}><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((d) => (
                  <tr key={d.id} className={d.is_active ? '' : 'text-ink-secondary'}>
                    <td className="px-4 py-3">
                      <span className="text-sm font-medium">{d.title}</span>
                      {!d.is_active && <Badge className="ml-2">Inactive</Badge>}
                    </td>
                    <td className="px-4 py-3">{d.department.name}</td>
                    <td className="px-4 py-3">{d.level || '—'}</td>
                    <td className="tabular px-4 py-3">
                      <Link to={`/employees?designation_id=${d.id}`} className="text-primary hover:underline">
                        {d.employee_count}
                      </Link>
                    </td>
                    <td className="px-2 py-1 text-right">
                      <button
                        type="button"
                        onClick={() => setDialog({ designation: d })}
                        className="rounded-control p-1.5 text-muted hover:bg-page hover:text-ink"
                        aria-label={`Edit ${d.title}`}
                      >
                        <Pencil size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {dialog && (
        <DesignationDialog
          designation={dialog.designation}
          departments={activeDepartments}
          defaultDepartmentId={departmentId}
          onClose={() => setDialog(null)}
          onSaved={(saved, isNew) => {
            setNotice(isNew ? `${saved.title} was added to ${saved.department.name}.` : `${saved.title} was updated.`)
            designations.reload()
          }}
        />
      )}
    </>
  )
}
