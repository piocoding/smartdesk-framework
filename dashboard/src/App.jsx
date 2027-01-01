import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes } from 'react-router-dom'
import { api, clearToken, getToken } from './api'
import { usePolling } from './usePolling'
import Login from './pages/Login'
import Devices from './pages/Devices'
import Monitoring from './pages/Monitoring'
import Control from './pages/Control'
import Alerts from './pages/Alerts'

function Layout() {
  const { data: me } = usePolling(() => api('/auth/me'), 0)
  const { data: unread } = usePolling(() => api('/registry/alerts?status=unread'), 5000)

  function logout() {
    clearToken()
    window.location.href = '/login'
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">SmartDesk</div>
        <nav>
          <NavLink to="/devices">Devices</NavLink>
          <NavLink to="/monitoring">Sensor Monitoring</NavLink>
          <NavLink to="/control">Environmental Control</NavLink>
          <NavLink to="/alerts">
            Alerts {unread?.length > 0 && <span className="count">{unread.length}</span>}
          </NavLink>
        </nav>
        <div className="user">
          <span>{me?.username}</span>
          <button className="link" onClick={logout}>Log out</button>
        </div>
      </aside>
      <main>
        <Outlet />
      </main>
    </div>
  )
}

function RequireLogin() {
  return getToken() ? <Layout /> : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<RequireLogin />}>
          <Route path="/devices" element={<Devices />} />
          <Route path="/monitoring" element={<Monitoring />} />
          <Route path="/control" element={<Control />} />
          <Route path="/alerts" element={<Alerts />} />
        </Route>
        <Route path="*" element={<Navigate to="/devices" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
