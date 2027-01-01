import { useEffect, useState } from 'react'
import { api, formatTime } from '../api'
import { usePolling } from '../usePolling'

const METRICS = ['temperature', 'humidity', 'air_quality']
const EMPTY = { metric: 'temperature', on_value: '', off_value: '' }

function ActuatorCard({ device, onChanged, setMessage }) {
  const { data: state, reload } = usePolling(() => api(`/control/devices/${device.device_id}/state`), 2000, [device.device_id])

  async function run(path, body) {
    setMessage('')
    try {
      await api(path, { method: 'POST', body })
      reload()
      onChanged()
    } catch (e) {
      setMessage(e.message)
    }
  }

  const offline = device.status !== 'online'
  return (
    <div className="card actuator">
      <div>
        <h3>{device.name}</h3>
        <span className={`badge ${device.status}`}>{device.status}</span>{' '}
        <span className={`badge ${device.mode}`}>{device.mode} mode</span>
      </div>
      <div className={`power ${state?.power}`}>{state?.power === 'unknown' ? '—' : state?.power?.toUpperCase()}</div>
      {state?.waiting_for_ack && <div className="muted">Waiting for the device…</div>}
      <div className="actions">
        <button disabled={offline} onClick={() => run(`/control/devices/${device.device_id}/command`, { action: 'on' })}>Turn on</button>
        <button disabled={offline} className="secondary" onClick={() => run(`/control/devices/${device.device_id}/command`, { action: 'off' })}>Turn off</button>
        {device.mode === 'manual' && (
          <button className="secondary" onClick={() => run(`/control/devices/${device.device_id}/auto`)}>Return to auto</button>
        )}
      </div>
    </div>
  )
}

export default function Control() {
  const { data: devices, reload: reloadDevices } = usePolling(() => api('/registry/devices'), 3000)
  const actuators = (devices || []).filter((d) => d.type === 'actuator')
  const [selected, setSelected] = useState('')
  const [form, setForm] = useState(EMPTY)
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (!selected && actuators.length) setSelected(actuators[0].device_id)
  }, [actuators, selected])

  const { data: thresholds, reload: reloadThresholds } = usePolling(
    () => (selected ? api(`/control/thresholds?device_id=${selected}`) : []),
    0,
    [selected],
  )
  const { data: actions } = usePolling(() => api('/control/actions?limit=20'), 3000)

  async function saveThreshold(e) {
    e.preventDefault()
    setMessage('')
    try {
      await api('/control/thresholds', {
        method: 'PUT',
        body: { device_id: selected, metric: form.metric, on_value: Number(form.on_value), off_value: Number(form.off_value) },
      })
      setForm(EMPTY)
      setMessage('Threshold saved')
      reloadThresholds()
    } catch (err) {
      setMessage(err.message)
    }
  }

  async function deleteThreshold(t) {
    if (!window.confirm(`Delete the ${t.metric} threshold?`)) return
    try {
      await api(`/control/thresholds/${t.threshold_id}`, { method: 'DELETE' })
      reloadThresholds()
    } catch (err) {
      setMessage(err.message)
    }
  }

  return (
    <>
      <h2>Environmental Control</h2>
      {message && <p className="notice">{message}</p>}

      <div className="cards">
        {actuators.length === 0 && <p className="muted">No actuators registered</p>}
        {actuators.map((d) => (
          <ActuatorCard key={d.device_id} device={d} onChanged={reloadDevices} setMessage={setMessage} />
        ))}
      </div>

      <h3>Thresholds</h3>
      <div className="card">
        <label className="inline">
          Actuator{' '}
          <select value={selected} onChange={(e) => setSelected(e.target.value)}>
            {actuators.map((d) => (
              <option key={d.device_id} value={d.device_id}>{d.name}</option>
            ))}
          </select>
        </label>
        <table>
          <thead>
            <tr><th>Reading</th><th>Switch on at</th><th>Switch off at</th><th>Updated</th><th></th></tr>
          </thead>
          <tbody>
            {thresholds?.length === 0 && (
              <tr><td colSpan="5" className="muted">No thresholds: this actuator is only controlled manually</td></tr>
            )}
            {thresholds?.map((t) => (
              <tr key={t.threshold_id}>
                <td>{t.metric.replace('_', ' ')}</td>
                <td>≥ {t.on_value}</td>
                <td>≤ {t.off_value}</td>
                <td>{formatTime(t.updated_at)}</td>
                <td className="actions">
                  <button className="secondary" onClick={() => setForm({ metric: t.metric, on_value: t.on_value, off_value: t.off_value })}>Edit</button>
                  <button className="danger" onClick={() => deleteThreshold(t)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <form className="form-grid" onSubmit={saveThreshold}>
          <label>
            Reading
            <select value={form.metric} onChange={(e) => setForm({ ...form, metric: e.target.value })}>
              {METRICS.map((m) => <option key={m} value={m}>{m.replace('_', ' ')}</option>)}
            </select>
          </label>
          <label>Switch on at<input type="number" step="any" value={form.on_value} onChange={(e) => setForm({ ...form, on_value: e.target.value })} required /></label>
          <label>Switch off at<input type="number" step="any" value={form.off_value} onChange={(e) => setForm({ ...form, off_value: e.target.value })} required /></label>
          <button disabled={!selected}>Save threshold</button>
        </form>
      </div>

      <h3>Recent actions</h3>
      <div className="card">
        <table>
          <thead>
            <tr><th>Time</th><th>Device</th><th>Action</th><th>Trigger</th><th>Reading</th><th>Result</th></tr>
          </thead>
          <tbody>
            {actions?.length === 0 && <tr><td colSpan="6" className="muted">No actions yet</td></tr>}
            {actions?.map((a) => (
              <tr key={a.action_id}>
                <td>{formatTime(a.created_at)}</td>
                <td className="mono">{a.device_id}</td>
                <td>{a.action}</td>
                <td>{a.trigger}</td>
                <td>{a.value ?? '—'}</td>
                <td><span className={`badge ${a.result || 'pending'}`}>{a.result || 'pending'}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
