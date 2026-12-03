import { useUnsavedChanges } from '../../components/useUnsavedChanges'
import { FieldNote } from '../../components/ui/FieldNote'
import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import api from '../../api'
import { useAuth } from '../../context/useAuth'
import PageHeader from '../../components/PageHeader'
import BackLink from '../../components/BackLink'
import { Busy } from '../../components/Spinner'
import { Bar, LoadingLabel } from '../../components/Skeleton'
import GithubAccounts from './GithubAccounts'
import { Toggle } from './profileParts'
import { aboutBody, errText, inputCls } from './profileUtils'
import { LANGUAGE_LEVELS } from './experienceKinds'

// Profile & privacy (21 Oct, her rename of "Links & visibility"; mock-up pp.png). It became a page, not a pop-up:
// six groups are too much for a dialog ("If there is too much information for a user to consume in a dialog context,
// consider using a full page instead", Carbon; references.md "Profile & privacy: a page, not a pop-up").
// One Save for the whole page, in an amber bar fixed at the bottom while something is unsaved; Discard asks first
// (her pick: the red button is inside the question, not on the bar). The two columns end on the same line.

const ABOUT_MAX = 300
const BLANK_LANG = { language: '', level: 'professional_working', test: '' }
const BLANK_LINK = { label: '', url: '' }
// 30 Nov (her ask: fill the blank under the links): common profiles graduates add, one tap adds the row with its name
const COMMON_LINKS = [['Google Scholar', 'https://scholar.google.com/citations?user=...'], ['ORCID', 'https://orcid.org/0000-...'],
  ['Kaggle', 'https://www.kaggle.com/your-name'], ['Behance', 'https://www.behance.net/your-name'], ['Medium', 'https://medium.com/@your-name']]
const linkHint = (label) => COMMON_LINKS.find(([n]) => n.toLowerCase() === (label || '').trim().toLowerCase())?.[1] || 'https://...'
const FULL = /^https?:\/\/[^\s/]+\.\S+$/i
// the same rules as backend/app/routers/profile.py (_check_link, _other_links)
function badLink(f) {
  if (f.linkedin_url.trim() && (!FULL.test(f.linkedin_url.trim()) || !f.linkedin_url.toLowerCase().includes('linkedin.com/')))
    return { id: 'pp-linkedin', msg: 'Use the full address, e.g. https://www.linkedin.com/in/your-name' }
  if (f.portfolio_url.trim() && !FULL.test(f.portfolio_url.trim()))
    return { id: 'pp-portfolio', msg: 'Use the full address, e.g. https://your-site.com' }
  for (const [i, o] of f.other_links.entries()) {
    if (!o.label.trim() && !o.url.trim()) continue
    if (!o.label.trim()) return { id: `pp-link-name-${i}`, msg: 'Give each link a name, e.g. Google Scholar' }
    if (!FULL.test(o.url.trim())) return { id: `pp-link-${i}`, msg: `Use the full address, e.g. ${linkHint(o.label).replace('https://...', 'https://your-page.com')}` }
  }
  return null
}
const box = 'pp-sec'   // 20 Nov: sections of ONE card (index.css .pp-card)
const label = 'block text-xs font-medium text-slate-600 mb-1'
const field = inputCls.replace('px-4 py-2.5', 'px-3 py-2')

// 29 Nov (her review: "messy"): each section is its own card with an icon, like the dashboards' cards
const ICON = {
  about: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 9a7 7 0 0 1 14 0',
  links: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  results: 'M12 3 2 8l10 5 10-5-10-5Zm-6 7.5V16c0 1.7 2.7 3 6 3s6-1.3 6-3v-5.5',
  contact: 'M4 6h16v12H4zM4 7l8 6 8-6',
  languages: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM3.6 9h16.8M3.6 15h16.8M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18',
}

function Section({ title, sub, grow, icon, children }) {
  return (
    <section className={`${box} ${grow ? 'flex-1' : ''}`}>
      <h2 className="pp-h">{icon && <i aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d={ICON[icon]} /></svg></i>}{title}</h2>
      {sub && <p className="text-xs text-slate-500 mb-3">{sub}</p>}
      {children}
    </section>
  )
}

