export default function EmptyState({ icon: Icon, title, children, action }) {
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center">
      {Icon && (
        <span className="mb-3 flex size-10 items-center justify-center rounded-full bg-primary-tint text-primary">
          <Icon size={20} aria-hidden="true" />
        </span>
      )}
      <p className="font-semibold">{title}</p>
      {children && <p className="mt-1 max-w-sm text-[13px] text-ink-secondary">{children}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}
