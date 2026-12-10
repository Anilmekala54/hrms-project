import { Building2, Plus } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import Alert from '../components/common/Alert'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import { TextArea, TextInput } from '../components/common/FormControls'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import Modal from '../components/common/Modal'
import PageHeader from '../components/common/PageHeader'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { createDepartment, listDepartments } from '../services/departmentService'
import { parseApiError } from '../utils/errors'
import { formatDate } from '../utils/format'

export default function Departments() {
  usePageTitle('Departments')
  const { data, loading, error, reload } = useApi(listDepartments)
  const [adding, setAdding] = useState(false)
  const [notice, setNotice] = useState('')

  const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'

  return (
    <>
      <PageHeader
        title="Departments"
        subtitle={data ? `${data.length} department${data.length === 1 ? '' : 's'}` : ' '}
        actions={<Button icon={Plus} onClick={() => setAdding(true)}>Add department</Button>}
      />
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}

      <div className="rounded-panel border border-line bg-surface">
        {loading && !data ? (
          <FullPageSpinner />
        ) : error ? (
          <div className="p-4"><LoadError message={error} onRetry={reload} /></div>
        ) : data.length === 0 ? (
          <EmptyState icon={Building2} title="No departments yet"
            action={<Button icon={Plus} onClick={() => setAdding(true)}>Add department</Button>}>
            Every employee belongs to a department, so start here.
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-120 text-[13px]">
              <thead className="bg-page">
                <tr className="border-b border-line">
                  <th className={th}>Department</th>
                  <th className={th}>Code</th>
                  <th className={th}>Employees</th>
                  <th className={`${th} hidden sm:table-cell`}>Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.map((d) => (
                  <tr key={d.id}>
                    <td className="px-4 py-3">
                      <p className="text-sm font-medium">{d.name}</p>
                      {d.description && <p className="text-ink-secondary">{d.description}</p>}
                      {!d.is_active && <Badge className="mt-1">Inactive</Badge>}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">{d.code || '—'}</td>
                    <td className="tabular px-4 py-3">
                      <Link to={`/employees?department_id=${d.id}`} className="text-primary hover:underline">
                        {d.employee_count}
                      </Link>
                    </td>
                    <td className="tabular hidden px-4 py-3 text-ink-secondary sm:table-cell">{formatDate(d.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <AddDepartmentDialog
        open={adding}
        onClose={() => setAdding(false)}
        onCreated={(dept) => {
          setNotice(`${dept.name} was added.`)
          reload()
        }}
      />
    </>
  )
}

const EMPTY = { name: '', code: '', description: '' }

function AddDepartmentDialog({ open, onClose, onCreated }) {
  const [values, setValues] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const close = () => {
    setValues(EMPTY)
    setErrors({})
    setFormError('')
    onClose()
  }

  const submit = async (event) => {
    event.preventDefault()
    const found = {}
    if (values.name.trim().length < 2) found.name = 'Enter a department name (at least 2 characters).'
    if (values.code.trim() && !/^[A-Za-z0-9-]{2,20}$/.test(values.code.trim())) {
      found.code = 'Use 2–20 letters, numbers or hyphens, e.g. ENG.'
    }
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length) return

    setSaving(true)
    try {
      const dept = await createDepartment({
        name: values.name.trim(),
        code: values.code.trim() || null,
        description: values.description.trim() || null,
      })
      onCreated(dept)
      close()
    } catch (error) {
      const parsed = parseApiError(error)
      setErrors(parsed.fields)
      if (!Object.keys(parsed.fields).length) setFormError(parsed.message)
    } finally {
      setSaving(false)
    }
  }

  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  return (
    <Modal
      open={open}
      onClose={close}
      title="Add department"
      footer={
        <>
          <Button variant="secondary" onClick={close} disabled={saving}>Cancel</Button>
          <Button type="submit" form="add-department" loading={saving}>Save department</Button>
        </>
      }
    >
      <form id="add-department" onSubmit={submit} noValidate className="space-y-4">
        {formError && <Alert>{formError}</Alert>}
        <TextInput label="Name" required value={values.name} onChange={set('name')} error={errors.name} maxLength={100} autoFocus />
        <TextInput label="Code" placeholder="e.g. ENG" hint="Optional short code." value={values.code} onChange={set('code')} error={errors.code} maxLength={20} />
        <TextArea label="Description" value={values.description} onChange={set('description')} error={errors.description} maxLength={1000} />
      </form>
    </Modal>
  )
}
