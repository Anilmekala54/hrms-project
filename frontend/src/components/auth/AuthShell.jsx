import { ArrowLeft } from 'lucide-react'
import { useEffect } from 'react'
import { Link } from 'react-router'
import { COMPANY_NAME } from '../../utils/constants'
import Logo from '../common/Logo'

/** Centered card with the logo, for pages used without signing in (same look as Sign in). */
export default function AuthShell({ title, subtitle, icon: Icon, children, footer = true }) {
  useEffect(() => {
    document.title = `${title} · ${COMPANY_NAME}`
  }, [title])

  return (
    <div className="flex min-h-svh items-center justify-center px-4 pt-[calc(2.5rem+env(safe-area-inset-top))] pb-[calc(2.5rem+env(safe-area-inset-bottom))]">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex justify-center">
          <Logo size="lg" />
        </div>
        <div className="rounded-panel border border-line bg-surface p-6 sm:p-8">
          {Icon && (
            <span className="mb-4 flex size-10 items-center justify-center rounded-full bg-primary-tint text-primary">
              <Icon size={20} aria-hidden="true" />
            </span>
          )}
          <h1 className="text-[22px] font-semibold leading-7">{title}</h1>
          {subtitle && <p className="mt-1 text-ink-secondary">{subtitle}</p>}
          {children}
        </div>
        {footer && (
          <div className="mt-4 text-center text-[13px]">
            <Link to="/login" className="inline-flex items-center gap-1.5 text-ink-secondary hover:text-ink">
              <ArrowLeft size={14} aria-hidden="true" /> Back to sign in
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
