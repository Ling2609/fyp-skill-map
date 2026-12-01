// Where this run's evidence goes: Chromium in docs/evidence/e2e/, another browser in its own folder there
// (the same rule as playwright.config.js, which chooses the browser from BROWSER)
const BROWSER = (process.env.BROWSER || 'chromium').toLowerCase()
export const EVIDENCE = BROWSER === 'chromium' ? '../docs/evidence/e2e' : `../docs/evidence/e2e/${BROWSER}`

// The accounts backend/scripts/tools/setup_e2e.py creates (same password there)
export const PASSWORD = 'Orchid-Lantern-42'
export const STUDENT = 'e2e.student@example.com'
export const APPLICANT = 'e2e.applicant@example.com'
export const EMPLOYER = 'e2e.employer@example.com'
export const ADMIN = 'e2e.admin@example.com'

export async function signIn(page, email) {
  await page.goto('/login')
  await page.getByLabel('Username or Email').fill(email)
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await page.waitForURL('**/dashboard')
  // 1 Dec (her Firefox runs): going to another page while the Dashboard was still loading its data ("Loading your
  // dashboard…") made Firefox abort that navigation (NS_ERROR_FAILURE / NS_BINDING_ABORTED), and the tests after it
  // failed in turn. Wait until its requests have settled, as a person would; a page that keeps loading can't hold
  // the test up for more than 10 s
  await page.waitForLoadState('networkidle', { timeout: 10_000 }).catch(() => {})
  // 1 Dec (her 5th Firefox run): Firefox can still cancel the next page change it sees as interrupted
  // (NS_ERROR_FAILURE / NS_BINDING_ABORTED, never in the other browsers). Such a goto is tried once more; any other
  // error fails the test as before
  if (!page.__retryAborted) {
    const goto = page.goto.bind(page)
    page.goto = async (url, options) => {
      try { return await goto(url, options) } catch (e) {
        if (!/NS_ERROR_FAILURE|NS_BINDING_ABORTED/.test(String(e))) throw e
        return goto(url, options)
      }
    }
    page.__retryAborted = true
  }
}

// Evidence: a full-page screenshot named after the system test case it supports
export async function shot(page, name) {
  await page.screenshot({ path: `${EVIDENCE}/${name}.png`, fullPage: false, animations: 'disabled' })   // fades finished, so the picture shows the end state
}
