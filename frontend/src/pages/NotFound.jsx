import { Link, useLocation } from 'react-router-dom'
import { Logo } from '../components/ui'

// 7 Dec (AI-assisted exploratory testing, X03): an address SkillMap doesn't have (a mistyped or old link) showed a
// blank page with no menu and no way back. It now says so and offers the way home: the Dashboard when signed in
// (shown inside the usual menu, App.jsx NotFoundRoute), else Sign in.
export default function NotFound({ signedIn }) {
  const { pathname } = useLocation()
  const home = signedIn ? { to: '/dashboard', text: 'Go to your Dashboard' } : { to: '/login', text: 'Go to Sign in' }
  return (
    <div className="flex min-h-[calc(100dvh-var(--bar-h))] items-center justify-center p-6">
      <div className="max-w-md rounded-2xl border border-line bg-white p-8 text-center shadow-card">
        {!signedIn && <div className="mb-5 flex justify-center"><Logo /></div>}
        <h1 className="m-0 text-xl font-bold text-ink">Page not found</h1>
        <p className="mt-2 mb-0 text-small text-muted">
          SkillMap has no page at <span className="break-all font-mono text-ink-soft">{pathname}</span>. The link may be
          mistyped or out of date.
        </p>
        <Link to={home.to} replace
          className="mt-6 inline-flex min-h-11 items-center rounded-full bg-accent px-5 font-semibold text-on-accent hover:bg-accent-strong">
          {home.text}
        </Link>
      </div>
    </div>
  )
}
