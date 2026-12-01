// 1 Dec: the employer's website as a safe link (http/https only) and its short name ("kayu.com.my"); null otherwise
export const siteOf = (url) => {
  try {
    const u = new URL(url)
    if (!/^https?:$/.test(u.protocol)) return null
    return { href: u.href, host: u.hostname.replace(/^www\./, '') }
  } catch { return null }
}
