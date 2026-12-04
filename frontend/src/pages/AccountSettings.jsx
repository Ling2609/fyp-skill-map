import { useEffect, useState } from 'react'
import { FieldNote } from '../components/ui/FieldNote'
import { noteProps } from '../components/ui/fieldNotes'
import { useNavigate } from 'react-router-dom'
import api from '../api'
import PageHeader from '../components/PageHeader'
import PasswordStrength from '../components/PasswordStrength'
import { useAuth } from '../context/useAuth'
import { Busy } from '../components/Spinner'
import { ErrorNotice } from '../components/ui'

// Account settings (4 Oct): login and account details, separate from the Skill Profile (references.md
// "Personal details page"). Two sections, Account information and Security; each row opens its own small form.
// Changing the email or password needs the current password. A new email only counts once the 6-digit code sent to
// it is entered (the old address is told afterwards). Changing the password signs out other devices; this one gets
// a new token (4 Oct, references.md "Account security fixes").

const RESEND_SECONDS = 60

const errorText = (err) => {
  const detail = err.response?.data?.detail
  if (Array.isArray(detail)) return (detail[0]?.msg || 'Check the form and try again.').replace(/^Value error, /, '')
  return detail || 'Something went wrong. Please try again.'
}

const inputClass = 'w-full border border-slate-200 rounded-lg px-3 py-2 text-sm text-slate-700 focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100'

// 4 Dec (her review): `note` is the box's own message, under it; noteId links it to the box (the box gets
// noteProps(noteId, note), so a screen reader reads the reason, not only "invalid entry")
function Field({ label, note, noteId, children }) {
  return (
    <label className="block">
      <span className="block text-xs font-medium text-slate-500 mb-1">{label}</span>
      {children}
      <FieldNote id={noteId} text={note} />
    </label>
  )
}

// One line of a section: label, current value, and a button that opens the row's form
// the privacy contact set at build time (VITE_PRIVACY_CONTACT, required in production: docker-compose.prod.yml)
const CONTACT = import.meta.env.VITE_PRIVACY_CONTACT || 'careers@university.example'

function Row({ label, value, valueShort, action, short, onAction, note, open, children, danger, wide, wrap }) {
  return (
    <div className="acct-row py-4 border-t border-slate-200 first:border-t-0">
      {/* 25 Nov (her phone review): the value never cut off. 29 Nov (her review: the action sat by the label, not the row):
          on a phone the label and value stack on the left and the action sits at the right, centred on the row */}
      <div className="flex items-center gap-4 max-sm:grid max-sm:grid-cols-[1fr_auto] max-sm:gap-x-3 max-sm:gap-y-0.5">
        <p className="w-32 shrink-0 text-sm text-slate-500 max-sm:w-auto max-sm:row-start-1">{label}</p>
        <p className={`flex-1 min-w-0 text-sm text-slate-800 ${wrap ? 'wrap-break-word' : 'truncate'} max-sm:col-start-1 max-sm:row-start-2 max-sm:whitespace-normal max-sm:wrap-break-word`}>{valueShort ? <><span className="max-sm:hidden">{value}</span><span className="sm:hidden">{valueShort}</span></> : value}</p>
        {action && !open && (
          <button onClick={onAction}
            className={`max-sm:col-start-2 max-sm:row-start-1 max-sm:row-span-2 max-sm:self-center max-sm:justify-self-end text-sm font-semibold focus:outline-none focus-visible:ring-2 ${danger
              ? 'acct-danger' : 'px-2 py-1 rounded text-blue-600 hover:text-blue-800 focus-visible:ring-blue-200'}`}>
            {short ? <><span className="max-sm:hidden">{action}</span><span className="sm:hidden" aria-hidden="true">{short}</span><span className="sr-only sm:hidden">{action}</span></> : action}
          </button>
        )}
        {note && <span className="text-xs text-slate-500 max-sm:col-start-1 max-sm:row-start-3">{note}</span>}
      </div>
      {open && <div className={`mt-4 sm:ml-36 ${wide ? '' : 'max-w-md'}`}>{children}</div>}
    </div>
  )
}

function FormButtons({ saving, onCancel, label }) {
  return (
    <div className="flex items-center gap-2 pt-1">
      <button type="submit" disabled={saving}
        className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 transition disabled:opacity-50">
        {saving ? <Busy>Saving…</Busy> : label}
      </button>
      <button type="button" onClick={onCancel} className="px-3 py-2 text-sm text-slate-500 hover:text-slate-800">Cancel</button>
    </div>
  )
}

