/* global D */
import * as T from 'three'
import { $, calm, r0, makeStage, makeSound, veil } from './stage.js'
import { makeDome } from './dome.js'
import { leads, judge, views, worth, pack, nice, num, pct, show } from './model.js'

const L = leads(D), VIEWS = views(D, L), real = D.weeks.map(x => x[2]), REAL = judge(D, real), S = pack(L.filter(l => l.r === 2 && l.rev > 0).sort((a, b) => b.rev - a.rev)), top = S.list[0], money = S.list.reduce((a, b) => a + b.l.rev, 0)
const NIGHTS = ['2018-02-26', '2018-03-05', '2018-04-02', '2018-04-23', '2018-04-30', '2018-05-14'].map(d => D.weeks.findIndex(w => w[0] === d)), DIST = 100
const st = makeStage($('gl'), 'observatory.jpg'), snd = makeSound($('sound')); let H = null, mode = 'intro', night = 0, said = [], view = 'all', pick = null, hidden = false, wins = [...real], at = D.weeks.length - 5, spots = null
const tall = () => innerWidth < innerHeight, day = d => show(new Date(d + 'T00:00Z'), { day: 'numeric', month: 'long' }), short = d => show(new Date(d + 'T00:00Z'), { day: 'numeric', month: 'short' })
const VIEW = { intro: () => tall() ? [[22, 2, -13], [0, 9, 2.5], 62] : [[16, 1.7, -9.5], [0, 7.4, 6.2], 58], watch: () => tall() ? [[.5, 1.55, 2.6], [.3, 4.1, -5], 78] : [[.7, 1.5, 2.3], [.35, 3.5, -5], 62], bell: () => [[1.2, 1.7, .4], [2.6, 3.2, -4], 48], sky: () => tall() ? [[22, 2, -13], [0, 16, 2.5], 66] : [[16, 1.7, -9.5], [0, 12.4, 5], 64], book: () => [[3.0, 1.75, 1.55], [3.4, .8, .45], 50] }

// ---------- where each star stands ----------
function plane(v) { const [p, t, fov] = v, f = new T.Vector3(...t).sub(new T.Vector3(...p)).normalize(), r = new T.Vector3().crossVectors(f, new T.Vector3(0, 1, 0)).normalize(), u = new T.Vector3().crossVectors(r, f), k = Math.tan(fov * Math.PI / 360), a = innerWidth / innerHeight; return { size: DIST * k, a, to: (x, y) => [0, 1, 2].map(i => p[i] + DIST * (f.getComponent(i) + r.getComponent(i) * x * k * a + u.getComponent(i) * y * k)) } }
const COL = [[.36, .43, .62], [.62, .9, 1.9], [2.1, 1.3, .42]], star = l => [l.r === 2 ? .95 : l.r ? .85 : .5 + .22 * r0(l.i), ...COL[l.r]]
const band = L.map(l => { const x = r0(l.i * 3 + 1) * 2 - 1, g = (r0(l.i * 5 + 2) + r0(l.i * 7 + 3) + r0(l.i * 11 + 4)) / 1.5 - 1; return r0(l.i * 13) < .62 ? [x * 1.3, x * .55 + g * .55 + .25] : [x * 1.35, r0(l.i * 17) * 2.1 - .95] })
function free() { const P = plane(VIEW.intro()); H.set(l => { const s = L[l], q = star(s); return [...P.to(band[l][0], band[l][1] + .12), q[0], q[1], q[2], q[3], 1] }) }
function week(w) { const P = plane(VIEW.watch()), t = tall(), l0 = L.filter(l => l.w === w), pos = {}, wd = t ? .9 : .43, lo = t ? .0 : -.32, hi = t ? .97 : .95; const done = []; for (const l of l0) { let b = null, bd = -1; for (let k = 0; k < 9; k++) { const x = (r0(l.i * 9 + k) * 2 - 1) * wd + .02, y = lo + (hi - lo) * r0(l.i * 5 + k * 3 + .3), d = Math.min(9, ...done.map(o => (o[0] - x) ** 2 * P.a * P.a + (o[1] - y) ** 2)); if (d > bd) { bd = d; b = [x, y] } } done.push(b); pos[l.i] = b }
  H.set(i => { const l = L[i], p = pos[i], fast = l.days >= 0 && l.days <= D.alertDays; if (!p) return [...P.to(band[i][0] * .5, 1.4 + r0(i)), .4, 0, 0, 0, 0]; return [...P.to(...p), fast ? 2.9 : 1.1, ...(fast ? [2.6, 1.6, .5] : [.42, .5, .72]), 1] }) }
