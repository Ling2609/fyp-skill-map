import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { STAGE_HTML } from './authStage'
import './authStage.css'
import Logo from './Logo'

// ── The SkillMap intro on the entry screens (19 Nov, her approved mock review/auth-intro.html) ─────────────────────
// Apple's product pages keep one object still while the words change around it, one idea per beat: here the map
// stage stays and SkillMap's own story plays on it. Sign-up research: the intro never blocks the form. It pauses
// while you hover it or when you press the chapter you are on (1 Dec: no longer while typing, her request) (WCAG 2.2.2: moving content can be
// stopped; her request: no separate pause button). Each chapter lasts as long as its animation plus a short read, and
// the story loops. Reduced motion: nothing plays; the chapters still step through it.
// [chapter label, title, sentence, stage beat, seconds]
const STORIES = {
  s: [
    ['Your modules', 'Your modules already count.', 'Add your grades and projects. SkillMap reads the skills they prove.', 1, 2.4],
    ['Real job ads', 'Then it reads real job ads.', 'Each live ad is checked for the skills it asks for, so you see a match, not a guess.', 2, 2.6],
    ['Where you stand', 'See where you stand.', 'How many skills you have, and which one to learn next to open more jobs.', 3, 2.8],
    ['AI for gaps', 'Close a gap with the AI Assistant.', 'Ask how to learn a missing skill and get a plan you can start today.', 4, 3.4],
    ['Meet employers', 'Meet the employer.', 'Apply on SkillMap and follow every step: applied, viewed, shortlisted, decided.', 5, 3.1],
  ],
  e: [
    ['Post a job', 'Post a job in plain words.', 'Paste the ad. SkillMap picks out the skills it asks for.', 1, 2.6],
    ['Who fits', 'See graduates who fit.', 'Ranked by skills they have proven, not by keywords on a CV.', 2, 2.2],
    ['The evidence', 'Check the evidence.', 'Every skill links back to where it came from: a module, a repo, a job.', 3, 2.6],
    ['Invite', 'Invite and decide.', 'Invite a graduate, then move them along: viewed, shortlisted, decided.', 5, 3.1],
  ],
}
const CAP = <><path d="M22 10 12 5 2 10l10 5 10-5Z" /><path d="M6 12v5c3 2 9 2 12 0v-5" /></>
const BAG = <><rect x="3" y="7" width="18" height="13" rx="2.5" /><path d="M9 7V5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5v2M3 13h18" /></>
const reducedMotion = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

