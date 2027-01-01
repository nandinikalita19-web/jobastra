// JobAstra link check. Run by hand from GitHub Actions ("Check links").
// Opens the home page of every site in the list once, obeying its robots.txt, and writes down whether it opened,
// where it landed, its title, and the links on it that lead to recruitment, notice or result pages.
// It reads nothing behind a login and tries nothing again when a site says no.
import { readFile, writeFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';

const UA = 'JobAstraBot/1.0 (+https://github.com/nandinikalita19-web/jobastra)';
const ROWS = (await readFile(process.argv[2], 'utf8')).split('\n').filter(l => l.trim() && l[0] !== '#').map(l => { const [n, ...u] = l.trim().split('|'); return { n, u }; });
const txt = s => s.replace(/<(script|style)[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&[a-z#0-9]+;/gi, ' ').replace(/\s+/g, ' ').trim();
async function get(url, ms) {
  const r = await fetch(url, { headers: { 'user-agent': UA, accept: 'text/html,*/*' }, redirect: 'follow', signal: AbortSignal.timeout(ms) });
  const b = Buffer.from(await r.arrayBuffer()), pdf = b.subarray(0, 5).toString() === '%PDF-';
  return { s: r.status, t: pdf ? '' : b.toString(), u: r.url, pdf: pdf ? b : null };
}
async function allowed(url) { // rules for "*" or for this bot; the longest match wins
  const o = new URL(url); let rules = [], mine = false, ag = false, r;
  try { r = await get(o.origin + '/robots.txt', 15000); } catch { return true; } // the page itself will show whether the site is down
  if (r.s >= 400 || /<html/i.test(r.t)) return true;
  for (const raw of r.t.split(/\r?\n/)) {
    const m = raw.replace(/#.*/, '').match(/^\s*([a-z-]+)\s*:\s*(.*?)\s*$/i); if (!m) continue;
    const k = m[1].toLowerCase(), v = m[2];
    if (k === 'user-agent') { if (!ag) mine = false; ag = true; if (v === '*' || /jobastrabot/i.test(v)) mine = true; }
    else { ag = false; if (mine && v && (k === 'allow' || k === 'disallow')) rules.push([k === 'allow', v]); }
  }
  const p = o.pathname + o.search; let b = [true, ''];
  for (const [ok, x] of rules) { const re = new RegExp('^' + x.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$')); if (re.test(p) && x.length >= b[1].length) b = [ok, x]; }
  return b[0];
}
const GROUP = [['result', /result|merit|select(ion)? list|परिणाम/i], ['jobs', /recruit|career|vacanc|advertis|\bjobs?\b|opportunit|engagement|भर्ती|विज्ञापन/i], ['notice', /notice|notification|what'?s new|latest|announce|सूचना/i]];
function find(html, base) {
  const out = { result: [], jobs: [], notice: [], files: [] }, seen = new Set(), re = /<a\b([^>]*)>([\s\S]*?)<\/a>/gi; let m;
  while ((m = re.exec(html))) {
    const h = m[1].match(/href\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+))/i), raw = h && (h[2] ?? h[3] ?? h[4]);
    if (!raw || /^(#|javascript:|mailto:|tel:)/i.test(raw.trim())) continue;
    let u; try { u = new URL(raw.trim().replace(/&amp;/g, '&'), base).href; } catch { continue; }
    const t = (txt(m[2]) || (m[1].match(/title\s*=\s*"([^"]*)"/i) || [])[1] || '').slice(0, 90); if (!t || seen.has(u)) continue;
    if (process.argv[4] && (/\.(pdf|docx?)($|\?)|\.(gov|nic)\.in\//i.test(u) || /apply|form/i.test(t)) && out.files.length < 25 && new URL(u).host !== new URL(base).host) out.files.push([txt(html.slice(Math.max(0, m.index - 700), m.index)).slice(-60) + ' | ' + t, u]);
    const g = GROUP.find(([, r]) => r.test(t) || r.test(decodeURI2(new URL(u).pathname))); if (!g || out[g[0]].length >= 7) continue;
    seen.add(u); out[g[0]].push([t, u]);
  }
  return out;
}
function decodeURI2(s) { try { return decodeURIComponent(s); } catch { return s; } }
async function words(r) { // the words of a notice, so that a person can read it before adding the job
  if (!r.pdf) { const i = r.t.search(/<main|<h1|id="(main|content)/i); return txt(r.t.slice(Math.max(0, i))).slice(0, 5000); }
  try { await writeFile('/tmp/n.pdf', r.pdf); return execFileSync('pdftotext', ['-layout', '-l', '8', '/tmp/n.pdf', '-'], { maxBuffer: 1e8 }).toString().replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').slice(0, 14000); } catch (e) { return 'PDF: ' + e.message.slice(0, 60); }
}
async function check(row) {
  const tries = [];
  for (const url of row.u) {
    try {
      if (!await allowed(url)) { tries.push({ url, why: 'robots.txt says no' }); continue; }
      const r = await get(url, 45000), title = txt((r.t.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1] || '').slice(0, 160);
      tries.push({ url, s: r.s, to: r.u, title, kb: Math.round(r.t.length / 1024) });
      if (r.s < 400) return { n: row.n, ok: 1, url, to: r.u, title, tries, ...(process.argv[4] ? { text: await words(r) } : {}), ...find(r.t, r.u) };
    } catch (e) { tries.push({ url, why: String(e.cause?.code || e.cause?.message || e.message).slice(0, 80) }); }
  }
  return { n: row.n, ok: 0, tries };
}
const out = []; let i = 0;
await Promise.all(Array.from({ length: process.argv[4] ? 1 : 12 }, async () => { while (i < ROWS.length) { const k = i++; out[k] = await check(ROWS[k]); } }));
await writeFile(process.argv[3], JSON.stringify(out, null, 1));
console.log(out.filter(x => x.ok).length, 'of', out.length, 'opened');
