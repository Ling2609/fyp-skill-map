// 19 Oct (E6, her layout G1): what the ad asks for besides skills, as short pills in one full-width row of the job
// header. Read by fixed rules (backend app/services/ad_requirements.py) and checked on 30 unseen live ads. Short
// labels only: the full sentences stay in the description, and each pill's tooltip shows the ad's own words.
// Citizenship is not shown (E6 found 0 of 2 real cases). Display only: nothing here changes the % or the ranking.

const FIELD_MAX = 100
const LANG_MAX = 3

// 19 Oct (her review, mock-up C2-blue A): a faint blue tint so the row is seen at a glance, but dark text, round ends
// and no arrow, so it doesn't look like the clickable chips (blue text, white, "→")
const pillCls = 'text-xs text-slate-800 bg-blue-50 border border-blue-100 px-2.5 py-1 rounded-full'

export function AdRequirementPills({ req, className = '' }) {
  if (!req) return null
  const pills = []
  if (req.qualification) pills.push({ key: 'q', text: req.qualification.level === 'phd' ? 'PhD' : req.qualification.level === 'other' ? req.qualification.name : `${req.qualification.name} or above`, quote: req.qualification.quote })
  if (req.field) {
    const f = req.field.field
    pills.push({ key: 'f', text: f.length > FIELD_MAX ? `${f.slice(0, FIELD_MAX).replace(/[\s,]+\S*$/, '')}…` : f, quote: req.field.quote })
  }
  // 1 Dec (her review: very long values made the header tall): more than 3 languages show as "A, B, C +4 more"
  if (req.languages) {
    const ls = req.languages.languages
    pills.push({ key: 'l', text: ls.length > LANG_MAX ? `${ls.slice(0, LANG_MAX).join(', ')} +${ls.length - LANG_MAX} more` : ls.join(', '),
      full: ls.join(', '), quote: req.languages.quote })
  }
  if (pills.length === 0) return null
  return (
    <div className={className || 'flex flex-wrap items-center gap-1.5 mt-4 pt-4 border-t border-slate-200'}>
      <span className="text-xs font-medium text-slate-700 mr-1">The ad asks for</span>
      {pills.map(p => (
        // 1 Dec: one line each from 640px (.ad-pill, ends with "…"); the hover text always has the whole value
        <span key={p.key} className={`ad-pill ${pillCls}`}
          title={[p.full || p.text, p.quote ? `From the ad: “${p.quote}”` : ''].filter(Boolean).join(' · ')}>{p.text}</span>
      ))}
    </div>
  )
}

// 1 Dec (her review: pills cut with "…" beside empty space): in the job description card, what the ad asks for is a
// short list, one requirement per line with its label and its full text, wrapping as needed. The hover text quotes the ad.
export function AdRequirementList({ req }) {
  if (!req) return null
  const rows = []
  if (req.qualification) rows.push({ key: 'q', label: 'Qualification', quote: req.qualification.quote,
    text: req.qualification.level === 'phd' ? 'PhD' : req.qualification.level === 'other' ? req.qualification.name : `${req.qualification.name} or above` })
  if (req.field) rows.push({ key: 'f', label: 'Field of study', text: req.field.field, quote: req.field.quote })
  if (req.languages) rows.push({ key: 'l', label: req.languages.languages.length === 1 ? 'Language' : 'Languages', text: req.languages.languages.join(', '), quote: req.languages.quote })
  if (rows.length === 0) return null
  return (
    <section className="jd-req" aria-label="What the ad asks for">
      <p className="jd-req-h">The ad asks for</p>
      <dl>
        {rows.map(r => (
          <div key={r.key} title={r.quote ? `From the ad: “${r.quote}”` : undefined}>
            <dt>{r.label}</dt><dd>{r.text}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

// "MYR 108000 - MYR 144000" a year -> "about RM 9,000 - 12,000 a month" (rounded to the nearest 100)
function perMonth(amount) {
  const nums = (amount.match(/\d[\d,]*(?:\.\d+)?\s?k?/gi) || []).map(n => {
    const v = parseFloat(n.replace(/,/g, ''))
    return /k/i.test(n) ? v * 1000 : v
  }).filter(v => v >= 1000)
  if (!nums.length) return ''
  const fmt = v => (Math.round(v / 12 / 100) * 100).toLocaleString('en-GB')
  return `about RM ${nums.map(fmt).join(' - ')} a month`
}

// The salary written in the ad text, for a job whose salary field is empty (her finding, 19 Oct)
export function SalaryFromAd({ salary }) {
  if (!salary) return null
  const per = salary.period === 'year' ? ' a year' : salary.period === 'month' ? ' a month' : ''
  const monthly = salary.period === 'year' ? perMonth(salary.salary) : ''
  return (
    <span title={salary.quote ? `From the ad: “${salary.quote}”` : undefined}>
      <span className="text-green-700 font-medium">{salary.salary}{per}</span>
      <span className="text-gray-500"> (from the ad){monthly ? ` · ${monthly}` : ''}</span>
    </span>
  )
}
