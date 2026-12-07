import { Busy } from './components/Spinner'
import { SESSION_EXPIRED } from './api'
import ConfirmationDialog from './components/ConfirmationDialog'
import { Fragment, lazy, Suspense, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Routes, Route, Navigate, ScrollRestoration, useLocation, useNavigate } from 'react-router-dom'
import { SidebarProvider } from './components/SidebarContext'
import { useAuth } from './context/useAuth'
import PrivacyUpdate from './components/PrivacyUpdate'
import ErrorBoundary from './components/ErrorBoundary'
import Sidebar from './components/Sidebar'
import { ToastBox } from './components/ToastBox'
// 13 Oct (audit: one 759 kB file): each page's code loads when it is first opened, so a student never downloads the
// admin or employer pages, and the sign-in page opens faster. The sign-in pages stay in the first file.
import Register from './pages/auth/Register';
import Login from './pages/auth/Login';
import ForgotPassword from './pages/auth/ForgotPassword'
import VerifyEmail from './pages/auth/VerifyEmail'
const Dashboard = lazy(() => import('./pages/student/Dashboard'))
const Recommend = lazy(() => import('./pages/student/Recommend'))
const JobDetail = lazy(() => import('./pages/student/JobDetail'))
const Chatbot = lazy(() => import('./pages/student/Chatbot'))
const MyPlans = lazy(() => import('./pages/student/MyPlans'))
const GithubCallback = lazy(() => import('./pages/student/GithubCallback'))
const MyProfile = lazy(() => import('./pages/student/MyProfile'))
const StudySetup = lazy(() => import('./pages/student/StudySetup'))
const AccountSettings = lazy(() => import('./pages/AccountSettings'))
const AdminDashboard = lazy(() => import('./pages/admin/AdminDashboard'))
const AdminUsers = lazy(() => import('./pages/admin/AdminUsers'))
const AdminAcademic = lazy(() => import('./pages/admin/AdminAcademic'))
const AdminWorkshop = lazy(() => import('./pages/admin/AdminWorkshop'))
const SavedWorkshopProposals = lazy(() => import('./pages/admin/SavedWorkshopProposals'))
const EmployerHome = lazy(() => import('./pages/employer/EmployerHome'))
const EmployerJobs = lazy(() => import('./pages/employer/EmployerJobs'))
const PostJob = lazy(() => import('./pages/employer/PostJob'))
const Applicants = lazy(() => import('./pages/employer/Applicants'))
const ApplicantProfile = lazy(() => import('./pages/employer/ApplicantProfile'))
const MyApplications = lazy(() => import('./pages/student/MyApplications'))
const EmployerPreview = lazy(() => import('./pages/student/EmployerPreview'))
const ProfilePrivacy = lazy(() => import('./pages/student/ProfilePrivacy'))
const Privacy = lazy(() => import('./pages/Privacy'))
const NotFound = lazy(() => import('./pages/NotFound'))

function RoleRoute({ children, roles }) {
  const { user, loading, serverDown, retrying, retryConnection } = useAuth()
  const { pathname, search } = useLocation()
  if (loading) return null
  if (!user && serverDown) return (
    <div className="min-h-[calc(100dvh-var(--bar-h))] flex items-center justify-center bg-slate-100 p-4">
      <div className="bg-white rounded-xl shadow p-6 text-center max-w-sm">
        <p className="font-semibold text-slate-800">Cannot connect to SkillMap</p>
        <p className="text-sm text-slate-500 mt-1">You are still signed in. Check your internet connection, then select Retry.</p>
        <button type="button" onClick={retryConnection} disabled={retrying} aria-busy={retrying}
          className="mt-4 px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-65"><span role="status">{retrying ? <Busy>Retrying…</Busy> : 'Retry'}</span></button>
      </div>
    </div>
  )
  // 8 Dec (exploratory testing P2): Sign in opens this page again afterwards (returnTo.js)
  if (!user) return <Navigate to="/login" replace state={{ from: pathname + search }} />
  // 22 Oct (her review of the browser test): say why she was brought back, instead of a silent jump to the Dashboard
  if (roles && !roles.includes(user.role)) return <Navigate to="/dashboard" replace state={{ notFor: roles }} />
  // An employer the career office hasn't approved only sees their status (on /dashboard) and account settings
  if (user.role === 'employer' && user.employer_status !== 'approved' && !['/dashboard', '/account'].includes(pathname)) return <Navigate to="/dashboard" replace />
  // First sign-in setup (8 Oct): a student without a programme picks one before anything else
  // 10 Oct: also a student whose programme has intakes but who hasn't picked one (each intake has its own module list)
  if (user.role === 'student' && (!user.programme_id || user.needs_study) && pathname !== '/setup') return <Navigate to="/setup" replace />
  return children
}

