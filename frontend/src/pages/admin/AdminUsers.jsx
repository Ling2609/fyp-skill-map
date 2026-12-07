import { useCallback, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api from '../../api'
import PageHeader, { HeadStats } from '../../components/PageHeader'
import { useAuth } from '../../context/useAuth'
import { ADMIN_COUNTS_CHANGED } from '../../components/Sidebar'
import ReasonDialog from './ReasonDialog'
import { CompanyChecks } from './CompanyChecks'
import HistoryDialog from './HistoryDialog'
import RowMenu from './RowMenu'
import { happened, willHappen } from './deleteEffects'
import { TableRowsSkeleton } from '../../components/Skeleton'
import { DECISIONS } from './decisions'
import { useLatest } from '../../components/useLatest'
import { useToast } from '../../components/Toast'

// Admin > Users (7 Oct, her pick B after mock-ups; references.md "Admin Users table"). Every account, with:
//  - filter buttons with counts (All / Students / Employers / Waiting / Deactivated) instead of two dropdowns:
//    one click, and the number says what is there (Hearst, query previews); kept in the URL, so the dashboard's
//    cards still open a filtered list
//  - one "⋯" menu per row (Approve / Reject / Deactivate / Reactivate / View history), so no column keeps room for
//    buttons a row doesn't have; the reasons live in View history, so every row is one line high
//  - full width, with the spare space shared between Name, Role, Joined and Status and only the ⋯ column narrow,
//    so no single gap stands out (option B)
// Employers are approved here or from the dashboard's "Needs your action" (one click there).

const ROLE = { student: 'Student', employer: 'Employer', admin: 'Admin' }
// The column titles sit in their own strip above the scrolling list, so the scroll bar starts at the first account;
// both tables share these widths, and the strip keeps a scroll-bar gutter so the columns line up
// role chips (20 Nov): a cap for students, a briefcase for employers, a shield for the career office
const ic = (d) => <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{d}</svg>
const ROLE_ICON = {
  student: ic(<><path d="M2 9l10-5 10 5-10 5Z" /><path d="M6 11v5c3 2 9 2 12 0v-5" /></>),
  employer: ic(<><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" /></>),
  admin: ic(<path d="M12 3 5 6v6c0 4 3 7.5 7 9 4-1.5 7-5 7-9V6Z" />),
}
const COLS = [['Name', '31%'], ['Role', '20%'], ['Joined', '22%'], ['Status', '20%'], ['Actions', '7%']]
const colgroup = <colgroup>{COLS.map(([n, w]) => <col key={n} style={{ width: w }} />)}</colgroup>
const day = (iso) => new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
const LIMIT = 500   // the server returns at most this many accounts

// Filter buttons: each sets role / status in the URL
const FILTERS = [
  { key: 'all', label: 'All', role: '', status: '' },
  { key: 'students', label: 'Students', role: 'student', status: '' },
  { key: 'employers', label: 'Employers', role: 'employer', status: '' },
  { key: 'waiting', label: 'Waiting', role: 'employer', status: 'pending', warn: true },
  { key: 'not_approved', label: 'Not approved', role: 'employer', status: 'rejected' },
  { key: 'deactivated', label: 'Deactivated', role: '', status: 'inactive' },
]

function Status({ u }) {
  if (!u.is_active) return <span className="text-xs font-medium rounded-full px-2 py-0.5 bg-rose-50 text-rose-700">Deactivated</span>
  if (u.employer_status === 'pending') return <span className="text-xs font-medium rounded-full px-2 py-0.5 bg-amber-100 text-amber-800">Waiting</span>
  if (u.employer_status === 'approved') return <span className="text-xs font-medium rounded-full px-2 py-0.5 bg-emerald-50 text-emerald-700">Approved</span>
  if (u.employer_status === 'rejected') return <span className="text-xs font-medium rounded-full px-2 py-0.5 bg-slate-100 text-slate-600">Rejected</span>
  return <span className="text-sm font-medium text-emerald-700">Active</span>
}

export default function AdminUsers() {
  const { user: me } = useAuth()
  const [params, setParams] = useSearchParams()
  const role = params.get('role') || ''
  const status = params.get('status') || ''
  const [q, setQ] = useState(params.get('q') || '')
  const [users, setUsers] = useState(null)
  // 20 Nov (her review): the Joined heading sorts, newest or oldest first (all loaded rows, up to LIMIT)
  const [oldest, setOldest] = useState(false)
  const sorted = users && (oldest ? [...users].sort((a, b) => new Date(a.created_at) - new Date(b.created_at)) : users)
  const [counts, setCounts] = useState(null)
  // 7 Dec (exploratory testing X11): the header shows every account; only the filter chips follow the search
  const [totals, setTotals] = useState(null)
  const [error, setError] = useState('')
  // 25 Oct (her review: green banners stayed): "done" messages are a short toast at the bottom that closes itself
  const toast = useToast()
  const [reloadTick, setReloadTick] = useState(0)
  const [busy, setBusy] = useState(null)
  const [asking, setAsking] = useState(null)     // { user, action }: the decision whose reason pop-up is open
  const [askError, setAskError] = useState('')
  const [history, setHistory] = useState(null)   // the user whose history pop-up is open
  const strip = useRef(null)                     // the column titles follow the list when it scrolls sideways

  // 30 Nov: each change starts from the address as it is now (the search writes ?q= after a pause, so a filter clicked
  // in between must not be undone by an older copy of the address)
  const setFilter = (key, value) => setParams(() => {
    const next = new URLSearchParams(window.location.search)   // the live address, not the last render's copy
    if (value) next.set(key, value); else next.delete(key)
    return next
  }, { replace: true })
  const pick = (f) => setParams(() => {
    const next = new URLSearchParams(window.location.search)   // the live address, not the last render's copy
    for (const [k, v] of [['role', f.role], ['status', f.status]]) { if (v) next.set(k, v); else next.delete(k) }
    return next
  }, { replace: true })

  // Search waits until typing pauses, so each key press doesn't ask the server
  useEffect(() => {
    const t = setTimeout(() => { if (q !== (params.get('q') || '')) setFilter('q', q.trim()) }, 300)
    return () => clearTimeout(t)
  }, [q])   // eslint-disable-line react-hooks/exhaustive-deps

  const query = params.toString()
  const search = params.get('q') || ''
  // 23 Oct (bug sweep): the counts for "ali" mustn't replace those for "alice" if they arrive later
  const startCounts = useLatest()
  const loadCounts = useCallback(() => {
    const isLatest = startCounts()
    const get = (s) => api.get(`/admin/users/counts${s ? `?q=${encodeURIComponent(s)}` : ''}`).then(res => res.data)
    Promise.all([get(search), search ? get('') : null])
      .then(([found, all]) => { if (isLatest()) { setCounts(found); setTotals(all || found) } })
      .catch(() => { if (isLatest()) setCounts(null) })
  }, [search, startCounts])
  useEffect(() => { loadCounts() }, [loadCounts])
  useEffect(() => {
    let cancelled = false
    api.get(`/admin/users${query ? `?${query}` : ''}`)
      .then(res => { if (!cancelled) { setUsers(res.data); setError('') } })
      .catch(() => { if (!cancelled) setError("Could not load the users. Please refresh the page, or try again later.") })
    return () => { cancelled = true }
  }, [query, reloadTick])

  const act = (id, action, reason) => {
    setBusy(id)
    api.post(`/admin/users/${id}/${action}`, reason === undefined ? undefined : { reason })
      .then(res => {
        if (action === 'delete-employer') {      // 30 Nov: the account leaves the list (its details are gone)
          const gone = users.find(u => u.id === id)
          setUsers(list => list.filter(u => u.id !== id))
          setReloadTick(t => t + 1)
          toast.show(happened(gone ? display(gone) : 'The employer', res.data))   // what really changed (1 Dec)
          setAsking(null)
          loadCounts()
          window.dispatchEvent(new Event(ADMIN_COUNTS_CHANGED))
          return
        }
        // 12 Oct (audit): reload the list with the current filter, so an employer approved under "Waiting" leaves
        // that list, and say what happened (the row may no longer be on screen)
        setUsers(list => list.map(u => (u.id === id ? res.data : u)))
        setReloadTick(t => t + 1)
        toast.show(`${display(res.data)} ${DONE_WORD[action]}.`)
        setAsking(null)
        loadCounts()
        window.dispatchEvent(new Event(ADMIN_COUNTS_CHANGED))
      })
      .catch(err => {
        const msg = err.response?.data?.detail || "Could not save that. Please try again."
        if (reason === undefined) setError(msg); else setAskError(msg)   // a pop-up shows its own error
      })
      .finally(() => setBusy(null))
  }

  // 1 Dec: a decision with preview: true first asks the backend what it would change for this account
  // 1 Dec: a decision's message may depend on the account (role, approval), so it is worked out for this one
  const decisionFor = ({ user, action }) => {
    const d = DECISIONS[action]
    return typeof d.message === 'function' ? { ...d, message: d.message(user) } : d
  }
  const ask = (user, action) => {
    setAskError(''); setAsking({ user, action })
    if (DECISIONS[action].preview) {
      api.get(`/admin/users/${user.id}/${action}`)
        .then(res => setAsking(a => (a?.user.id === user.id ? { ...a, details: willHappen(res.data) } : a)))
        .catch(() => setAsking(a => (a?.user.id === user.id ? { ...a, details: null } : a)))
    }
  }
  const DONE_WORD = { approve: 'approved', reject: 'not approved', deactivate: 'deactivated', reactivate: 'reactivated' }
  const display = (u) => (u.role === 'employer' && u.company_name ? u.company_name : u.name)
  const active = FILTERS.find(f => f.role === role && f.status === status)?.key

  // What each row's ⋯ menu offers: approve / reject while waiting, reactivate when deactivated, history always
  const menuFor = (u) => {
    const self = u.id === me?.id
    const items = []
    if (u.is_active && u.role === 'employer' && u.employer_status !== 'approved') items.push({ label: 'Approve', success: true, onSelect: () => act(u.id, 'approve') })
    if (u.is_active && u.role === 'employer' && u.employer_status === 'pending') items.push({ label: 'Reject…', onSelect: () => ask(u, 'reject') })
    if (!self && !u.is_active) items.push({ label: 'Reactivate account…', success: true, onSelect: () => ask(u, 'reactivate') })
    items.push({ label: 'View history', onSelect: () => setHistory(u) })
    if (!self && u.role !== 'admin' && u.is_active) items.push({ label: 'Deactivate account…', danger: true, onSelect: () => ask(u, 'deactivate') })
    // 30 Nov: employers ask the career office to delete their account (students delete their own in Account settings)
    if (u.role === 'employer') items.push({ label: 'Delete account…', danger: true, onSelect: () => ask(u, 'delete-employer') })
    return items
  }

  return (
    <div className="h-[calc(100dvh-var(--bar-h))] flex flex-col">
      <PageHeader>
        <div className="pb-5 flex flex-wrap items-center gap-x-6 gap-y-3">
          <div className="min-w-0 flex-1 basis-80">
          <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">Admin · Users</p>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Users</h1>
          <p className="text-sm text-slate-500 mt-1">Approve employers, deactivate accounts that should not sign in, and delete an employer's account when they ask.</p>
          </div>
          {totals && <HeadStats items={[[totals.students, 'Students', 'blue'], [totals.employers, 'Employers'], [totals.waiting, 'Waiting', totals.waiting ? 'todo' : '']]} />}
        </div>
      </PageHeader>

      <div className="flex-1 min-h-0 flex flex-col gap-3.5 px-8 pt-3.5 pb-4">
        <div className="filter-bar flex flex-wrap items-center gap-2.5">
          {/* magnifying glass and ✕ to clear, the same as the Job Matches search (7 Oct, her review) */}
          <div className="relative w-80 max-w-full mr-1 max-sm:w-full max-sm:mr-0">
            <svg aria-hidden="true" className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500"
              fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <label className="sr-only" htmlFor="user-search">Search users</label>
            <input id="user-search" value={q} onChange={e => setQ(e.target.value)} placeholder="Search name, email or company"
              onKeyDown={e => { if (e.key === 'Escape' && q) setQ('') }}
              className="w-full pl-9 pr-8 py-2 text-sm bg-white border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" />
            {q && (
              <button type="button" onClick={() => setQ('')} aria-label="Clear search"
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded text-slate-500 hover:text-slate-700">
                <svg aria-hidden="true" className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            )}
          </div>
          <div role="group" aria-label="Show" className="fchips x-scroll flex flex-wrap gap-2">
            {FILTERS.map(f => {
              const on = active === f.key
              const n = counts?.[f.key]
              return (
                <button key={f.key} type="button" aria-pressed={on} onClick={() => pick(f)}
                  className={`px-3 py-1.5 text-sm rounded-full border transition ${on
                    ? 'bg-accent border-accent text-white'
                    : f.warn && n ? 'bg-amber-50 border-amber-300 text-amber-800 hover:bg-amber-100'
                      : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                  {f.label}
                  {n !== undefined && <span className="tab-n">{n}</span>}
                </button>
              )
            })}
          </div>
        </div>

        {error && <p className="text-sm text-rose-600">{error}</p>}

        <div className="emp-tile min-h-0 flex flex-col bg-white rounded-2xl border overflow-hidden">
          <div ref={strip} className="tbl-head relative overflow-hidden scrollbar-gutter-stable bg-slate-50 border-b border-slate-200">
            <table role="presentation" className="ph-strip users w-full min-w-190 table-fixed text-xs">
              {colgroup}
              <thead>
                {/* 21 Oct (her review: admin blue, employer grey): every table's titles grey, as blue means clickable */}
                <tr className="text-left text-slate-500">
                  {COLS.map(([n]) => <th key={n} className="font-semibold px-4 py-3">{n === 'Actions' ? <span className="sr-only">Actions</span> : n === 'Joined'
                    ? <button type="button" onClick={() => setOldest(v => !v)} className="sort-btn">Joined <span className="font-normal text-muted">· {oldest ? 'oldest' : 'newest'} first</span>
                        <svg aria-hidden="true" className={`w-3.5 h-3.5 transition-transform ${oldest ? 'rotate-180' : ''}`} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M12 5v14M6 13l6 6 6-6" /></svg></button> : n}</th>)}
                </tr>
              </thead>
            </table>
          </div>
          <div tabIndex={0} aria-label="User accounts" className="relative flex-1 min-h-0 overflow-auto scrollbar-gutter-stable focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-300"
            onScroll={e => { if (strip.current) strip.current.scrollLeft = e.currentTarget.scrollLeft }}>
            <table className="ph-cards users w-full text-sm min-w-190 table-fixed">
              {colgroup}
              {/* real column titles for screen readers; the visible ones are the strip above */}
              <thead>
                <tr>{COLS.map(([n]) => <th key={n} scope="col" aria-sort={n === 'Joined' ? (oldest ? 'ascending' : 'descending') : undefined} className="p-0 h-0"><span className="sr-only">{n}</span></th>)}</tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users === null && <TableRowsSkeleton cols={COLS.length} rows={8} />}
                {users?.length === 0 && <tr><td colSpan={COLS.length} className="px-4 py-6 text-slate-500">No accounts match.</td></tr>}
                {sorted?.map(u => (
                  <tr key={u.id} className={u.is_active && u.employer_status === 'pending' ? 'bg-amber-50/70' : ''}>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3 min-w-0">
                        <span aria-hidden="true" className={`usr-ava ${u.role === 'employer' ? 'co' : ''}`}>{display(u).split(/\s+/).slice(0, 2).map(w => w[0]).join('').toUpperCase()}</span>
                        <div className="min-w-0">
                          <p className="font-medium text-slate-800 truncate">{display(u)}</p>
                          <p className="text-xs text-slate-500 mt-0.5 truncate">
                            {u.role === 'employer' && u.company_name ? `${u.name} · ` : ''}{u.email}
                          </p>
                          {u.role === 'employer' && u.employer_status === 'pending' && <CompanyChecks u={u} />}
                        </div>
                      </div>
                    </td>
                    {/* 20 Nov (her review): students and employers told apart by an icon chip, not only a word */}
                    <td className="px-4 py-3"><span className={`usr-role ${u.role}`}>{ROLE_ICON[u.role]}{ROLE[u.role] || u.role}</span></td>
                    <td className="px-4 py-3 text-slate-700 whitespace-nowrap">{day(u.created_at)}</td>
                    <td className="px-4 py-3"><Status u={u} /></td>
                    <td className="px-4 py-3 text-right">
                      <RowMenu label={`Actions for ${display(u)}`} items={menuFor(u)} disabled={busy === u.id} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        {users?.length >= LIMIT && (
          <p className="text-xs text-slate-500 -mt-2">Showing the newest {LIMIT} accounts. Search to find others.</p>
        )}
      </div>

      {asking && (
        <ReasonDialog decision={decisionFor(asking)} name={display(asking.user)} busy={busy === asking.user.id}
          error={askError} details={asking.details} onConfirm={reason => act(asking.user.id, asking.action, reason)} onCancel={() => setAsking(null)} />
      )}
      {history && <HistoryDialog user={history} name={display(history)} onClose={() => setHistory(null)} />}
      {toast.ui}
    </div>
  )
}
