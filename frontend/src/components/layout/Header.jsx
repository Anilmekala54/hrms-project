import { Menu } from 'lucide-react'
import { Fragment } from 'react'
import { Link } from 'react-router'
import { usePageCrumbs } from './PageTitle'
import UserMenu from './UserMenu'

/** 56px top bar: menu button (mobile), page title or breadcrumbs, account menu. */
export default function Header({ onOpenMenu }) {
  const crumbs = usePageCrumbs()

  return (
    <header className="sticky top-0 z-20 flex h-[calc(3.5rem+env(safe-area-inset-top))] shrink-0 items-center gap-3 border-b border-line bg-surface px-4 pt-[env(safe-area-inset-top)] sm:px-8">
      <button
        type="button"
        onClick={onOpenMenu}
        className="-ml-2 flex size-10 items-center justify-center rounded-control text-ink-secondary hover:bg-page lg:hidden"
        aria-label="Open menu"
      >
        <Menu size={20} />
      </button>

      <nav aria-label="Breadcrumb" className="min-w-0 flex-1">
        <ol className="flex items-center gap-2 truncate text-sm">
          {crumbs.map((crumb, i) => (
            <Fragment key={crumb.label}>
              {i > 0 && <li aria-hidden="true" className="text-muted">/</li>}
              <li className="truncate">
                {crumb.to ? (
                  <Link to={crumb.to} className="text-ink-secondary hover:text-ink">{crumb.label}</Link>
                ) : (
                  <span className="font-medium" aria-current="page">{crumb.label}</span>
                )}
              </li>
            </Fragment>
          ))}
        </ol>
      </nav>

      <UserMenu />
    </header>
  )
}
