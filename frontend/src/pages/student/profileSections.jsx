import { useState } from 'react'
import api from '../../api'
import { AddSkillChip, ConfirmDelete, CrossIcon, IconButton, Modal, PencilIcon, SkillChip } from './profileParts'
import { AwardForm, CertForm, ExperienceForm, ProjectForm } from './profileForms'
import { categoryLabel } from './experienceKinds'
import { ADDED_BY_YOU, btnBlueCls, monthLabel, projectContext, softBtnCls } from './profileUtils'
import ModulesEditor from './ModulesEditor'

// The four tabs of My Profile (9 Oct): Modules, Projects, Certificates, Awards, the places a student's skills come
// from. Each tab is one white panel: a title row with its buttons (fixed), then the list (scrolls inside the panel on
// wide screens, like the module lists). 10 Oct (her review): each item is a card in one column; its ✎ and ✕ are always
// shown (hover-only buttons are easy to miss and don't work on touch, references.md "Projects tab and GitHub
// import"); hovering tints the card blue. The "Self-declared" pill left these tabs: she typed them herself, so it
// told her nothing; Job Detail still labels where a matched skill came from.

function Panel({ title, actions, children }) {
  return (
    <section className="bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col lg:h-full min-h-0">
      {/* 29 Nov (her phone review): the title and its buttons stay on one line; on a phone the labels shorten (ph-long) */}
      <div className="panel-head shrink-0 flex flex-wrap items-center justify-between gap-3 px-6 py-4 border-b border-slate-200">
        <h2 className="text-base font-semibold text-slate-800 min-w-0">{title}</h2>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
      <div tabIndex={0} aria-label={title}
        className="px-6 py-4 flex flex-col lg:flex-1 lg:min-h-0 lg:overflow-y-auto rounded-b-2xl focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-300">
        {children}
      </div>
    </section>
  )
}

function RowActions({ what, onEdit, onDelete }) {
  return (
    <div className="flex items-center gap-0.5 shrink-0 -mt-1 -mr-1">
      <IconButton label={`Edit ${what}`} onClick={onEdit}><PencilIcon /></IconButton>
      <IconButton label={`Delete ${what}`} danger onClick={onDelete}><CrossIcon /></IconButton>
    </div>
  )
}

const cardCls = 'border border-slate-200 rounded-xl px-5 py-4 transition-colors hover:border-blue-300 hover:bg-blue-50/40'

function Note({ text, onClose }) {
  if (!text) return null
  return (
    <p role="status" className="text-xs text-amber-700 bg-amber-50 rounded-lg px-3 py-2 mb-3 flex justify-between gap-3">
      <span>{text}</span><button type="button" onClick={onClose} aria-label="Dismiss" className="text-amber-500 hover:text-amber-800">×</button>
    </p>
  )
}

// An empty tab says what goes here and how to add the first one (NN/g, empty states), centred in the panel
function Empty({ icon, title, text }) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center text-center py-12 gap-3">
      <span aria-hidden="true" className="text-4xl">{icon}</span>
      <div className="max-w-sm">
        <p className="text-sm font-medium text-slate-700">{title}</p>
        <p className="text-sm text-slate-500 mt-1">{text}</p>
      </div>
    </div>
  )
}

// What every list tab shares: the open pop-up, the "Delete?" question, a note, and small chip actions that say when
// they fail (5 Oct audit). base = '/profile/projects' etc.
function useItems(base, onRefresh) {
  const [editing, setEditing] = useState(null)     // null | 'new' | the item
  const [deleting, setDeleting] = useState(null)
  const [dirty, setDirty] = useState(false)
  const [note, setNote] = useState('')
  const close = () => { setEditing(null); setDirty(false) }
  const run = async (call) => {
    try { await call(); onRefresh() } catch { setNote("Could not save that change. Please try again.") }
  }
  return {
    editing, setEditing, deleting, setDeleting, dirty, setDirty, note, setNote, close,
    remove: async (id) => { await api.delete(`${base}/${id}`); setDeleting(null); onRefresh() },
    removeSkill: (id, skill) => run(() => api.post(`${base}/${id}/remove-skill`, { skill })),
    addSkill: async (id, skill) => { await api.post(`${base}/${id}/add-skill`, { skill }); onRefresh() },
  }
}

// ── Modules ───────────────────────────────────────────────────────────────────
// The year-by-year grade grid itself (ModulesEditor.jsx). Programme and intake are in the page header (9 Oct).

export function ModulesTab({ onUnsavedChange, onSaved }) {
  return <div className="lg:h-full"><ModulesEditor onUnsavedChange={onUnsavedChange} onSaved={onSaved} /></div>
}

