import { useState, useEffect } from 'react'
import { AuthContext } from './useAuth'
import api, { SIGNED_IN, isSignedIn } from '../api'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [serverDown, setServerDown] = useState(false)

  const [retryAttempt, setRetryAttempt] = useState(0)
  const [retrying, setRetrying] = useState(false)
  const retryConnection = () => {
    if (retrying) return
    setRetrying(true)
    setRetryAttempt(attempt => attempt + 1)
  }

  useEffect(() => {
    let cancelled = false

    const init = async () => {
      // 5 Dec: the token is an httpOnly cookie now; a token left in localStorage by the old app is removed (that
      // person signs in once more). No SIGNED_IN mark = nobody signed in on this browser, so /auth/me isn't asked.
      try { localStorage.removeItem('token') } catch { /* storage blocked */ }
      if (!isSignedIn()) {
        if (!cancelled) { setUser(null); setLoading(false); setRetrying(false) }
        return
      }
      // Only a 401 means the token is bad. A network error or 500 (e.g. uvicorn reloading) used to log the
      // user out too (F22): now retry for a few seconds, and if the server is still down keep the token and
      // show "can't reach the server" instead of the login page.
      for (let attempt = 0; attempt < 4 && !cancelled; attempt++) {
        try {
          const res = await api.get('/auth/me', { timeout: 10000 })
          if (!cancelled) { setUser(res.data); setServerDown(false) }
          localStorage.setItem(SIGNED_IN, String(res.data.id))
          break
        } catch (err) {
          if (err.response?.status === 401) {
            localStorage.removeItem(SIGNED_IN)
            if (!cancelled) setUser(null)
            break
          }
          if (attempt === 3) { if (!cancelled) setServerDown(true); break }
          await new Promise(r => setTimeout(r, 1500))
        }
      }
      if (!cancelled) { setLoading(false); setRetrying(false) }
    }

    init()
    return () => { cancelled = true }
  }, [retryAttempt])

  // 5 Dec: the sign-in answer has already set the httpOnly cookie; this only loads the account
  const login = async () => {
    sessionStorage.clear()   // don't show a previous user's cached job matches
    try {
      const res = await api.get('/auth/me')
      localStorage.setItem(SIGNED_IN, String(res.data.id))
      setUser(res.data)
      setServerDown(false)
    } catch (err) {
      localStorage.removeItem(SIGNED_IN)
      setUser(null)
      throw err   // let Login show an error instead of moving to a page that bounces back (F22)
    }
  }

  const logout = () => {
    api.post('/auth/logout').catch(() => {})   // 5 Dec: the server removes the httpOnly cookie (scripts cannot)
    localStorage.removeItem(SIGNED_IN)
    localStorage.removeItem('moduleSelections')
    localStorage.removeItem('selectedModules')
    localStorage.removeItem('extraSkills')
    sessionStorage.removeItem('lastRecommendResults')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, serverDown, retrying, retryConnection, login, logout, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}