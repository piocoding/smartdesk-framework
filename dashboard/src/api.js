const TOKEN_KEY = 'smartdesk_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (token) => localStorage.setItem(TOKEN_KEY, token)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

// Every request goes through the gateway (/api/...) with the login token attached.
export async function api(path, { method = 'GET', body } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (res.status === 401 && !path.startsWith('/auth/login')) {
    clearToken() // token missing or expired: back to the login page
    window.location.href = '/login'
    throw new Error('Session expired, please log in again')
  }
  if (res.status === 204) return null

  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg.replace(/^Value error, /, '')).join(', ')
      : detail || `Request failed (${res.status})`
    throw new Error(message)
  }
  return data
}

// The services store UTC; show it in the browser's local time (Malaysia).
export function formatTime(iso, withDate = true) {
  if (!iso) return '—'
  const utc = /[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`
  return new Date(utc).toLocaleString('en-MY', {
    day: withDate ? '2-digit' : undefined,
    month: withDate ? 'short' : undefined,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  })
}

export function secondsAgo(iso) {
  if (!iso) return Infinity
  const utc = /[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`
  return (Date.now() - new Date(utc).getTime()) / 1000
}