// One /dashboard address for everyone (Login goes there); each role sees its own home (7 Oct)
function Home() {
  const { user } = useAuth()
  const page = user?.role === 'admin' ? <AdminDashboard />
    : user?.role === 'employer' ? <EmployerHome />      // 12 Oct: the employer dashboard, or "waiting for approval"
    : <Dashboard />
  return <>{page}<NotForYou /></>
}

// After a page meant for another role: a short note at the bottom that fades after a few seconds (Nielsen's heuristic
// 9: say plainly what happened). Shown once; reloading the Dashboard doesn't bring it back.
const WHO = { student: 'students', employer: 'employers', admin: 'the career office' }
function NotForYou() {
  const { state, pathname } = useLocation()
  const navigate = useNavigate()
  const [roles] = useState(() => state?.notFor)
  const [open, setOpen] = useState(!!roles)
  useEffect(() => {
    if (!roles) return
    navigate(pathname, { replace: true, state: null })
    const t = setTimeout(() => setOpen(false), 6000)
    return () => clearTimeout(t)
  }, [])   // eslint-disable-line react-hooks/exhaustive-deps
  if (!open) return null
  const who = roles.map(r => WHO[r] || r).join(' and ')
  return (
    // 29 Nov (her review: packed): one short line. 5 Dec: the same toast box as every other
    <ToastBox info text={`That page is for ${who}. Here is your Dashboard.`} onClose={() => setOpen(false)} />
  )
}

// 7 Dec (exploratory testing X03): any other address. Signed in, the message sits inside the usual menu, so the
// way back is where it always is; signed out (or while the sign-in check is still running) it stands alone.
function NotFoundRoute() {
  const { user, loading } = useAuth()
  if (loading) return null
  return user ? <Layout><NotFound signedIn /></Layout> : <NotFound signedIn={false} />
}

function Layout({ children }) {
  return (
    <div className="flex min-h-screen">
      {/* no background here: the body's soft colour wash (index.css --grad-page) shows through, as in the mock */}
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-50 focus:rounded-full focus:bg-accent focus:px-4 focus:py-2.5 focus:font-bold focus:text-on-accent">Skip to content</a>
      <Sidebar />
      <PrivacyUpdate />
      {/* 20 Nov: the menu is a fixed sidebar (rail under 1280px), so the page column starts beside it and the page
          itself never scrolls: only the lists inside the cards do. Phones: a slim top bar and a bottom tab bar
          (index.css .app-main, --bar-h) */}
      <main id="main" tabIndex={-1} className="app-main">
        {children}
      </main>
    </div>
  )
}

// 23 Oct (bug sweep): React Router keeps the SAME page open when two addresses use the same page (Edit job → Post a
// Job; one applicant → "Next to review"), so an answer for the old address could fill the new one (job 7's ad in a
// new post; applicant 5 shown at /applications/6). A new address now opens a fresh page.
function Fresh({ children }) {
  const { pathname } = useLocation()
  return <Fragment key={pathname}>{children}</Fragment>
}

function Logout() {
  const { logout } = useAuth()
  const { state } = useLocation()
  const navigate = useNavigate()
  const started = useRef(false)

  useEffect(() => {
    if (started.current) return
    started.current = true
    if (state?.logout === true) {
      try { sessionStorage.clear() } catch { /* storage blocked */ }
      logout()
    }
    const reason = state?.expiredReason
    // 8 Dec (P2): a session that ran out on a page goes back to that page after signing in again
    navigate(reason ? `/login?expired=${reason}` : '/login', { replace: true, state: state?.from ? { from: state.from } : undefined })
  }, [logout, navigate, state])
  return null
}

