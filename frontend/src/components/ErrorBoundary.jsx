// 30 Nov (audit): a page that throws while drawing, or a page's code file that is gone after a redeploy while a tab was
// open ("Failed to fetch dynamically imported module"), used to blank the whole screen. This shows a short message
// with Reload instead. A missing code file reloads the page once by itself, which fetches the new build.
// React only catches render errors in a class component (react.dev "Catching rendering errors with an error boundary").
import { Component } from 'react'

const STALE = /Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module|ChunkLoadError/i
const RELOADED = 'skillmap-chunk-reload'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error) {
    if (STALE.test(String(error?.message || error))) {
      // a new version was deployed: reload once to get it (the flag stops a loop if the file is really missing)
      let done = false
      try { done = sessionStorage.getItem(RELOADED) === '1'; sessionStorage.setItem(RELOADED, '1') } catch { /* storage blocked */ }
      if (!done) window.location.reload()
    }
  }

  componentDidMount() {
    // 30 Nov review: the page has loaded and stayed up, so the one automatic reload is available again for a later
    // redeploy in the same tab (an error within these seconds still shows the message, so a missing file can't loop)
    this.clearFlag = setTimeout(() => { try { sessionStorage.removeItem(RELOADED) } catch { /* storage blocked */ } }, 10000)
  }

  componentWillUnmount() {
    clearTimeout(this.clearFlag)
  }

  componentDidUpdate(prev) {
    // a different page: try again (the error belonged to the page that was left)
    if (prev.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null })
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div role="alert" className="min-h-[60dvh] flex items-center justify-center px-4">
        <div className="max-w-md w-full bg-white border border-slate-200 rounded-2xl px-6 py-6 text-center shadow-sm">
          <h1 className="text-lg font-semibold text-slate-900">This page couldn&apos;t load</h1>
          <p className="mt-1.5 text-sm text-slate-600">Something went wrong while showing it. Reloading usually fixes this; nothing you saved is lost.</p>
          <div className="mt-4 flex items-center justify-center gap-3">
            <button type="button" onClick={() => window.location.reload()} className="head-cta h-10 px-4 text-sm">Reload</button>
            <a href="/dashboard" className="acad-btn edit h-10 px-4 text-sm">Go to Dashboard</a>
          </div>
        </div>
      </div>
    )
  }
}
