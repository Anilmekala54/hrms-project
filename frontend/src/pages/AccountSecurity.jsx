import { KeyRound, Mail, ShieldCheck } from 'lucide-react'
import { useSearchParams } from 'react-router'
import ChangeEmailForm from '../components/account/ChangeEmailForm'
import ChangePasswordForm from '../components/account/ChangePasswordForm'
import InfoList from '../components/common/InfoList'
import PageHeader from '../components/common/PageHeader'
import Panel from '../components/common/Panel'
import Tabs from '../components/common/Tabs'
import { usePageTitle } from '../components/layout/PageTitle'
import { useAuth } from '../context/useAuth'
import { ROLE_LABELS } from '../utils/constants'

const TABS = [
  { value: 'overview', label: 'Overview', icon: ShieldCheck },
  { value: 'password', label: 'Change password', icon: KeyRound },
  { value: 'email', label: 'Change email', icon: Mail },
]

/** Admin's own sign-in details: password and sign-in email. */
export default function AccountSecurity() {
  usePageTitle('Account security')
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const tab = TABS.some((t) => t.value === params.get('tab')) ? params.get('tab') : 'overview'

  return (
    <>
      <PageHeader title="Account security" subtitle="Your sign-in email and password." />
      <Tabs tabs={TABS} value={tab} onChange={(value) => setParams({ tab: value }, { replace: true })} label="Account security" />

      {tab === 'overview' && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <Panel title="Sign-in details">
            <InfoList rows={[
              { label: 'Sign-in email', value: user.email },
              { label: 'Role', value: ROLE_LABELS[user.role] },
            ]} />
          </Panel>
          <Panel title="If you forget your password">
            <ul className="list-disc space-y-2 pl-5 text-[13px] text-ink-secondary">
              <li>Use <strong className="text-ink">Forgot password?</strong> on the sign-in page. A reset link is sent to your sign-in email and works once, for 15 minutes.</li>
              <li>Keep your sign-in email up to date, because the reset link can only reach that inbox.</li>
              <li>If you can no longer open that inbox, your server administrator can run the emergency recovery script.</li>
            </ul>
          </Panel>
        </div>
      )}
      {tab === 'password' && <ChangePasswordForm />}
      {tab === 'email' && <ChangeEmailForm />}
    </>
  )
}
