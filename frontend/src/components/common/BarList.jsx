/**
 * Horizontal bars, as in "Employees by department".
 * items = [{ key, label, value, tone? }]  — widths are relative to the largest value.
 */
export default function BarList({ items, emptyText = 'No data yet.' }) {
  const max = Math.max(0, ...items.map((item) => item.value))
  if (!items.length) return <p className="text-[13px] text-muted">{emptyText}</p>

  return (
    <ul className="space-y-3">
      {items.map((item) => (
        <li key={item.key} className="grid grid-cols-[minmax(0,9rem)_1fr_2.5rem] items-center gap-3">
          <span className="truncate text-[13px]" title={item.label}>{item.label}</span>
          <span className="h-1.5 overflow-hidden rounded-full bg-neutral-tint" aria-hidden="true">
            <span
              className={`block h-full rounded-full ${item.tone === 'muted' ? 'bg-muted' : 'bg-primary'}`}
              style={{ width: max ? `${(item.value / max) * 100}%` : '0%' }}
            />
          </span>
          <span className="tabular text-right text-[13px]">{item.value}</span>
        </li>
      ))}
    </ul>
  )
}
