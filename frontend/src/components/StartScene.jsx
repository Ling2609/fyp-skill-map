import { useEffect, useRef, useState } from 'react'

// 2 Dec (her idea: "like ads where the mascot fuses into the logo"): the first-use intro on the student's empty
// Dashboard and the employer's no-jobs-yet Dashboard. Each mascot first shows its part (the graduate's modules turn
// into skill stars; the employer's job ad asks for skills), then both fly into the logo's two "people" dots while the
// folded map folds up into the logo's map; the tile pops, the route joins them, the word SkillMap comes in, and the
// two pop back out beside the mark with their things. Not the sign-in intro (no figures, cards or chips).
// Decorative: the card's text and buttons say it in words. It loops (4.5 s, then a rest on the finished picture) and,
// like the sign-in intro, pauses while hovered or after a click / Enter / Space, and resumes on the next one
// (WCAG 2.2.2 Pause, Stop, Hide). Under reduced motion it is the finished still picture and does not loop.
// One viewBox, so it scales on phones.
// Logo geometry = public/favicon.svg / components/ui/Logo.jsx, drawn at 3x: a 144 px tile at (248, 20).
const LOGO = { x: 248, y: 20, s: 3 }
const at = (gx, gy) => [LOGO.x + (6 + gx * 0.75) * LOGO.s, LOGO.y + (5 + gy * 0.75) * LOGO.s]   // logo grid -> scene
const HEADS = { grad: at(12, 7), emp: at(36, 7) }                                               // the two "people" dots
const COLOURS = { grad: { body: '#d6e4fb', dark: '#2557c4' }, emp: { body: '#cdeee9', dark: '#0a6c62' } }
const POS = { grad: [145, 118], emp: [495, 118] }
// who is "you" follows the page's role
const LABELS = {
  student: { grad: 'You add what you’ve done', emp: 'Employers post jobs' },
  employer: { grad: 'Graduates add their skills', emp: 'You post a job' },
}
// 2 Dec (her idea): at the end the two talk to the person looking: "you" is invited to start with what is below the
// picture (the five boxes / Post your first job), the other wishes them luck, and SkillMap welcomes them (2 Dec: "Welcome to", not "thanks"). Wishes and an
// invitation only: no claim about jobs, employers or numbers.
const TALK = {
  student: { you: 'grad', grad: ['Let’s get started!', 'Pick one below.'], emp: ['Best of luck!', 'Can’t wait to meet you.'],
             thanks: 'Welcome to SkillMap' },
  employer: { you: 'emp', emp: ['Glad you’re here!', 'Post your first job below.'], grad: ['Best of luck!', 'Can’t wait to meet you.'],
              thanks: 'Welcome to SkillMap' },
}

// a speech bubble over a mascot: two short lines, the tail pointing at its head
function Bubble({ x, lines, d }) {
  const w = 186, top = 14, h = 50
  return (
    <g className="ss-pop ss-talk" style={{ '--d': d }}>
      <rect x={x - w / 2} y={top} width={w} height={h} rx="14" className="ss-bubble" />
      <path d={`M${x - 8} ${top + h - 1}l8 11 8-11`} className="ss-bubble tail" />
      <text x={x} y={top + 21} textAnchor="middle" className="ss-say strong">{lines[0]}</text>
      <text x={x} y={top + 39} textAnchor="middle" className="ss-say">{lines[1]}</text>
    </g>
  )
}

const star = (cx, cy, r) => {
  let d = ''
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.48 : r
    d += `${i ? 'L' : 'M'}${(cx + rr * Math.cos(a)).toFixed(1)} ${(cy + rr * Math.sin(a)).toFixed(1)}`
  }
  return d + 'Z'
}

