import { useCallback, useEffect, useState } from 'react'

// Calls fetcher now and then every intervalMs (0 = only once). Returns the latest data.
export function usePolling(fetcher, intervalMs = 3000, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(async () => {
    try {
      setData(await fetcher())
      setError(null)
    } catch (e) {
      setError(e.message)
    }
  }, deps)

  useEffect(() => {
    load()
    if (!intervalMs) return
    const id = setInterval(load, intervalMs)
    return () => clearInterval(id)
  }, [load, intervalMs])

  return { data, error, reload: load }
}
