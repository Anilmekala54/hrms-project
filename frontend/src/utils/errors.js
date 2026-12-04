/**
 * Turn any API error into { message, fields } for forms.
 *
 * The backend sends two shapes:
 *   409/422 from our rules:  { detail: { message, fields: { email: "..." } } }
 *   422 from FastAPI:        { detail: [ { loc: ["body", "email"], msg: "..." } ] }
 *   others:                  { detail: "Some message" }
 */
export function parseApiError(error, fallback = 'Something went wrong. Please try again.') {
  if (!error?.response) {
    return {
      message: 'Cannot reach the server. Check that the API is running and try again.',
      fields: {},
    }
  }

  const { status, data } = error.response
  const detail = data?.detail

  if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
    return { message: detail.message || fallback, fields: detail.fields || {} }
  }

  if (Array.isArray(detail)) {
    const fields = {}
    for (const item of detail) {
      const field = item.loc?.[item.loc.length - 1]
      if (field && !fields[field]) fields[field] = cleanMessage(item.msg)
    }
    const count = Object.keys(fields).length
    return { message: `Fix ${count} field${count === 1 ? '' : 's'} to continue`, fields }
  }

  if (typeof detail === 'string') return { message: detail, fields: {} }
  if (status >= 500) return { message: 'The server had a problem. Please try again.', fields: {} }
  return { message: fallback, fields: {} }
}

function cleanMessage(msg = '') {
  const text = msg.replace(/^Value error, /, '').replace(/^value is not a valid email address: .*/, 'Enter a valid email, like name@company.com.')
  return text.charAt(0).toUpperCase() + text.slice(1)
}
