// 1 Dec (her review: a sentence must never contradict the numbers beside it, e.g. "no one was selected" on a job where
// someone was accepted). Each note is chosen from the row's real data; when a fact is unknown, nothing is claimed.
// job_stats.accepted = applicants accepted on this job (on a Not-selected row, this student is not among them).

const others = (n) => (n === 1 ? 'another applicant' : `${n} other applicants`)

// The employer's account was deleted (on their request) while this application was still waiting (30 Nov)
export default function EmployerLeft({ r }) {
  const n = r.job_stats?.accepted
  const head = <b className="font-semibold">{r.company} left SkillMap, so this job closed.</b>
  if (n > 0) return <>{head} They had already accepted {others(n)}, but left before deciding on yours.</>
  if (n === 0) return <>{head} They left before choosing anyone, so no one was selected.</>
  return <>{head} They left before deciding on your application.</>
}

// The employer closed the job as "not filling" (employer.py close_or_reopen). They may still have accepted someone
// earlier (hired fewer than planned), so "No one was selected" is only said when no one was accepted.
export function JobCancelled({ r }) {
  const n = r.job_stats?.accepted
  if (n > 0) return <><b className="font-semibold">The job was closed.</b> {r.company} accepted {others(n)} and stopped hiring for it, so you were not selected.</>
  if (n === 0) return <><b className="font-semibold">The job was closed without being filled.</b> No one was selected.</>
  return <><b className="font-semibold">The job was closed.</b> You were not selected.</>
}

// Accepted, then the employer left. Contact details are shown to the employer from Shortlisted on (employer.py
// CONTACT_STATUSES; EmployerView.jsx shows the email always, phone / city / start month only when filled in).
// "From" is the real step: the shortlist date when there is one, else the acceptance.
export function AcceptedLeft({ r }) {
  const short = r.progress?.steps?.find(s => s.key === 'shortlisted')?.at
  const since = short ? 'when they shortlisted you' : 'when they accepted you'
  return <>{r.company} has left SkillMap. SkillMap showed them your contact details {since} (your email, and your phone, city and start date if you added them), so any next steps come from them directly.</>
}
