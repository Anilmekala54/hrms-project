import { X } from 'lucide-react'
import { useEffect, useRef } from 'react'

/** Accessible dialog built on the native <dialog> element (Esc closes it). */
export default function Modal({ open, title, onClose, children, footer }) {
  const ref = useRef(null)

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      className="m-auto w-[calc(100%-32px)] max-w-md rounded-panel border border-line bg-surface p-0 text-ink backdrop:bg-ink/40"
    >
      {open && (
        <>
          <header className="flex items-center justify-between border-b border-line px-5 py-4">
            <h2 className="text-[15px] font-semibold">{title}</h2>
            <button
              type="button"
              onClick={onClose}
              className="rounded-control p-1 text-muted hover:bg-page hover:text-ink"
              aria-label="Close"
            >
              <X size={18} />
            </button>
          </header>
          <div className="px-5 py-4">{children}</div>
          {footer && <footer className="flex justify-end gap-2 border-t border-line px-5 py-3">{footer}</footer>}
        </>
      )}
    </dialog>
  )
}
