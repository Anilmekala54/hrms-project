import { useId } from 'react'

const controlClass = (error) =>
  [
    'w-full rounded-control border bg-surface px-3 text-sm text-ink placeholder:text-muted',
    'focus:outline-2 focus:-outline-offset-1 focus:outline-primary',
    'disabled:bg-page disabled:text-muted',
    error ? 'border-error' : 'border-line-strong',
  ].join(' ')

/** Label + control + hint/error, wired together for screen readers. */
export function Field({ label, required, hint, error, className = '', children }) {
  const id = useId()
  const messageId = `${id}-message`
  return (
    <div className={className}>
      {label && (
        <label htmlFor={id} className="mb-1.5 block text-[13px] font-medium text-ink">
          {label}
          {required && <span aria-hidden="true"> *</span>}
        </label>
      )}
      {children({ id, invalid: Boolean(error), describedBy: error || hint ? messageId : undefined })}
      {error ? (
        <p id={messageId} className="mt-1.5 text-xs text-error">{error}</p>
      ) : hint ? (
        <p id={messageId} className="mt-1.5 text-xs text-muted">{hint}</p>
      ) : null}
    </div>
  )
}

export function TextInput({ label, required, hint, error, className, ...props }) {
  return (
    <Field label={label} required={required} hint={hint} error={error} className={className}>
      {({ id, invalid, describedBy }) => (
        <input
          id={id}
          aria-invalid={invalid}
          aria-describedby={describedBy}
          required={false /* validated in JS so messages match the design */}
          className={`${controlClass(error)} h-11 sm:h-9`}
          {...props}
        />
      )}
    </Field>
  )
}

export function SelectInput({ label, required, hint, error, className, options = [], placeholder, ...props }) {
  return (
    <Field label={label} required={required} hint={hint} error={error} className={className}>
      {({ id, invalid, describedBy }) => (
        <select
          id={id}
          aria-invalid={invalid}
          aria-describedby={describedBy}
          className={`${controlClass(error)} h-11 pr-8 sm:h-9`}
          {...props}
        >
          {placeholder !== undefined && <option value="">{placeholder}</option>}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      )}
    </Field>
  )
}

export function TextArea({ label, required, hint, error, className, ...props }) {
  return (
    <Field label={label} required={required} hint={hint} error={error} className={className}>
      {({ id, invalid, describedBy }) => (
        <textarea
          id={id}
          aria-invalid={invalid}
          aria-describedby={describedBy}
          rows={3}
          className={`${controlClass(error)} py-2`}
          {...props}
        />
      )}
    </Field>
  )
}
