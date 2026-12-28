// JobAstra daily check.
// Reads the public notice pages of official recruiters and saves new notice titles with their links
// to docs/notices.json. It copies titles as they are written and never guesses dates, posts or fees.
// It obeys each site's robots.txt and visits every page once per run.
import { readFile, writeFile } from 'node:fs/promises';

const FILE = new URL('../docs/notices.json', import.meta.url);
const SOURCES = JSON.parse(await readFile(new URL('./sources.json', import.meta.url), 'utf8'));
const UA = 'JobAstraBot/1.0 (+https://github.com/nandinikalita19-web/jobastra)';
const KEEP_PER_SOURCE = 12;
const OLDEST = new Date(Date.now() - 90 * 864e5).getFullYear();
const now = new Date();
const today = new Date(now.getTime() + 5.5 * 3600e3).toISOString().slice(0, 10); // date in India

const JOB = /recruit|vacanc|advt|advertis|notification|apply|engagement|walk.?in|apprentice|\bposts?\b|भर्ती|विज्ञापन/i;
const RESULT = /result|merit list|select list|shortlist|marks|cut.?off|परिणाम/i;
const ADMIT = /admit card|call letter|hall ticket|e-?admit|interview (letter|schedule)|exam(ination)? (date|schedule|city)/i;
const KEY = /answer key|syllabus|question paper/i;
const SKIP = /tender|quotation|auction|rti\b|privacy|copyright|sitemap|screen reader|feedback|contact us|terms|disclaimer|holiday|pension|circular for staff|login|sign in|register here|browse and view|duplicate (marksheet|certificate)|email id for|user guide|unfair means|view and apply|representation of (ms|mr|smt|shri)|marks entry|otr service|recruitment calendar|previous question papers download/i;

async function get(url, ms = 25000) {
  const r = await fetch(url, { headers: { 'user-agent': UA, accept: 'text/html,*/*' }, redirect: 'follow', signal: AbortSignal.timeout(ms) });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return { text: await r.text(), url: r.url };
}

// Minimal robots.txt reader: the rules for "*" (longest match wins).
const robots = new Map();
async function allowed(url) {
  const u = new URL(url);
  if (!robots.has(u.origin)) {
    let rules = [];
    try {
      const { text } = await get(u.origin + '/robots.txt', 12000);
      if (!/<html/i.test(text)) {
        let mine = false, inAgents = false;
        for (const raw of text.split(/\r?\n/)) {
          const m = raw.replace(/#.*/, '').match(/^\s*([a-z-]+)\s*:\s*(.*?)\s*$/i);
          if (!m) continue;
          const k = m[1].toLowerCase(), v = m[2];
          if (k === 'user-agent') { if (!inAgents) mine = false; inAgents = true; if (v === '*' || /jobastrabot/i.test(v)) mine = true; }
          else { inAgents = false; if (mine && (k === 'disallow' || k === 'allow') && v) rules.push([k === 'allow', v]); }
        }
      }
    } catch (e) {
      if (!/HTTP 4/.test(e.message)) throw e; // no robots.txt (4xx) means no rules; any other failure means the site is down
    }
    robots.set(u.origin, rules);
  }
  const path = u.pathname + u.search;
  let best = [true, ''];
  for (const [ok, p] of robots.get(u.origin)) {
    const re = new RegExp('^' + p.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$'));
    if (re.test(path) && p.length >= best[1].length) best = [ok, p];
  }
  return best[0];
}

const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', ndash: '-', mdash: '-', rsquo: "'", lsquo: "'", ldquo: '"', rdquo: '"' };
const clean = s => s.replace(/<(script|style)[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' ')
  .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d))
  .replace(/&([a-z]+);/gi, (m, n) => ENT[n.toLowerCase()] ?? ' ').replace(/\s+/g, ' ').trim();
const kindOf = t => ADMIT.test(t) ? 'admit' : KEY.test(t) ? 'key' : RESULT.test(t) ? 'result' : JOB.test(t) ? 'job' : '';
const GENERIC = /^(click here|view|download|read more|more|apply( online)?|details?|pdf|notification|recruitments?|results?|vacanc(y|ies)|advertisements?|admit cards?|notices?|careers?|here|new|link|syllabus|answer keys?|latest results?|all|see all|view all|apply here|current recruitments?)\W*$/i;

function links(html, base, src) {
  const out = [], seen = new Set();
  html = html.replace(/<!--[\s\S]*?-->/g, '');
  for (const tag of ['header', 'footer', 'nav']) if (!src.keepNav) html = html.replace(new RegExp(`<${tag}\\b[\\s\\S]*?</${tag}>`, 'gi'), ' ');
  const re = /<a\b([^>]*)>([\s\S]*?)<\/a>/gi;
  let m;
  while ((m = re.exec(html))) {
    const href = m[1].match(/href\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+))/i);
    const raw = href && (href[2] ?? href[3] ?? href[4]);
    if (!raw || /^(#|javascript:|mailto:|tel:)/i.test(raw.trim())) continue;
    let url; try { url = new URL(raw.trim().replace(/&amp;/g, '&'), base); } catch { continue; }
    if (url.protocol === 'http:') url.protocol = 'https:';
    if (url.protocol !== 'https:') continue;
    let t = clean(m[2]) || clean((m[1].match(/title\s*=\s*"([^"]*)"/i) || [])[1] || '');
    if (GENERIC.test(t) || t.length < 15) {
      // "Click here" links: use the text of the table row or list item they sit in.
      const before = html.slice(Math.max(0, m.index - 1500), m.index);
      const cut = Math.max(before.lastIndexOf('<tr'), before.lastIndexOf('<li'), before.lastIndexOf('<p'));
      if (cut < 0) continue;
      const row = clean(before.slice(cut));
      if (row.length < 15) continue;
      t = row;
    }
    t = t.replace(/\b[a-z]+(_[a-z]+)+\b/g, ' ').replace(/^\s*\d{1,2} [A-Z][a-z]{2} \d{4}\s+/, '').replace(/^\s*\d{1,3}\s+(?=\D)/, '').replace(/[\s|]+$/, '').replace(/\s+/g, ' ').trim();
    t = t.replace(/\s*\(?\s*(pdf)?\s*[\d.]+\s*(kb|mb)\s*\)?\s*$/i, '').replace(/\s+new\s*$/i, '').slice(0, 220);
    if (t.length < 15 || SKIP.test(t)) continue;
    const own = kindOf(t), k = src.kind || own;
    if (!k) continue;
    // A real notice names an advertisement number, year or date, or is a full sentence. Menu items are neither.
    if (!/\d/.test(t) && (t.length < 45 || !own)) continue;
    const years = (t.match(/\b20\d\d\b/g) || []).map(Number);
    if (years.length && Math.max(...years) < OLDEST) continue;
    const key = t.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ t, u: url.href, k });
    if (out.length >= 200) break;
  }
  // Some sites print a cut title ("...") and the full one: keep the full one.
  return out.filter(a => !/(\.\.|…)$/.test(a.t) || !out.some(b => b !== a && b.t.startsWith(a.t.replace(/[.…\s]+$/, ''))));
}

