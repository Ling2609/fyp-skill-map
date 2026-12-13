import { useState, useEffect } from 'react'
import api from '../../api'
import { Spinner } from './profileParts'
import { Bar, LoadingLabel } from '../../components/Skeleton'
import { PROGRAMME_TIP } from './profileUtils'
import { skillName } from '../../skillName'
import { ErrorNotice } from '../../components/ui'

// Modules & grades: the year-by-year grid (4 Oct), shown straight in My Profile's Modules tab (9 Oct, her choice: no
// separate read-only list and side panel, one click fewer). Leaving the tab with grades not saved asks first
// (My Profile handles that through onUnsavedChange).

const GRADE_OPTIONS = [
  { label: 'A+ (4.0)', value: 4.0 },   // APU letters (13 Dec, testing D3: was A / A- / B- / C+ / C)
  { label: 'A (3.7)', value: 3.7 },
  { label: 'B+ (3.3)', value: 3.3 },
  { label: 'B (3.0)', value: 3.0 },
  { label: 'C+ (2.7)', value: 2.7 },
  { label: 'C (2.3)', value: 2.3 },
  { label: 'C- (2.0)', value: 2.0 },
]

// Under each module: its code and "3 skills ▾" (9 Oct, her idea: shows where the skill count comes from, i.e. why a
// grade matters). Closed by default, so rows keep their size. Open, the skills show as chips across the whole row
// width, under the grade box too, so a long list takes fewer lines (her request 9 Oct).
function SkillsToggle({ mod, open, onToggle }) {
  const n = (mod.skills || []).length
  return (
    <p className="text-xs text-gray-500">
      {mod.code}
      {n > 0 && (
        <> · <button type="button" onClick={onToggle} aria-expanded={open}
          className="text-blue-600 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-300 rounded">
          {n} {n === 1 ? 'skill' : 'skills'} {open ? '▴' : '▾'}
        </button></>
      )}
    </p>
  )
}

function SkillChips({ mod }) {
  return (
    <div className="flex flex-wrap gap-1 mt-2">
      {(mod.skills || []).map(skillName).map(n => (
        <span key={n} className="text-[11px] px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-100">{n}</span>
      ))}
    </div>
  )
}