function groups() {
  const P = plane(VIEW.sky()), g = VIEWS[view], t = tall(), sets = g.map(x => L.filter(x.has).sort((a, b) => b.r - a.r || b.rev - a.rev)), most = Math.max(...sets.map(s => s.length)), n = g.length, cols = n === 1 ? 1 : t ? (n > 6 ? 3 : 2) : n > 6 ? 5 : n, rows = Math.ceil(n / cols), y0 = t ? -.34 : -.2, y1 = t ? .72 : .85, x1 = t ? 1 : .97, ch = (y1 - y0) / rows, cw = 2 * x1 / cols, lab = n === 1 ? 0 : t ? .085 : .15, R = Math.min(cw * P.a / 2 * .86, (ch - lab) / 2 * .97), k = R / Math.sqrt(most), pos = {}, pins = []
  sets.forEach((s, j) => { const last = Math.floor(j / cols) === rows - 1 ? n - (rows - 1) * cols : cols, cx = (j % cols - (last - 1) / 2) * cw, cy = y1 - ch * Math.floor(j / cols) - (ch - lab) / 2; s.forEach((l, i) => { const r = k * Math.sqrt(i + .5), a = i * 2.399963; pos[l.i] = [cx + r * Math.cos(a) / P.a, cy + r * Math.sin(a), j] }); if (n > 1) { const won = s.filter(l => l.r).length; pins.push({ at: P.to(cx, cy - k * Math.sqrt(s.length) - lab * .5), html: `<b>${g[j].name}</b>${view === 'speed' ? `${num(s.length)} deals` : `${num(s.length)}, ${pct(won / s.length)} won`}`, cls: `name ${pick === j ? 'on' : ''}`, go: () => { pick = pick === j ? null : j; groups(); say() } }) } })
  const w = k * P.size * 1.75; H.set(i => { const p = pos[i], l = L[i]; if (!p) return [...P.to(band[i][0], 1.6), .3, 0, 0, 0, 0]; const dim = pick != null && p[2] !== pick ? .22 : 1, q = COL[l.r].map(c => c * dim * (l.r ? 1.1 : 1.25)); return [...P.to(p[0], p[1]), w * (l.r ? 1.25 : 1), ...q, 1] }); st.pins(pins)
}
function sellers() { const P = plane(VIEW.sky()), t = tall(), cx = t ? 0 : -.24, cy = t ? .56 : .34, R = t ? .46 * P.a * 2 * .98 : .58, k = Math.min(R, t ? .27 : .58) / S.span, pos = new Map(S.list.map(b => [b.l.i, b])); spots = b => P.to(cx + b.x * k / P.a, cy + b.y * k); H.set(i => { const b = pos.get(i); if (!b || hidden && b === top) return [...(b ? spots(b) : P.to(band[i][0], 1.6)), .2, 0, 0, 0, 0]; const c = b === top ? [1.5, .92, .34] : [.42, .62, 1.05]; return [...spots(b), b.r * 2 * k * P.size * 1.1, ...c, 1] }); st.pins(hidden ? [] : [{ at: spots(top), html: `<b style="color:#241803;text-shadow:none">${pct(top.l.rev / money)}</b><span style="color:#241803;text-shadow:none">of revenue</span>`, cls: 'name', go: cover }]) }
const arrange = () => { if (!H) return; tip(null); if (mode === 'watch') week(NIGHTS[Math.min(night, 5)]); else if (mode === 'sky') view === 'star' ? sellers() : groups(); else free() }

