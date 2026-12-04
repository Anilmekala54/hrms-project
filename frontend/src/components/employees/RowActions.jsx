import { Ellipsis } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'

/** The "…" menu at the end of an employee row. */
export default function RowActions({ employee, onToggleStatus }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const isInactive = employee.employment_status === 'inactive'

  useEffect(() => {
    if (!open) return
    const close = (e) => !ref.current?.contains(e.target) && setOpen(false)
    const onKey = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('mousedown', close)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', close)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const item = 'block w-full px-3 py-2 text-left text-sm hover:bg-page'

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="rounded-control p-1.5 text-muted hover:bg-page hover:text-ink"
        aria-label={`Actions for ${employee.full_name}`}
        aria-haspopup="menu"
        aria-expanded={open}
      >
        <Ellipsis size={18} />
      </button>
      {open && (
        <div role="menu" className="absolute right-0 z-10 mt-1 w-44 rounded-panel border border-line bg-surface py-1 shadow-lg">
          <Link role="menuitem" to={`/employees/${employee.id}`} className={item}>View details</Link>
          <Link role="menuitem" to={`/employees/${employee.id}/edit`} className={item}>Edit</Link>
          <button
            role="menuitem"
            type="button"
            className={`${item} ${isInactive ? 'text-primary' : 'text-error'}`}
            onClick={() => {
              setOpen(false)
              onToggleStatus(employee)
            }}
          >
            {isInactive ? 'Reactivate' : 'Deactivate'}
          </button>
        </div>
      )}
    </div>
  )
}
