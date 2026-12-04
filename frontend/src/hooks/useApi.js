import { useCallback, useEffect, useState } from 'react'
import { parseApiError } from '../utils/errors'

/**
 * Load data when a page opens.
 *   const { data, loading, error, reload } = useApi(() => getEmployee(id), [id])
 * `deps` work like useEffect: the request re-runs when they change.
 * Responses that arrive after a newer request started are ignored.
 */
export default function useApi(fetcher, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: '' })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let current = true
    // Show the loading state for the new request; this is the standard data-fetching pattern.
    // oxlint-disable-next-line react/set-state-in-effect
    setState((prev) => ({ ...prev, loading: true, error: '' }))
    fetcher()
      .then((data) => current && setState({ data, loading: false, error: '' }))
      .catch((err) => current && setState({ data: null, loading: false, error: parseApiError(err).message }))
    return () => {
      current = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  return { ...state, reload, setData: (data) => setState((s) => ({ ...s, data })) }
}
