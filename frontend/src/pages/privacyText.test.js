// 30 Nov (audit): each version of the privacy notice is made from the one before by swapping sentences; a swap whose
// old sentence was reworded would do nothing, silently. These check the newest version really says what changed.
import { describe, expect, it } from 'vitest'
import { VERSIONS } from './privacyText'

const text = (v, lang) => JSON.stringify(v.text.sections[lang])

describe('privacy notice versions', () => {
  it('the newest version says how each role deletes an account', () => {
    expect(text(VERSIONS[0], 'en')).toContain('**Students:** Account settings → Delete account')
    expect(text(VERSIONS[0], 'en')).toContain('**Employers:** email the career office')
    expect(text(VERSIONS[0], 'ms')).toContain('**Majikan:** e-mel pejabat kerjaya')
    expect(text(VERSIONS[0], 'en')).not.toContain('its data: Account settings → Delete account.')
  })
  it('the newest version gives the failed sign-in retention the daily tidy uses', () => {
    expect(text(VERSIONS[0], 'en')).toContain('a failed sign-in record is deleted after one day')
    expect(text(VERSIONS[0], 'ms')).toContain('dipadam selepas satu hari')
  })
  it('the newest version tells people about the server\'s request log and how it is limited', () => {
    expect(text(VERSIONS[0], 'en')).toContain('**technical log of requests**')
    expect(text(VERSIONS[0], 'en')).toContain('the oldest entries are overwritten')
    expect(text(VERSIONS[0], 'ms')).toContain('**log teknikal permintaan**')
    expect(text(VERSIONS.find(v => v.date === '2026-11-30'), 'en')).not.toContain('technical log')
  })
  it('the newest version names the one sign-in cookie and what it is not used for (5 Dec)', () => {
    expect(text(VERSIONS[0], 'en')).toContain('**one cookie**, only to keep you signed in')
    expect(text(VERSIONS[0], 'en')).toContain('not used for tracking or advertising')
    expect(text(VERSIONS[0], 'ms')).toContain('**satu kuki**')
    expect(text(VERSIONS.find(v => v.date === '2026-11-30'), 'en')).not.toContain('cookie')
  })
  it('older versions keep the text people agreed to', () => {
    const v1127 = VERSIONS.find(v => v.date === '2026-11-27')
    expect(text(v1127, 'en')).toContain('its data: Account settings → Delete account.')
  })
  it('versions are newest first, with no repeated date', () => {
    const dates = VERSIONS.map(v => v.date)
    expect([...dates].sort().reverse()).toEqual(dates)
    expect(new Set(dates).size).toBe(dates.length)
  })
})
