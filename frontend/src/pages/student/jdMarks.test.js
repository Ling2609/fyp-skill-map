// 29 Nov: the job ad highlights match the skills the skill gap counts (jdMarks.js)
import { describe, expect, it } from 'vitest'
import { markRanges } from './jdMarks'

const marked = (text, skills, whole) => markRanges(text, skills, whole).map(([s, e, k]) => `${text.slice(s, e)}:${k}`)

describe('job ad highlights', () => {
  it('marks a skill by its name, whole words only', () => {
    expect(marked('Strong SQL and MySQL', [{ name: 'SQL', kind: 'h' }])).toEqual(['SQL:h'])
  })
  it('marks each part of an either-or skill', () => {
    expect(marked('A Cisco certification (e.g., CCNA, CCNP) is a bonus', [{ name: 'CCNA or CCNP', kind: 'm' }]))
      .toEqual(['CCNA:m', 'CCNP:m'])
  })
  it('keeps a name whole when the ad has it elsewhere ("TCP/IP" never becomes "IP")', () => {
    const one = 'configure IP addressing and VLANs', two = 'networking (TCP/IP, subnets)'
    expect(marked(one, [{ name: 'TCP/IP', kind: 'm' }], `${one} | ${two}`)).toEqual([])
    expect(marked(two, [{ name: 'TCP/IP', kind: 'm' }], `${one} | ${two}`)).toEqual(['TCP/IP:m'])
  })
  it('uses the short form of a vendor name', () => {
    expect(marked('Spark Structured Streaming or Beam also considered', [{ name: 'Apache Beam', kind: 'm' }])).toEqual(['Beam:m'])
  })
  it('finds the words inside the skill\'s own quote, or its initials', () => {
    const ad = 'Identity & access management (password resets, MFA, account lockouts)'
    expect(marked(ad, [{ name: 'Multi-factor authentication', quote: 'password resets, MFA, account lockouts', kind: 'm' }])).toEqual(['MFA:m'])
    const ad2 = 'Experience in design, deployment and support of network solutions'
    expect(marked(ad2, [{ name: 'Network deployment', quote: ad2, kind: 'h' }])[0]).toMatch(/deployment/)
  })
  it('never marks a common word outside the skill\'s own sentence', () => {
    const ad = 'Our network is large. | We value support of network solutions.'
    const got = marked(ad, [{ name: 'Network support', quote: 'support of network solutions', kind: 'm' }])
    expect(got).toEqual(['support of network:m'])
  })
  it('ignores no-break spaces from the assistant', () => {
    expect(markRanges('Kafka Streams in production', [{ name: 'Kafka Streams', kind: 'h' }])).toEqual([[0, 13, 'h']])
  })
})
