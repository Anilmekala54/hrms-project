import { initials } from '../../utils/format'

const SIZES = {
  sm: 'size-7 text-[11px]',
  md: 'size-8 text-xs',
  lg: 'size-14 text-lg',
  xl: 'size-20 text-2xl',
}

/** Initials avatar. "primary" tone is used for the signed-in user. */
export default function Avatar({ name, size = 'md', tone = 'neutral' }) {
  const colors = tone === 'primary' ? 'bg-primary-tint text-primary' : 'bg-neutral-tint text-ink-secondary'
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full font-semibold ${SIZES[size]} ${colors}`}
      aria-hidden="true"
    >
      {initials(name)}
    </span>
  )
}
