import { Link } from 'react-router'
import Spinner from './Spinner'

const VARIANTS = {
  primary: 'bg-primary text-white hover:bg-primary-hover border border-transparent',
  secondary: 'bg-surface text-ink border border-line-strong hover:bg-page',
  ghost: 'bg-transparent text-primary border border-transparent hover:bg-primary-tint',
  danger: 'bg-error text-white border border-transparent hover:brightness-90',
  dangerOutline: 'bg-surface text-error border border-line-strong hover:bg-error-tint',
  dark: 'bg-ink text-white border border-transparent hover:bg-black',
}

const SIZES = {
  sm: 'h-8 px-3 text-[13px]',
  md: 'h-11 px-4 text-sm sm:h-9',
}

/**
 * Design rules: primary for the main action, hover darkens, 2px focus ring,
 * loading shows a spinner and keeps the button width.
 * Pass `to` to render a router link styled as a button.
 */
export default function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  icon: Icon,
  to,
  className = '',
  children,
  type = 'button',
  ...props
}) {
  const classes = [
    'relative inline-flex select-none items-center justify-center gap-2 whitespace-nowrap rounded-control font-medium transition-colors',
    'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary',
    'disabled:cursor-not-allowed disabled:border-transparent disabled:bg-neutral-tint disabled:text-muted',
    VARIANTS[variant],
    SIZES[size],
    className,
  ].join(' ')

  const content = (
    <>
      <span className={`inline-flex items-center gap-2 ${loading ? 'invisible' : ''}`}>
        {Icon && <Icon size={16} aria-hidden="true" />}
        {children}
      </span>
      {loading && (
        <span className="absolute inset-0 flex items-center justify-center">
          <Spinner />
        </span>
      )}
    </>
  )

  if (to) {
    return (
      <Link to={to} className={classes} {...props}>
        {content}
      </Link>
    )
  }

  return (
    <button type={type} className={classes} disabled={disabled || loading} aria-busy={loading} {...props}>
      {content}
    </button>
  )
}
