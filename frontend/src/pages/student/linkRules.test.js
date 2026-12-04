import { describe, expect, it } from 'vitest'
import { linkOk } from './linkRules'
import table from '../../../../shared/link-cases.json'

// 4 Dec (audit): backend/tests/test_link_rules.py reads the same table, so the page and the server agree on every case
describe('link rules match the server', () => {
  it.each(table.cases)('$field "$url" -> ok $ok', ({ field, url, ok }) => {
    expect(linkOk(field, url)).toBe(ok)
  })
})
