const NOTE_TONES = {
  success: 'text-success',
  warning: 'text-warning',
  error: 'text-error',
  info: 'text-info',
  muted: 'text-ink-secondary',
}

/**
 * The row of key numbers at the top of a dashboard: one panel split into cells.
 * stats = [{ label, value, note, noteTone }]
 * compact: smaller values, for text (names, dates) rather than numbers.
 */
export default function StatStrip({ stats, compact = false }) {
  const valueClass = compact ? 'text-lg leading-7' : 'text-[28px] leading-9'
  return (
    <div className="grid grid-cols-2 overflow-hidden rounded-panel border border-line bg-surface lg:grid-cols-4">
      {stats.map((stat, index) => (
        <div
          key={stat.label}
          className={[
            'px-5 py-4',
            index % 2 === 1 ? 'border-l border-line' : '',
            index >= 2 ? 'border-t border-line lg:border-t-0' : '',
            index === 2 ? 'lg:border-l' : '',
          ].join(' ')}
        >
          <p className="text-[13px] text-ink-secondary">{stat.label}</p>
          <p className={`tabular mt-1 font-semibold ${valueClass}`}>{stat.value}</p>
          {stat.note && <p className={`mt-0.5 text-xs ${NOTE_TONES[stat.noteTone || 'muted']}`}>{stat.note}</p>}
        </div>
      ))}
    </div>
  )
}
