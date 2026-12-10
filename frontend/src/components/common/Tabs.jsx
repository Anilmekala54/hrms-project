/**
 * Underlined tabs, as in the design (Daily | Monthly). tabs = [{ value, label, icon? }]
 * On narrow screens the bar scrolls sideways by itself instead of widening the page.
 * The grey line is an inset shadow (not a border), so it isn't cut off by the scrolling.
 * line={false} for tabs that sit in their own white bar.
 */
export default function Tabs({ tabs, value, onChange, label = 'Views', className = 'mb-5', line = true }) {
  return (
    <div
      role="tablist"
      aria-label={label}
      className={[
        'flex gap-6 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden',
        line ? 'shadow-[inset_0_-1px_0_var(--color-line)]' : '',
        className,
      ].join(' ')}
    >
      {tabs.map((tab) => {
        const active = tab.value === value
        return (
          <button
            key={tab.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(tab.value)}
            className={[
              'inline-flex min-h-11 shrink-0 items-center gap-2 whitespace-nowrap border-b-2 px-1 pb-2.5 text-sm transition-colors sm:min-h-0',
              'focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-primary',
              active ? 'border-primary font-medium text-primary' : 'border-transparent text-ink-secondary hover:text-ink',
            ].join(' ')}
          >
            {tab.icon && <tab.icon size={16} aria-hidden="true" />}
            {tab.label}
          </button>
        )
      })}
    </div>
  )
}
