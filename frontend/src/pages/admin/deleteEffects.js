// 1 Dec (her review: be transparent, no fixed sentences). What deleting THIS employer changes, built from the counts
// the backend returns (admin.py _employer_effects, the same rules the deletion applies). A part that doesn't apply
// is left out; nothing is claimed that the numbers don't show.

const n = (count, one, many = `${one}s`) => `${count} ${count === 1 ? one : many}`
const list = (items) => (items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`)

// Before: the confirmation form. e = { jobs, open_jobs, waiting, decided, invitations, has_website, has_ssm }
export function willHappen(e) {
  const removed = ['name', 'email', 'username', 'password', ...(e.has_website ? ['website'] : []), ...(e.has_ssm ? ['SSM number'] : [])]
  const out = [`This cannot be undone. Their ${list(removed)} are removed, so they cannot sign in.`]
  if (e.jobs === 0) {
    out.push('They have posted no jobs, so no student is affected.')
    return out
  }
  out.push(e.open_jobs === 0 ? 'None of their jobs is open.' : `${n(e.open_jobs, 'open job')} will close.`)
  if (e.waiting > 0) out.push(`${n(e.waiting, 'applicant')} still waiting will see Not selected, with the reason that the employer left SkillMap.`)
  if (e.invitations > 0) out.push(`${n(e.invitations, 'unanswered invitation')} will be withdrawn.`)
  const kept = [n(e.jobs, 'job ad'), ...(e.decided > 0 ? [n(e.decided, 'decided application')] : [])]
  out.push(`The company name stays on ${list(kept)}, so students' records stay complete.`)
  return out
}

// After: the message once it is done, from the counts the deletion itself returned
export function happened(name, e) {
  const parts = []
  if (e?.open_jobs > 0) parts.push(`${n(e.open_jobs, 'job')} closed`)
  if (e?.waiting > 0) parts.push(`${n(e.waiting, 'applicant')} told`)
  if (e?.invitations > 0) parts.push(`${n(e.invitations, 'invitation')} withdrawn`)
  return `${name}'s account was deleted.${parts.length ? ` ${list(parts)}.` : ''}`
}