function AppRoutes() {
  const { pathname } = useLocation()
  return (
    // 30 Nov (audit): a page that fails shows "This page couldn't load · Reload", not a blank screen
    <ErrorBoundary resetKey={pathname}>
    {/* fallback null: a page's code arrives in well under a second, too short to need a loading sign (NN/g) */}
    <Suspense fallback={null}>
    <Routes>
      <Route path="/" element={<Navigate to="/login" />} />
      <Route path="/register" element={<Register />} />
      <Route path="/logout" element={<Logout />} />
      <Route path="/login" element={<Login />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/verify-email" element={<VerifyEmail />} />
      <Route path="/privacy" element={<Privacy />} />
      <Route path="/dashboard" element={<RoleRoute><Layout><Home /></Layout></RoleRoute>} />
      <Route path="/admin/users" element={<RoleRoute roles={['admin']}><Layout><AdminUsers /></Layout></RoleRoute>} />
      <Route path="/admin/academic" element={<RoleRoute roles={['admin']}><Layout><AdminAcademic /></Layout></RoleRoute>} />
      <Route path="/admin/workshop/proposals" element={<RoleRoute roles={['admin']}><Layout><SavedWorkshopProposals /></Layout></RoleRoute>} />
      <Route path="/admin/workshop" element={<RoleRoute roles={['admin']}><Layout><AdminWorkshop /></Layout></RoleRoute>} />
      <Route path="/employer/post" element={<RoleRoute roles={['employer']}><Layout><Fresh><PostJob /></Fresh></Layout></RoleRoute>} />
      <Route path="/employer/jobs" element={<RoleRoute roles={['employer']}><Layout><EmployerJobs /></Layout></RoleRoute>} />
      <Route path="/employer/graduates/:studentId" element={<RoleRoute roles={['employer']}><Layout><Fresh><ApplicantProfile /></Fresh></Layout></RoleRoute>} />
      <Route path="/employer/jobs/:jobId/edit" element={<RoleRoute roles={['employer']}><Layout><Fresh><PostJob /></Fresh></Layout></RoleRoute>} />
      <Route path="/employer/jobs/:jobId" element={<RoleRoute roles={['employer']}><Layout><Applicants /></Layout></RoleRoute>} />
      <Route path="/employer/applications/:appId" element={<RoleRoute roles={['employer']}><Layout><Fresh><ApplicantProfile /></Fresh></Layout></RoleRoute>} />
      <Route path="/applications" element={<RoleRoute roles={['student']}><Layout><MyApplications /></Layout></RoleRoute>} />
      <Route path="/setup" element={<RoleRoute roles={['student']}><StudySetup /></RoleRoute>} />
      <Route path="/modules" element={<Navigate to="/profile?tab=modules" replace />} />
      <Route path="/recommend" element={<RoleRoute roles={['student']}><Layout><Recommend /></Layout></RoleRoute>} />
      <Route path="/jobs/:jobId" element={<RoleRoute><Layout><JobDetail /></Layout></RoleRoute>} />
      {/* 21 Oct: what the employer will see, before applying (/jobs/:jobId/check) and from My Profile (/profile/preview) */}
      <Route path="/jobs/:jobId/check" element={<RoleRoute roles={['student']}><Layout><EmployerPreview /></Layout></RoleRoute>} />
      <Route path="/my-plans" element={<RoleRoute roles={['student']}><Layout><MyPlans /></Layout></RoleRoute>} />
      <Route path="/chatbot" element={<RoleRoute roles={['student']}><Layout><Chatbot /></Layout></RoleRoute>} />
      {/* 8 Oct: My Profile and Skill Profile are one page; the old /my-profile address still works */}
      <Route path="/profile" element={<RoleRoute roles={['student']}><Layout><MyProfile /></Layout></RoleRoute>} />
      <Route path="/profile/preview" element={<RoleRoute roles={['student']}><Layout><EmployerPreview /></Layout></RoleRoute>} />
      <Route path="/profile/settings" element={<RoleRoute roles={['student']}><Layout><ProfilePrivacy /></Layout></RoleRoute>} />
      <Route path="/my-profile" element={<Navigate to="/profile" replace />} />
      <Route path="/github/callback" element={<RoleRoute roles={['student']}><GithubCallback /></RoleRoute>} />
      <Route path="/account" element={<RoleRoute><Layout><AccountSettings /></Layout></RoleRoute>} />
      <Route path="*" element={<NotFoundRoute />} />
    </Routes>
    </Suspense>
    </ErrorBoundary>
  )
}

function SessionExpiredDialog() {
  const [reason, setReason] = useState('')
  const navigate = useNavigate()
  useLayoutEffect(() => {
    const handleExpiry = event => {
      event.preventDefault()
      setReason(event.detail)
    }
    window.addEventListener(SESSION_EXPIRED, handleExpiry)
    return () => window.removeEventListener(SESSION_EXPIRED, handleExpiry)
  }, [])
  if (!reason) return null
  return (
    <ConfirmationDialog wording={{
      title: reason === 'deactivated' ? 'Account deactivated' : 'You’ve been signed out',
      message: reason === 'password' ? 'Your password changed. Please sign in again to continue.'
        : reason === 'deactivated' ? 'Contact the career office if you need help with your account.'
          : 'Your session expired. Please sign in again to continue.',
      confirmLabel: reason === 'deactivated' ? 'Return to sign in' : 'Sign in again',
      cancelLabel: null,
    }} onAnswer={() => {
      setReason('')
      navigate('/logout', { replace: true, state: { logout: true, expiredReason: reason,
        from: window.location.pathname + window.location.search } })
    }} />
  )
}

export default function App() {
  return (
    <SidebarProvider>
      {/* 26 Nov (her phone: a page opened scrolled to the middle or the end of the last one): a new page starts at the
          top; Back returns to where you were (React Router's own scroll restoration) */}
      <ScrollRestoration />
      <AppRoutes />
      <SessionExpiredDialog />
    </SidebarProvider>
  )
}