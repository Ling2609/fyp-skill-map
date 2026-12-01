import { describe, expect, it } from 'vitest'
import { siteOf } from './siteOf'

// 1 Dec: the employer's website link on Job Detail: only http(s), shown by its short name
describe('siteOf', () => {
  it('gives the link and a short name', () => {
    expect(siteOf('https://www.kayu.com.my/')).toEqual({ href: 'https://www.kayu.com.my/', host: 'kayu.com.my' })
    expect(siteOf('http://tropika.com.my/careers').host).toBe('tropika.com.my')
  })
  it('never links anything that is not a web address', () => {
    for (const bad of ['javascript:alert(1)', 'data:text/html,hi', 'kayu', '', null, undefined]) expect(siteOf(bad)).toBeNull()
  })
})