export default function AccountSettings() {
  const { user, setUser, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState('')          // 'name' | 'email' | 'password' | ''
  const [form, setForm] = useState({})
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState('')           // short confirmation after a save
  const [emailStep, setEmailStep] = useState('form')   // 'form' | 'code'
  const [resendAt, setResendAt] = useState(0)
  const [now, setNow] = useState(() => Date.now())
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState('')
  const downloadData = async () => {
    if (downloading) return
    setDownloading(true); setDownloadError('')
    try {
      const res = await api.get('/auth/me/export', { responseType: 'blob' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(res.data)
      link.download = `skillmap-data-${user?.username || 'me'}.json`
      link.click()
      URL.revokeObjectURL(link.href)
    } catch {
      setDownloadError("Could not prepare your data. Please try again.")
    } finally { setDownloading(false) }
  }

  // Resend countdown from a fixed end time (same as Forgot password)
  useEffect(() => {
    if (resendAt <= Date.now()) return
    const timer = setInterval(() => setNow(Date.now()), 500)
    return () => clearInterval(timer)
  }, [resendAt])
  const wait = Math.max(0, Math.ceil((resendAt - now) / 1000))

  const [pwNotes, setPwNotes] = useState({})     // 4 Dec: password messages under their boxes
  const start = (what) => {
    setOpen(what)
    setError('')
    setDone('')
    setEmailStep('form')
    setForm(what === 'name' ? { first_name: user?.first_name || '', last_name: user?.last_name || '' } : {})
  }
  const cancel = () => { setOpen(''); setError(''); setEmailStep('form'); setPwNotes({}) }
  const set = (key) => (e) => { setForm(f => ({ ...f, [key]: e.target.value })); setPwNotes({}) }   // typing clears the red notes

  const save = async (e, request, message) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const res = await request()
      // a password change answers with a token (5 Dec: it has also set this device's new sign-in cookie, nothing to
      // store here); the other changes answer with the account
      if (res.data && !res.data.access_token) setUser(res.data)
      setOpen('')
      setEmailStep('form')
      setDone(message)
    } catch (err) {
      setError(errorText(err))
    } finally {
      setSaving(false)
    }
  }

  const saveName = (e) => save(e, () => api.patch('/auth/me', form), 'Name saved')
  // Email, step 1: password + new address -> code sent to the new address (nothing changes yet)
  const sendEmailCode = async (e) => {
    e?.preventDefault()
    setSaving(true)
    setError('')
    try {
      await api.put('/auth/me/email', { new_email: form.new_email, current_password: form.current_password })
      setForm(f => ({ ...f, code: '' }))
      setEmailStep('code')
      setResendAt(Date.now() + RESEND_SECONDS * 1000)
      setNow(Date.now())
    } catch (err) {
      setError(errorText(err))
    } finally {
      setSaving(false)
    }
  }
  // Email, step 2: the code from the new inbox
  const verifyEmail = (e) => save(e, () => api.post('/auth/me/email/verify', { code: form.code }),
    'Email changed. We let your old address know.')
  const countdown = `${Math.floor(wait / 60)}:${String(wait % 60).padStart(2, '0')}`
  const savePassword = (e) => {
    // 4 Dec (her ask: check every form): the same rules as Register, before anything is sent
    const notes = {
      current: !form.current_password && 'Enter your current password.',
      // too short: the strength line under the box already says "Enter at least 8 characters." in red, so no second note
      new: !form.new_password ? 'Enter a new password.' : form.new_password.length < 8 && ' ',
      confirm: form.new_password !== form.confirm_password && 'The passwords do not match.',
    }
    if (Object.values(notes).some(Boolean)) { e.preventDefault(); setError(''); setPwNotes(notes); return }
    setPwNotes({})
    return save(e, () => api.put('/auth/me/password', {
      current_password: form.current_password, new_password: form.new_password,
    }), 'Password changed. Other devices were signed out.')
  }

  // 13 Oct (audit; Malaysia's PDPA 2010): a student can delete their account and everything in it. The password is
  // asked again, and the form says what goes; it can't be undone
  const deleteAccount = async (e) => {
    e.preventDefault()
    setSaving(true); setError('')
    try {
      await api.post('/auth/me/delete', { password: form.current_password || '' })
      // Sign out and open the sign-in page afresh with the message in the address (as "session expired" does):
      // a navigate() with state lost the message to the page guard's own redirect to /login
      logout()
      window.location.replace('/login?deleted=1')
    } catch (err) {
      setError(errorText(err))
      setSaving(false)
    }
  }

  const errorBox = <ErrorNotice>{error}</ErrorNotice>

  return (
    <div className="flex flex-col min-h-[calc(100dvh-var(--bar-h))] lg:h-[calc(100dvh-var(--bar-h))]">
      <PageHeader>
        <div className="pb-5 pt-1">
          <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">Account</p>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Account settings</h1>
          <p className="text-sm text-slate-500 mt-1">Your name and login details</p>
        </div>
      </PageHeader>

      {/* 20 Nov (her approved mock): one card, the three sections stacked and sharing the screen's height */}
      <div className="acct-card emp-tile mx-4 sm:mx-8 mt-3.5 mb-4 flex-1 min-h-0 overflow-y-auto bg-white border rounded-2xl px-6 py-2">
        {done && (
          <p role="status" className="text-sm text-emerald-700 bg-emerald-50 border border-emerald-100 rounded-lg px-4 py-2.5">{done}</p>
        )}

        <section className="acct-sec">
          <h2 className="acct-h text-sm font-semibold text-slate-800 pt-4 pb-1"><i aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 9a7 7 0 0 1 14 0" /></svg></i>Account information</h2>

          <Row label="Name" value={[user?.first_name, user?.last_name].filter(Boolean).join(' ')}
            action="Edit" onAction={() => start('name')} open={open === 'name'}>
            <form onSubmit={saveName} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <Field label="First name"><input className={inputClass} value={form.first_name || ''} onChange={set('first_name')} autoFocus /></Field>
                <Field label="Last name"><input className={inputClass} value={form.last_name || ''} onChange={set('last_name')} /></Field>
              </div>
              {errorBox}
              <FormButtons saving={saving} onCancel={cancel} label="Save name" />
            </form>
          </Row>

          <Row label="Username" value={user?.username} note="Cannot be changed: you log in with it" />

          <Row label="Email" value={user?.email} action="Change" onAction={() => start('email')} open={open === 'email'}>
            {emailStep === 'form' ? (
              <form onSubmit={sendEmailCode} className="space-y-3">
                <Field label="New email"><input type="email" className={inputClass} value={form.new_email || ''} onChange={set('new_email')} autoFocus /></Field>
                <Field label="Current password"><input type="password" className={inputClass} value={form.current_password || ''} onChange={set('current_password')} autoComplete="current-password" /></Field>
                {errorBox}
                <FormButtons saving={saving} onCancel={cancel} label="Send code" />
              </form>
            ) : (
              <form onSubmit={verifyEmail} className="space-y-3">
                <p className="text-sm text-slate-500">
                  Code sent to <span className="font-medium text-slate-800">{form.new_email.trim().toLowerCase()}</span>.{' '}
                  <button type="button" onClick={() => { setEmailStep('form'); setError('') }}
                    className="text-blue-600 font-medium hover:text-blue-800">Change</button>
                </p>
                <div>
                  <div className="flex items-baseline justify-between mb-1">
                    <span className="text-xs font-medium text-slate-500">Code</span>
                    <span className="text-xs text-slate-500">Expires in 15 minutes</span>
                  </div>
                  <input type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={form.code || ''}
                    onChange={e => setForm(f => ({ ...f, code: e.target.value.replace(/\D/g, '') }))}
                    className={`${inputClass} tracking-[0.4em] font-medium`} placeholder="000000" aria-label="Code" autoFocus />
                </div>
                {errorBox}
                <div className="flex items-center gap-2 pt-1">
                  <button type="submit" disabled={saving || (form.code || '').length !== 6}
                    className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 transition disabled:opacity-50">
                    {saving ? <Busy>Checking…</Busy> : 'Verify'}
                  </button>
                  <button type="button" onClick={cancel} className="px-3 py-2 text-sm text-slate-500 hover:text-slate-800">Cancel</button>
                  <span className="ml-auto text-sm">
                    {wait > 0
                      ? <span className="text-slate-500">Resend code in {countdown}</span>
                      : <button type="button" onClick={sendEmailCode} disabled={saving} className="text-blue-600 font-medium hover:text-blue-800">Resend code</button>}
                  </span>
                </div>
              </form>
            )}
          </Row>
        </section>

        <section className="acct-sec">
          <h2 className="acct-h text-sm font-semibold text-slate-800 pt-4 pb-1"><i aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3Zm-3 9 2 2 4-4" /></svg></i>Security</h2>

          <Row label="Password" value="••••••••••" action="Change password" short="Change" onAction={() => start('password')} open={open === 'password'}>
            <form onSubmit={savePassword} noValidate className="space-y-3">
              <Field label="Current password" note={pwNotes.current} noteId="acct-pw-current-note"><input type="password" {...noteProps('acct-pw-current-note', pwNotes.current)} className={inputClass} value={form.current_password || ''} onChange={set('current_password')} autoComplete="current-password" autoFocus /></Field>
              <div className="[&>div[aria-live]]:mt-1.5">
                <Field label="New password" note={pwNotes.new} noteId="acct-pw-new-note"><input type="password" {...noteProps(pwNotes.new?.trim() ? 'acct-pw-new-note' : 'acct-pw-strength', pwNotes.new)} className={inputClass} value={form.new_password || ''} onChange={set('new_password')} autoComplete="new-password" /></Field>
                <PasswordStrength id="acct-pw-strength" password={form.new_password} username={user?.username} email={user?.email} />   {/* the 'too short' reason */}
              </div>
              <Field label="Confirm new password" note={pwNotes.confirm} noteId="acct-pw-confirm-note"><input type="password" {...noteProps('acct-pw-confirm-note', pwNotes.confirm)} className={inputClass} value={form.confirm_password || ''} onChange={set('confirm_password')} autoComplete="new-password" /></Field>
              {errorBox}
              <FormButtons saving={saving} onCancel={cancel} label="Change password" />
            </form>
          </Row>

        </section>

        {/* 14 Oct: your data, the notice and deleting the account together, apart from sign-in security */}
        <section className="acct-sec">
          <h2 className="acct-h text-sm font-semibold text-slate-800 pt-4 pb-1"><i aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 7c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3Zm0 0v10c0 1.7 3.6 3 8 3s8-1.3 8-3V7M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" /></svg></i>Privacy and data</h2>
          {/* 14 Oct (PDPA access principle, 2024 data portability): everything SkillMap holds, as one JSON file */}
          <Row label="Your data" value="Everything SkillMap holds about you, in one file" valueShort="All of it, in one file" action={downloading ? <Busy>Preparing…</Busy> : 'Download my data'} short={downloading ? null : 'Download'}
            onAction={downloadData} />
          <ErrorNotice className="mb-3">{downloadError}</ErrorNotice>
          {/* 14 Oct: the privacy notice beside the data controls (NN/g: in Settings when there is no footer) */}
          <Row label="Privacy notice" value="What SkillMap keeps, why, who sees it and your rights" valueShort="What we keep and why" action="Read"
            onAction={() => navigate('/privacy?from=account')} />

          {/* 30 Nov (audit: the privacy notice offered every role a Delete button only students had): an employer asks
              the career office by email, which removes their details (Admin > Users > Delete account); an admin
              account is removed on the server (no screen does it). Their jobs and decisions are part of students' records, so they aren't deleted with one click */}
          {user?.role === 'employer' && (
            // 1 Dec (her review): the address is shown too, for a computer with no mail app set up (the button then does nothing)
            <Row label="Delete account" value={<>Email the career office at <span className="font-medium select-all">{CONTACT}</span>; they remove your details</>}
              valueShort={<>Email the career office at <span className="font-medium select-all">{CONTACT}</span></>} wrap
              action="Ask to delete…" short="Ask" onAction={() => { window.location.href = `mailto:${CONTACT}?subject=${encodeURIComponent('Delete my SkillMap employer account')}&body=${encodeURIComponent(`Please delete the SkillMap account of ${user?.company_name || 'our company'} (username ${user?.username || ''}).`)}` }} />
          )}
          {user?.role === 'admin' && (
            // 1 Dec (her review): SkillMap has no screen that removes an admin (Users won't deactivate or delete one);
            // whoever runs the server does it with scripts/tools/remove_admin.py (refused for the last admin)
            <Row label="Delete account" value="Admin accounts are removed by the system administrator, not on this page"
              valueShort="Ask the system administrator" wrap />
          )}
          {user?.role === 'student' && (
            <Row label="Delete account" value="Remove your account and your data" valueShort="Removes everything" action="Delete account…" danger wide
              onAction={() => start('delete')} open={open === 'delete'}>
              <form onSubmit={deleteAccount} className="space-y-3">
                <p className="text-sm text-slate-700">This deletes your profile, grades, projects, experience, certificates, awards, applications, invitations and AI Assistant chats.<br className="max-sm:hidden" /> Employers no longer see you. It cannot be undone.</p>
                <div className="max-w-md"><Field label="Your password"><input type="password" className={inputClass} value={form.current_password || ''} onChange={set('current_password')} autoComplete="current-password" autoFocus /></Field></div>
                {errorBox}
                <div className="flex items-center gap-2 pt-1">
                  <button type="submit" disabled={saving || !form.current_password}
                    className="bg-rose-700 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-rose-800 transition disabled:opacity-50">
                    {saving ? <Busy>Deleting…</Busy> : 'Delete my account'}
                  </button>
                  <button type="button" onClick={cancel} className="px-3 py-2 text-sm text-slate-500 hover:text-slate-800">Cancel</button>
                </div>
              </form>
            </Row>
          )}
        </section>
      </div>
    </div>
  )
}
