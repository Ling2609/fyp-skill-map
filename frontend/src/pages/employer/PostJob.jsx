import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import api from '../../api'
import PageHeader from '../../components/PageHeader'
import { errText } from '../student/profileUtils'
import { Busy } from '../../components/Spinner'
import { FieldNote } from '../../components/ui/FieldNote'
import { focusFirst, noteProps } from '../../components/ui/fieldNotes'
import { Bar, FieldSkeleton, LoadingLabel } from '../../components/Skeleton'
import { ErrorNotice, WarnNotice, Notice } from '../../components/ui'
import { salaryInput } from './salary'

// Employer > Post a Job (11 Oct; mock-up 9 Oct board 2; one form since 13 Oct). "Read the skills" adds what SkillMap
// found under the ad (the same extractor and quote check as live jobs). The employer removes what
// is wrong, adds what is missing, moves nothing they don't want to, then publishes. If the ad changes after reading,
// the skills must be read again before publishing (the same rule as Admin's "Find skills" for modules).
const MIN_DESCRIPTION = 80
const MAX_DESCRIPTION = 12000
const BOXES = [
  { level: 'required', title: 'Required', hint: "Counted in each student's match. Hover a skill to see the words in your ad it came from." },
  { level: 'preferred', title: 'Nice to have', hint: 'Shown to students, not counted in the match %.' },
  // 19 Oct (her wording G1): the ad's "you will learn / exposure to" skills are gained by doing the job, not taught
  { level: 'trained', title: 'Gained in the role', hint: 'Not expected before starting; graduates build these by doing the job. Students see them; not counted in the match.' },
]
const field = 'w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500'
const label = 'block text-sm font-medium text-slate-700 mb-1'

function ChipBox({ box, skills, onRemove, onAdd }) {
  const [draft, setDraft] = useState('')
  const take = () => {
    draft.split(/[,;\n]/).map(s => s.replace(/\s+/g, ' ').trim()).filter(s => s && s.length <= 80).forEach(onAdd)
    setDraft('')
  }
  return (
    <div>
      <h3 className="text-sm font-semibold text-slate-800">{box.title} <span className="font-normal text-slate-500">({skills.length})</span></h3>
      <p className="text-xs text-slate-500 mt-0.5 mb-2">{box.hint}</p>
      <div className="border border-slate-200 rounded-lg px-2.5 py-2 flex flex-wrap items-center gap-1.5 focus-within:ring-2 focus-within:ring-blue-500">
        {skills.map(s => (
          <span key={s.name} title={s.quote ? `From your ad: "${s.quote}"` : 'Added by you'}
            className={`inline-flex items-center gap-1 text-sm pl-3 pr-1.5 py-0.5 rounded-full border ${s.quote
              ? 'bg-blue-50 border-blue-200 text-blue-800' : 'bg-white border-slate-300 text-slate-700'}`}>
            {s.name}
            <button type="button" aria-label={`Remove ${s.name}`} onClick={() => onRemove(s)}
              className="touch24 w-5 h-5 inline-flex items-center justify-center rounded-full hover:bg-black/10">×</button>
          </span>
        ))}
        <input aria-label={`Add a skill to ${box.title}`} value={draft} onChange={e => setDraft(e.target.value)} onBlur={take} maxLength={200}
          onKeyDown={e => { if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); take() } }}
          placeholder="+ Add skill" className="flex-1 min-w-28 text-sm py-0.5 focus:outline-none" />
      </div>
    </div>
  )
}

// 13 Oct: the same page edits a posted job (/employer/jobs/:jobId/edit; her design after research, references.md
// "Editing a published job"). Title, location and category are locked once published; the rest works as here.
const lockedCls = 'bg-slate-50 text-slate-500 cursor-not-allowed'

// 19 Oct (E6, option F; references.md "Employer posts"): minimum qualification (Malaysian Qualifications Framework
// names), field of study and languages. Optional; students see them as pills under the job title.
const QUALIFICATIONS = [['', 'Not required'], ['certificate', 'Certificate'], ['diploma', 'Diploma'],
  ['advanced_diploma', 'Advanced Diploma'], ['bachelor', "Bachelor's degree"], ['master', "Master's degree"], ['phd', 'PhD']]
