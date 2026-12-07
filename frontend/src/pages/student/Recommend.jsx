import { Fragment, useState, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../context/useAuth'
import api from '../../api'
import { cached, peek } from '../../pageCache'
import LevelTag from '../../components/LevelTag'
import PageHeader from '../../components/PageHeader'
import { Bar, LoadingLabel } from '../../components/Skeleton'
import { skillName } from '../../skillName'
import { Busy } from '../../components/Spinner'
import { FIT_BANDS, FIT_FILTERS, filterOf } from '../../fitBands'

const LOADING_STEPS = [
  'Building your skill profile...',
  'Analysing your strengths...',
  'Comparing against job market...',
  'Ranking best matches...',
  'Almost done...',
]

// Location filter (3 Oct): country, then state (references.md "Location filter layout"). Locations are stored as
// "City, State" or just the country, so a Malaysian job without a city belongs to "All Malaysia" only.
// Filter values: 'all', a country ('MY'), or country:state ('MY:Selangor').
const COUNTRY_NAMES = { MY: 'Malaysia', SG: 'Singapore' }
const countryOf = (place) => (place.country || 'MY').toUpperCase()
const stateOf = (place) => {
  const last = (place.location || '').split(',').pop().trim().replace(/^Federal Territory of /, '')
  return Object.values(COUNTRY_NAMES).includes(last) ? '' : last
}
const inLocation = (job, loc) => loc === 'all'
  || (loc.includes(':') ? `${countryOf(job)}:${stateOf(job)}` === loc : countryOf(job) === loc)
// "Hide senior roles" (3 Oct): only jobs whose TITLE says Senior / Lead / Manager (the amber tags). No "Entry level only"
// filter: 130 of 214 titles state no level and about half of such postings are entry level (references.md), so it
// would hide most suitable jobs. Off by default; the level penalty already ranks these lower.
const SENIOR_LEVELS = ['senior', 'lead', 'manager']

const monogram = (name = '') => (w => w.length > 1 ? w.map(x => x[0]).join('') : (w[0] || '').slice(0, 2))((name.match(/[A-Za-z]+/g) || []).slice(0, 2)).toUpperCase() || '·'   // 26 Nov: one word -> 2 letters (EX)

function NoSkillsState() {
  const navigate = useNavigate()
  return (
    // 25 Nov (axe on a new student's page: no h1): the same header as the full page, the message under it
    <div className="flex h-[calc(100dvh-var(--bar-h))] flex-col">
      <PageHeader>
        <div className="pb-4">
          <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">Job Matches</p>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Jobs that fit your skills</h1>
        </div>
      </PageHeader>
    <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-5 px-4 sm:px-8 text-center">
      <div className="w-12 h-12 rounded-tile bg-accent-soft flex items-center justify-center">
        <svg className="w-6 h-6 text-accent" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
        </svg>
      </div>
      <div>
        <h2 className="text-base font-semibold text-ink mb-1">Your skill profile is empty</h2>
        <p className="text-sm text-muted max-w-sm">
          Add your module grades, projects, or certifications on your Profile page — we'll match you with jobs that fit your skills.
        </p>
      </div>
      <button onClick={() => navigate('/profile')}
        className="bg-accent text-white px-5 py-2.5 rounded-control text-sm font-medium hover:bg-accent transition flex items-center gap-2">
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
        </svg>
        Go to My Profile
      </button>
    </div>
    </div>
  )
}

const BASIS_WORD = { required: 'required', unspecified: 'listed', preferred: 'preferred' }
const BASIS_TIP = {
  required: 'Required skills in the ad that you already have',
  unspecified: 'The ad marks no skill as required: skills it lists that you already have',
  preferred: 'The ad only lists preferred skills: preferred skills you already have',
}

// "12 days ago" on each card (F8, 5 Oct): most postings close within about a month, so the age helps decide
const daysAgo = (days) => {
  if (days == null || days < 0) return ''
  if (days === 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 14) return `${days} days ago`
  return `${Math.floor(days / 7)} weeks ago`
}

// Where the student was (sort, how many shown, scroll) when opening a job, to put them back there (6 Oct).
// The results themselves are kept by pageCache.js.
const VIEW = 'jobMatchesView'
const readView = () => {
  try { return JSON.parse(sessionStorage.getItem(VIEW)) || {} } catch { return {} }
}

const searchBody = (role, category) => ({
  top_n: 0,  // 0 = all
  role_filter: role,
  category: category === 'all' ? '' : category,   // chip and typed search both apply
})

// 20 Oct (her pick P1+P2): the tag on a job already applied for. Green while it's going; grey once it has ended.
const ENDED = ['rejected', 'not_selected', 'withdrew']
function AppliedPill({ m }) {
  const ended = ENDED.includes(m.status)
  const text = `✓ Applied${m.site ? ` on ${m.site}` : ''}${m.status !== 'applied' ? ` · ${m.status_label}` : ''}`
  return <span className={`shrink-0 text-small font-medium border rounded-full px-2 py-0.5 ${ended
    ? 'text-ink-soft bg-well border-line' : 'text-green-800 bg-green-50 border-green-200'}`}>{text}</span>
}

export default function Recommend() {
  const navigate = useNavigate()
  const { user } = useAuth()

  const [skillCount, setSkillCount] = useState(() => peek('/profile/skills')?.total ?? null) // null = loading, 0 = empty profile, -1 = failed
  const [results, setResults] = useState(null)
  const [shownQuery, setShownQuery] = useState('')   // the search the shown results are for
  const [sortBy, setSortBy] = useState('fit')   // 'fit' | 'skills'
  const [filtersOpen, setFiltersOpen] = useState(false)   // 25 Nov: phones fold the four filters behind one button
  const [loading, setLoading] = useState(false)
  const [loadingStep, setLoadingStep] = useState(0)
  const [loadingProgress, setLoadingProgress] = useState(0)
  const [error, setError] = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [subcategories, setSubcategories] = useState([])
  const [activeCategory, setActiveCategory] = useState('all')
  const [locations, setLocations] = useState([])     // every (country, location) of current openings
  const [params, setParams] = useSearchParams()
  // "How well you fit" (17 Nov, her idea): the same bands as the Dashboard chart (fitBands.js); ?fit= picks one
  const fromLink = !!filterOf(params.get('fit'))
  const [fit, setFit] = useState(fromLink ? params.get('fit') : 'all')
  // Arriving from a Dashboard bar (?fit=): the same jobs the bar counted, so no location or "hide senior" from before
  const [location, setLocation] = useState(fromLink ? 'all' : sessionStorage.getItem('lastLocation') || 'all')
  const [hideSenior, setHideSenior] = useState(fromLink ? false : sessionStorage.getItem('lastHideSenior') === '1')
  const [visibleCount, setVisibleCount] = useState(10)
  const latestSearch = useRef(0)   // only the newest search may update the page
  const restoreScroll = useRef(null)   // scroll position to go back to once cached results are shown
  const listRef = useRef(null)         // the results list scrolls, not the window

  const doSearch = async (role, category) => {
    const searchId = ++latestSearch.current
    const searchRole = role !== undefined ? role : roleFilter
    const searchCategory = category !== undefined ? category : activeCategory
    const body = searchBody(searchRole, searchCategory)
    const show = (data) => {
      setResults(data)
      setShownQuery(searchRole.trim())
      sessionStorage.setItem('lastRoleFilter', searchRole)
      sessionStorage.setItem('lastActiveCategory', searchCategory)
      setLoading(false)
    }
    setError('')
    setVisibleCount(10)
    const saved = peek('/recommend/', body)
    if (saved) {          // asked for in the last few minutes and nothing changed since: no loading screen
      show(saved)
      return
    }
    setLoading(true)
    setResults(null)
    setLoadingStep(0)
    setLoadingProgress(0)

    const stepInterval = setInterval(() => {
      setLoadingStep(prev => Math.min(prev + 1, LOADING_STEPS.length - 1))
      setLoadingProgress(prev => Math.min(prev + 20, 90))
    }, 800)

    try {
      const data = await cached('/recommend/', body)
      clearInterval(stepInterval)
      if (searchId !== latestSearch.current) return   // a newer search has started, ignore this one
      setLoadingProgress(100)
      setTimeout(() => {
        if (searchId !== latestSearch.current) return
        show(data)
      }, 300)
    } catch (err) {
      clearInterval(stepInterval)
      if (searchId !== latestSearch.current) return
      setError(err.response?.data?.detail || 'Failed to get recommendations')
      setLoading(false)
    }
  }

  useEffect(() => {
    // Check total skills across ALL sources (modules + projects + certs)
    cached('/profile/skills').then(data => {
      const count = data.total ?? 0
      setSkillCount(count)
      if (count === 0) return

      cached('/jobs/subcategories').then(setSubcategories).catch(() => {})
      cached('/jobs/locations').then(setLocations).catch(() => {})

      // Keep the last search. Its results come from pageCache (dropped after any profile change, so they never
      // show different numbers from Job Detail: the 30 Sep problem)
      sessionStorage.removeItem('lastRecommendResults')   // left by older versions
      sessionStorage.removeItem('jobMatchesCache')        // left by 19a84cb
      // The category picked earlier in this visit; else the career goal (9 Oct: Job Matches opens on it, and the
      // category filter can still be cleared or changed); else all jobs
      const savedCategory = sessionStorage.getItem('lastActiveCategory') || user?.target_category || 'all'
      // Before 3 Oct a chip also wrote its name into the search box; don't restore that as typed text
      const savedRole = (sessionStorage.getItem('lastRoleFilter') || '') === savedCategory ? ''
        : sessionStorage.getItem('lastRoleFilter') || ''
      setRoleFilter(savedRole)
      setActiveCategory(savedCategory)
      // Back from a job: the same results, at the same place
      const view = readView()
      const resume = view.role === savedRole && view.category === savedCategory && peek('/recommend/', searchBody(savedRole, savedCategory))
      doSearch(savedRole, savedCategory)
      if (resume) {
        setSortBy(view.sortBy || 'fit')
        setVisibleCount(view.visible || 10)
        restoreScroll.current = view.scrollY || 0
      }
    }).catch(() => {
      // Not "empty profile": the request failed (e.g. server down). Show the error instead.
      setError('Could not load your skill profile. Please refresh the page, or try again later.')
      setSkillCount(-1)
    })
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // 12 Oct: jobs already applied for (with where they stand) and invitations, for a tag on the card, so a job the
  // student has dealt with doesn't look new (fetched fresh: a status can change at any time)
  const [mine, setMine] = useState({})
  useEffect(() => { api.get('/applications/refs').then(res => setMine(res.data)).catch(() => {}) }, [])

  useEffect(() => {
    if (results && restoreScroll.current !== null) {
      const y = restoreScroll.current
      restoreScroll.current = null
      // 3 Dec: on a phone the page scrolls, not the list (index.css), so the window's position is put back instead
      requestAnimationFrame(() => {
        const el = listRef.current
        if (el && el.scrollHeight > el.clientHeight + 1) el.scrollTop = y
        else window.scrollTo(0, y)
      })
    }
  }, [results])

  // Remember where the student was (sort, how many shown, scroll) before opening a job
  const openJob = (jobId) => {
    try {
      sessionStorage.setItem(VIEW, JSON.stringify({ role: sessionStorage.getItem('lastRoleFilter') || '', category: activeCategory, sortBy,
                                                    visible: visibleCount, scrollY: listRef.current?.scrollTop || window.scrollY || 0 }))
    } catch { /* storage blocked: start at the top */ }
    navigate(`/jobs/${encodeURIComponent(jobId)}`, { state: { from: 'Job Matches' } })
  }

  // First load (checking the profile): the page's own header and a few job cards in grey bars (9 Oct)
  if (skillCount === null) return (
    <div className="flex h-[calc(100dvh-var(--bar-h))] flex-col" aria-busy="true">
      <LoadingLabel>Loading your job matches…</LoadingLabel>
      <PageHeader>
        <div className="pb-4">
          <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">Job Matches</p>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Jobs that fit your skills</h1>
          <Bar className="mt-2 h-3.5 w-72" />
          <Bar className="mt-4 h-11 w-full rounded-control" />
          <div className="mt-3 flex gap-2">{['w-28', 'w-36', 'w-36'].map((w, i) => <Bar key={i} className={`h-9 ${w} rounded-pill`} />)}</div>
        </div>
      </PageHeader>
      <div className="flex-1 overflow-hidden px-4 pb-4 pt-3 sm:px-8"><JobCardsSkeleton /></div>
    </div>
  )

  if (skillCount === 0) return <NoSkillsState />

  // Typed search, category chip and location combine (Baymard: different filter types use AND)
  const handleCategoryClick = (cat) => {
    setActiveCategory(cat)
    doSearch(roleFilter, cat)
  }

  const handleFindJobs = () => doSearch(roleFilter, activeCategory)

  const handleLocation = (loc) => {
    setLocation(loc)
    setVisibleCount(10)
    sessionStorage.setItem('lastLocation', loc)
  }

  const handleHideSenior = (on) => {
    setHideSenior(on)
    setVisibleCount(10)
    sessionStorage.setItem('lastHideSenior', on ? '1' : '0')
  }

  const handleFit = (value) => {
    setFit(value)
    setVisibleCount(10)
    const next = new URLSearchParams(params)
    if (value === 'all') next.delete('fit'); else next.set('fit', value)
    setParams(next, { replace: true })
  }

  const clearFilters = () => {
    handleFit('all')
    handleLocation('all')
    handleHideSenior(false)
    setActiveCategory('all')
    doSearch(roleFilter, 'all')
  }

  const allJobs = results?.recommendations || []
  const levelJobs = hideSenior ? allJobs.filter(j => !SENIOR_LEVELS.includes((j.level || '').toLowerCase())) : allJobs
  const coverageOf = (job) => job.skills_total ? job.skills_matched / job.skills_total : (job.match_percent || 0) / 100
  const inPlace = levelJobs.filter(job => inLocation(job, location))
  const fitCount = (k) => inPlace.filter(job => filterOf(k).test(coverageOf(job))).length
  const placeJobs = fit === 'all' ? inPlace : inPlace.filter(job => filterOf(fit).test(coverageOf(job)))

  const countIn = (loc) => levelJobs.filter(job => inLocation(job, loc)).length
  const statesBy = {}
  for (const place of locations) {
    const c = countryOf(place), st = stateOf(place)
    statesBy[c] = statesBy[c] || new Set()
    if (st) statesBy[c].add(st)
  }
  const countries = Object.keys(statesBy).sort((a, b) => (a === 'MY' ? -1 : b === 'MY' ? 1 : a.localeCompare(b)))
  // A typed search puts jobs matching it (title, company or location; search_match 3..0 from the backend) first;
  // the chosen sort only orders jobs within each group. Without a typed search every value is 0: nothing changes.
  const titleOf = (job) => job.search_match ?? 0
  // 7 Dec (exploratory testing X15, her pick): a job whose application has ended (Not selected, withdrawn) can't be
  // applied for again, so it goes below the others in either sort, keeping its grey tag; one still in progress keeps
  // its place. A typed search still comes first, so a student looking for that job finds it.
  const endedOf = (job) => (mine[job.job_id]?.applied && ENDED.includes(mine[job.job_id]?.status) ? 1 : 0)
  const sortedJobs = sortBy === 'skills'
    // by how sure the coverage is (Wilson lower bound from the backend), so 1 of 1 doesn't beat 9 of 10 (5 Oct)
    ? [...placeJobs].sort((a, b) => titleOf(b) - titleOf(a) || endedOf(a) - endedOf(b)
        || (b.coverage_confidence ?? 0) - (a.coverage_confidence ?? 0) || coverageOf(b) - coverageOf(a)
        || b.match_score - a.match_score)
    : [...placeJobs].sort((a, b) => titleOf(b) - titleOf(a) || endedOf(a) - endedOf(b))
  const visibleJobs = sortedJobs.slice(0, visibleCount)
  const hasMore = results && visibleCount < sortedJobs.length

  const filtersOn = location !== 'all' || activeCategory !== 'all' || hideSenior || fit !== 'all'
  const matchCount = placeJobs.filter(job => titleOf(job) > 0).length
  const locationOptions = (
    <>
      <option value="all">All locations</option>
      {countries.map(c => (
        <optgroup key={c} label={COUNTRY_NAMES[c] || c}>
          <option value={c} disabled={countIn(c) === 0}>All {COUNTRY_NAMES[c] || c} ({countIn(c)})</option>
          {[...statesBy[c]].sort().map(st => (
            <option key={st} value={`${c}:${st}`} disabled={countIn(`${c}:${st}`) === 0}>{st} ({countIn(`${c}:${st}`)})</option>
          ))}
        </optgroup>
      ))}
    </>
  )
  // The button shows the choice without a count ("Selangor", not "Selangor (45)"): a number on a filter button can
  // read as results, filters or places. Counts stay inside the open list, where they help to choose.
  const locationLabel = (loc) => loc.includes(':') ? loc.split(':')[1]
    : loc === 'MY' ? 'All Malaysia' : COUNTRY_NAMES[loc] || loc
  const categoryOptions = (
    <>
      <option value="all">All job categories</option>
      {subcategories.map(cat => <option key={cat} value={cat}>{cat}</option>)}
    </>
  )
  const searchInput = (pad) => (
    <div className={`flex-1 flex items-center gap-2 ${pad} pr-3 py-2.5 min-w-0`}>
      <svg className="w-4 h-4 text-muted shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
      </svg>
      <input type="text" value={roleFilter} aria-label="Search jobs"
        onChange={e => {
          setRoleFilter(e.target.value)
          // Emptied by hand: show the full list again (as the ✕ does), instead of keeping the old search's results
          if (!e.target.value.trim() && shownQuery) doSearch('', activeCategory)
        }}
        onKeyDown={e => {
          if (e.key === 'Enter') handleFindJobs()
          if (e.key === 'Escape' && roleFilter) { setRoleFilter(''); doSearch('', activeCategory) }
        }}
        placeholder="Job title, skill or company"
        className="flex-1 min-w-0 -my-2.5 py-2.5 bg-transparent text-sm focus:outline-none text-ink-soft placeholder-slate-400" />   {/* 4 Dec: the whole bar height is tappable */}
      {roleFilter && (
        <button onClick={() => { setRoleFilter(''); doSearch('', activeCategory) }} aria-label="Clear search"
          className="text-muted hover:text-ink-soft text-label">✕</button>
      )}
    </div>
  )
  const searchButton = (
    <button onClick={handleFindJobs} disabled={loading}
      className="shrink-0 bg-accent text-white px-4 sm:px-5 rounded-control text-sm font-medium hover:bg-accent transition disabled:opacity-50">
      {loading ? <Busy>Searching…</Busy> : 'Search'}
    </button>
  )
  // Sort shows plain text with the browser's list invisibly on top (same as the filter buttons), so it is only as
  // wide as its label in every browser. 7 Dec (exploratory testing X02): the default was called "Best fit", but the
  // Dashboard's "fit best" lists jobs where you have half or more of the required skills, so a 7/45 job above a 2/3
  // one looked wrong.
  // The default order mixes more than the share (see the title below), so it is now called "Recommended".
  const sortSelect = (
    <span className="relative inline-flex items-center gap-1.5 text-sm text-muted rounded focus-within:ring-2 focus-within:ring-accent/30">
      Sort by
      <span className="text-ink-soft font-medium">{sortBy === 'fit' ? 'Recommended' : 'Most skills matched'}</span>
      <svg className="w-3.5 h-3.5 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
      </svg>
      <select aria-label="Sort by" value={sortBy} onChange={e => { setSortBy(e.target.value); setVisibleCount(10) }}
        title={sortBy === 'fit'
          ? 'Mixes skills matched, how close your overall profile is to the role, and entry-level roles first'
          : 'Jobs where you already have the most of the skills they ask for'}
        className="absolute inset-0 w-full opacity-0 cursor-pointer">
        <option value="fit">Recommended</option>
        <option value="skills">Most skills matched</option>
      </select>
    </span>
  )

  const nOn = [location !== 'all', activeCategory !== 'all', fit !== 'all', hideSenior].filter(Boolean).length
  return (
    <div className="mx-auto flex h-[calc(100dvh-var(--bar-h))] w-full max-w-310 flex-col">
      {/* 25 Nov (her review: "make it same as other pages"): the shared glass header (icon tile, blue label, title,
          one line), with the search and the filters inside it */}
      <PageHeader>
        <div>
          <div className="mb-3 flex items-start justify-between gap-4 max-sm:items-center">
            <div className="min-w-0">
              <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">Job Matches</p>
              <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Jobs that fit your skills</h1>
              <p className="text-sm text-slate-500 mt-1">
                From your skill profile
                {results && <span> · {results.total_jobs_compared} openings compared</span>}
              </p>
            </div>
            {/* A visible button: matches come from the profile, so updating it is the main way to change them */}
            {/* 3 Dec (mobile audit): on a phone a round icon button, so the title keeps one line */}
            <button onClick={() => navigate('/profile')} aria-label="Update profile" title="Update profile"
              className="acad-btn edit rec-upd shrink-0 rounded-full! active:scale-95">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M15.232 5.232l3.536 3.536M9 13l6.232-6.232a2.5 2.5 0 113.536 3.536L12.536 16.536 8 18l1.464-4.536z" />
              </svg>
              <span className="rec-upd-t">Update profile</span>
            </button>
          </div>

          <div className="flex gap-2 mb-3">
            <div className="flex min-w-0 flex-1 items-center rounded-control border border-line-strong bg-card transition focus-within:border-accent focus-within:ring-[3px] focus-within:ring-accent/15">
              {searchInput('pl-3.5')}
            </div>
            {searchButton}
          </div>
          {/* Filters (3 Oct): one row of identical buttons, sort on the right (Indeed-style top bar, references.md
              "How job sites lay out search + filters"). A button shows its value when set and clears with ✕. */}
          {/* 25 Nov (her phone mock): on phones one "Filters" button (with how many are on) opens the four filters;
              Sort stays in view. Tablet and laptop keep the whole row */}
          <div className="flex flex-wrap items-center gap-2 pb-4">
            <button type="button" onClick={() => setFiltersOpen(o => !o)} aria-expanded={filtersOpen} aria-controls="rec-filters"
              className={`${PILL} sm:hidden px-3.5 py-1.5 inline-flex items-center gap-1.5 ${nOn ? PILL_ON : PILL_OFF}`}>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path strokeLinecap="round" strokeWidth={2} d="M4 6h16M7 12h10M10 18h4" /></svg>
              Filters{nOn > 0 && ` · ${nOn}`}
            </button>
            <div id="rec-filters" className={`${filtersOpen ? 'flex' : 'hidden'} sm:contents order-last w-full flex-wrap items-center gap-2`}>
            <FilterButton label="Location" display={locationLabel(location)} active={location !== 'all'}
              value={location} onChange={handleLocation} onClear={() => handleLocation('all')}>{locationOptions}</FilterButton>
            <FilterButton label="Job category" display={activeCategory} active={activeCategory !== 'all'}
              value={activeCategory} onChange={handleCategoryClick} onClear={() => handleCategoryClick('all')}>{categoryOptions}</FilterButton>
            <FilterButton label="How well you fit" display={filterOf(fit)?.label} active={fit !== 'all'}
              value={fit} onChange={handleFit} onClear={() => handleFit('all')}>
              <option value="all">Any fit</option>
              {FIT_FILTERS.map(f => <option key={f.key} value={f.key} disabled={!fitCount(f.key)}>{f.label} of the skills ({fitCount(f.key)})</option>)}
            </FilterButton>
            <button type="button" aria-pressed={hideSenior} onClick={() => handleHideSenior(!hideSenior)}
              title="Hides jobs whose title says Senior, Lead or Manager"
              className={`${PILL} px-3.5 py-1.5 ${hideSenior ? PILL_ON : PILL_OFF}`}>
              Hide senior roles{hideSenior && <span aria-hidden="true" className="ml-2">✕</span>}
            </button>
            </div>
            <div className="ml-auto">{sortSelect}</div>
          </div>
        </div>
      </PageHeader>

      <div ref={listRef} className="scroll-y min-h-0 flex-1 px-4 pt-3 pb-4 sm:px-8">
        {loading && (
          <>
          <div className="flex flex-col items-center justify-center pt-6 pb-5 gap-4">
            <div className="w-full max-w-xs">
              <div className="flex justify-between text-label mb-2">
                <span className="text-muted">{LOADING_STEPS[loadingStep]}</span>
                <span className="text-accent font-medium tabular-nums">{loadingProgress}%</span>
              </div>
              <div className="w-full bg-well rounded-full h-1">
                <div className="bg-accent h-1 rounded-full transition-all duration-500" style={{ width: `${loadingProgress}%` }} />
              </div>
            </div>
          </div>
          {/* A search can take over 10 s, so the step text and % stay (NN/g: progress bar beyond ~10 s); the cards
              below show where the results will appear */}
          <JobCardsSkeleton />
          </>
        )}

        {error && !loading && (
          <div className="bg-missing-soft text-missing-strong text-sm px-4 py-3 rounded-control border border-missing/25 mb-4">{error}</div>
        )}

        {results && !loading && (
          <div className="space-y-2">
            {/* Count line (3 Oct): a search only ranks (others stay below the divider), so with a search it counts the
                jobs that match it, not the whole list; with nothing typed or set the header already gives the total */}
            {allJobs.length > 0 && (shownQuery || filtersOn) && (
              <div className="pb-1 text-sm">
                <p className="text-muted">
                  {shownQuery && matchCount === 0 && filtersOn
                    ? `No openings match “${shownQuery}” with these filters. Showing the ${placeJobs.length} ${placeJobs.length === 1 ? 'opening' : 'openings'} in these filters instead.`
                    : shownQuery && matchCount === 0
                    ? `No openings match “${shownQuery}”. Showing others that fit your profile.`
                    : shownQuery
                    ? `${matchCount} ${matchCount === 1 ? 'opening matches' : 'openings match'} “${shownQuery}”`
                    : `${placeJobs.length} ${placeJobs.length === 1 ? 'opening' : 'openings'}`}
                  {filtersOn && (
                    <button onClick={clearFilters} className="ml-3 text-accent hover:underline">Clear filters</button>
                  )}
                </p>
              </div>
            )}
            {placeJobs.length === 0 ? (
              <div className="rounded-[20px] bg-card p-10 text-center shadow-card">
                <p className="text-muted text-sm">No current openings match this search. Try a broader search, another category or location.</p>
              </div>
            ) : (
              <>
                {visibleJobs.map((job, idx) => (
                  <Fragment key={job.job_id}>
                  {idx > 0 && titleOf(job) === 0 && titleOf(visibleJobs[idx - 1]) > 0 && (
                    <p className="text-label text-muted pt-3 pb-1 px-1">Other openings that fit your profile</p>
                  )}
                  <div onClick={() => openJob(job.job_id)} style={{ '--k': Math.min(idx, 10) }}
                    onPointerMove={e => { const r = e.currentTarget.getBoundingClientRect(); e.currentTarget.style.setProperty('--mx', `${e.clientX - r.left}px`); e.currentTarget.style.setProperty('--my', `${e.clientY - r.top}px`) }}
                    className="jm-card group relative flex cursor-pointer rounded-[20px] border border-transparent bg-card">
                    <div className="flex min-w-0 flex-1 flex-wrap items-start gap-3 px-3.5 py-3 sm:flex-nowrap">
                      {/* 25 Nov (her phone mock): phones show title + fit, company · place · pay, one line of skills */}
                      <span aria-hidden="true" className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-accent-soft font-display text-label font-bold text-accent-strong max-sm:hidden">
                        {monogram(job.company)}
                      </span>
                      <div className="min-w-0 flex-1 max-sm:basis-full">
                        <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1 sm:flex-nowrap">
                          <a href={`/jobs/${encodeURIComponent(job.job_id)}`}
                            onClick={e => { e.stopPropagation(); if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return; e.preventDefault(); openJob(job.job_id) }}
                            className="min-w-0 rounded font-display text-lead font-bold leading-snug text-ink sm:truncate transition group-hover:text-accent focus:outline-none focus-visible:ring-2 focus-visible:ring-accent/40">{job.job_title}</a>
                          {mine[job.job_id]?.applied ? <AppliedPill m={mine[job.job_id]} />
                            : job.source === 'employer' ? <span className="shrink-0 rounded-pill border border-accent/30 bg-accent-soft px-2 py-0.5 text-label font-medium text-accent max-sm:hidden">On SkillMap</span>
                            : job.source === 'live' ? <span className="shrink-0 rounded-pill border border-line bg-band px-2 py-0.5 text-label font-medium text-muted max-sm:hidden">{job.publisher || 'employer site'} ↗</span>
                            : null}
                          {mine[job.job_id]?.invited && <span className="shrink-0 rounded-pill border border-c3/40 bg-c3/15 px-2 py-0.5 text-label font-medium text-ink-soft">Invited</span>}
                          {job.skills_total > 0 && <span className="sm:hidden ml-auto shrink-0 rounded-pill bg-have-soft px-2 py-0.5 font-mono text-label font-medium tabular text-have-strong">{job.skills_matched}/{job.skills_total}<span className="sr-only"> {BASIS_WORD[job.coverage_basis] || 'required'} skills</span></span>}
                        </div>
                        <p className="m-0 mt-0.5 truncate text-[13px] leading-4.5 text-muted">
                          {job.company} · {job.location}{daysAgo(job.posted_days_ago) && <span className="max-sm:hidden"> · {daysAgo(job.posted_days_ago)}</span>}
                          {job.salary && job.salary !== 'nan' && <span className="sm:hidden"> · {job.salary}</span>}
                        </p>
                        <div className="mt-2 flex flex-wrap items-center gap-1.5">
                          <LevelTag level={job.level} />
                          <span className="rounded-chip bg-well px-2 py-0.5 text-small font-medium text-ink-soft max-sm:hidden">{job.subcategory}</span>
                          {job.salary && job.salary !== 'nan' && (
                            <span className="rounded-chip bg-well px-2 py-0.5 text-small font-medium text-ink-soft max-sm:hidden">{job.salary}</span>
                          )}
                          {job.top_job_skills?.slice(0, 3).map(skill => (
                            <span key={skill} className={skill === job.search_skill
                              ? 'rounded-chip border border-accent/30 bg-accent-soft px-2 py-0.5 text-small font-medium text-accent'
                              : 'rounded-chip border border-line px-2 py-0.5 text-small text-muted'}>{skillName(skill)}</span>
                          ))}
                        </div>
                      </div>
                      <div className="flex w-28 shrink-0 flex-col items-end gap-1.5 max-sm:hidden">
                        <span title={BASIS_TIP[job.coverage_basis] || BASIS_TIP.required}
                          className="rounded-pill bg-have-soft px-2 py-0.5 font-mono text-small font-medium tabular text-have-strong whitespace-nowrap">
                          {job.skills_total ? `${job.skills_matched}/${job.skills_total} ${BASIS_WORD[job.coverage_basis] || 'required'}` : `${job.match_percent}%`}
                        </span>
                        {job.skills_total ? (
                          <span aria-hidden="true" className="h-1.5 w-full overflow-hidden rounded-full bg-well max-sm:order-first max-sm:flex-1">
                            <span className={`dash-grow block h-full rounded-full ${(FIT_BANDS.find(b => b.test(coverageOf(job))) || FIT_BANDS[0]).tone}`} style={{ width: Math.round((job.skills_matched / Math.max(1, job.skills_total)) * 100) + '%' }} />
                          </span>
                        ) : null}
                      </div>
                    </div>
                  </div>
                  </Fragment>
                ))}
                {hasMore && (
                  <button onClick={() => setVisibleCount(prev => prev + 10)}
                    className="mt-2 w-full rounded-[20px] bg-card py-3 text-sm font-semibold text-accent-strong shadow-card transition hover:bg-accent-soft active:scale-[.99]">
                    Show more ({sortedJobs.length - visibleCount} remaining)
                  </button>
                )}
                {!hasMore && sortedJobs.length > 0 && (
                  <p className="text-center text-label text-muted py-3">{sortedJobs.length === 1 ? 'End of list' : `End of list · all ${sortedJobs.length} shown`}</p>
                )}
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

// The spread of fit across the openings: a five-bucket bar strip, so "most ads
// ask for 3-5 of these 10 skills" is visible without reading every card.
const Chevron = () => (
  <svg className="w-3.5 h-3.5 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none text-muted"
    fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
  </svg>
)

const PILL = 'inline-flex items-center rounded-pill border text-small transition'
const PILL_ON = 'border-accent/40 bg-accent-soft text-accent'
const PILL_OFF = 'border-line bg-card text-ink-soft hover:border-line-strong'

// Filter button: shows "Location ⌄" or the chosen value with ✕. The browser's own list sits invisibly on top of the
// label, so opening, keyboard use and screen readers work as with a normal dropdown.
function FilterButton({ label, display, active, value, onChange, onClear, children }) {
  return (
    <span className={`${PILL} focus-within:ring-2 focus-within:ring-accent/30 ${active ? PILL_ON : PILL_OFF}`}>
      <span className={`relative py-1.5 pl-3.5 ${active ? 'pr-1.5' : 'pr-8'}`}>
        {active ? display : label}
        {!active && <Chevron />}
        <select aria-label={label} value={value} onChange={e => onChange(e.target.value)}
          className="absolute inset-0 w-full opacity-0 cursor-pointer">
          {children}
        </select>
      </span>
      {active && (
        <button type="button" onClick={onClear} aria-label={`Clear ${label.toLowerCase()}`}
          className="pr-3 pl-1 py-1.5 text-blue-500 hover:text-blue-800">✕</button>
      )}
    </span>
  )
}

// Job cards in grey bars: the same card shape as the results (accent bar, title, company line, pill, tags)
function JobCardsSkeleton({ count = 5 }) {
  return (
    <div className="space-y-2.5" aria-hidden="true">
      {[...Array(count)].map((_, i) => (
        <div key={i} className="flex overflow-hidden rounded-[20px] bg-card shadow-card">
          <div className="w-1 shrink-0 bg-line-strong" />
          <div className="flex-1 px-4 py-3.5 space-y-2.5">
            <div className="flex items-center justify-between gap-3">
              <div className="space-y-2 flex-1"><Bar className="h-3.5 w-2/5" /><Bar className="h-3 w-1/3" /></div>
              <Bar className="h-6 w-20 rounded-full" />
            </div>
            <div className="flex gap-1.5">{['w-24', 'w-14', 'w-16', 'w-20'].map((w, k) => <Bar key={k} className={`h-5 ${w}`} />)}</div>
          </div>
        </div>
      ))}
    </div>
  )
}