export default function ModulesEditor({ onUnsavedChange, onSaved }) {
  const [openSkills, setOpenSkills] = useState({})   // module code -> skills shown
  const toggleSkills = (code) => setOpenSkills(o => ({ ...o, [code]: !o[code] }))
  const [modules, setModules] = useState([])
  const [selections, setSelections] = useState({})
  const [savedSelections, setSavedSelections] = useState({})
  const [selectedYear, setSelectedYear] = useState(1)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [saving, setSaving] = useState(false)
  const [saveStatus, setSaveStatus] = useState('') // '', 'saved', 'error'

  // Only entries with a real grade value (number, not '' or undefined)
  const gradedSelections = (s) =>
    Object.fromEntries(Object.entries(s).filter(([, v]) => v !== '' && v !== undefined))

  const hasUnsaved = JSON.stringify(gradedSelections(selections)) !== JSON.stringify(gradedSelections(savedSelections))
  // 19 Oct (her pick S2): which modules differ from what is saved, for the save bar's count and the row highlight
  const now = gradedSelections(selections), was = gradedSelections(savedSelections)
  const changed = new Set([...Object.keys(now), ...Object.keys(was)].filter(c => now[c] !== was[c]))
  const undo = () => { setSelections(savedSelections); setSaveStatus('') }

  // Notify parent of unsaved state changes
  useEffect(() => {
    onUnsavedChange?.(hasUnsaved)
  }, [hasUnsaved, onUnsavedChange])

  useEffect(() => {
    let cancelled = false
    Promise.all([
      api.get('/modules/'),
      api.get('/profile/modules'),
    ]).then(([modRes, gradeRes]) => {
      if (cancelled) return
      const saved = {}
      for (const { module_code, grade } of gradeRes.data.grades) {
        saved[module_code] = grade
      }
      setModules(modRes.data)
      setSelections(saved)
      setSavedSelections(saved)
    }).catch(() => {
      if (!cancelled) setLoadError("Could not load your modules and grades. Please try again.")
    }).finally(() => {
      if (!cancelled) setLoading(false)
    })
    return () => { cancelled = true }
  }, [loadAttempt])

  const retryLoad = () => {
    setLoadError('')
    setLoading(true)
    setLoadAttempt(n => n + 1)
  }

  const saveGrades = async () => {
    if (loading || loadError || saving) return
    // Send only entries with a real grade — backend will delete anything not in this list
    const grades = Object.entries(selections)
      .filter(([, g]) => g !== '' && g !== undefined)
      .map(([module_code, grade]) => ({ module_code, grade }))
    setSaving(true)
    try {
      await api.post('/profile/modules', { grades })
      setSavedSelections(gradedSelections(selections))
      setSaveStatus('saved')
      onSaved?.()  // My Profile reloads its counts
      setTimeout(() => setSaveStatus(''), 2500)
    } catch {
      setSaveStatus('error')
    } finally { setSaving(false) }
  }

  const yearModules = modules.filter(m => m.level === selectedYear)
  const compulsory = yearModules.filter(m => m.type === 'common' || m.type === 'specialised')
  const electives = yearModules.filter(m => m.type === 'elective')

  const toggleElective = (code) => setSelections(prev => {
    if (prev[code] !== undefined) { const u = { ...prev }; delete u[code]; return u }
    return { ...prev, [code]: '' }
  })

  // "Not graded yet" ('') clears a grade picked by mistake; only graded modules are saved (IR §1.6.1: completed modules)
  const setGrade = (code, grade) => setSelections(prev => ({ ...prev, [code]: grade === '' ? '' : parseFloat(grade) }))

  // Loading: year buttons and module rows (name + grade box) in grey bars, the shape of the grid below (9 Oct)
  if (loading) return (
    <div aria-busy="true">
      <LoadingLabel>Loading modules…</LoadingLabel>
      <div className="flex gap-2 mb-4">{[0, 1, 2].map(i => <Bar key={i} className="h-10 w-20 rounded-xl" />)}</div>
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm">
        <div className="px-6 py-4 border-b border-slate-200"><Bar className="h-4 w-48" /></div>
        <div className="px-6 divide-y divide-slate-100">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="flex items-center justify-between gap-4 py-3.5">
              <div className="space-y-2"><Bar className="h-3.5 w-48" /><Bar className="h-3 w-20" /></div>
              <Bar className="h-9 w-36 rounded-lg" />
            </div>
          ))}
        </div>
      </div>
    </div>
  )

  if (loadError) return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6">
      <ErrorNotice>{loadError}</ErrorNotice>
      <button type="button" onClick={retryLoad}
        className="mt-3 px-4 py-2 rounded-xl text-sm font-medium bg-blue-700 text-white hover:bg-blue-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-300">
        Retry
      </button>
    </div>
  )

  return (
    // Her layout (4 Oct 23:31): on a wide screen the tab fills the window; the year row and each card's title stay put
    // and only the module lists scroll, each in its own panel. The panels can take keyboard focus (tabIndex) so they
    // can be scrolled without a mouse (the accessibility risk of separate scroll areas, references.md). Below the lg
    // breakpoint the cards stack and the page scrolls as normal.
    <div className="lg:h-full flex flex-col gap-5">

      {/* Year tabs + save status */}
      <div className="shrink-0 flex flex-wrap items-center justify-between gap-3">
        <div className="year-row flex flex-wrap items-center gap-2">
          {/* 29 Nov (her review: consistency): the year switch is a tab track like the profile tabs above it */}
          <div role="tablist" aria-label="Year of study" className="tab-track year-track flex gap-1">
          {[1, 2, 3].map(year => (
            <button key={year} type="button" role="tab" aria-selected={selectedYear === year} onClick={() => setSelectedYear(year)}
              className={`h-8 px-4 rounded-full text-sm font-semibold transition-colors ${
                selectedYear === year
                  ? 'bg-accent text-white shadow-[0_6px_14px_-8px_rgb(37_87_196/70%)]'
                  : 'text-ink-soft hover:bg-well'
              }`}>
              Year {year}
            </button>
          ))}
          </div>
          {/* Where these skills come from (A6): the programme, not the student */}
          {/* 29 Nov (her question): kept on a laptop as a quiet hint; a phone drops it (the module's skills list says the same) */}
          {/* 30 Nov (her ask): blue with an icon, like the Academics notice, so it reads as information about the list */}
          <span className="src-note ml-1 max-sm:hidden" title={PROGRAMME_TIP}>
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M22 10 12 5 2 10l10 5 10-5Z" /><path d="M6 12v5c3 2 9 2 12 0v-5" /></svg>
            Skills set by your programme</span>
        </div>

        {/* 20 Nov (her review): the save bar sits at the top, on the year row, under Preview / Privacy; amber while
            grades aren't saved, green once they are */}
        {hasUnsaved ? (
          <div role="region" aria-label="Unsaved grades" className="save-bar unsaved">
            <span className={`save-dot ${saveStatus === 'error' ? 'error' : ''}`} aria-hidden="true" />
            <p className="m-0 text-sm font-semibold">
              {changed.size} {changed.size === 1 ? 'grade' : 'grades'} not saved<span className="max-sm:hidden"> yet</span>
              {saveStatus === 'error' && <span role="alert" className="ml-2 font-normal text-rose-700">Could not save. Please try again.</span>}
            </p>
            <button type="button" onClick={undo} disabled={saving}
              className="h-8 px-3 rounded-lg text-sm font-semibold border border-[#e2c26a] bg-white text-ink hover:bg-[#fffaf0] disabled:opacity-50">Undo</button>
            <button type="button" onClick={saveGrades} disabled={saving} className="head-cta h-8 px-3.5 text-sm disabled:opacity-70">
              {saving ? <><Spinner size="sm" />Saving…</> : 'Save grades'}</button>
          </div>
        ) : saveStatus === 'saved' && (
          <span role="status" className="save-bar saved">
            <svg aria-hidden="true" className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 5 5 9-10" /></svg>
            Grades saved. Skills and matches updated.
          </span>
        )}
      </div>

      {/* Split panels */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 lg:flex-1 lg:min-h-0">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-gray-200 flex flex-col lg:min-h-0 overflow-hidden">
          {/* Title left, hint right, on one line, so the list gets more room (her requests 9 Oct) */}
          <div className="shrink-0 px-6 py-3 border-b border-slate-200 flex flex-wrap items-baseline justify-between gap-x-3">
            <p className="text-sm font-semibold text-gray-800">Compulsory Modules</p>
            {/* Users are final-year students and recent graduates (IR §3.2.2); only completed modules count (IR §1.6.1),
                so a final-year student leaves current modules blank. No honesty checkbox (Kristal et al. 2020) */}
            <p className="text-xs text-gray-500">{compulsory.length} modules · leave blank if not completed yet</p>
          </div>
          {/* key = year: a new year opens at the top of its list, not where the last year was scrolled to */}
          <div key={`c${selectedYear}`} tabIndex={0} aria-label="Compulsory modules"
            className="px-4 sm:px-6 py-2 divide-y divide-slate-100 lg:flex-1 lg:overflow-y-auto focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-300">
            {compulsory.map(mod => (
              <div key={mod.code} className={`py-3 ${changed.has(mod.code) ? 'bg-amber-50 -mx-4 sm:-mx-6 px-4 sm:px-6' : ''}`}>
                {/* A phone has no room for name and grade side by side: the grade box drops under the name */}
                <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
                  <div className="flex items-start gap-3 min-w-48 flex-1">
                    <span className="w-2 h-2 rounded-full bg-blue-500 shrink-0 mt-1.5" />
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-gray-800">{mod.name}</p>
                      <SkillsToggle mod={mod} open={!!openSkills[mod.code]} onToggle={() => toggleSkills(mod.code)} />
                    </div>
                  </div>
                  <select aria-label={`Grade for ${mod.name}`}
                    value={selections[mod.code] ?? ''}
                    onChange={e => setGrade(mod.code, e.target.value)}
                    className="max-sm:ml-5 border border-gray-200 rounded-lg px-2 py-1 text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500 shrink-0"
                  >
                    <option value="">Not graded yet</option>
                    {GRADE_OPTIONS.map(g => <option key={g.value} value={g.value}>{g.label}</option>)}
                  </select>
                </div>
                {openSkills[mod.code] && <div className="pl-5"><SkillChips mod={mod} /></div>}
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-gray-200 flex flex-col lg:min-h-0 overflow-hidden">
          <div className="shrink-0 px-6 py-3 border-b border-slate-200 flex flex-wrap items-baseline justify-between gap-x-3">
            <p className="text-sm font-semibold text-gray-800">Elective Modules</p>
            <p className="text-xs text-gray-500">Tick the ones you took</p>
          </div>
          <div key={`e${selectedYear}`} tabIndex={0} aria-label="Elective modules"
            className="px-6 py-3 divide-y divide-slate-100 lg:flex-1 lg:overflow-y-auto focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-300">
            {electives.length === 0 ? (
              <p className="text-sm text-gray-500 py-6 text-center">No electives for Year {selectedYear}</p>
            ) : electives.map(mod => (
              <div key={mod.code} className={`py-3 ${changed.has(mod.code) ? 'bg-amber-50 -mx-6 px-6' : ''}`}>
                <div className="flex items-start gap-3">
                  <input type="checkbox" checked={selections[mod.code] !== undefined}
                    onChange={() => toggleElective(mod.code)} aria-label={`I took ${mod.name}`}
                    className="w-4 h-4 mt-0.5 accent-blue-700 shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-800">{mod.name}</p>
                    <SkillsToggle mod={mod} open={!!openSkills[mod.code]} onToggle={() => toggleSkills(mod.code)} />
                    {openSkills[mod.code] && <SkillChips mod={mod} />}
                    {selections[mod.code] !== undefined && (
                      <select aria-label={`Grade for ${mod.name}`} value={selections[mod.code] ?? ''} onChange={e => setGrade(mod.code, e.target.value)}
                        className="mt-2 border border-gray-200 rounded-lg px-2 py-1 text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500 w-full">
                        <option value="">Not graded yet</option>
                        {GRADE_OPTIONS.map(g => <option key={g.value} value={g.value}>{g.label}</option>)}
                      </select>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>


    </div>
  )
}
