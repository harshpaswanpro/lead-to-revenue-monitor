// The leads and the weekly test, the same as weekly_alerts in src/leadfunnel/analysis.py.
export const nice = s => (s = s.replace(/_/g, ' '), s[0].toUpperCase() + s.slice(1))
export const num = n => Math.round(n).toLocaleString('en-US'), pct = v => (100 * v).toFixed(1) + '%'
export const show = (d, o) => d.toLocaleDateString('en-GB', { timeZone: 'UTC', ...o })
export const leads = D => D.leads.map((a, i) => { const d = new Date(Date.parse(D.first + 'T00:00Z') + a[0] * 864e5); return { i, d, s: a[1], days: a[2], rev: Math.max(0, a[3]), r: a[3] >= 0 ? 2 : a[2] >= 0 ? 1 : 0, m: d.getUTCMonth(), w: Math.floor(a[0] / 7) } })
export const score = (won, n, bw, bl) => { const p = (bw + won) / (bl + n), se = Math.sqrt(p * (1 - p) * (1 / n + 1 / bl)); return se ? (won / n - bw / bl) / se : 0 }
export function judge(D, wins) {
  const A = D.alerts, clean = []
  return D.weeks.map(([d, n], i) => {
    const won = wins[i], base = clean.slice(-A.baseline_weeks), bl = base.reduce((a, b) => a + b[0], 0), bw = base.reduce((a, b) => a + b[1], 0), o = { d, leads: n, won, rate: won / n, status: 'none' }
    if (n < A.min_leads) o.status = 'few'
    else if (base.length >= A.min_baseline_weeks) {
      o.expected = bw / bl; o.z = score(won, n, bw, bl); o.status = o.z < -A.z_limit ? 'low' : o.z > A.z_limit ? 'high' : 'normal'
      let lo = 0, hi = n; while (lo < n && score(lo, n, bw, bl) < -A.z_limit) lo++; while (hi > 0 && score(hi, n, bw, bl) > A.z_limit) hi--; o.lo = lo; o.hi = hi
    }
    if (o.status === 'normal' || o.status === 'none') clean.push([n, won]); return o
  })
}
export function views(D, L) {
  const months = [...new Set(L.map(l => l.m))].sort((a, b) => a - b), t = [7, 14, 30, 60, D.window]
  return { all: [{ name: 'All leads', has: () => true }], source: D.sources.map((s, i) => ({ name: nice(s), has: l => l.s === i })), month: months.map(m => ({ name: show(new Date(Date.UTC(2018, m, 1)), { month: 'long' }), has: l => l.m === m })), speed: t.map((x, i) => ({ name: i ? `${t[i - 1] + 1} to ${x} days` : `Within ${x} days`, has: l => l.days >= 0 && l.days <= x && (!i || l.days > t[i - 1]) })) }
}
export function worth(D, L, without) { const sum = D.sources.map(() => 0), n = D.sources.map(() => 0); for (const l of L) { n[l.s]++; if (l !== without) sum[l.s] += l.rev } return D.valued.map(s => { const i = D.sources.indexOf(s); return { s: i, name: nice(s), v: sum[i] / n[i] } }) }
// circles that touch, biggest in the middle
export function pack(list) { const done = []; for (const l of list) { const b = { l, r: Math.sqrt(l.rev), x: 0, y: 0 }; if (done.length) for (let k = 0; ; k++) { const t = k * .35, d = 1.1 * t; b.x = d * Math.cos(t); b.y = d * Math.sin(t); if (!done.some(o => (o.x - b.x) ** 2 + (o.y - b.y) ** 2 < (o.r + b.r + 2.5) ** 2)) break } done.push(b) } return { list: done, span: Math.max(...done.map(b => Math.hypot(b.x, b.y) + b.r)) } }
