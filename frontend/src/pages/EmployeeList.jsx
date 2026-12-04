import { Search, UserPlus, Users } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Pagination from '../components/common/Pagination'
import Spinner from '../components/common/Spinner'
import EmployeeTable from '../components/employees/EmployeeTable'
import StatusChangeDialog from '../components/employees/StatusChangeDialog'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { listDepartments } from '../services/departmentService'
import { listDesignations } from '../services/designationService'
import { listEmployees } from '../services/employeeService'
import { EMPLOYMENT_STATUS } from '../utils/constants'

const PAGE_SIZE = 10
const selectClass =
  'h-11 rounded-control border border-line-strong bg-surface px-3 pr-8 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'

export default function EmployeeList() {
  usePageTitle('Employees')

  // Filters live in the URL (?q=&status=&department_id=&page=) so refresh/back keep them.
  const [params, setParams] = useSearchParams()
  const q = params.get('q') || ''
  const status = params.get('status') || ''
  const departmentId = params.get('department_id') || ''
  const designationId = params.get('designation_id') || ''
  const page = Number(params.get('page')) || 1

  const [searchText, setSearchText] = useState(q)
  const [statusTarget, setStatusTarget] = useState(null)

  const updateParams = (changes) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([key, value]) => (value ? next.set(key, value) : next.delete(key)))
    if (!('page' in changes)) next.delete('page') // new filter -> back to page 1
    setParams(next, { replace: true })
  }

  // Wait until typing pauses before searching
  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchText.trim() !== q) updateParams({ q: searchText.trim() })
    }, 300)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchText])

  const employees = useApi(
    () => listEmployees({ q, status, department_id: departmentId, designation_id: designationId, page, page_size: PAGE_SIZE }),
    [q, status, departmentId, designationId, page],
  )
  const departments = useApi(listDepartments)
  const designations = useApi(listDesignations)

  const result = employees.data
  const departmentOptions = departments.data ?? []
  const hasFilters = Boolean(q || status || departmentId || designationId)
  // Designation filter lists only the chosen department's designations
  const designationOptions = (designations.data ?? []).filter(
    (d) => !departmentId || String(d.department.id) === departmentId,
  )
  const activeHeadcount = departmentOptions.reduce((sum, d) => sum + d.employee_count, 0)

  return (
    <>
      <PageHeader
        title="Employees"
        subtitle={
          departments.data
            ? `${activeHeadcount} current ${activeHeadcount === 1 ? 'person' : 'people'} across ${departmentOptions.length} departments`
            : ' '
        }
        actions={<Button to="/employees/new" icon={UserPlus}>Add employee</Button>}
      />

      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
        <label className="relative sm:w-80">
          <span className="sr-only">Search employees</span>
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" aria-hidden="true" />
          <input
            type="search"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Search name, ID, email or job title"
            className={`${selectClass} w-full pl-9 pr-3`}
          />
        </label>
        <select
          aria-label="Filter by status"
          value={status}
          onChange={(e) => updateParams({ status: e.target.value })}
          className={selectClass}
        >
          <option value="">All statuses</option>
          {EMPLOYMENT_STATUS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
        </select>
        <select
          aria-label="Filter by department"
          value={departmentId}
          onChange={(e) => updateParams({ department_id: e.target.value, designation_id: '' })}
          className={selectClass}
        >
          <option value="">All departments</option>
          {departmentOptions.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
        <select
          aria-label="Filter by designation"
          value={designationId}
          onChange={(e) => updateParams({ designation_id: e.target.value })}
          className={selectClass}
        >
          <option value="">All designations</option>
          {designationOptions.map((d) => (
            <option key={d.id} value={d.id}>{departmentId ? d.title : `${d.title} · ${d.department.name}`}</option>
          ))}
        </select>
        {employees.loading && result && <Spinner className="self-center text-muted" />}
      </div>

      <div className="rounded-panel border border-line bg-surface">
        {employees.loading && !result ? (
          <FullPageSpinner label="Loading employees…" />
        ) : employees.error ? (
          <div className="p-4"><LoadError message={employees.error} onRetry={employees.reload} /></div>
        ) : result.items.length === 0 ? (
          hasFilters ? (
            <EmptyState icon={Search} title="No employees match these filters"
              action={<Button variant="secondary" onClick={() => { setSearchText(''); setParams({}, { replace: true }) }}>Clear filters</Button>}>
              Try a different name, ID or email, or clear the filters.
            </EmptyState>
          ) : (
            <EmptyState icon={Users} title="No employees yet" action={<Button to="/employees/new" icon={UserPlus}>Add employee</Button>}>
              Employees you add will appear here.
            </EmptyState>
          )
        ) : (
          <>
            <EmployeeTable employees={result.items} onToggleStatus={setStatusTarget} />
            <Pagination
              page={result.page}
              pageSize={result.page_size}
              total={result.total}
              pages={result.pages}
              noun={result.total === 1 ? 'employee' : 'employees'}
              onChange={(n) => updateParams({ page: n > 1 ? String(n) : '' })}
            />
          </>
        )}
      </div>

      <StatusChangeDialog
        employee={statusTarget}
        onClose={() => setStatusTarget(null)}
        onChanged={() => {
          employees.reload()
          departments.reload()
        }}
      />
    </>
  )
}
