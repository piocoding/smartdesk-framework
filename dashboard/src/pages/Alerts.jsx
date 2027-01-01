import { useState } from 'react'
import { api, formatTime } from '../api'
import { usePolling } from '../usePolling'

export default function Alerts() {
  const [onlyUnread, setOnlyUnread] = useState(true)
  const { data: alerts, error, reload } = usePolling(
    () => api(`/registry/alerts${onlyUnread ? '?status=unread' : ''}`),
    5000,
    [onlyUnread],
  )

  async function markRead(id) {
    await api(`/registry/alerts/${id}/read`, { method: 'PATCH' })
    reload()
  }

  return (
    <>
      <h2>Alerts</h2>
      {error && <p className="error">{error}</p>}
      <label className="inline">
        <input type="checkbox" checked={onlyUnread} onChange={(e) => setOnlyUnread(e.target.checked)} /> Unread only
      </label>
      <div className="card">
        <table>
          <thead>
            <tr><th>Time</th><th>Device</th><th>Message</th><th>Priority</th><th>Status</th><th></th></tr>
          </thead>
          <tbody>
            {alerts?.length === 0 && <tr><td colSpan="6" className="muted">No alerts</td></tr>}
            {alerts?.map((a) => (
              <tr key={a.alert_id}>
                <td>{formatTime(a.created_at)}</td>
                <td className="mono">{a.device_id}</td>
                <td>{a.message}</td>
                <td><span className={`badge ${a.priority}`}>{a.priority}</span></td>
                <td>{a.status}</td>
                <td>{a.status === 'unread' && <button className="secondary" onClick={() => markRead(a.alert_id)}>Mark as read</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
