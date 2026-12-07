import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import api from '../../api'
import PageHeader from '../../components/PageHeader'
import BackLink from '../../components/BackLink'
import { errText } from '../student/profileUtils'
import { ApplicantCards, ApplicantHeading, VersionBar } from '../../components/EmployerView'
import { STATUSES, STATUS_CLS } from './statuses'
import { useStatusChange } from './statusChange'
import { CardSkeleton, LoadingLabel } from '../../components/Skeleton'
import { Busy } from '../../components/Spinner'
import InviteLabel from '../../components/InviteLabel'
import { ErrorNotice } from '../../components/ui'

// Employer > one applicant (11 Oct, batch 2; mock-up board 4). Their match for this job, each required skill with
// where it comes from (module, project, certificate), then the showcase: projects, strongest modules (grades only if
// the student allows it), certificates and awards.
// 12 Oct: also a graduate who fits one of the employer's jobs but hasn't applied (/employer/graduates/:studentId?job=):
// the same page without the status menu.
// 14 Oct (her rule; references.md "Contact details"): email, phone, city and start month only once the employer
// shortlists the applicant, so contacting someone always shows on SkillMap as a shortlist.

export default function ApplicantProfile() {
  const { appId, studentId } = useParams()
  const [params] = useSearchParams()
  const jobId = params.get('job')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [inviting, setInviting] = useState(false)
  const navigate = useNavigate()

  const [view, setView] = useState('sent')      // 21 Oct: the copy sent when applying, or the latest profile
  const url = appId ? `/employer/applications/${appId}?view=${view}` : `/employer/graduates/${studentId}?job_id=${jobId}`
  useEffect(() => {
    api.get(url).then(res => setData(res.data)).catch(err => setError(errText(err, "Could not load this profile.")))
  }, [url])

  // 12 Oct: Rejected / Accepted ask first; Shortlisted / Applied change at once with Undo (statusChange.jsx).
  // 14 Oct: reloaded after a change, because shortlisting shows the contact details (and undoing hides them)
  const status = useStatusChange((id, res) => {
    setData(d => ({ ...d, application: { ...d.application, status: res.status } }))
    api.get(url).then(r => setData(r.data)).catch(() => {})
  })
  // 12 Oct (her supervisor's point): a graduate who fits can be invited to apply; they decide, their email stays private
  const invite = () => {
    setInviting(true); setError('')
    api.post('/employer/invitations', { job_id: data.job.id, student_id: Number(studentId) })
      .then(res => setData(d => ({ ...d, invited_at: res.data.invited_at,
        invite: { state: 'invited', label: 'Invited', at: res.data.invited_at, invited_at: res.data.invited_at } })))
      .catch(err => setError(errText(err, "Could not send the invitation. Please try again.")))
      .finally(() => setInviting(false))
  }
  const s = data?.student, fit = data?.fit

  return (
    <div className="flex flex-col h-[calc(100dvh-var(--bar-h))]">
      {/* 21 Oct (her review: every back link the same, near the left edge) */}
      {data && (data.application
        ? <BackLink label={`Applicants for ${data.job.title}`} onClick={() => navigate(`/employer/jobs/${data.job.id}`)} />
        : <BackLink label={`Dashboard · fits ${data.job.title}`} onClick={() => navigate('/dashboard')} />)}
      {/* 21 Oct (her pick D): a thicker line, apart from the CV below */}
      <PageHeader strong>
        <div className="pb-4 flex items-end justify-between gap-4 max-sm:flex-wrap max-sm:gap-3">
          <div className="min-w-0 flex-1 max-sm:basis-full">
            {s ? <ApplicantHeading s={s} note={data.application && !s.contact ? 'Contact details (email, and phone if given) appear after you shortlist this applicant.' : ''} />
              : <h1 className="text-2xl font-semibold tracking-tight text-slate-900 mt-2">Applicant</h1>}
            {data && !data.application && <p className="text-xs text-slate-500 mt-2">
              They have not applied. Invite them to apply; their contact details appear only if you shortlist them.
            </p>}
          </div>
          {data?.application && (
            <div className="shrink-0 flex items-start gap-5 max-sm:w-full max-sm:flex-wrap max-sm:justify-between max-sm:gap-3">
            <label className="shrink-0 text-xs text-slate-500 flex flex-col gap-1">
              Status for this job
              <select value={data.application.status} disabled={status.busy === data.application.id}
                onChange={e => status.request({ id: data.application.id, name: s.name, status: data.application.status, job_title: data.job.title,
                  have: fit?.have, total: fit?.total }, e.target.value)}
                className={`text-sm font-semibold border rounded-lg px-3 py-1.5 ${STATUS_CLS[data.application.status]}`}>
                {STATUSES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </label>
            {/* 12 Oct: go on to the next application for this job still at Applied, without going back to the list */}
            {/* 30 Nov (her pick): two lines like "Status for this job", the label small and the name under it; after the
                status, as you decide on this applicant first and then move on */}
            {data.next_to_review && <Link to={`/employer/applications/${data.next_to_review.id}`} title={`Next to review: ${data.next_to_review.name}`}
              className="group min-w-0 max-w-56 max-sm:max-w-[55%] flex flex-col gap-1">
              <span className="text-xs text-blue-700">Next to review</span>
              {/* as tall as the status picker beside it, so both labels and both values sit on the same lines */}
              {/* a long name is cut with "…" (the full name is the tooltip); the › always shows */}
              <span className="h-9 flex items-center gap-1 text-sm font-semibold text-blue-700"><span className="truncate group-hover:underline">{data.next_to_review.name}</span><span aria-hidden="true">›</span></span></Link>}
            </div>
          )}
          {data && !data.application && (data.applied_application_id
            ? <Link to={`/employer/applications/${data.applied_application_id}`} className="shrink-0 text-sm font-medium text-blue-700 hover:underline">They applied: open the application</Link>
            : data.invite
              ? <InviteLabel invite={data.invite} className="text-sm px-3.5 py-2" />    /* 25 Oct: Invited / Declined / No reply */
              : <button onClick={invite} disabled={inviting || data.job.taking_applications === false}
                  className="shrink-0 px-4 py-2 text-sm font-medium rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-40">
                  {inviting ? <Busy>Inviting…</Busy> : data.job.taking_applications === false ? 'New applications paused' : 'Invite to apply'}
                </button>)}
        </div>
      </PageHeader>

      {/* 21 Oct (her review): three columns that fill the screen and end on one line; each card shows whole rows only
          (components/EmployerView). Narrow windows: one column and the page scrolls */}
      {data?.versions && <VersionBar versions={data.versions} onView={setView} name={s?.name} />}
      <div className="flex-1 min-h-0 overflow-y-auto lg:overflow-hidden flex flex-col">
        <ErrorNotice className="m-4 sm:mx-8">{error}</ErrorNotice>
        {!data && !error && (<div className="px-4 sm:px-8 py-5">
          <LoadingLabel>Loading the applicant…</LoadingLabel>
          <div className="grid lg:grid-cols-[1fr_23rem] gap-4"><CardSkeleton rows={6} /><CardSkeleton rows={5} /></div>
        </div>)}
        {data && <div className="max-lg:shrink-0 lg:flex-1 lg:min-h-0 mx-4 sm:mx-8 mt-3 mb-4 overflow-hidden emp-tile border border-slate-200 rounded-2xl"><ApplicantCards s={s} fit={fit} /></div>}
      </div>
      {status.ui}
    </div>
  )
}
