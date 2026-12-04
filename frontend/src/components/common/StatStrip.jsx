const NOTE_TONES = {
  success: 'text-success',
  warning: 'text-warning',
  error: 'text-error',
  info: 'text-info',
  muted: 'text-ink-secondary',
}

const COLUMNS = {
  4: 'lg:grid-cols-4',
  5: 'lg:grid-cols-5',
}

/**
 * The row of key numbers at the top of a page: one panel split into cells.
 * stats = [{ label, value, note, noteTone }]
 * compact: smaller values, for text (names, dates) rather than numbers.
 * The 1px gaps over a border-coloured background draw the dividers, so any
 * number of cells lines up on every screen size.
 */
export default function StatStrip({ stats, compact = false, columns = 4 }) {
  const valueClass = compact ? 'text-lg leading-7' : 'text-[28px] leading-9'
  return (
    <div
      className={[
        'grid grid-cols-2 gap-px overflow-hidden rounded-panel border border-line bg-line',
        '[&>*:last-child:nth-child(odd)]:col-span-2 lg:[&>*:last-child:nth-child(odd)]:col-span-1',
        COLUMNS[columns] ?? COLUMNS[4],
      ].join(' ')}
    >
      {stats.map((stat) => (
        <div key={stat.label} className="bg-surface px-5 py-4">
          <p className="text-[13px] text-ink-secondary">{stat.label}</p>
          <p className={`tabular mt-1 font-semibold ${valueClass}`}>{stat.value}</p>
          {stat.note && <p className={`mt-0.5 text-xs ${NOTE_TONES[stat.noteTone || 'muted']}`}>{stat.note}</p>}
        </div>
      ))}
    </div>
  )
}
