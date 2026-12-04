/** Label / value rows, as on the My Profile design. rows = [{ label, value }] */
export default function InfoList({ rows }) {
  return (
    <dl className="divide-y divide-line">
      {rows.map((row) => (
        <div key={row.label} className="flex items-baseline justify-between gap-4 py-3 first:pt-0 last:pb-0">
          <dt className="shrink-0 text-ink-secondary">{row.label}</dt>
          <dd className="min-w-0 break-words text-right font-medium">
            {row.value || <span className="font-normal text-muted">Not added</span>}
          </dd>
        </div>
      ))}
    </dl>
  )
}