export default function ProfilePrivacy() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [initial, setInitial] = useState(null)
  const [form, setForm] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const [badField, setBadField] = useState('')    // id of the link box that failed the check (4 Dec)
  const [badMsg, setBadMsg] = useState('')        // its message, shown under that box
  const [undone, setUndone] = useState(null)      // the form as it was before Discard, for Undo (4 Dec)
  // back from GitHub's sign-in (Connect GitHub): "GitHub connected as …"; the address is tidied so a reload doesn't repeat it
  const [params, setParams] = useSearchParams()
  const [githubNote, setGithubNote] = useState(() => params.get('github') || '')
  const [githubLinked] = useState(() => Number(params.get('linked') || 0))
  useEffect(() => { if (params.get('github')) setParams({}, { replace: true }) }, [params, setParams])

  const load = useCallback(() => api.get('/profile/showcase').then(res => {
    const body = aboutBody(res.data)
    // 20 Nov (her review): an empty row ready to type in, for languages and links (dropped on save when empty)
    if (!body.languages.length) body.languages = [{ ...BLANK_LANG }]
    if (!body.other_links.length) body.other_links = [{ ...BLANK_LINK }]
    setInitial(body); setForm(body)
  }).catch(() => setError("Couldn't load your profile. Please refresh the page.")), [])
  useEffect(() => { load() }, [load])

  const changed = !!form && JSON.stringify(form) !== JSON.stringify(initial)
  const leaveConfirmation = useUnsavedChanges(changed)

  const set = (key, value) => { setForm(f => ({ ...f, [key]: value })); setSaved(false); setUndone(null); setBadField(''); setBadMsg(''); setError('') }   // editing again ends Undo
  // the green "Saved" goes away by itself after a few seconds
  useEffect(() => { if (!saved) return; const t = setTimeout(() => setSaved(false), 3500); return () => clearTimeout(t) }, [saved])
  // Undo stays for 8 s after Discard, and goes as soon as something is edited again
  useEffect(() => { if (!undone) return; const t = setTimeout(() => setUndone(null), 8000); return () => clearTimeout(t) }, [undone])
  const setLink = (i, key, value) => set('other_links', form.other_links.map((l, j) => (j === i ? { ...l, [key]: value } : l)))
  const setLang = (i, key, value) => set('languages', form.languages.map((l, j) => (j === i ? { ...l, [key]: value } : l)))
  const back = () => navigate('/profile')

  const save = async () => {
    setBusy(true); setError('')
    const cgpa = form.cgpa.trim()
    const body = { ...form, languages: form.languages.filter(l => l.language.trim()),
                   other_links: form.other_links.filter(o => o.label.trim() || o.url.trim()),
                   cgpa: cgpa ? Number(cgpa) : null, clear_cgpa: !cgpa, show_cgpa: cgpa ? form.show_cgpa : false }
    if (cgpa && Number.isNaN(body.cgpa)) { setError('CGPA: a number from 0.00 to 4.00, as on your transcript'); setBusy(false); return }
    // 4 Dec (her report: the message sat in the bar and the box wasn't marked): links are checked here first, with the
    // server's rules; the wrong box is marked and gets the cursor
    const bad = badLink(form)
    if (bad) {
      setError('Fix the link marked in red, then save'); setBadField(bad.id); setBadMsg(bad.msg); setBusy(false)
      document.getElementById(bad.id)?.focus()
      return
    }
    try {
      await api.put('/profile/about', body)
      await load()          // what was saved, as the server tidied it (spaces, CGPA to two decimals)
      setSaved(true)
    } catch (err) { setError(errText(err, "Couldn't save. Please try again.")) }
    finally { setBusy(false) }
  }

  if (!form) {
    return (
      <div className="h-[calc(100dvh-var(--bar-h))] flex flex-col" aria-busy="true">
        <LoadingLabel>Loading…</LoadingLabel>
        <BackLink label="My Profile" onClick={() => navigate('/profile')} />
        <div className="bg-white border-b border-slate-200 px-8 py-5"><Bar className="h-7 w-56" /></div>
        {error && <p role="alert" className="m-8 text-sm text-rose-700 bg-rose-50 border border-rose-200 rounded-lg px-4 py-2.5">{error}</p>}
      </div>
    )
  }

  const cgpaSet = form.cgpa.trim() !== ''
  return (
    <div className="h-[calc(100dvh-var(--bar-h))] flex flex-col">
      <div className="relative">
        <BackLink label="My Profile" onClick={back} />
      </div>
      {/* 20 Nov (her review: "undone yet?"): the glass header of every other page */}
      {leaveConfirmation}
      <PageHeader>
      <div className="pb-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">My Profile</p>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Profile &amp; privacy</h1>
          <p className="text-sm text-slate-500 mt-1">What employers read about you, and what they can see.</p>
        </div>
        {/* 25 Nov (her phone review): on a phone the switch and the preview link each keep one line, left-aligned */}
        <div className="pp-visible text-right max-sm:text-left max-sm:w-full">
          {/* 4 Dec (her review: the link sat alone on its own line on phones): one row, switch left, a short link right */}
          <div className="flex items-center justify-end gap-5 max-sm:justify-between max-sm:gap-3">
            <label className="flex items-center gap-2.5 text-sm text-slate-700 cursor-pointer whitespace-nowrap">
              <Switch checked={form.visible_to_employers} onChange={v => set('visible_to_employers', v)} />
              Visible to employers
            </label>
            <Link to="/profile/preview" className="tap-pad text-sm font-medium text-blue-700 hover:underline whitespace-nowrap">
              Preview<span className="max-sm:hidden"> as employer</span></Link>
          </div>
          <p className="text-xs text-slate-500 mt-1">{form.visible_to_employers
            ? 'Employers whose jobs fit you can find you and invite you to apply.'
            : "Employers can't find you; a job you apply for still shares your profile."}</p>
        </div>
      </div>
      </PageHeader>

      <div className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-8 pt-3.5 pb-4">
        {githubNote && (
          <p role="status" className="mb-3 text-sm text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-2 flex justify-between gap-3">
            <span>GitHub connected as <b>{githubNote}</b>.{githubLinked > 0 && ` ${githubLinked} ${githubLinked === 1 ? 'project now shows' : 'projects now show'} as yours.`}</span>
            <button type="button" onClick={() => setGithubNote('')} aria-label="Close" className="text-emerald-700">×</button>
          </p>
        )}
        {/* 20 Nov (her review: big blank under Languages): one card whose sections flow into two balanced columns */}
        <div className="pp-card">
          <div className="pp-col">
            <Section icon="about" title="About you" sub="The first thing employers read, at the top of your profile.">
              <label htmlFor="pp-headline" className={label}>Headline</label>
              <input id="pp-headline" value={form.headline} maxLength={120} className={field}
                placeholder="e.g. Final-year Software Engineering student" onChange={e => set('headline', e.target.value)} />
              <label htmlFor="pp-about" className={`${label} mt-3`}>About you</label>
              <textarea id="pp-about" rows={2} maxLength={ABOUT_MAX} value={form.about} className={`${field} resize-none`}
                placeholder="e.g. Looking for a backend or data role; I enjoy building APIs and working with databases."
                onChange={e => set('about', e.target.value)} />
              <p className="text-[11px] text-slate-500 mt-1 flex justify-between gap-3"><span>What role you want and what you enjoy.</span>
                <span className="tabular-nums">{form.about.length} / {ABOUT_MAX}</span></p>
            </Section>
            <Section icon="links" title="Other profiles" sub="Links employers can open.">
              {/* 29 Nov (her review: messy): one list of links, every row the same shape: its name on the left, the
                  address beside it; GitHub (connected by signing in) is a row of the list too */}
              {/* 30 Nov (her review): GitHub first, then LinkedIn, Website and any other link, every row one line */}
              <div className="pp-links">
                {/* 14 Oct: GitHub is connected by signing in, not typed (GithubAccounts); blocked while other changes
                    aren't saved, because connecting leaves the page for GitHub */}
                <div className="pp-links-wide pp-gh"><GithubAccounts blocked={changed} compact /></div>
                <label htmlFor="pp-linkedin" className="pp-ln">LinkedIn</label>
                <input id="pp-linkedin" aria-invalid={badField === 'pp-linkedin' || undefined} aria-describedby={badField === 'pp-linkedin' ? 'pp-link-note' : undefined} type="url" value={form.linkedin_url} maxLength={300} className={field}
                  placeholder="https://www.linkedin.com/in/your-name" onChange={e => set('linkedin_url', e.target.value)} />
                <span aria-hidden="true" />
                {badField === 'pp-linkedin' && <div className="pp-note-row" style={{ gridColumn: '2 / -1' }}><FieldNote id="pp-link-note" text={badMsg} /></div>}
                <label htmlFor="pp-portfolio" className="pp-ln">Website</label>
                <input id="pp-portfolio" aria-invalid={badField === 'pp-portfolio' || undefined} aria-describedby={badField === 'pp-portfolio' ? 'pp-link-note' : undefined} type="url" value={form.portfolio_url} maxLength={300} className={field}
                  placeholder="https://your-site.com" onChange={e => set('portfolio_url', e.target.value)} />
                <span aria-hidden="true" />
                {badField === 'pp-portfolio' && <div className="pp-note-row" style={{ gridColumn: '2 / -1' }}><FieldNote id="pp-link-note" text={badMsg} /></div>}
                {/* 20 Nov (her supervisor: Google Scholar): any other profile, name + address */}
                {form.other_links.map((o, i) => [
                  <input key={`n${i}`} id={`pp-link-name-${i}`} aria-invalid={badField === `pp-link-name-${i}` || undefined} aria-describedby={badField === `pp-link-name-${i}` ? 'pp-link-note' : undefined} aria-label="Link name" value={o.label} maxLength={40} className={field} placeholder="Name"
                    onChange={e => setLink(i, 'label', e.target.value)} />,
                  <input key={`u${i}`} id={`pp-link-${i}`} aria-invalid={badField === `pp-link-${i}` || undefined} aria-describedby={badField === `pp-link-${i}` ? 'pp-link-note' : undefined} aria-label={`Address of ${o.label || 'this link'}`} type="url" value={o.url} maxLength={300} className={field}
                    placeholder={linkHint(o.label)} onChange={e => setLink(i, 'url', e.target.value)} />,
                  <button key={`x${i}`} type="button" aria-label={`Remove ${o.label || 'this link'}`} className="pp-x"
                    onClick={() => set('other_links', form.other_links.filter((_, j) => j !== i))}>×</button>,
                  (badField === `pp-link-${i}` || badField === `pp-link-name-${i}`) && <div key={`m${i}`} className="pp-note-row"
                    style={{ gridColumn: badField === `pp-link-${i}` ? '2 / -1' : '1 / -1' }}><FieldNote id="pp-link-note" text={badMsg} /></div>,
                ])}
              </div>
              {form.other_links.length < 5 && (() => {
                const have = new Set(form.other_links.map(o => o.label.trim().toLowerCase()))
                // a common one fills the empty row if there is one, else adds a row
                const add = (label) => {
                  const empty = form.other_links.findIndex(o => !o.label.trim() && !o.url.trim())
                  set('other_links', empty >= 0 ? form.other_links.map((o, j) => (j === empty ? { label, url: '' } : o)) : [...form.other_links, { label, url: '' }])
                }
                return (
                  <div className="pp-add mt-3">
                    <span className="pp-add-lbl">Add</span>
                    {COMMON_LINKS.filter(([n]) => !have.has(n.toLowerCase())).map(([n]) => (
                      <button key={n} type="button" className="pp-add-chip" onClick={() => add(n)}>+ {n}</button>
                    ))}
                    <button type="button" className="pp-add-chip other" onClick={() => set('other_links', [...form.other_links, { ...BLANK_LINK }])}>+ Other link</button>
                  </div>
                )
              })()}
            </Section>
          </div>
          <div className="pp-col">
            <Section icon="results" title="Results" sub="Shown to employers only if you switch them on.">
              <div className="flex items-center gap-3">
                <label htmlFor="pp-cgpa" className="text-sm font-medium text-slate-800">CGPA</label>
                <input id="pp-cgpa" inputMode="decimal" value={form.cgpa} maxLength={4} placeholder="3.72"
                  className={`${field} w-20!`} onChange={e => set('cgpa', e.target.value.replace(/[^0-9.]/g, ''))} />
                <span className="text-xs text-slate-500">as on your transcript</span>
              </div>
              <div className="mt-2 space-y-1">
                <Toggle id="pp-show-cgpa" checked={cgpaSet && form.show_cgpa} disabled={!cgpaSet} onChange={v => set('show_cgpa', v)}
                  label="Show my CGPA to employers" hint={!cgpaSet ? 'Type your CGPA first.' : form.show_cgpa ? 'Employers see it beside your programme.' : 'Off: employers see no CGPA.'} />
                <Toggle id="pp-show-grades" checked={form.show_grades_to_employers} onChange={v => set('show_grades_to_employers', v)}
                  label="Show my module grades to employers" hint={form.show_grades_to_employers ? 'Employers see your grade for each module.' : 'Off: they see your modules without grades.'} />
              </div>
            </Section>
            <Section icon="contact" title="Contact" sub="Employers see these only after they shortlist you.">
              {/* 20 Nov (her question): the sign-up email is already shared on shortlist, so it shows here, not asked again */}
              <p className="m-0 mb-3 text-sm text-ink-soft">Email <b className="font-semibold text-ink">{user?.email}</b>
                <Link to="/account" className="ml-2 font-medium text-blue-700 hover:underline">Change</Link></p>
              <div className="grid sm:grid-cols-3 gap-3">
                <div><label htmlFor="pp-phone" className={label}>Phone</label>
                  <input id="pp-phone" type="tel" value={form.phone} maxLength={30} className={field} placeholder="012-345 6789" onChange={e => set('phone', e.target.value)} /></div>
                <div><label htmlFor="pp-city" className={label}>City</label>
                  <input id="pp-city" value={form.city} maxLength={80} className={field} placeholder="Kuala Lumpur" onChange={e => set('city', e.target.value)} /></div>
                <div><label htmlFor="pp-from" className={label}>Available from</label>
                  <input id="pp-from" type="month" value={form.available_from} className={field} onChange={e => set('available_from', e.target.value)} /></div>
              </div>
            </Section>
            <Section icon="languages" title="Languages" sub="Employers in Malaysia often ask for English. Test result is optional, e.g. MUET Band 5 or IELTS 7.0.">
              <div className="pp-langs flex flex-col gap-2">
                {form.languages.map((l, i) => (
                  <div key={i} className="pp-lang grid grid-cols-[1fr_1.7fr_1fr_auto] gap-2 items-center">
                    <input aria-label="Language" data-f="lang" value={l.language} maxLength={40} className={field} placeholder="e.g. English"
                      onChange={e => setLang(i, 'language', e.target.value)} />
                    <select data-f="level" aria-label={`How well you speak ${l.language || 'it'}`} value={l.level} className={field}
                      onChange={e => setLang(i, 'level', e.target.value)}>
                      {LANGUAGE_LEVELS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                    <input aria-label="Test result" data-f="test" value={l.test} maxLength={40} className={field} placeholder="Test result"
                      onChange={e => setLang(i, 'test', e.target.value)} />
                    <button type="button" aria-label={`Remove ${l.language || 'this language'}`} data-f="x" className="pp-x"
                      onClick={() => set('languages', form.languages.filter((_, j) => j !== i))}>×</button>
                  </div>
                ))}
              </div>
              {form.languages.length < 8 && (
                <button type="button" className="mt-2 text-sm font-medium text-blue-700 hover:underline"
                  onClick={() => set('languages', [...form.languages, { ...BLANK_LANG }])}>+ Add language</button>
              )}
            </Section>
          </div>
        </div>
      </div>

      {/* 29 Nov (her review: a full-width "Saved" strip looked unfinished): one compact bar floating at the foot of the
          form, the same as the grades bar on My Profile: amber with Discard / Save while there are changes, a short
          green "Saved" after saving */}
      {/* 4 Dec (her review: the "Discard your changes?" question was one step too many and crowded the bar): Discard
          acts at once and the bar offers Undo for a few seconds (the grades bar has Undo too; NN/g: undo beats asking) */}
      {(changed || saved || error || undone) && (
        <div className={`pp-save ${changed || error ? 'unsaved' : undone ? 'undone' : 'saved'}`}>
          {/* 4 Dec (her review): the same pulsing dot and tick as the grades bar on My Profile */}
          <p role="status" className={`m-0 text-sm font-semibold inline-flex items-center gap-2.5 ${error ? 'text-rose-700' : ''}`}>
            {changed && !error && <span className="save-dot shrink-0" aria-hidden="true" />}
            {!changed && !error && !undone && <svg aria-hidden="true" className="w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 5 5 9-10" /></svg>}
            {error || (changed ? 'Changes not saved yet' : undone ? 'Changes discarded' : 'Saved · employers see the new version')}</p>
          {changed ? (
            <div className="flex gap-2">
              <button type="button" onClick={() => { setUndone(form); setForm(initial); setError('') }} className="acad-btn plain">Discard</button>
              <button type="button" onClick={save} disabled={busy} className="acad-btn solid disabled:opacity-60">
                {busy ? <Busy>Saving…</Busy> : 'Save changes'}</button>
            </div>
          ) : undone && (
            <div className="flex gap-2">
              <button type="button" onClick={() => { setForm(undone); setUndone(null) }} className="acad-btn plain">Undo</button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function Switch({ checked, onChange }) {
  return (
    <button type="button" role="switch" aria-checked={checked} onClick={() => onChange(!checked)}
      className={`relative w-9 h-5 rounded-full transition-colors ${checked ? 'bg-blue-600' : 'bg-slate-300'}`}>
      <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-all ${checked ? 'right-0.5' : 'left-0.5'}`} />
    </button>
  )
}
