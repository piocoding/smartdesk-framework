import { useEffect, useState } from 'react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, formatTime, secondsAgo } from '../api'
import { usePolling } from '../usePolling'

const RANGES = [
  { label: 'Last 15 minutes', hours: 0.25, bucket: 'raw' },
  { label: 'Last hour (per minute)', hours: 1, bucket: 'minute' },
  { label: 'Last 24 hours (per hour)', hours: 24, bucket: 'hour' },
]

export default function Monitoring() {
  const { data: latest, error } = usePolling(() => api('/telemetry/latest'), 3000)
  const { data: devices } = usePolling(() => api('/registry/devices'), 10000)
  const [selected, setSelected] = useState('')      // "device_id|metric"
  const [range, setRange] = useState(0)

  useEffect(() => {
    if (!selected && latest?.length) setSelected(`${latest[0].device_id}|${latest[0].metric}`)
  }, [latest, selected])

  const [deviceId, metric] = selected.split('|')
  const { hours, bucket } = RANGES[range]
  const { data: history } = usePolling(
    () => (deviceId ? api(`/telemetry/history?device_id=${deviceId}&metric=${metric}&hours=${hours}&bucket=${bucket}`) : []),
    5000,
    [deviceId, metric, hours, bucket],
  )

  const nameOf = (id) => devices?.find((d) => d.device_id === id)?.name || id
  const unit = latest?.find((r) => r.device_id === deviceId && r.metric === metric)?.unit || ''
  const points = (history || []).map((p) => ({ ...p, label: formatTime(p.time, bucket === 'hour') }))

  return (
    <>
      <h2>Sensor Monitoring</h2>
      {error && <p className="error">{error}</p>}

      <div className="cards">
        {latest?.length === 0 && <p className="muted">No readings yet</p>}
        {latest?.map((r) => {
          const key = `${r.device_id}|${r.metric}`
          const stale = secondsAgo(r.recorded_at) > 15
          return (
            <button key={key} className={`card reading ${key === selected ? 'selected' : ''}`} onClick={() => setSelected(key)}>
              <div className="muted">{nameOf(r.device_id)}</div>
              <div className="metric">{r.metric.replace('_', ' ')}</div>
              <div className="value">
                {r.value} <span className="unit">{r.unit}</span>
              </div>
              <div className={stale ? 'stale' : 'muted'}>
                {stale ? 'No new data since ' : 'Updated '}
                {formatTime(r.recorded_at, false)}
              </div>
            </button>
          )
        })}
      </div>

      {deviceId && (
        <div className="card">
          <div className="chart-header">
            <h3>
              {nameOf(deviceId)}: {metric.replace('_', ' ')} {unit && `(${unit})`}
            </h3>
            <select value={range} onChange={(e) => setRange(Number(e.target.value))}>
              {RANGES.map((r, i) => (
                <option key={r.label} value={i}>{r.label}</option>
              ))}
            </select>
          </div>
          {points.length === 0 ? (
            <p className="muted">No readings in this period</p>
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={points}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="label" minTickGap={40} />
                <YAxis domain={['auto', 'auto']} width={50} />
                <Tooltip />
                <Line type="monotone" dataKey="value" stroke="#2563eb" dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      )}
    </>
  )
}
