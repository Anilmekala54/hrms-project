/** White bordered panel (10px radius) used for cards, forms and tables. */
export default function Panel({ title, subtitle, action, className = '', bodyClassName = 'p-5', children }) {
  return (
    <section className={`rounded-panel border border-line bg-surface ${className}`}>
      {(title || action) && (
        <header className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div>
            {title && <h2 className="text-[15px] font-semibold leading-[22px]">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-[13px] text-ink-secondary">{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      <div className={bodyClassName}>{children}</div>
    </section>
  )
}
