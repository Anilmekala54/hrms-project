import Spinner from './Spinner'

export default function FullPageSpinner({ label = 'Loading…' }) {
  return (
    <div className="flex min-h-[50vh] flex-1 items-center justify-center gap-2 text-ink-secondary" role="status">
      <Spinner size={18} />
      <span>{label}</span>
    </div>
  )
}
