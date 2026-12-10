import { Share, SquarePlus } from 'lucide-react'
import Button from '../components/common/Button'
import Modal from '../components/common/Modal'
import { closeIosSteps, useInstallState } from './installPrompt'

/**
 * iPhone / iPad have no install button: this dialog shows the Safari steps.
 * Mounted once in App.jsx; opened by requestInstall() from any "Install HRMS app" option.
 */
export default function IosInstallSteps() {
  const { iosStepsOpen } = useInstallState()
  return (
    <Modal open={iosStepsOpen} onClose={closeIosSteps} title="Install HRMS on iPhone or iPad"
      footer={<Button onClick={closeIosSteps}>Got it</Button>}>
      <ol className="space-y-3 text-sm">
        <li className="flex gap-3">
          <Step n={1} />
          <span>Open this page in <strong>Safari</strong>.</span>
        </li>
        <li className="flex gap-3">
          <Step n={2} />
          <span>Tap the <strong>Share</strong> button <Share size={16} className="inline align-text-bottom" aria-hidden="true" /> in the toolbar.</span>
        </li>
        <li className="flex gap-3">
          <Step n={3} />
          <span>Scroll down, tap <strong>Add to Home Screen</strong> <SquarePlus size={16} className="inline align-text-bottom" aria-hidden="true" />, then <strong>Add</strong>.</span>
        </li>
      </ol>
      <p className="mt-4 text-[13px] text-ink-secondary">
        HRMS then opens from your home screen like an app. An internet connection is needed to check in or out.
      </p>
    </Modal>
  )
}

function Step({ n }) {
  return (
    <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-primary-tint text-xs font-semibold text-primary" aria-hidden="true">
      {n}
    </span>
  )
}