// ---------- the charts on paper ----------
const NS = 'http://www.w3.org/2000/svg', TOP = .2
function chart(svg, o, upto, edit) {
  const w = svg.clientWidth || 600, h = svg.clientHeight || 180; svg.replaceChildren(); svg.setAttribute('viewBox', `0 0 ${w} ${h}`); const mk = (n, a, t) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; svg.append(e); return e }, X = i => 42 + (w - 58) * i / (o.length - 1), Y = v => 10 + (h - 38) * (1 - Math.min(TOP, v) / TOP), q = o.slice(0, upto + 1)
  for (const v of [0, .1, .2]) { mk('line', { x1: 42, x2: w, y1: Y(v), y2: Y(v), stroke: '#cdbf9f' }); mk('text', { x: 34, y: Y(v) + 5, 'text-anchor': 'end' }, Math.round(v * 100) + '%') }
  const b = q.map((x, i) => ({ ...x, i })).filter(x => x.lo != null && (edit || x.i < upto || x.shown)); if (b.length > 1) { mk('path', { fill: '#23407c', 'fill-opacity': .14, d: 'M' + b.map(x => X(x.i) + ' ' + Y(x.hi / x.leads)).join('L') + 'L' + [...b].reverse().map(x => X(x.i) + ' ' + Y(x.lo / x.leads)).join('L') + 'Z' }) }
  mk('path', { fill: 'none', stroke: '#23407c', 'stroke-width': 2, d: 'M' + q.map((x, i) => X(i) + ' ' + Y(x.rate)).join('L') }); const every = w < 560 ? 6 : 3
  o.forEach((x, i) => { if (i % every === 0) mk('text', { x: X(i), y: h - 6, 'text-anchor': i === o.length - 1 ? 'end' : i ? 'middle' : 'start' }, short(x.d)); if (i > upto) return; const hot = (x.status === 'low' || x.status === 'high') && (edit || i < upto || x.shown), me = edit ? i === at : i === upto; if (edit && wins[i] !== real[i]) mk('circle', { cx: X(i), cy: Y(real[i] / x.leads), r: 6, fill: 'none', stroke: '#5b4f3b', 'stroke-dasharray': '2 2' }); if (me) mk('circle', { cx: X(i), cy: Y(x.rate), r: 13, fill: '#a52a12', 'fill-opacity': .2 }); mk('circle', { cx: X(i), cy: Y(x.rate), r: me ? 7 : 5, fill: hot ? '#a52a12' : '#23407c', stroke: '#efe5cb', 'stroke-width': 2 }); if (edit) mk('circle', { cx: X(i), cy: Y(x.rate), r: Math.max(9, Math.min(20, (w - 58) / 44)), fill: 'transparent', 'data-i': i }) })
  return y => Math.max(0, Math.min(TOP, TOP * (1 - (y - 10) / (h - 38))))
}

// ---------- the night watch ----------
const show1 = m => { for (const k of ['intro', 'watch', 'sky', 'book']) $(k).hidden = k !== m; mode = m; $('key').hidden = m !== 'sky' || view === 'star'; $('rank').hidden = !(m === 'sky' && view === 'star'); st.pins([]); tip(null); $('fade').hidden = m === 'book' }
function watch() { night = 0; said = []; veil(() => { show1('watch'); st.fly(...VIEW.watch(), 0, .25); snd.room(.05, 300); ask() }) }
function ask() {
  const i = NIGHTS[night], o = REAL.map(x => ({ ...x })), x = o[i]; arrange(); chart($('small'), o, i); $('who').textContent = `${x.won} of ${x.leads} won`; $('msg').innerHTML = `Week of ${day(x.d)}, night ${night + 1} of 6. That is ${pct(x.rate)}. In the normal weeks before it, ${pct(x.expected)} were won. Is something going on, or is it only luck?`
  $('acts').innerHTML = '<button class="go" id="yes">Ring the bell</button><button id="no">Let it pass</button>'; $('yes').onclick = () => answer(true); $('no').onclick = () => answer(false); $('yes').focus({ preventScroll: true })
}
function answer(rang) {
  const i = NIGHTS[night], o = REAL.map((x, j) => ({ ...x, shown: j === i })), x = o[i], odd = x.status !== 'normal', ok = rang === odd; said.push({ rang, odd }); chart($('small'), o, i)
  if (rang) { H?.ring(); snd.tone([392, 392, 392], 'sine', .45, .2, 1.4) } else snd.tone([ok ? 660 : 262], 'sine')
  $('who').textContent = ok ? (rang ? 'Right to ring' : 'Right to wait') : rang ? 'Only luck' : 'You missed one'
  $('msg').innerHTML = odd ? (x.status === 'low' ? `The bell should ring at ${x.lo - 1} deals or fewer, and this week had ${x.won}. Too few to be luck.` : `The bell should ring at ${x.hi + 1} deals or more, and this week had ${x.won}. Good news is worth a look too.`) : `With ${x.leads} leads, anything from ${x.lo} to ${x.hi} deals can happen by chance. This week had ${x.won}.`
  $('acts').innerHTML = `<button class="go" id="next">${night < 5 ? 'Next night' : 'Morning'}</button>`; $('next').onclick = () => { night++; night < 6 ? ask() : morning() }; $('next').focus({ preventScroll: true })
}
const rate = m => { const s = L.filter(l => l.m === m); return s.filter(l => l.r).length / s.length }
function morning() {
  const good = said.filter(s => s.rang === s.odd).length; $('who').textContent = `${good} of 6 right`; chart($('small'), REAL, REAL.length - 1)
  $('msg').innerHTML = `Two of the last weeks were too low to be luck. Over the month, deals fell from ${pct(rate(3))} of leads in April to ${pct(rate(4))} in May. Most sources fell together, so I would check follow-up and lead quality before moving any budget.`
  $('acts').innerHTML = '<button class="go" id="out">Go outside and see all the stars</button><button id="again">Watch again</button>'; $('out').onclick = () => outside('source'); $('again').onclick = watch
}

