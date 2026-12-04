import { STATUS_BY_VALUE } from '../../utils/constants'

const TONES = {
  success: 'bg-success-tint text-success',
  warning: 'bg-warning-tint text-warning',
  error: 'bg-error-tint text-error',
  info: 'bg-info-tint text-info',
  neutral: 'bg-neutral-tint text-ink-secondary',
  primary: 'bg-primary-tint text-primary',
}

/** Pill badge. Status colors always come with a text label (design rule). */
export default function Badge({ tone = 'neutral', children, className = '' }) {
  return (
    <span className={`inline-flex items-center whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ${TONES[tone]} ${className}`}>
      {children}
    </span>
  )
}

export function StatusBadge({ status }) {
  const meta = STATUS_BY_VALUE[status] || { label: status, tone: 'neutral' }
  return <Badge tone={meta.tone}>{meta.label}</Badge>
}