const LANGUAGES = ['English', 'Malay', 'Mandarin', 'Cantonese', 'Tamil', 'Japanese', 'Korean', 'Thai', 'Vietnamese', 'Indonesian']

// "Other" is always there (her rule, 19 Oct): a qualification or languages in the employer's own words
const KNOWN_QUALS = QUALIFICATIONS.map(([v]) => v)

function OtherRequirements({ reqs, setReqs, qualOther, setQualOther, langOther, setLangOther, langText, setLangText, note }) {
  const listed = reqs.languages.filter(l => LANGUAGES.includes(l))
  const setLangs = (picked, text) => setReqs(r => ({ ...r, languages: [...new Set([...picked,
    ...text.split(',').map(x => x.trim()).filter(Boolean)])] }))
  const toggle = (lang) => setLangs(listed.includes(lang) ? listed.filter(x => x !== lang) : [...listed, lang], langOther ? langText : '')
  const pill = (on) => `text-sm font-medium rounded-full px-3.5 py-1.5 border ${on
    ? 'bg-blue-600 border-blue-600 text-white' : 'bg-white border-slate-300 text-slate-700 hover:border-blue-300'}`
  return (
    <div className="pt-5 border-t border-slate-200 flex flex-col gap-4">
      <div>
        <h2 className="text-[15px] font-semibold text-slate-900">Other requirements <span className="font-normal text-sm text-slate-500">(optional)</span></h2>
        <p className="text-xs text-slate-500 mt-1">Students see these under the job title. They do not change the match.</p>
      </div>
      <div className="flex flex-wrap gap-3">
        <div className="flex-1 basis-48 flex flex-col gap-2">
          <div>
            <label htmlFor="pj-qual" className={label}>Minimum qualification</label>
            <select id="pj-qual" value={qualOther ? 'other' : reqs.min_qualification} className={field}
              onChange={e => {
                const v = e.target.value
                setQualOther(v === 'other')
                setReqs(r => ({ ...r, min_qualification: v === 'other' ? '' : v }))
              }}>
              {QUALIFICATIONS.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
              <option value="other">Other…</option>
            </select>
          </div>
          {qualOther && (
            <div>
              <label htmlFor="pj-other-qualification" className={label}>Other qualification <span className="text-rose-700" aria-hidden="true">*</span></label>
              <input id="pj-other-qualification" value={reqs.min_qualification} maxLength={40} required aria-describedby={`pj-other-qualification-help${note('pj-other-qualification') ? ' pj-other-qualification-note' : ''}`} aria-invalid={!!note('pj-other-qualification') || undefined}
                placeholder="e.g. SPM, professional certificate" className={field}
                onChange={e => setReqs(r => ({ ...r, min_qualification: e.target.value }))} />
              <FieldNote id="pj-other-qualification-note" text={note('pj-other-qualification')} />
              <p id="pj-other-qualification-help" className="mt-1 text-xs text-slate-500">Required when Other is selected. Choose Not required to leave this unspecified.</p>
            </div>
          )}
        </div>
        <div className="flex-2 basis-64">
          <label htmlFor="pj-field" className={label}>Field of study</label>
          <input id="pj-field" value={reqs.study_field} maxLength={200} placeholder="e.g. Computer Science, IT or related"
            onChange={e => setReqs(r => ({ ...r, study_field: e.target.value }))} className={field} />
        </div>
      </div>
      <div className="flex flex-col gap-2">
        <p className={label} id="pj-langs">Languages</p>
        <div role="group" aria-labelledby="pj-langs" className="flex flex-wrap gap-2">
          {LANGUAGES.map(lang => (
            <button key={lang} type="button" aria-pressed={listed.includes(lang)} onClick={() => toggle(lang)}
              className={pill(listed.includes(lang))}>{lang}</button>
          ))}
          <button type="button" aria-pressed={langOther} className={pill(langOther)}
            onClick={() => { setLangOther(!langOther); setLangs(listed, langOther ? '' : langText) }}>Other…</button>
        </div>
        {langOther && (
          <div>
            <label htmlFor="pj-other-languages" className={label}>Other languages <span className="text-rose-700" aria-hidden="true">*</span></label>
            <input id="pj-other-languages" value={langText} maxLength={120} required aria-describedby={`pj-other-languages-help${note('pj-other-languages') ? ' pj-other-languages-note' : ''}`} aria-invalid={!!note('pj-other-languages') || undefined}
              placeholder="e.g. Hokkien, French (separate with commas)" className={field}
              onChange={e => { setLangText(e.target.value); setLangs(listed, e.target.value) }} />
            <FieldNote id="pj-other-languages-note" text={note('pj-other-languages')} />
            <p id="pj-other-languages-help" className="mt-1 text-xs text-slate-500">Enter at least one language, or deselect Other.</p>
          </div>
        )}
      </div>
    </div>
  )
}

const TIPS_KEY = 'sm-post-tips'

export default function PostJob() {
  // 20 Nov (her pick): the tips fold, remembered; the description box follows the height of the fields beside it,
  // so folding them leaves no blank
  const [tipsOpen, setTipsOpen] = useState(() => { try { return localStorage.getItem(TIPS_KEY) !== 'closed' } catch { return true } })
  const toggleTips = (e) => { const open = e.currentTarget.open; setTipsOpen(open); try { localStorage.setItem(TIPS_KEY, open ? 'open' : 'closed') } catch { /* storage blocked */ } }
  const navigate = useNavigate()
  const { jobId } = useParams()
  const editing = Boolean(jobId)
  const [editJob, setEditJob] = useState(null)        // the post being edited (applicants count etc.)
  const [ad, setAd] = useState({ title: '', location: '', salary: '', category: '', description: '' })
  const [categories, setCategories] = useState([])
  const [skills, setSkills] = useState([])     // [{ name, level, quote, group }]
  const [soft, setSoft] = useState([])
  const [recordId, setRecordId] = useState(null)
  const [readFor, setReadFor] = useState(null) // the title + description the skills were read from
  const [reading, setReading] = useState(false)
  const [publishing, setPublishing] = useState(false)
  // 14 Oct (transparency flow): the date the employer promises a decision by; students see it before applying
  const [decideDays, setDecideDays] = useState(30)
  // 19 Oct (E6, option F): what the job asks for besides skills, chosen here (not read from the ad); students see them
  // as pills on Job Detail. All optional.
  const [reqs, setReqs] = useState({ min_qualification: '', study_field: '', languages: [] })
  const [qualOther, setQualOther] = useState(false)
  const [langOther, setLangOther] = useState(false)
  const [otherLanguageText, setOtherLanguageText] = useState('')
  const [error, setError] = useState('')
  const [asksMore, setAsksMore] = useState(false)    // 21 Oct: the edit asked for more after people applied (409)
  const skillsRef = useRef(null)
  const [justRead, setJustRead] = useState(false)   // first read on a new post: bring the skills into view
  // 24 Oct (TC-64): SkillMap's reader couldn't be reached on the last try; the employer adds the skills by hand
  const [readerDown, setReaderDown] = useState(false)

  useEffect(() => {
    api.get('/jobs/subcategories', { params: { include_past: true } }).then(res => setCategories(res.data)).catch(() => {})
  }, [])
  useEffect(() => {
    if (!editing) return
    api.get(`/employer/jobs/${jobId}/edit`).then(res => {
      const j = res.data
      setEditJob(j)
      setAd({ title: j.title, location: j.location || '', salary: j.salary || '', category: j.category || '', description: j.description })
      setSkills(j.skills); setSoft(j.soft)
      setReqs({ min_qualification: j.min_qualification || '', study_field: j.study_field || '', languages: j.languages || [] })
      setQualOther(!KNOWN_QUALS.includes(j.min_qualification || ''))
      setLangOther((j.languages || []).some(language => !LANGUAGES.includes(language)))
      setOtherLanguageText((j.languages || []).filter(language => !LANGUAGES.includes(language)).join(', '))
      setReadFor(`${j.title.trim()}\n${j.description.trim()}`)     // the saved skills belong to the saved ad
    }).catch(err => setError(errText(err, "Could not load this job.")))
  }, [editing, jobId])

  // 21 Oct (references.md "Changing a job's requirements after people applied"): "Post a new job" from an edit that
  // asked for more starts a new post filled in with that edit (the skills count as read for that ad)
  const copy = useLocation().state?.copy
  useEffect(() => {
    if (editing || !copy) return
    setAd(copy.ad); setSkills(copy.skills); setSoft(copy.soft); setReqs(copy.reqs)  // eslint-disable-line react-hooks/set-state-in-effect
    setEditJob(null); setError(''); setAsksMore(false); setRecordId(null)
    setQualOther(!KNOWN_QUALS.includes(copy.reqs.min_qualification || ''))
    setLangOther((copy.reqs.languages || []).some(language => !LANGUAGES.includes(language)))
    setOtherLanguageText((copy.reqs.languages || []).filter(language => !LANGUAGES.includes(language)).join(', '))       // the same page was showing the edit
    setReadFor(`${copy.ad.title.trim()}\n${copy.ad.description.trim()}`)
  }, [editing, copy])

  const set = (key) => (e) => setAd(a => ({ ...a, [key]: e.target.value }))
  // Salary: thousands commas appear and go as the employer types (9000 -> 9,000); the cursor stays by its digit.
  const salaryRef = useRef(null)
  const salaryCaret = useRef(null)
  const setSalary = (e) => {
    const { text, caret } = salaryInput(ad.salary, e.target.value, e.target.selectionStart ?? e.target.value.length)
    salaryCaret.current = caret
    setAd(a => ({ ...a, salary: text }))
  }
  useLayoutEffect(() => {
    const el = salaryRef.current
    if (el && salaryCaret.current !== null && document.activeElement === el) el.setSelectionRange(salaryCaret.current, salaryCaret.current)
    salaryCaret.current = null
  }, [ad.salary])
  const adKey = `${ad.title.trim()}\n${ad.description.trim()}`
  const read = readFor !== null
  const stale = read && readFor !== adKey
  const desc = ad.description.trim().length
  // 13 Oct: no maxLength on the box: a long ad pasted from Word or a website was cut off without a word. Now it
  // pastes whole and the employer is asked to shorten it.
  const tooLong = ad.description.length > MAX_DESCRIPTION
  // 7 Dec (exploratory testing X04): "RM 9,000 - 2,000" was accepted. Two numbers, the first larger = a reversed range.
  // Anything else typed here ("4k - 3500", "RM 3,500 - 4,500, 13th month") is left as the employer wrote it.
  const salaryNumbers = ad.salary.replace(/,/g, '').match(/\d+(?:\.\d+)?/g)
  const salaryReversed = salaryNumbers?.length === 2 && Number(salaryNumbers[0]) > Number(salaryNumbers[1])
  const missing = [
    ad.title.trim().length < 3 && 'a job title',
    !editing && ad.location.trim().length < 2 && 'where the job is based',
    !editing && !ad.category && 'a job category',
    desc < MIN_DESCRIPTION && `a description of at least ${MIN_DESCRIPTION} characters`,
  ].filter(Boolean)
  const cantRead = missing.length > 0 || tooLong
  const detailsMissing = [
    ad.location.trim().length < 2 && 'where the job is based',
    !ad.category && 'a job category',
    qualOther && !reqs.min_qualification.trim() && 'the other qualification',
    langOther && !otherLanguageText.split(',').some(language => language.trim()) && 'the other language',
  ].filter(Boolean)
  const required = skills.filter(s => s.level === 'required').length
  const canPublish = read && !stale && !tooLong && required > 0 && !detailsMissing.length && !publishing
  // 4 Dec (her review: "the hint should be put on the input field respectively"): each missing detail is said under its
  // own box once Read the skills / Publish is pressed; the buttons stay usable so pressing them shows what to fix
  const [tried, setTried] = useState('')          // '' | 'read' | 'publish'
  const notes = {
    'pj-title': !editing && ad.title.trim().length < 3 && 'Enter the job title (at least 3 characters).',
    'pj-location': !editing && ad.location.trim().length < 2 && 'Enter the job location.',
    'pj-salary': salaryReversed && 'Enter the range from low to high, e.g. RM 3,500 - 4,500.',
    'pj-category': !editing && !ad.category && 'Select a job category.',
    'pj-description': tooLong ? `Shorten the description to ${MAX_DESCRIPTION.toLocaleString()} characters or fewer.`
      : desc < MIN_DESCRIPTION && `Enter at least ${MIN_DESCRIPTION} characters (${desc} entered).`,
    'pj-other-qualification': qualOther && !reqs.min_qualification.trim() && 'Enter the qualification, or select Not required.',
    'pj-other-languages': langOther && !otherLanguageText.split(',').some(language => language.trim()) && 'Enter at least one language, or deselect Other.',
  }
  // 7 Dec (exploratory testing X05): location and category were only checked on Publish, after SkillMap had already
  // read the ad; every box of step 1 is now checked before reading
  const READ_IDS = ['pj-title', 'pj-location', 'pj-salary', 'pj-category', 'pj-description']
  const PUBLISH_IDS = ['pj-title', 'pj-location', 'pj-salary', 'pj-category', 'pj-description', 'pj-other-qualification', 'pj-other-languages']
  const note = (id) => (id === 'pj-description' && tooLong && notes[id])
    || ((tried === 'publish' ? PUBLISH_IDS : tried === 'read' ? READ_IDS : []).includes(id) && notes[id]) || ''
  const tryRead = () => {
    if (READ_IDS.some(id => notes[id])) { setTried(t => t || 'read'); focusFirst(notes, READ_IDS); return }
    readSkills()
  }
  const tryPublish = () => {
    if (PUBLISH_IDS.some(id => notes[id])) { setTried('publish'); focusFirst(notes, PUBLISH_IDS); return }
    publish()
  }

  const readSkills = () => {
    setReading(true); setError('')
    api.post('/employer/jobs/read', { title: ad.title, description: ad.description })
      .then(res => {
        // Reading again replaces what SkillMap found; skills the employer typed stay
        setSkills(prev => {
          const mine = prev.filter(s => !s.quote)
          const have = new Set(mine.map(s => s.name.toLowerCase()))
          return [...res.data.skills.filter(s => !have.has(s.name.toLowerCase())), ...mine]
        })
        setSoft(res.data.soft)
        setRecordId(res.data.record_id || null)    // 14 Oct: sent back on publish (what you changed vs SkillMap's reading)
        if (!read) setJustRead(true)
        setReadFor(adKey)
        setReaderDown(false)
      })
      .catch(err => {
        if (err.response?.status !== 503) setError(errText(err, "Could not read the skills. Please try again."))
        if (err.response?.status === 503) {
          // 24 Oct (TC-64): said at the top of the skills, not as a red line by Publish below the fold
          setReaderDown(true)
          if (!read) setJustRead(true)
          // SkillMap's reader is down: the employer may add the skills by hand. 12 Oct (audit): skills read from an
          // EARLIER version of the ad are dropped first, so they can't be published with the new ad; typed ones stay
          setSkills(prev => prev.filter(s => !s.quote))
          setSoft([])
          setReadFor(adKey)
        }
      })
      .finally(() => setReading(false))
  }
  const add = (level) => (name) => setSkills(prev =>
    prev.some(s => s.name.toLowerCase() === name.toLowerCase())
      ? prev.map(s => s.name.toLowerCase() === name.toLowerCase() ? { ...s, level } : s)   // typed again = moved here
      : [...prev, { name, level, quote: '', group: '' }])
  const remove = (skill) => setSkills(prev => prev.filter(s => s !== skill))
  const publish = () => {
    if (!canPublish) return
    setPublishing(true); setError(''); setAsksMore(false)
    const req = editing
      ? api.put(`/employer/jobs/${jobId}`, { description: ad.description, salary: ad.salary, skills, soft, record_id: recordId, ...reqs })
      : api.post('/employer/jobs', { ...ad, skills, soft, decide_days: decideDays, record_id: recordId, ...reqs })
    req.then(res => navigate('/employer/jobs', { state: editing ? { saved: ad.title.trim() } : { posted: ad.title.trim(), fit: res.data.graduates_fit, fitAll: res.data.graduates_all_required } }))
      .catch(err => {
        setError(errText(err, editing ? "Could not save the changes. Please try again." : "Could not publish the job. Please try again."))
        setAsksMore(editing && err.response?.status === 409)
        setPublishing(false)
      })
  }
  useEffect(() => {
    if (!justRead) return
    skillsRef.current?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' })
    setJustRead(false)    // eslint-disable-line react-hooks/set-state-in-effect
  }, [justRead])
  const loadingJob = editing && !editJob && !error
  const byLevel = useMemo(() => Object.fromEntries(BOXES.map(b => [b.level, skills.filter(s => s.level === b.level)])), [skills])

  return (
    <div className="flex flex-col h-[calc(100dvh-var(--bar-h))]">
      <PageHeader>
        <div className="pb-5 flex flex-wrap items-center gap-x-6 gap-y-3">
          <div className="min-w-0 flex-1 basis-96">
          <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">{editing ? 'My Jobs' : 'Post a Job'}</p>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{editing ? `Edit ${editJob?.title || 'job'}` : readerDown ? 'Add the skills students are matched on' : read ? 'Check the skills SkillMap read from your ad' : 'Write your job ad'}</h1>
          <p className="text-sm text-slate-500 mt-1">{editing
            // 21 Oct: once people applied, the job can ask for less, not more (references.md "Changing a job's
            // requirements after people applied")
            ? (editJob ? `${editJob.applicants ? `${editJob.applicants} applicant${editJob.applicants === 1 ? '' : 's'}: you can fix the ad or ask for less; to ask for more, post a new job` : 'Changes show in Job Matches when you save'} · posted date stays the same` : '')
            : readerDown
              ? 'Enter the skills your ad asks for below, then publish.'
              : read
              ? 'Students are matched on these. Remove anything wrong, add anything missing, then publish.'
              : 'SkillMap reads the skills from your ad, and you check them before the job goes live.'}</p>
          </div>
          {/* 20 Nov (her approved mock): where you are in posting */}
          {!editing && (
            <ol className="post-steps" aria-label={`Step ${read ? 2 : 1} of 2`}>
              <li className={read ? 'done' : 'now'}><b aria-hidden="true">{read ? '✓' : 1}</b>Write the ad</li>
              <li aria-hidden="true" className="bar" />
              <li className={read ? 'now' : ''}><b aria-hidden="true">2</b>Check the skills</li>
            </ol>
          )}
        </div>
      </PageHeader>

      {/* 13 Oct (her review: two columns felt crowded): ONE form, top to bottom. The ad first; "Read the skills" adds
          the skills under it in the same form, then Cancel / Publish at the end. Before reading, the description box
          takes the height left so the form shows without scrolling (12 Oct); after reading, the page scrolls. */}
      <div className="flex-1 min-h-0 px-4 sm:px-8 pt-3.5 pb-4 flex flex-col">
        {/* 15 Oct (her review: loading for all): editing a job, the saved ad is fetched first; grey bars in the form's
            shape until it arrives, instead of empty boxes that fill in a moment later */}
        {loadingJob && (
          <section className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5">
            <LoadingLabel>Loading the job…</LoadingLabel>
            <FieldSkeleton n={3} />
            <div aria-hidden="true" className="space-y-2"><Bar className="h-3 w-24" /><Bar className="h-48 w-full rounded-lg" /></div>
          </section>
        )}
        <section className={`post-card emp-tile flex-1 bg-white border border-slate-200 rounded-2xl p-6 flex flex-col gap-4 min-h-0 overflow-y-auto ${loadingJob ? 'hidden' : ''}`}>
          {/* 20 Nov (her approved mock): before the skills are read, the short fields sit left and the description fills
              the right, so the form fits one screen with nothing empty */}
          <div className={read ? 'flex flex-col gap-4' : 'post-grid'}>
          <div className="flex flex-col gap-4">
          <div>
            <label htmlFor="pj-title" className={label}>Job title</label>
            <input id="pj-title" value={ad.title} onChange={set('title')} maxLength={120} placeholder="e.g. Junior Backend Developer"
              disabled={editing} className={`${field} ${editing ? lockedCls : ''}`} {...noteProps('pj-title-note', note('pj-title'))} />
            <FieldNote id="pj-title-note" text={note('pj-title')} />
          </div>
          <div className="flex flex-wrap gap-3">
            <div className="flex-1 basis-48">
              <label htmlFor="pj-location" className={label}>Location</label>
              <input id="pj-location" value={ad.location} onChange={set('location')} maxLength={120} placeholder="e.g. Kuala Lumpur"
                disabled={editing} className={`${field} ${editing ? lockedCls : ''}`} {...noteProps('pj-location-note', note('pj-location'))} />
              <FieldNote id="pj-location-note" text={note('pj-location')} />
            </div>
            <div className="flex-1 basis-48">
              <label htmlFor="pj-salary" className={label}>Salary <span className="font-normal text-slate-500">(optional)</span></label>
              <input id="pj-salary" value={ad.salary} ref={salaryRef} onChange={setSalary} maxLength={60} placeholder="e.g. RM 3,500 - 4,500" className={field} {...noteProps('pj-salary-note', note('pj-salary'))} />
              <FieldNote id="pj-salary-note" text={note('pj-salary')} />
            </div>
          </div>
          <div>
            <label htmlFor="pj-category" className={label}>Job category</label>
            <select id="pj-category" value={ad.category} onChange={set('category')} disabled={editing} className={`${field} ${editing ? lockedCls : ''}`} {...noteProps('pj-category-note', note('pj-category'))}>
              <option value="">Choose a category</option>
              {[...new Set([...categories, ...(ad.category ? [ad.category] : [])])].map(c => <option key={c} value={c}>{c}</option>)}
            </select>
            <FieldNote id="pj-category-note" text={note('pj-category')} />
            {editing && <p className="text-xs text-slate-500 mt-1.5">Title, location and category cannot change once a job is posted. To change them, close this job and post a new one.</p>}
          </div>
          {!editing && (
            <div>
              <p className={label} id="pj-decide">Decide by</p>
              <div role="radiogroup" aria-labelledby="pj-decide" className="flex flex-wrap gap-2">
                {[[14, '14 days'], [21, '21 days'], [30, '30 days'], [45, '45 days']].map(([d, text]) => (
                  <button key={d} type="button" role="radio" aria-checked={decideDays === d} onClick={() => setDecideDays(d)}
                    className={`text-sm font-medium rounded-full px-3.5 py-1.5 border ${decideDays === d
                      ? 'bg-blue-600 border-blue-600 text-white' : 'bg-white border-slate-300 text-slate-700 hover:border-blue-300'}`}>{text}</button>
                ))}
              </div>
              <p className="text-xs text-slate-500 mt-1.5">Students see this date before applying. New applications pause when it passes. Existing applications stay pending until you decide, and missed promises remain in your reply record.</p>
            </div>
          )}
          {!read && (
            <details className="post-tips" open={tipsOpen} onToggle={toggleTips}>
              <summary>
                <span className="post-tips-title">Tips for finding the right graduates</span>
                <span className="post-tips-toggle" aria-hidden="true">
                  <span className="post-tips-hide">Hide</span><span className="post-tips-show">Show</span>
                  <svg className="post-tips-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m6 9 6 6 6-6" /></svg>
                </span>
              </summary>
              <ul>
                <li>Name each skill you need, e.g. "SQL", "REST APIs". SkillMap uses these to find graduates who have them.</li>
                <li>Say which skills are a must and which are nice to have.</li>
                <li>Skills you will teach on the job, e.g. "you will learn Docker", are not held against anyone.</li>
                <li>Describe two or three day-to-day tasks so graduates know what the role involves.</li>
                <li>Say whether coursework, personal projects or internships count as relevant experience.</li>
              </ul>
            </details>
          )}
          </div>
          <div className={read ? '' : 'flex-1 min-h-0 flex flex-col'}>
            <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5">
              <label htmlFor="pj-description" className={label}>Description</label>
              <p className={`text-xs tabular-nums shrink-0 ${tooLong ? 'text-rose-700 font-medium' : 'text-slate-500'}`}>{ad.description.length.toLocaleString()} / {MAX_DESCRIPTION.toLocaleString()}</p>
            </div>
             <textarea id="pj-description" aria-describedby={`pj-read-help${note('pj-description') ? ' pj-description-note' : ''}`} aria-invalid={!!note('pj-description') || undefined} rows={read ? 10 : undefined} value={ad.description} onChange={set('description')}
              placeholder="What the graduate will do, and the skills you ask for, prefer, or will teach"
              className={`${field} leading-relaxed ${read ? 'resize-y' : 'flex-1 min-h-40 resize-none'}`} />
            <FieldNote id="pj-description-note" text={note('pj-description')} />
          </div>
          </div>

          {!read && (
            <div className="post-form-actions shrink-0 pt-3 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3">
              <Link to="/employer/jobs" className="pj-cancel text-sm text-slate-600 hover:underline">Cancel</Link>
              <div className="post-read-action flex flex-wrap items-center justify-end gap-3 ml-auto min-w-0">
              {/* 25 Nov: a reading error (incl. the AI usage limit) shows here, beside the button, instead of below the
                  card where a short laptop screen cut it off */}
              {/* 4 Dec (her review): the same pink box as the profile pop-ups (FormError), so every form-wide error looks alike */}
              {error ? <ErrorNotice id="pj-read-help" className="post-read-help pj-read-error">{error}</ErrorNotice> : (
              <p id="pj-read-help" className="post-read-help text-xs text-muted">
                {cantRead ? 'SkillMap reads the skills from your ad for you to check.' : 'Your ad is ready for the skills check.'}
              </p>)}
              <button type="button" onClick={tryRead} disabled={reading}
                className="head-cta disabled:opacity-40 disabled:cursor-not-allowed">
                {reading ? <Busy>Reading the skills…</Busy> : 'Read the skills'}
              </button>
              </div>
            </div>
          )}

          {read && (
            <div ref={skillsRef} className="pt-5 border-t border-slate-200 flex flex-col gap-5 scroll-mt-4">
              <div className="flex flex-wrap items-baseline justify-between gap-3">
                <h2 className="text-[15px] font-semibold text-slate-900">Skills students are matched on</h2>
                <button type="button" onClick={tryRead} disabled={reading}
                  className="ml-auto inline-flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-semibold text-blue-700 hover:bg-blue-50 focus-visible:outline-2 focus-visible:outline-blue-600 disabled:opacity-45 disabled:cursor-not-allowed">
                  {reading ? <Busy>Reading the skills…</Busy> : <>
                    <svg aria-hidden="true" className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M20 7v5h-5M4 17v-5h5" /><path d="M6.1 7a7 7 0 0 1 11.6-1L20 9M4 15l2.3 3A7 7 0 0 0 17.9 17" /></svg>
                    Read the skills again
                  </>}
                </button>
              </div>
              {readerDown && !reading && (
                <WarnNotice alert>
                  SkillMap could not read the skills just now. Add them yourself below, or read the skills again in a
                  few minutes.
                </WarnNotice>
              )}
              {stale && (
                <WarnNotice>
                  Your ad changed: read the skills again so they match it. Skills you added stay.
                </WarnNotice>
              )}
              {BOXES.map(b => <ChipBox key={b.level} box={b} skills={byLevel[b.level]} onRemove={remove} onAdd={add(b.level)} />)}
              <OtherRequirements key={editJob ? `edit-${editJob.id}` : 'new'} reqs={reqs} setReqs={setReqs} qualOther={qualOther} setQualOther={setQualOther} langOther={langOther} setLangOther={setLangOther} langText={otherLanguageText} setLangText={setOtherLanguageText} note={note} />
              {error && (asksMore ? (
                <Notice tone="warn" icon><div role="alert">
                  <p>{error}</p>
                  <button type="button" onClick={() => navigate('/employer/post', { state: { copy: { ad, skills, soft, reqs } } })}
                    className="mt-2 font-medium text-blue-700 hover:underline">Post a new job with these changes →</button>
                </div></Notice>
              ) : <ErrorNotice>{error}</ErrorNotice>)}
              {/* 30 Nov (her review): the same row as step 1: Cancel left, the hint between, the main button right; on a phone
                  the hint goes above and Cancel sits beside the button */}
              <div className="pj-pub-actions pt-4 border-t border-slate-200">
                <Link to="/employer/jobs" className="pj-cancel text-sm text-slate-600 hover:underline">Cancel</Link>
                <div className="contents">
                  {/* the skill boxes have no single input, so this one note stays beside the button */}
                  {!stale && required === 0 && (
                    <span className="pj-pub-hint text-xs text-amber-800">Add at least one required skill.</span>
                  )}
                  <button type="button" onClick={tryPublish} disabled={publishing || !read || stale || required === 0}
                    className="pj-pub-btn head-cta disabled:opacity-40 disabled:pointer-events-none">
                    {editing ? (publishing ? <Busy>Saving…</Busy> : 'Save changes') : publishing ? <Busy>Publishing…</Busy> : 'Publish job'}
                  </button>
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
