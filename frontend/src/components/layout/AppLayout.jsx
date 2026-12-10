import { useState } from 'react'
import { Outlet } from 'react-router'
import Header from './Header'
import { PageTitleProvider } from './PageTitle'
import Sidebar from './Sidebar'

/**
 * Sidebar 240px on desktop; on smaller screens it slides in from the left.
 * Page padding 32px (16px on mobile), content max width 1280px.
 */
export default function AppLayout() {
  // Mobile menu; the sidebar closes it via onNavigate when a link is clicked
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <PageTitleProvider>
      <div className="flex min-h-svh">
        {/* Desktop sidebar */}
        <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 border-r border-line bg-surface lg:block">
          <Sidebar />
        </aside>

        {/* Mobile drawer */}
        {menuOpen && (
          <div className="fixed inset-0 z-40 lg:hidden">
            <button
              type="button"
              className="absolute inset-0 bg-ink/40"
              aria-label="Close menu"
              onClick={() => setMenuOpen(false)}
            />
            <aside className="absolute inset-y-0 left-0 w-64 max-w-[85vw] border-r border-line bg-surface pt-[env(safe-area-inset-top)] pb-[env(safe-area-inset-bottom)] shadow-xl">
              <Sidebar onNavigate={() => setMenuOpen(false)} />
            </aside>
          </div>
        )}

        <div className="flex min-w-0 flex-1 flex-col lg:pl-60">
          <Header onOpenMenu={() => setMenuOpen(true)} />
          <main className="mx-auto w-full max-w-7xl flex-1 px-4 pt-6 pb-[calc(1.5rem+env(safe-area-inset-bottom))] sm:px-8 sm:pt-8 sm:pb-[calc(2rem+env(safe-area-inset-bottom))]">
            <Outlet />
          </main>
        </div>
      </div>
    </PageTitleProvider>
  )
}
