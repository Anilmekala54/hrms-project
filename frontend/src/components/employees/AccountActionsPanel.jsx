import { KeyRound, UserCheck, UserX } from 'lucide-react'
import Alert from '../common/Alert'
import Button from '../common/Button'
import Panel from '../common/Panel'

/**
 * Employee Details > Account details tab: the two account actions, each with a
 * short line that says what will happen. The dialogs themselves live in the page.
 */
export default function AccountActionsPanel({ employee, isSelf, onResetPassword, onChangeStatus }) {
  const isInactive = employee.employment_status === 'inactive'

  return (
    <Panel title="Account actions">
      {isSelf ? (
        <p className="text-[13px] text-ink-secondary">
          This is your own account. Use Change password from your profile menu; another admin must deactivate it.
        </p>
      ) : (
        <div className="divide-y divide-line">
          {!isInactive && (
            <Action
              title="Reset password"
              text="Gives a temporary password and signs them out everywhere. They choose a new one at next sign-in."
              button={<Button variant="secondary" icon={KeyRound} onClick={onResetPassword}>Reset password</Button>}
            />
          )}
          <Action
            title={isInactive ? 'Reactivate employee' : 'Deactivate employee'}
            text={isInactive
              ? 'Lets them sign in again. Their history was kept.'
              : 'Blocks sign-in. Attendance and leave history are kept, and you can reactivate any time.'}
            button={
              <Button variant={isInactive ? 'primary' : 'dangerOutline'} icon={isInactive ? UserCheck : UserX} onClick={onChangeStatus}>
                {isInactive ? 'Reactivate' : 'Deactivate'}
              </Button>
            }
          />
        </div>
      )}
      <Alert tone="info" className="mt-4">
        Sign-in access follows employment status: deactivating the employee also disables their login.
      </Alert>
    </Panel>
  )
}

function Action({ title, text, button }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 py-4 first:pt-0 last:pb-0">
      <div className="min-w-0 flex-1 basis-56">
        <p className="font-medium">{title}</p>
        <p className="mt-0.5 text-[13px] text-ink-secondary">{text}</p>
      </div>
      {button}
    </div>
  )
}
