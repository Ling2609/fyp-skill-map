// The three admin decisions that open the reason pop-up (ReasonDialog). Approve needs no reason and no pop-up.
export const DECISIONS = {
  // 30 Nov (audit: employers had no way to delete their account): on the employer's request, by email to the career
  // office. Their personal details go; the company name and the records students rely on stay (admin.py delete_employer)
  'delete-employer': {
    title: name => `Delete ${name}'s account?`,
    // 1 Dec (her review: no fixed sentences): the consequences are THIS employer's, counted by the backend first
    // (GET /admin/users/{id}/delete-employer -> deleteEffects.js willHappen); the form waits for them
    message: null, preview: true,
    example: 'Employer asked by email on 30 Nov',
    action: 'Delete account', required: true, danger: true,
  },
  deactivate: {
    title: name => `Deactivate ${name}?`,
    // 1 Dec (her review: no fixed sentences): what really happens to THIS kind of account (auth.py signs out on the
    // next request; employer_availability.py hides a deactivated employer's jobs; employer.py drops inactive students
    // from "graduates who fit")
    message: u => `They are signed out the next time they use SkillMap and cannot sign in. ${u.role === 'employer'
      ? "Their jobs stop showing to students and cannot take applications; applications already made stay as they are."
      : 'Employers stop seeing them among graduates who fit.'} Nothing is deleted, and you can reactivate the account later.`,
    example: 'Duplicate account',
    action: 'Deactivate account', required: true, danger: true,
  },
  reactivate: {
    title: name => `Reactivate ${name}?`,
    message: u => `They can sign in again with their existing password. ${u.role !== 'employer'
      ? 'Employers can see them again if their profile is set to visible.'
      : u.employer_status === 'approved' ? 'Their open jobs show to students again.'
      : "Their jobs stay hidden from students until the employer is approved."}`,
    example: 'Student asked to keep this account',
    action: 'Reactivate account', required: true, danger: false,
  },
  reject: {
    title: name => `Reject ${name}?`,
    message: "They can still sign in but cannot post jobs. You can approve them later.",
    example: 'Company not registered with SSM',
    action: 'Reject employer', required: false, danger: true,
  },
}