// ---------- the whole sky ----------
const TABS = [['all', 'All leads'], ['source', 'By source'], ['month', 'By month'], ['speed', 'By time to win'], ['star', 'The brightest star'], ['book', 'Fool the bell']]
$('tabs').innerHTML = TABS.map(([k, n]) => `<button data-v="${k}">${n}</button>`).join(''); $('tabs').onclick = e => { const v = e.target.dataset.v; if (!v) return; if (v === 'book') return book(); pick = null; view = v; draw() }
function outside(v) { view = v; pick = null; const f = () => { show1('sky'); st.fly(...VIEW.sky(), 0, .3); snd.room(.07, 240); draw() }; mode === 'intro' ? (show1('sky'), st.fly(...VIEW.sky(), 1.8, .3), snd.room(.07, 240), draw()) : veil(f) }
function draw() { $('key').hidden = view === 'star'; $('rank').hidden = view !== 'star'; $('tabs').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === view)); st.pins([]); arrange(); say() }
function say() {
  if (view === 'star') return rank(); const g = pick == null ? null : VIEWS[view][pick], s = g ? L.filter(g.has) : L, won = s.filter(l => l.r), sold = s.filter(l => l.r === 2), rev = sold.reduce((a, l) => a + l.rev, 0), total = L.filter(l => l.r).length
  if (view === 'speed') $('read').innerHTML = g ? `<b>${num(won.length)} deals</b> (${pct(won.length / total)} of all deals) were won ${pick ? 'after ' : ''}${g.name.toLowerCase()}. ${num(sold.length)} of them went on to sell something.` : `<b>${pct(L.filter(l => l.days >= 0 && l.days <= 14).length / total)}</b> of deals are won within two weeks. Only ${pct(L.filter(l => l.days > 30).length / total)} take longer than a month.`
  else $('read').innerHTML = `${g ? g.name + ': ' : ''}${num(s.length)} leads became <b>${num(won.length)} deals</b> (${pct(won.length / s.length)}). ${num(sold.length)} of those sold something, worth ${num(rev)} reais, or ${num(rev / s.length)} for every lead.`
}
const LI = worth(D, L).map(r => { const li = document.createElement('li'); li.innerHTML = `<span>${r.name}</span><output></output><i></i>`; $('rank').append(li); return { li, s: r.s } })
function rank() {
  const v = worth(D, L, hidden ? top.l : null), max = Math.max(...worth(D, L).map(r => r.v)), o = [...v].sort((a, b) => b.v - a.v), gap = tall() ? 24 : 46; for (const { li, s } of LI) { const i = o.findIndex(r => r.s === s); li.style.transform = `translateY(${i * gap}px)`; li.className = s === top.l.s ? 'big' : ''; li.children[1].textContent = num(o[i].v); li.children[2].style.transform = `scaleX(${o[i].v / max})` }
  const i = o.findIndex(r => r.s === top.l.s), m = o[i], name = m.name; $('read').innerHTML = (hidden ? `Without that one seller, a lead from “${name}” is worth ${num(m.v)} reais and drops to place ${i + 1}. ` : `Each star is a seller, sized by revenue. “${name}” looks like the best source, at <b>${num(m.v)} reais a lead</b>. ${o[1].name} is next, at ${num(o[1].v)}. `) + `<button id="cover">${hidden ? 'Uncover it' : 'Cover the brightest star'}</button>`; $('cover').onclick = cover
}
function cover() { hidden = !hidden; snd.tone(hidden ? [523, 392] : [392, 523], 'sine'); sellers(); rank(); $('cover').focus() }

