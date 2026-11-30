// The three admin decisions that open the reason pop-up (ReasonDialog). Approve needs no reason and no pop-up.
export const DECISIONS = {
  // 30 Nov (audit: employers had no way to delete their account): on the employer's request, by email to the career
  // office. Their personal details go; the company name and the records students rely on stay (admin.py delete_employer)
  'delete-employer': {
    title: name => `Delete ${name}'s account?`,
    message: "This can't be undone. Their name, email, website and SSM number are removed and they can't sign in. Open jobs close, applicants still waiting are told, and unanswered invitations are withdrawn. The company name stays on past job ads and students' application records.",
    example: 'Employer asked by email on 30 Nov',
    action: 'Delete account', required: true, danger: true,
  },
  deactivate: {
    title: name => `Deactivate ${name}?`,
    message: "They are signed out at once and can't sign in. Nothing is deleted, and you can reactivate the account later.",
    example: 'Duplicate account',
    action: 'Deactivate account', required: true, danger: true,
  },
  reactivate: {
    title: name => `Reactivate ${name}?`,
    message: 'They can sign in again with their existing password.',
    example: 'Student asked to keep this account',
    action: 'Reactivate account', required: true, danger: false,
  },
  reject: {
    title: name => `Reject ${name}?`,
    message: "They can still sign in but can't post jobs. You can approve them later.",
    example: 'Company not registered with SSM',
    action: 'Reject employer', required: false, danger: true,
  },
}
