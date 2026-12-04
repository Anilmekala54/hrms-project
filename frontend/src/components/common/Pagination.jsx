/** "Showing 1–10 of 248 employees" + Previous / page numbers / Next */
export default function Pagination({ page, pageSize, total, pages, onChange, noun = 'results' }) {
  if (!total) return null
  const from = (page - 1) * pageSize + 1
  const to = Math.min(page * pageSize, total)

  return (
    <div className="flex flex-col items-center justify-between gap-3 border-t border-line px-4 py-3 sm:flex-row">
      <p className="tabular text-[13px] text-ink-secondary">
        Showing {from}–{to} of {total} {noun}
      </p>
      {pages > 1 && (
        <nav className="flex items-center gap-1" aria-label="Pagination">
          <PageButton disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</PageButton>
          {pageNumbers(page, pages).map((n, i) =>
            n === '…' ? (
              <span key={`gap-${i}`} className="px-1 text-muted">…</span>
            ) : (
              <PageButton key={n} active={n === page} onClick={() => onChange(n)}>{n}</PageButton>
            ),
          )}
          <PageButton disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</PageButton>
        </nav>
      )}
    </div>
  )
}

function PageButton({ active, disabled, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-current={active ? 'page' : undefined}
      className={[
        'tabular h-8 min-w-8 rounded-control px-2.5 text-[13px] font-medium',
        active ? 'bg-primary-tint text-primary' : 'border border-line-strong bg-surface text-ink hover:bg-page',
        typeof children === 'number' && !active ? 'border-transparent' : '',
        'disabled:cursor-not-allowed disabled:text-muted disabled:hover:bg-surface',
      ].join(' ')}
    >
      {children}
    </button>
  )
}

/** [1, 2, 3, '…', 10] style list around the current page */
function pageNumbers(page, pages) {
  if (pages <= 7) return Array.from({ length: pages }, (_, i) => i + 1)
  const set = new Set([1, pages, page - 1, page, page + 1])
  const list = [...set].filter((n) => n >= 1 && n <= pages).sort((a, b) => a - b)
  const out = []
  list.forEach((n, i) => {
    if (i > 0 && n - list[i - 1] > 1) out.push('…')
    out.push(n)
  })
  return out
}
