import { useState, useEffect } from 'react'
import { FieldNote } from '../../components/ui/FieldNote'
import { useNavigate, Link, useLocation } from 'react-router-dom'
import api from '../../api'
import { useAuth } from '../../context/useAuth'
import { AuthShell, AUTH_FIELD, AUTH_TONE, Notice, RevealButton } from '../../components/ui'
import { PressButton } from '../../components/ui'
import { Busy } from '../../components/Spinner'
import { safeReturn } from '../../returnTo'

// 27 Nov (her review: the floating message covered "Welcome back"): the message the previous page passed ("Account
// created…", "Password changed…", "…were deleted") now sits inside the card, like "Email verified"

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { login } = useAuth()
  const [form, setForm] = useState({ email: location.state?.email || '', password: '' })
  const justVerified = location.state?.verified   // 23 Nov: arrived from Check your email
  const expiredReason = new URLSearchParams(location.search).get('expired')
  const sessionExpired = !!expiredReason
  const [error, setError] = useState(!sessionExpired ? ''
    : expiredReason === 'password' ? 'Your password was changed, so you were signed out. Please sign in again.'
    : expiredReason === 'deactivated' ? 'This account has been deactivated. Contact the career office.'
    : 'Your session has expired. Please sign in again.')
  const [loading, setLoading] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  // 13 Oct: after "Delete my account" the page opens as /login?deleted=1 (a fresh load, so no navigate state)
  const deleted = new URLSearchParams(location.search).get('deleted') === '1'
  const toastMessage = deleted ? 'Your account and its data were deleted.' : location.state?.message
  const shownMessage = toastMessage || location.state?.message
  // 8 Dec (exploratory testing P2): the page the user was sent here from (RoleRoute's state, or ?next= after a
  // session expired on a full reload), opened again after signing in; only a page of this app (returnTo.js)
  const returnTo = safeReturn(location.state?.from) || safeReturn(new URLSearchParams(location.search).get('next'))

  // Show "session expired" once, then tidy the URL so a refresh doesn't show it again
  useEffect(() => {
    if (sessionExpired || deleted) navigate('/login', { replace: true,
      state: deleted ? { message: toastMessage } : returnTo ? { from: returnTo } : undefined })
  }, [sessionExpired, deleted, toastMessage, returnTo, navigate])

  const [notes, setNotes] = useState({})          // 4 Dec: what's missing, under its box
  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    const notes = { email: !form.email.trim() && 'Enter your username or email address.', password: !form.password && 'Enter your password.' }
    setNotes(notes)
    if (notes.email || notes.password) { document.getElementById(notes.email ? 'login-email' : 'login-password')?.focus(); return }
    setLoading(true)
    try {
      const res = await api.post('/auth/login', form)
      await login(res.data.access_token)
      navigate(returnTo || '/dashboard', { replace: !!returnTo })
    } catch (err) {
      // 23 Nov: the right password for an account whose email isn't verified yet: back to Check your email
      const d = err.response?.data?.detail
      if (err.response?.status === 403 && d?.code === 'email_not_verified') {
        navigate('/verify-email', { state: { ticket: d.ticket, verification: d.verification, from: 'signin' } })
        return
      }
      setError(err.response?.data?.detail
        || (err.response ? 'The username or password is incorrect.' : 'Cannot connect to SkillMap. Check your internet connection, then try again.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthShell
      title="Welcome back"
      sub="Sign in to see your jobs and skills."
      // 19 Nov: returning people are greeted; on a phone the form comes first
      intro={{ headline: <>Your next step is <em>waiting</em>.</> }}
      formFirst
    >
      {shownMessage && !justVerified && !error && <Notice tone="good" icon><span role="status">{shownMessage}</span></Notice>}

      {justVerified && !error && (
        <Notice tone="good" icon><span role="status"><b>Email verified.</b> Sign in to continue.{location.state?.role === 'employer'
          && ' You can post jobs once your company is approved.'}</span></Notice>
      )}

      {error && <Notice tone="bad"><span role="alert">{error}</span></Notice>}

      {/* 4 Dec (her form check): the form's own red messages, not the browser's grey bubble (which hid them) */}
      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-3.5">
        {/* 22 Oct (found by the browser tests): each box updates from the latest form (f => ...), so filling both
            at once (a password manager, autofill) no longer empties the other; labels linked for screen readers */}
        <div className="flex flex-col gap-1.5">
          <label htmlFor="login-email" className="text-small font-semibold text-ink-soft">Username or Email</label>
          <input
            id="login-email" type="text" autoComplete="username"
            value={form.email}
            onChange={e => { const v = e.target.value; setForm(f => ({ ...f, email: v })) }}
            placeholder="Enter your username or email"
            className={`${AUTH_FIELD} ${notes.email ? AUTH_TONE.bad : AUTH_TONE.idle}`}
            aria-invalid={!!notes.email || undefined} aria-describedby={notes.email ? 'login-email-note' : undefined}
            required
          />
          <FieldNote id="login-email-note" text={notes.email} />
        </div>

        <div className="flex flex-col gap-1.5">
          <div className="flex items-baseline justify-between gap-2">
            <label htmlFor="login-password" className="text-small font-semibold text-ink-soft">Password</label>
            <Link to="/forgot-password" className="tap-pad text-small font-semibold text-accent hover:underline">Forgot password?</Link>
          </div>
          <div className="relative">
            <input
              id="login-password" type={showPassword ? 'text' : 'password'} autoComplete="current-password"
              value={form.password}
              onChange={e => { const v = e.target.value; setForm(f => ({ ...f, password: v })) }}
              className={`${AUTH_FIELD} ${notes.password ? AUTH_TONE.bad : AUTH_TONE.idle} pr-11`}
              aria-invalid={!!notes.password || undefined} aria-describedby={notes.password ? 'login-password-note' : undefined}
              placeholder="••••••••"
              required
            />
            <RevealButton shown={showPassword} onToggle={() => setShowPassword(v => !v)} />
          </div>
          <FieldNote id="login-password-note" text={notes.password} />
        </div>

        <PressButton type="submit" disabled={loading} className="mt-1.5">
          {loading ? <Busy>Signing in…</Busy> : 'Sign in'}
        </PressButton>
      </form>

      <div className="mt-1 flex flex-col gap-2 border-t border-line pt-3.5 text-center">
        <p className="m-0 text-small text-muted">
          New to SkillMap?{' '}
          <Link to="/register" className="font-semibold text-accent hover:underline">Create account</Link>
        </p>
        {/* 14 Oct: the notice can be read at any time, not only at sign-up (NN/g: a link on every entry page) */}
        <p className="m-0">
          <Link to="/privacy" className="text-small text-muted hover:text-accent hover:underline">Privacy notice</Link>
        </p>
      </div>
    </AuthShell>
  )
}