function Mascot({ kind }) {
  const [x, y] = POS[kind], [hx, hy] = HEADS[kind], c = COLOURS[kind]
  return (
    <g className="ss-morph" style={{ '--hx': `${hx - x}px`, '--hy': `${hy - y}px` }}>
      <g transform={`translate(${x} ${y}) scale(.72)`}>
        <ellipse cx="-16" cy="40" rx="10" ry="6" fill={c.dark} />
        <ellipse cx="16" cy="40" rx="10" ry="6" fill={c.dark} />
        <ellipse cx="0" cy="0" rx="42" ry="38" fill={c.body} stroke={c.dark} strokeWidth="3" />
        <ellipse cx="-24" cy="10" rx="7" ry="4" className="ss-blush" />
        <ellipse cx="24" cy="10" rx="7" ry="4" className="ss-blush" />
        <g className="ss-eyes-open"><circle cx="-14" cy="-3" r="4.5" /><circle cx="14" cy="-3" r="4.5" /></g>
        <path d="M-19-1q5-7 10 0M9-1q5-7 10 0" className="ss-eyes-happy" />
        <path d="M-8 9q8 8 16 0" className="ss-mouth" />
        {kind === 'grad' ? (
          <>
            <path d="M-36-38 0-53l36 15L0-23Z" fill="#16142b" />
            <path d="M-19-31v10c10 5 28 5 38 0v-10" fill="#16142b" />
            <path d="M32-36v16" stroke="#e0a21a" strokeWidth="3" strokeLinecap="round" />
          </>
        ) : (
          <>
            <path d="M-6 36l6-7 6 7-6 6Z" fill={c.dark} />
            <rect x="40" y="18" width="22" height="16" rx="3" fill={c.dark} />
            <path d="M46 18v-4h10v4" fill="none" stroke={c.dark} strokeWidth="2.5" />
          </>
        )}
      </g>
    </g>
  )
}

// each one's part, before they meet: shown, folded away with them, and back at the end
function GradPart() {
  return (
    <g className="ss-prop">
      <g className="ss-pop" style={{ '--d': '450ms' }}>
        {/* an open book: modules and grades */}
        <path d="M78 52q12-6 24 0v22q-12-6-24 0Z" className="ss-book" />
        <path d="M102 52q12-6 24 0v22q-12-6-24 0Z" className="ss-book" />
        <path d="M84 59h12M84 65h9M108 59h12M108 65h9" className="ss-book-line" />
      </g>
      {[[132, 34, 750], [160, 22, 900], [188, 34, 1050]].map(([x, y, d]) => (
        <g key={x} className="ss-pop" style={{ '--d': `${d}ms` }}>
          <g className="ss-fly" style={{ '--d': `${d}ms`, '--fx': `${102 - x}px`, '--fy': `${60 - y}px` }}>
            <path d={star(x, y, 10)} className="ss-star" />
          </g>
        </g>
      ))}
    </g>
  )
}
function EmpPart() {
  return (
    <g className="ss-prop">
      <g className="ss-pop" style={{ '--d': '550ms' }}>
        {/* a job ad that asks for skills */}
        <rect x="452" y="14" width="112" height="52" rx="10" className="ss-ad" />
        <rect x="462" y="24" width="18" height="13" rx="3" fill="#0a6c62" />
        <path d="M466 24v-3h10v3" fill="none" stroke="#0a6c62" strokeWidth="2" />
        <rect x="486" y="25" width="62" height="6" rx="3" className="ss-ad-line" />
        <rect x="486" y="35" width="40" height="5" rx="2.5" className="ss-ad-line soft" />
      </g>
      {[478, 506, 534].map((x, i) => (
        <circle key={x} cx={x} cy="53" r="7" className="ss-slot ss-pop" style={{ '--d': `${850 + i * 150}ms` }} />
      ))}
    </g>
  )
}

const SLOW = 1.4                                         // = --ss-k in index.css (2 Dec: "a bit quick")
const PLAY_MS = 6200 * SLOW, REST_MS = 5000             // one run with the talk, then time to read it
const still = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