export function AuthIntro({ story = 's', headline, lede }) {
  const list = STORIES[story] || STORIES.s
  const [beat, setBeat] = useState(1)
  const [held, setHeld] = useState({ hover: false, focus: false, user: false })
  const [still] = useState(reducedMotion)
  const box = useRef(null), stage = useRef(null)
  const paused = still || held.hover || held.focus || held.user

  // a new story (Register's Student / Employer switch) starts at its first chapter
  const [shownStory, setShownStory] = useState(story)
  if (shownStory !== story) { setShownStory(story); setBeat(1) }

  // the stage: drawn at 560×400, scaled to its box. 25 Nov (devices check): before the first paint, else a phone shows
  // the 560px stage for a moment and the page scrolls sideways
  useLayoutEffect(() => {
    const el = box.current
    if (!el) return
    const fit = () => stage.current?.style.setProperty('--k', el.clientWidth / 560)
    fit()
    const ro = new ResizeObserver(fit)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  // the stage beat. The old beat fades out while the next arrives; replaying the same beat resets it first
  useEffect(() => {
    const el = stage.current
    if (!el) return
    const to = String(list[beat - 1][3])
    if (el.dataset.beat !== to) { el.dataset.beat = to; return }
    el.dataset.beat = '0'
    const id = requestAnimationFrame(() => requestAnimationFrame(() => { el.dataset.beat = to }))
    return () => cancelAnimationFrame(id)
  }, [beat, list, story])

  // 1 Dec (her review: the story stopped as soon as she clicked into the form): it keeps playing while you type; it
  // still pauses on hover, on keyboard focus on the chapters, or on the current chapter (WCAG 2.2.2), and never
  // moves with reduced motion

  const next = () => setBeat(b => (b < list.length ? b + 1 : 1))
  const pick = (i) => {
    if (i === beat && !still) { setHeld(h => ({ ...h, user: !h.user })); return }
    setBeat(i)
  }

  return (
    <div className="sm-lede">
      <h1 className="sm-h1">{headline}</h1>
      {/* 30 Nov (her phone review: "only these words?"): on a phone Register hides the moving story, so one plain line
          says what SkillMap does for this role (authStage.css shows it there only; the story says it elsewhere) */}
      {lede && <p className="sm-lede-p">{lede}</p>}
      {/* 30 Nov (her idea): something small and alive in the gap. Graduate and employer meet on the map: dots walk from
          the cap and from the briefcase toward SkillMap in the middle, as the Meet-on-the-map logo says. The same for
          both roles; the side of the role picked is the solid one (you). Phone Register only; still when motion is reduced */}
      {lede && (
        <div className="sm-route" aria-hidden="true">
          <span className={`sm-route-end grad ${story === 'e' ? '' : 'me'}`}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{CAP}</svg></span>
          <span className="sm-route-line in-right"><i /><i /></span>
          <span className="sm-route-hub"><Logo size="sm" /></span>
          <span className="sm-route-line in-left"><i /><i /></span>
          <span className={`sm-route-end job ${story === 'e' ? 'me' : ''}`}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{BAG}</svg></span>
        </div>
      )}
      <div className="sm-caption">
        {list.map((b, i) => (
          <p key={b[0]} className={i + 1 === beat ? 'on' : ''} aria-hidden={i + 1 !== beat}>
            <b><span className="n">0{i + 1}</span>{b[1]}</b><span>{b[2]}</span>
          </p>
        ))}
      </div>
      <div ref={box} className="sm-stagebox" aria-hidden="true"
        onMouseEnter={() => setHeld(h => ({ ...h, hover: true }))} onMouseLeave={() => setHeld(h => ({ ...h, hover: false }))}>
        <div ref={stage} className="sm-stage" data-story={story} data-beat="0" dangerouslySetInnerHTML={{ __html: STAGE_HTML }} />
      </div>
      {/* 1 Dec (W3C carousel pattern): keyboard focus on the chapters holds the story, like hovering it does */}
      <ol className={`sm-chapters ${paused ? 'paused' : ''}`}
        onFocus={() => setHeld(h => ({ ...h, focus: true }))}
        onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setHeld(h => ({ ...h, focus: false })) }}>
        {list.map((b, i) => {
          const n = i + 1, now = n === beat
          // 25 Nov (Lighthouse, WCAG 2.5.3 Label in Name): the spoken name starts with the words on screen
          const shown = b[0] + (now && paused && !still ? ' · paused' : '')
          return (
            <li key={b[0]} className={n < beat ? 'done' : now ? 'now' : ''} style={{ '--beat': `${b[4]}s` }}>
              <button type="button" onClick={() => pick(n)}
                aria-label={now && !still ? `${shown}. ${held.user ? 'Play' : 'Pause'} the intro at chapter ${n}: ${b[1]}` : `${shown}. Chapter ${n}: ${b[1]}`}
                aria-current={now ? 'step' : undefined} aria-pressed={now && !still ? held.user : undefined}>
                {/* the bar fills over the chapter's time; when it is full the next chapter starts */}
                <span className="bar"><i key={`${story}-${beat}`} onAnimationEnd={now && !still ? next : undefined} /></span>
                <span className="lbl">{b[0]}{now && paused && !still && <span className="held"> · paused</span>}</span>
              </button>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
