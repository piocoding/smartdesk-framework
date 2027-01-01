import { useState } from 'react'
import { api, formatTime } from '../api'
import { usePolling } from '../usePolling'

const EMPTY = { device_id: '', name: '', type: 'sensor', model: '', bus: 'gpio', address_or_pin: '' }

export default function Devices() {
  const { data: devices, error, reload } = usePolling(() => api('/registry/devices'), 3000)
  const [form, setForm] = useState(EMPTY)
  const [editing, setEditing] = useState(null) // { device_id, name }
  const [message, setMessage] = useState('')

  async function run(action, success) {
    setMessage('')
    try {
      await action()
      if (success) setMessage(success)
      reload()
      return true
    } catch (e) {
      setMessage(e.message)
      return false
    }
  }

  async function register(e) {
    e.preventDefault()
    const ok = await run(() => api('/registry/devices', { method: 'POST', body: form }), `Registered ${form.name}`)
    if (ok) setForm(EMPTY)
  }

  const rename = () =>
    run(() => api(`/registry/devices/${editing.device_id}`, { method: 'PATCH', body: { name: editing.name } }))
      .then((ok) => ok && setEditing(null))

  const remove = (d) =>
    window.confirm(`Delete ${d.name}? Its alerts are deleted too.`) &&
    run(() => api(`/registry/devices/${d.device_id}`, { method: 'DELETE' }), `Deleted ${d.name}`)

  const field = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) })

  return (
    <>
      <h2>Devices</h2>
      <p className="muted">I2C devices appear automatically when plugged in. GPIO devices are registered below.</p>
      {error && <p className="error">{error}</p>}
      {message && <p className="notice">{message}</p>}

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th><th>ID</th><th>Type</th><th>Bus</th><th>Address / pin</th>
              <th>Status</th><th>Mode</th><th>Last seen</th><th></th>
            </tr>
          </thead>
          <tbody>
            {devices?.length === 0 && (
              <tr><td colSpan="9" className="muted">No devices yet</td></tr>
            )}
            {devices?.map((d) => (
              <tr key={d.device_id}>
                <td>
                  {editing?.device_id === d.device_id ? (
                    <input value={editing.name} onChange={(e) => setEditing({ ...editing, name: e.target.value })} />
                  ) : (
                    d.name
                  )}
                </td>
                <td className="mono">{d.device_id}</td>
                <td>{d.type}</td>
                <td>{d.bus}</td>
                <td className="mono">{d.address_or_pin}</td>
                <td><span className={`badge ${d.status}`}>{d.status}</span></td>
                <td>{d.mode}</td>
                <td>{formatTime(d.last_seen)}</td>
                <td className="actions">
                  {editing?.device_id === d.device_id ? (
                    <>
                      <button onClick={rename}>Save</button>
                      <button className="secondary" onClick={() => setEditing(null)}>Cancel</button>
                    </>
                  ) : (
                    <>
                      <button className="secondary" onClick={() => setEditing({ device_id: d.device_id, name: d.name })}>Rename</button>
                      <button className="danger" onClick={() => remove(d)}>Delete</button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>Register a GPIO device</h3>
      <form className="card form-grid" onSubmit={register}>
        <label>Device ID<input {...field('device_id')} placeholder="fan-2" required /></label>
        <label>Name<input {...field('name')} placeholder="Second fan" required /></label>
        <label>
          Type
          <select {...field('type')}>
            <option value="sensor">Sensor</option>
            <option value="actuator">Actuator</option>
          </select>
        </label>
        <label>Model<input {...field('model')} placeholder="relay-fan" /></label>
        <label>GPIO pin<input {...field('address_or_pin')} placeholder="GPIO17" required /></label>
        <button>Register</button>
      </form>
    </>
  )
}