// ── Projects ──────────────────────────────────────────────────────────────────

export function ProjectsTab({ projects, onRefresh, onImport, importNote, onImportNoteClose, githubConnected }) {
  const s = useItems('/profile/projects', onRefresh)
  const done = (saved) => {
    s.close()
    const notes = [saved.skills_note, saved.github_note].filter(Boolean)
    s.setNote(notes.length ? `${saved.name}: ${notes.join(' ')}` : '')
    onRefresh()
  }
  const tooltip = (q) => !q ? undefined : q === ADDED_BY_YOU || q.startsWith('GitHub:') ? q : `“${q}”`
  const addButton = <button type="button" onClick={() => s.setEditing('new')} className={btnBlueCls}>+ Add<span className="ph-long"> project</span></button>

  return (
    <Panel title="Your projects" actions={<>
      <button type="button" onClick={onImport} className={softBtnCls}>
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M12 4v11m0 0l-4-4m4 4l4-4" />
        </svg>
        {/* 14 Oct (Connect GitHub): only her connected accounts' repos can be imported */}
        <span className="ph-long">{githubConnected ? 'Import from GitHub' : 'Connect GitHub to import'}</span>
        <span className="ph-short">GitHub</span>
      </button>{addButton}
    </>}>
      <Note text={importNote} onClose={onImportNoteClose} />
      <Note text={s.note} onClose={() => s.setNote('')} />
      {projects.length === 0 ? (
        <Empty icon="🗂️" title="No projects yet" text="Add a project you built, or import your repositories from GitHub. SkillMap finds the skills you used." />
      ) : (
        <ul className="flex flex-col gap-3">
          {projects.map(p => (
            <li key={p.id} className={cardCls}>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-baseline gap-2 flex-wrap">
                    <p className="text-sm font-semibold text-slate-800">{p.name}</p>
                    {p.github_url && <a href={p.github_url} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-600 hover:underline">GitHub ↗</a>}
                    {p.demo_url && <a href={p.demo_url} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-600 hover:underline">Demo ↗</a>}
                    <RepoCheck project={p} who="your" />
                  </div>
                  {/* 21 Oct: the project's context, when given */}
                  {projectContext(p) && <p className="text-xs text-slate-500">{projectContext(p)}</p>}
                  <p className="text-sm text-slate-600 mt-0.5 line-clamp-2">{p.description}</p>
                </div>
                <RowActions what="project" onEdit={() => s.setEditing(p)} onDelete={() => s.setDeleting(p)} />
              </div>
              <div className="flex flex-wrap items-center gap-1.5 mt-2">
                {(p.extracted_skills || []).map((sk, i) => (
                  <SkillChip key={i} skill={sk} title={tooltip(p.skill_quotes?.[sk])} added={p.skill_quotes?.[sk] === ADDED_BY_YOU}
                    onRemove={() => s.removeSkill(p.id, sk)} />
                ))}
                <AddSkillChip onAdd={(sk) => s.addSkill(p.id, sk)} />
              </div>
            </li>
          ))}
        </ul>
      )}
      {s.deleting && <ConfirmDelete name={s.deleting.name} onCancel={() => s.setDeleting(null)} onDelete={() => s.remove(s.deleting.id)} />}
      {s.editing && (
        <Modal title={s.editing === 'new' ? 'Add a project' : 'Edit project'} dirty={s.dirty} onClose={s.close} size="form">
          <ProjectForm project={s.editing === 'new' ? null : s.editing} onDone={done} onDirty={s.setDirty} onCancel={s.close} />
        </Modal>
      )}
    </Panel>
  )
}

// ── Certificates ──────────────────────────────────────────────────────────────

export function CertsTab({ certs, onRefresh }) {
  const s = useItems('/profile/certifications', onRefresh)
  const confirm = async (id) => {
    try { await api.post(`/profile/certifications/${id}/confirm`); onRefresh() }
    catch { s.setNote("Could not save that change. Please try again.") }
  }

  return (
    <Panel title="Your certificates" actions={<button type="button" onClick={() => s.setEditing('new')} className={btnBlueCls}>+ Add<span className="ph-long"> certificate</span></button>}>
      <Note text={s.note} onClose={() => s.setNote('')} />
      {certs.length === 0 ? (
        <Empty icon="🎓" title="No certificates yet" text="Add a certificate and the skills it lists, or let SkillMap suggest them from its name." />
      ) : (
        <ul className="flex flex-col gap-3">
          {certs.map(c => {
            const added = c.added_skills || []
            const estimated = c.skills_source == null || c.skills_source === 'estimated'
            const aiSkills = c.mapped_skills.filter(sk => !added.includes(sk))
            return (
              <li key={c.id} className={cardCls}>
                <div className="flex items-start justify-between gap-3">
                  <p className="text-sm min-w-0">
                    <span className="font-semibold text-slate-800">{c.cert_name}</span>
                    <span className="text-slate-500"> · {c.issuer}</span>
                    {c.credly_url && <a href={c.credly_url} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-600 hover:underline ml-2">Credly ↗</a>}
                  </p>
                  <RowActions what="certificate" onEdit={() => s.setEditing(c)} onDelete={() => s.setDeleting(c)} />
                </div>
                {estimated && aiSkills.length > 0 && (
                  <p className="text-xs text-slate-500 mt-1.5 flex flex-wrap items-center gap-2">
                    Suggested by AI from the certificate name. Remove any that do not apply.
                    <button type="button" onClick={() => confirm(c.id)}
                      className="font-medium text-blue-700 border border-blue-200 rounded-full px-2.5 py-0.5 hover:bg-blue-50">Confirm skills</button>
                  </p>
                )}
                <div className="flex flex-wrap items-center gap-1.5 mt-2">
                  {c.mapped_skills.map((sk, i) => (
                    <SkillChip key={i} skill={sk} added={added.includes(sk)} estimated={estimated && !added.includes(sk)}
                      title={added.includes(sk) ? ADDED_BY_YOU : estimated ? 'Suggested by AI' : undefined}
                      onRemove={() => s.removeSkill(c.id, sk)} />
                  ))}
                  <AddSkillChip onAdd={(sk) => s.addSkill(c.id, sk)} />
                </div>
              </li>
            )
          })}
        </ul>
      )}
      {s.deleting && <ConfirmDelete name={s.deleting.cert_name} onCancel={() => s.setDeleting(null)} onDelete={() => s.remove(s.deleting.id)} />}
      {s.editing && (
        <Modal title={s.editing === 'new' ? 'Add a certificate' : 'Edit certificate'} dirty={s.dirty} onClose={s.close} size="form">
          <CertForm cert={s.editing === 'new' ? null : s.editing} onDirty={s.setDirty}
            onDone={() => { s.close(); onRefresh() }} onCancel={s.close} />
        </Modal>
      )}
    </Panel>
  )
}

// ── Awards ────────────────────────────────────────────────────────────────────

export function AwardsTab({ awards, onRefresh }) {
  const s = useItems('/profile/awards', onRefresh)

  return (
    <Panel title="Your awards" actions={<button type="button" onClick={() => s.setEditing('new')} className={btnBlueCls}>+ Add<span className="ph-long"> award</span></button>}>
      <Note text={s.note} onClose={() => s.setNote('')} />
      {awards.length === 0 ? (
        <Empty icon="🏆" title="No awards yet" text="Add prizes (such as a hackathon win), scholarships or a dean's list. Taking part without a prize goes under Experience." />
      ) : (
        <ul className="flex flex-col gap-3">
          {awards.map(a => {
            const added = a.added_skills || []
            return (
              <li key={a.id} className={cardCls}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800">{a.title}</p>
                    <p className="text-xs text-slate-500">{a.issuer}{a.award_date && ` · ${monthLabel(a.award_date)}`}</p>
                    {a.description && <p className="text-sm text-slate-600 mt-1">{a.description}</p>}
                  </div>
                  <RowActions what="award" onEdit={() => s.setEditing(a)} onDelete={() => s.setDeleting(a)} />
                </div>
                <div className="flex flex-wrap items-center gap-1.5 mt-2">
                  {a.mapped_skills.map((sk, i) => (
                    <SkillChip key={i} skill={sk} added={added.includes(sk)} title={added.includes(sk) ? ADDED_BY_YOU : undefined}
                      onRemove={() => s.removeSkill(a.id, sk)} />
                  ))}
                  <AddSkillChip onAdd={(sk) => s.addSkill(a.id, sk)} />
                </div>
              </li>
            )
          })}
        </ul>
      )}
      {s.deleting && <ConfirmDelete name={s.deleting.title} onCancel={() => s.setDeleting(null)} onDelete={() => s.remove(s.deleting.id)} />}
      {s.editing && (
        <Modal title={s.editing === 'new' ? 'Add an award' : 'Edit award'} dirty={s.dirty} onClose={s.close} size="form">
          <AwardForm award={s.editing === 'new' ? null : s.editing} onDirty={s.setDirty}
            onDone={() => { s.close(); onRefresh() }} onCancel={s.close} />
        </Modal>
      )}
    </Panel>
  )
}


// ── Experience (21 Oct) ───────────────────────────────────────────────────────
// Work experience (internship, placement, part-time) and activities (clubs, hackathons, volunteering) in one tab,
// in two groups, each newest first with the ones still going on top (references.md "What employers look for").

const period = (e) => `${monthLabel(e.start_month)} - ${e.end_month ? monthLabel(e.end_month) : 'now'}`

export function ExperienceTab({ items, onRefresh }) {
  const s = useItems('/profile/experiences', onRefresh)
  const groups = [['work', 'Work experience', 'Internships, industrial placement, part-time or freelance work.'],
                  ['activity', 'Activities', 'Clubs and societies, hackathons, competitions, volunteering, organising events.']]
  const editingKind = s.editing && (s.editing.kind || s.editing.newKind)
  return (
    <Panel title="Your experience" actions={<>
      <button type="button" onClick={() => s.setEditing({ newKind: 'work' })} className={btnBlueCls}>+ <span className="ph-long">Add </span>Work</button>
      <button type="button" onClick={() => s.setEditing({ newKind: 'activity' })} className={softBtnCls}><span>+ <span className="ph-long">Add </span>Activity</span></button>   {/* 4 Dec: one piece of text, so the button's gap doesn't split it ("+  Add  Activity") */}
    </>}>
      <Note text={s.note} onClose={() => s.setNote('')} />
      {items.length === 0 ? (
        <Empty icon="💼" title="No experience yet" text="Add an internship or industrial placement, a part-time job, or a club role or hackathon. SkillMap suggests the skills each one shows, from your own words." />
      ) : groups.map(([kind, title, hint]) => {
        const list = items.filter(e => e.kind === kind)
        return (
          <div key={kind} className="mb-5 last:mb-0">
            <h3 className="text-sm font-semibold text-slate-700">{title} <span className="text-slate-500 font-normal tabular-nums">{list.length}</span></h3>
            {list.length === 0 ? <p className="text-xs text-slate-500 mt-1">{hint}</p> : (
              <ul className="flex flex-col gap-3 mt-2">
                {list.map(e => {
                  const added = e.added_skills || []
                  return (
                    <li key={e.id} className={cardCls}>
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="text-sm font-semibold text-slate-800">{e.role} <span className="font-normal text-slate-600">· {e.organisation}</span></p>
                          <p className="text-xs text-slate-500">{categoryLabel(e.kind, e.category)} · {period(e)}</p>
                          {e.description && <p className="text-sm text-slate-600 mt-1">{e.description}</p>}
                        </div>
                        <RowActions what={e.role} onEdit={() => s.setEditing(e)} onDelete={() => s.setDeleting(e)} />
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 mt-2">
                        {e.mapped_skills.map((sk, i) => (
                          <SkillChip key={i} skill={sk} added={added.includes(sk)} title={added.includes(sk) ? ADDED_BY_YOU : undefined}
                            onRemove={() => s.removeSkill(e.id, sk)} />
                        ))}
                        <AddSkillChip onAdd={(sk) => s.addSkill(e.id, sk)} />
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
          </div>
        )
      })}
      {s.deleting && <ConfirmDelete name={`${s.deleting.role}, ${s.deleting.organisation}`} onCancel={() => s.setDeleting(null)} onDelete={() => s.remove(s.deleting.id)} />}
      {s.editing && (
        <Modal title={`${s.editing.id ? 'Edit' : 'Add'} ${editingKind === 'work' ? 'work experience' : 'an activity'}`} dirty={s.dirty} onClose={s.close} size="form">
          <ExperienceForm item={s.editing.id ? s.editing : null} kind={editingKind} onDirty={s.setDirty}
            onDone={() => { s.close(); onRefresh() }} onCancel={s.close} />
        </Modal>
      )}
    </Panel>
  )
}

// 14 Oct (Connect GitHub): is the repo hers? 15 Oct (her decision): employers see only the positive badge;
// "Not linked to your GitHub" is shown to the student alone (the backend doesn't send it to employers either)
export function RepoCheck({ project, who }) {
  if (!project.github_url || !project.repo_check) return null
  if (project.repo_check === 'yours') {
    return <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 rounded-full px-2 py-0.5"
      title={project.repo_check_as ? `Owned or contributed to by ${project.repo_check_as}` : undefined}>✓ {who === 'your' ? 'Your GitHub' : "Student's own GitHub"}</span>
  }
  return who === 'your' ? <span className="text-xs text-slate-600 bg-slate-100 rounded-full px-2 py-0.5">Not linked to your GitHub</span> : null
}
