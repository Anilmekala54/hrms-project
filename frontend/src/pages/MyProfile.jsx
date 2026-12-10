import { Pencil } from 'lucide-react'
import { useState } from 'react'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import { TextArea, TextInput } from '../components/common/FormControls'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Panel from '../components/common/Panel'
import {
  AccountPanel,
  JobDetailsPanel,
  PersonalInfoPanel,
  ProfileHeader,
} from '../components/employees/ProfilePanels'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { getEmployeeDashboard } from '../services/dashboardService'
import { updateMyContact } from '../services/employeeService'
import { checkPhone } from '../utils/employeeValidation'
import { parseApiError } from '../utils/errors'

export default function MyProfile() {
  usePageTitle('My Profile')
  // The employee dashboard endpoint returns the signed-in user's own full profile.
  const { data, loading, error, reload, setData } = useApi(getEmployeeDashboard)
  const [editing, setEditing] = useState(false)
  const [notice, setNotice] = useState('')

  if (loading) return <FullPageSpinner />
  if (error) return <LoadError message={error} onRetry={reload} />

  const { profile } = data
  return (
    <>
      <PageHeader title="My Profile" subtitle="Job details are managed by HR " />
      <div className="space-y-6">
        {notice && <Alert tone="success">{notice}</Alert>}
        <ProfileHeader employee={profile} />
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 cursor-pointer">
          {editing ? (
            <ContactEditor
              profile={profile}
              onCancel={() => setEditing(false)}
              onSaved={(updated) => {
                setData({ ...data, profile: updated })
                setEditing(false)
                setNotice('Your contact details were updated.')
              }}
            />
          ) : (
            <PersonalInfoPanel
              employee={profile}
              subtitle="You can update your phone number and address."
              action={
                <Button variant="secondary" size="sm" icon={Pencil} onClick={() => { setNotice(''); setEditing(true) }}>
                  Edit
                </Button>
              }
            />
          )}
          <JobDetailsPanel employee={profile} subtitle="Managed by HR. Ask HR if something is wrong." />
          <AccountPanel employee={profile} />
        </div>
      </div>
    </>
  )
}

function ContactEditor({ profile, onCancel, onSaved }) {
  const [phone, setPhone] = useState(profile.phone ?? '')
  const [address, setAddress] = useState(profile.address ?? '')
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setFormError('')
    const phoneError = checkPhone(phone)
    setErrors(phoneError ? { phone: phoneError } : {})
    if (phoneError) return

    setSaving(true)
    try {
      onSaved(await updateMyContact({ phone: phone.trim() || null, address: address.trim() || null }))
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setErrors(fields)
      if (!Object.keys(fields).length) setFormError(message)
      setSaving(false)
    }
  }

  return (
    <Panel title="Personal information" subtitle="You can update your phone number and address.">
      <form onSubmit={submit} noValidate className="space-y-4">
        {formError && <Alert>{formError}</Alert>}
        <TextInput label="Work email" value={profile.email} disabled hint="Ask HR to change your work email." />
        <TextInput label="Phone" type="tel" placeholder="+91 98765 43210" value={phone}
          onChange={(e) => setPhone(e.target.value)} error={errors.phone} maxLength={20} autoFocus />
        <TextArea label="Address" value={address} onChange={(e) => setAddress(e.target.value)}
          error={errors.address} maxLength={500} />
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onCancel} disabled={saving}>Cancel</Button>
          <Button type="submit" loading={saving}>Save</Button>
        </div>
      </form>
    </Panel>
  )
}
