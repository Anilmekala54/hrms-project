import { useState } from 'react'
import Alert from '../components/common/Alert'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import { usePageTitle } from '../components/layout/PageTitle'
import WorkingHoursForm from '../components/settings/WorkingHoursForm'
import { useAuth } from '../context/useAuth'
import useApi from '../hooks/useApi'
import { getWorkingHours } from '../services/settingsService'
import { ROLES } from '../utils/constants'

/** Settings (Admin and HR). Admin can save; HR sees the same values read-only.
 *  The backend enforces the same rule (PUT is Admin only). */
export default function Settings() {
  usePageTitle('Settings')
  const { user } = useAuth()
  const canEdit = user?.role === ROLES.ADMIN
  const workingHours = useApi(getWorkingHours)
  const [notice, setNotice] = useState('')

  return (
    <>
      <PageHeader title="Settings" subtitle="Company-wide rules for attendance and leave." />
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}

      {workingHours.loading && !workingHours.data ? (
        <FullPageSpinner />
      ) : workingHours.error ? (
        <LoadError message={workingHours.error} onRetry={workingHours.reload} />
      ) : (
        <WorkingHoursForm
          key={workingHours.data.updated_at ?? 'defaults'}
          settings={workingHours.data}
          canEdit={canEdit}
          onSaved={(saved) => {
            workingHours.setData(saved)
            setNotice('Working hours saved. The new rules apply from now on.')
          }}
        />
      )}
    </>
  )
}
