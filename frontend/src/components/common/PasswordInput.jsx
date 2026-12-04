import { Eye, EyeOff, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { TextInput } from './FormControls'

/**
 * Password field with a show/hide button. `extra` renders more buttons beside it.
 * Visibility is internal (start shown with `defaultVisible`), or controlled with
 * `visible` + `onVisibleChange` when a parent needs to change it.
 */
export default function PasswordInput({ extra, visible, onVisibleChange, defaultVisible = false, className = '', ...props }) {
  const [ownVisible, setOwnVisible] = useState(defaultVisible)
  const shown = visible ?? ownVisible
  const setShown = onVisibleChange ?? setOwnVisible

  return (
    <div className={`relative ${className}`}>
      <TextInput type={shown ? 'text' : 'password'} className={extra ? '[&_input]:pr-28' : '[&_input]:pr-10'} {...props} />
      <div className="absolute right-1.5 top-7.5 flex gap-1 sm:top-6.75">
        <button
          type="button"
          onClick={() => setShown(!shown)}
          className="rounded-control p-1.5 text-muted hover:text-ink"
          aria-label={shown ? 'Hide password' : 'Show password'}
          aria-pressed={shown}
        >
          {shown ? <EyeOff size={16} /> : <Eye size={16} />}
        </button>
        {extra}
      </div>
    </div>
  )
}

/** Small "Generate" button for use as PasswordInput's `extra`. */
export function GenerateButton({ onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex items-center gap-1 rounded-control px-1.5 text-xs font-medium text-primary hover:bg-primary-tint"
    >
      <RefreshCw size={13} aria-hidden="true" /> Generate
    </button>
  )
}