// ---------- pointing at one star ----------
const v3 = new T.Vector3(); function near(x, y) { let b = null, bd = 144; const list = view === 'star' ? S.list.map(q => q.l) : L; for (const l of list) { v3.set(...H.at(l.i)).project(st.cam); const d = ((v3.x + 1) * innerWidth / 2 - x) ** 2 + ((1 - v3.y) * innerHeight / 2 - y) ** 2; if (d < bd) { bd = d; b = l } } return b }
function tip(l, x, y) { const e = $('tip'); e.hidden = !l; if (!l) return; e.innerHTML = view === 'star' ? `${num(l.rev)} reais, from ${nice(D.sources[l.s]).toLowerCase()}` : `<b>${nice(D.sources[l.s])}</b><br>Arrived ${show(l.d, { day: 'numeric', month: 'long' })}. ${l.r ? `Won ${l.days === 0 ? 'the same day' : `after ${l.days} day${l.days === 1 ? '' : 's'}`}` : `Not won in ${D.window} days`}${l.r === 2 ? `, then sold ${num(l.rev)} reais.` : '.'}`; e.style.transform = `translate(${Math.min(x + 16, innerWidth - 256)}px,${Math.min(y + 16, innerHeight - 110)}px)` }
const point = (ray, e) => { if (mode === 'sky' && H && !H.busy) tip(near(e.clientX, e.clientY), e.clientX, e.clientY) }; st.hover = point; st.click = point

// ---------- the log book ----------
function book() { show1('book'); st.fly(...VIEW.book(), 0); drawBook() }
function drawBook() {
  const o = judge(D, wins), q = o[at], name = 'Week of ' + day(q.d); scale = chart($('chart'), o, o.length - 1, true); const start = `${name}: ${q.won} of ${q.leads} leads won, ${pct(q.rate)}. `
  $('verdict').innerHTML = start + (q.lo == null ? 'Too early to judge, because there are not enough weeks to compare with.' : q.status === 'low' ? `<b>The bell rings.</b> It should be near ${pct(q.expected)}. ${q.lo - q.won} more ${q.lo - q.won === 1 ? 'deal' : 'deals'} would silence it.` : q.status === 'high' ? `<b>The bell rings.</b> That is unusually good against ${pct(q.expected)}.` : q.lo ? `Normal. The bell needs ${q.lo - 1} or fewer.` : 'Normal. This week is too small to ring the bell for a low result.')
  $('week').value = at; $('won').max = Math.ceil(q.leads * TOP); $('won').value = q.won; $('wonout').textContent = q.won; $('undo').disabled = wins.every((v, i) => v === real[i])
}
let scale = null, hold = false; $('week').innerHTML = D.weeks.map((x, i) => `<option value="${i}">${short(x[0])}</option>`).join(''); $('week').onchange = () => { at = +$('week').value; drawBook() }; $('won').oninput = () => { wins[at] = +$('won').value; drawBook() }; $('undo').onclick = () => { wins = [...real]; drawBook() }; $('shutbook').onclick = () => outside(view)
const C = $('chart'); C.onpointerdown = e => { const i = e.target.dataset?.i; if (i == null) return; at = +i; hold = true; C.setPointerCapture(e.pointerId); e.preventDefault(); drawBook() }; C.onpointermove = e => { if (!hold) return; const n = Math.round(scale(e.clientY - C.getBoundingClientRect().top) * D.weeks[at][1]); if (n !== wins[at]) { wins[at] = n; drawBook() } }; C.onpointerup = C.onpointercancel = () => { hold = false }

$('count').textContent = num(L.length); $('fine').textContent = `The bell compares each week with up to ${D.alerts.baseline_weeks} normal weeks before it. It rings when the share won within ${D.alertDays} days is more than ${D.alerts.z_limit} standard errors away. In the sky, a lead counts as won if it became a deal within ${D.window} days. Revenue is item price only, up to August 2018, so early deals had more time to earn.`
$('start').onclick = watch; $('skip').onclick = () => outside('all'); $('about').onclick = () => $('info').showModal(); $('shut').onclick = () => $('info').close(); st.free = .5
st.frame = (now, dt) => { if (!H) return; const h = st.gl.domElement.height, r = st.gl.getPixelRatio(); H.frame(now, dt, calm, h / (2 * Math.tan(st.cam.fov * Math.PI / 360)), 1.5 * r) }
let wait; st.resized = () => { clearTimeout(wait); wait = setTimeout(() => { if (mode === 'book') return drawBook(); st.fly(...VIEW[mode](), 0, .3); arrange(); if (mode === 'watch') { const i = NIGHTS[Math.min(night, 5)]; chart($('small'), REAL, night > 5 ? REAL.length - 1 : i) } if (mode === 'sky') say() }, 150) }
document.fonts.load('400 40px Head').finally(() => { if (st.gl) { H = makeDome(L.length); free(); H.set(i => { const p = 4 * i; return [...H.at(i), star(L[i])[0], ...COL[L[i].r], 1] }, true); st.scene(H.scene, { exposure: 1.05, bloom: .3, threshold: 1, vignette: .7 }) } st.start(); st.fly(...VIEW.intro(), 0, .5); if (H) st.bake(H.scene, H.room, [0, 2, 1], .45) })
window.__go = { outside, watch, answer }
