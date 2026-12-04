/** Underlined tabs, as in the design (Daily | Monthly). tabs = [{ value, label }] */
export default function Tabs({ tabs, value, onChange, label = 'Views' }) {
  return (
    <div role="tablist" aria-label={label} className="mb-5 flex gap-6 border-b border-line">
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
              '-mb-px border-b-2 px-1 pb-2.5 text-sm transition-colors',
              active ? 'border-primary font-medium text-primary' : 'border-transparent text-ink-secondary hover:text-ink',
            ].join(' ')}
          >
            {tab.label}
          </button>
        )
      })}
    </div>
  )
}