export default function StartScene({ role = 'student' }) {
  const label = LABELS[role] || LABELS.student
  const talk = TALK[role] || TALK.student
  const [run, setRun] = useState(0)
  const [held, setHeld] = useState(false)       // paused by a click
  const [hover, setHover] = useState(false)     // paused while the pointer is on it
  const paused = held || hover
  // time already played in this run, so a pause keeps its place and the loop restarts only after a full run + rest
  const played = useRef(0), since = useRef(0)
  useEffect(() => { played.current = 0 }, [run])
  useEffect(() => {
    if (paused || still()) return
    since.current = performance.now()
    const t = setTimeout(() => setRun(r => r + 1), Math.max(0, PLAY_MS + REST_MS - played.current))
    return () => { clearTimeout(t); played.current += performance.now() - since.current }
  }, [paused, run])
  return (
    <div className="start-scene relative mt-4 flex min-h-0 flex-col items-center justify-center md:mt-6 md:flex-1">
      <button type="button" onClick={() => setHeld(h => !h)} onMouseEnter={() => setHover(true)} onMouseLeave={() => setHover(false)}
        aria-pressed={held} aria-label={held ? 'Play the SkillMap intro animation' : 'Pause the SkillMap intro animation'}
        className={`ss-stage flex h-full max-h-80 w-full min-h-0 cursor-pointer items-center justify-center rounded-panel ${paused ? 'paused' : ''}`}>
      <svg key={run} viewBox="44 0 552 240" className="h-auto max-h-80 w-full md:h-full" aria-hidden="true" focusable="false">
        {/* the mark: tile, folded map, route; the map starts big and flat under the two and folds into place */}
        <rect x={LOGO.x} y={LOGO.y} width={48 * LOGO.s} height={48 * LOGO.s} rx={11 * LOGO.s} className="ss-tile ss-pop" style={{ '--d': '2250ms' }} />
        <g transform={`translate(${LOGO.x} ${LOGO.y}) scale(${LOGO.s}) translate(6 5) scale(.75)`}>
          <g className="ss-fold-in">
            <path d="m6 19 12-6 12 6 12-6v25l-12 5-12-6-12 6Z" className="ss-map" />
            <path d="M18 13v24l12 6V19Z" className="ss-map-mid" />
          </g>
          <path d="M12 26c8-11 15 15 24-1" pathLength="100" className="ss-route" />
          <circle cx="12" cy="26" r="3" className="ss-end ss-pop" style={{ '--d': '3000ms' }} />
          <circle cx="36" cy="25" r="3.6" className="ss-end hollow ss-pop" style={{ '--d': '3100ms' }} />
          <circle cx="12" cy="7" r="4" className="ss-head ss-pop" style={{ '--d': '2250ms' }} />
          <circle cx="36" cy="7" r="4" className="ss-head ss-pop" style={{ '--d': '2250ms' }} />
        </g>
        <text x="320" y="200" textAnchor="middle" className="ss-word ss-in" style={{ '--d': '3250ms' }}>SkillMap</text>
        <text x="320" y="224" textAnchor="middle" className="ss-tag ss-tag-first">matches them by skills</text>
        <text x="320" y="224" textAnchor="middle" className="ss-tag ss-thanks">{talk.thanks}</text>

        {[[228, 30, 3300], [420, 96, 3450], [406, 158, 3600], [232, 152, 3750]].map(([x, y, d]) => (
          <path key={x} d={`M${x} ${y - 8}q1.5 6.5 8 8q-6.5 1.5-8 8q-1.5-6.5-8-8q6.5-1.5 8-8Z`} className="ss-pop ss-spark" style={{ '--d': `${d}ms` }} />
        ))}

        <GradPart />
        <EmpPart />
        <Mascot kind="grad" />
        <Mascot kind="emp" />
        <text x={POS.grad[0]} y="182" textAnchor="middle" className="ss-name ss-in" style={{ '--d': '250ms' }}>{label.grad}</text>
        <text x={POS.emp[0]} y="182" textAnchor="middle" className="ss-name ss-in" style={{ '--d': '350ms' }}>{label.emp}</text>

        {/* the talk: "you" first, then the other one */}
        <Bubble x={talk.you === 'grad' ? 152 : POS.emp[0]} lines={talk[talk.you]} d="4500ms" />
        <Bubble x={talk.you === 'grad' ? POS.emp[0] : 152} lines={talk[talk.you === 'grad' ? 'emp' : 'grad']} d="5100ms" />
      </svg>
      </button>
      {/* phones: the bubbles would be too small to read, so the talk is one line of normal text under the picture */}
      <p className="ss-talk-line" aria-hidden="true">
        <b>{talk[talk.you][0]}</b> {talk[talk.you][1]}
      </p>
    </div>
  )
}