let old = { notices: [], sources: {} };
try { old = JSON.parse(await readFile(FILE, 'utf8')); } catch {}
const byId = new Map(old.notices.map(n => [n.o + '|' + n.t.toLowerCase(), n]));
// Every title already seen on a page, so an old notice that moves up the list is never called new.
const SEEN = new URL('./seen.json', import.meta.url);
let seenAt = {};
try { seenAt = JSON.parse(await readFile(SEEN, 'utf8')); } catch {}
const report = {}, result = [];

const found_ = [];
async function check(s) {
  const prev = old.notices.filter(n => n.o === s.o && n.p === s.url);
  const mine = found_[SOURCES.indexOf(s)] = [];
  const firstTime = !seenAt[s.url], known = new Set(seenAt[s.url] || []);
  try {
    if (!(await allowed(s.url))) { report[s.url] = { o: s.o, robots: false }; return; }
    const page = await get(s.url);
    const found = links(page.text, page.url, s);
    if (!found.length) throw new Error('no notices found');
    for (const f of found.slice(0, KEEP_PER_SOURCE)) {
      const had = byId.get(s.o + '|' + f.t.toLowerCase());
      // "d" is the day JobAstra first saw a notice. On the first run nothing is marked new.
      mine.push({ o: s.o, s: s.s, ...f, p: s.url, ...(had ? (had.d ? { d: had.d } : {}) : firstTime || known.has(f.t.toLowerCase()) ? {} : { d: today }) });
    }
    seenAt[s.url] = [...new Set([...found.map(f => f.t.toLowerCase()), ...known])].slice(0, 400);
    report[s.url] = { o: s.o, ok: today, n: Math.min(found.length, KEEP_PER_SOURCE) };
  } catch (e) {
    mine.push(...prev); // keep what was known when a site does not answer
    report[s.url] = { ...(old.sources?.[s.url] || {}), o: s.o, err: String(e.cause?.code || e.message).slice(0, 80) };
  }
}
// Eight sites at a time; pages of one site one after another.
const queue = Object.values(Object.groupBy(SOURCES, s => new URL(s.url).origin));
await Promise.all(Array.from({ length: 8 }, async () => { for (let g; (g = queue.shift());) for (const s of g) await check(s); }));
for (const f of found_) result.push(...(f || []));
const uniq = [], ids = new Set();
for (const n of result) { const k = n.o + '|' + n.t.toLowerCase(); if (!ids.has(k)) { ids.add(k); uniq.push(n); } }
await writeFile(FILE, JSON.stringify({ updated: now.toISOString(), notices: uniq, sources: report }) + '\n');
await writeFile(SEEN, JSON.stringify(seenAt) + '\n');
for (const { url: u } of SOURCES) { const r = report[u]; console.log((r.err ? 'FAIL ' + r.err : r.robots === false ? 'ROBOTS' : 'ok ' + r.n).padEnd(34), r.o, u); }
console.log(uniq.length, 'notices,', uniq.filter(n => n.d === today).length, 'new today');
