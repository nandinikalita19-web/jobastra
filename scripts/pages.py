# (c) 2026 Nandini Kalita - JobAstra. All rights reserved. See the LICENSE file.
"""Writes one plain page for every job and every news item, one for every state, list pages, sitemap.xml and 404.html into docs/.
Runs on GitHub twice a day, so a job whose last date has passed shows as closed. Needs only Python."""
import os, json, re, html, shutil, pathlib, datetime, urllib.parse
from config import SITE, slug, url_of
R = pathlib.Path(__file__).resolve().parent.parent
DOC = R/'docs'
load = lambda f: json.loads((DOC/f'{f}.json').read_text(encoding='utf8'))
ND = load('news')
JD, NEWS, SD, P, I = load('jobs'), ND['news'], load('schemes'), load('places'), load('i18n')
CHN = [(k, v) for k, v in {'whatsapp':'WhatsApp Channel','telegram':'Telegram','facebook':'Facebook','instagram':'Instagram','youtube':'YouTube','x':'X','threads':'Threads','linkedin':'LinkedIn'}.items() if ND.get('ch', {}).get(k)]
JOBS, CHECK, LINKS, SCH, CO = JD['jobs'], JD['checked'], SD['links'], SD['schemes'], SD.get('co', [])
CK = {'bank':'Bank','ins':'Insurance','fin':'Finance, loans','it':'IT, office','shop':'Stores, delivery','care':'Hotels, airlines','make':'Factory','course':'Course, then a job'}
CWARN = 'No genuine company takes money to give a job. If anyone asks, refuse and call 1930.'
POSTED = dict(l.split('=') for l in (R/'data/posted.txt').read_text(encoding='utf8').split('\n') if '=' in l and l[0] != '#')
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5.5)))
TODAY = os.environ.get('JA_TODAY') or NOW.date().isoformat()
KEEP_JOB, KEEP_NEWS = 120, 45  # days a closed job or an old news page stays, marked as closed
T = lambda k, l='en': I[l][k]
H = lambda k: I['hl'][k]
TR = SD.get('tr', {})
tr = lambda x: TR.get(x, x)
e = lambda s: html.escape(str(s), quote=True)
D = datetime.date.fromisoformat
days = lambda s: (D(s) - D(TODAY)).days
MON = 'January February March April May June July August September October November December'.split()
dm = lambda s: f'{D(s).day} {MON[D(s).month-1]} {D(s).year}'
dsh = lambda s: f'{D(s).day} {MON[D(s).month-1][:3]} {D(s).year}'
QUAL = {'8':'8th','10':'10th','12':'12th','iti':'ITI','dip':'Diploma','grad':'Graduate','eng':'B.Tech / B.E','pg':'PG','med':'Medical','law':'Law','phd':'PhD'}
TYPES = {'state':'State','central':'Central','bank':'Bank','railway':'Railway','police':'Police','defence':'Defence','teaching':'Teaching','medical':'Medical','psu':'PSU','court':'Court','research':'Research','company':'Company','panch':'Panchayat','angan':'Anganwadi'}
NTAG = {'elaan':'Announced','notice':'Notice awaited','form':'Form dates','exam':'Exam','cal':'Calendar','post':'From JobAstra'}

def num(n):
    s = str(n)
    if len(s) <= 3: return s
    a, b = s[:-3], s[-3:]
    return ','.join(re.findall(r'\d{1,2}(?=(?:\d\d)*$)', a)) + ',' + b
def en(s):  # the same small word list as the main page
    if s in TR: return TR[s]
    for a, b in ((r' aur anya', ' and others'), (r'\((\d+) post Tezpur mein\)', r'(\1 posts in Tezpur)'), (r' ki post\b', ' posts'), (r' aur ', ' and '), ('Alag-alag post', 'Various posts'), ('form dobara khula', 'form reopened'), (r'\(mahila\)', '(women)'), ('APGCL ke liye', 'for APGCL')): s = re.sub(a, b, s)
    return s
sname = lambda c: 'All India' if c == 'IN' else P[c]['n']
ename = lambda c: 'India' if c == 'IN' else P[c]['n']
SU = {c: slug(v['n']) for c, v in P.items()}
closed = lambda j: bool(j['l']) and j['l'] < TODAY
soon = lambda j: j['a'] == 'soon' or (bool(j['a']) and j['a'] > TODAY)
stale = lambda j: not j['l'] and days(CHECK) < -30
JOBS = [j for j in JOBS if not (closed(j) and days(j['l']) < -KEEP_JOB)]
NEWS = [n for n in NEWS if days(n['h']) >= -KEEP_NEWS]
JU, NU = url_of(JOBS, lambda j: j['o'] + ' ' + j['t']), url_of(NEWS, lambda n: n['t'][1])
OPEN = [j for j in JOBS if not closed(j) and not stale(j)]
LIVE = [n for n in NEWS if n['h'] >= TODAY]
rich = lambda j: j['v'] == 1 or bool(j['u']) or bool(j.get('r'))  # a page with no official or exact link yet is not offered to search engines
MAP = []

HEADTOK = (R/'web/index.html').read_text(encoding='utf8').split('<style>', 1)[1].split('*{box-sizing', 1)[0]
CSS = HEADTOK + '''*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.5 var(--f)}
a{color:var(--blue)}h1,h2,h3,p,ul,ol,dl,dd{margin:0}ul,ol{padding:0;list-style:none}
:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.top{background:var(--bar);color:var(--on-bar)}
.top div{max-width:760px;margin:auto;padding:8px 16px;display:flex;align-items:center;justify-content:space-between;gap:10px}
.top a{color:inherit;text-decoration:none;display:flex;align-items:center;gap:9px;min-height:44px;font-weight:500}
.top a:first-child{font-size:22px;font-weight:700}
.top svg{width:27px;height:27px;fill:none;stroke:#f3c95f;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
main{max-width:760px;margin:auto;padding:14px 16px 26px;display:grid;gap:14px}
.crumb{font-size:15px;color:var(--soft);display:flex;flex-wrap:wrap;gap:0 7px}.crumb a{color:var(--soft);display:inline-flex;align-items:center;min-height:32px}
.crumb span{display:inline-flex;align-items:center}
h1{font-size:27px;font-weight:700;line-height:1.2;text-wrap:balance;overflow-wrap:anywhere}
h2{font-size:21px;font-weight:600;line-height:1.25;margin-top:10px}
.org{color:var(--soft);font-size:18px;margin-top:4px}
.card{background:var(--card);border-radius:14px;padding:14px}
.key strong{display:block;font-size:20px;font-weight:600}
.shut{background:var(--goldbg)}
.ok,.nt{border-radius:12px;padding:11px 14px;font-size:16px;background:var(--goldbg)}.ok{background:var(--okbg)}
.nt strong{display:block;font-weight:600}
dl div{display:grid;grid-template-columns:minmax(96px,30%) 1fr;gap:10px;padding-block:9px}
dl div+div{border-top:1px solid var(--line)}dt{color:var(--soft)}dd{overflow-wrap:anywhere}
.st{counter-reset:a}.st li{counter-increment:a;display:grid;grid-template-columns:30px 1fr;gap:10px;padding-block:9px}
.st li+li{border-top:1px solid var(--line)}
.st li::before{content:counter(a);display:grid;place-items:center;width:28px;height:28px;border-radius:9px;background:var(--tint);color:var(--blue);font-weight:600;font-size:15px}
.bt{min-height:50px;border-radius:12px;padding:8px 18px;font-weight:600;background:var(--tint);color:var(--blue);display:flex;align-items:center;justify-content:center;text-align:center;text-decoration:none;line-height:1.25;overflow-wrap:anywhere;min-width:0}
.bt.p{background:var(--blue);color:var(--card)}
.acts{display:grid;gap:9px}
.lks{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.lt{display:block;border-radius:12px;padding:12px;background:var(--card);border-left:4px solid var(--blue);color:var(--ink);text-decoration:none;min-height:74px}
.lt.g{border-color:var(--ok)}.lt.y{border-color:var(--gold)}.lt b{display:block;font-weight:600}.lt small{display:block;color:var(--soft);font-size:14px;line-height:1.3;margin-top:3px;overflow-wrap:anywhere}
.lt.off{border-color:var(--line)}.lt.off b{color:var(--soft)}
.ls{display:grid;gap:9px}.ls a{display:block;background:var(--card);border-radius:14px;padding:12px 14px;color:inherit;text-decoration:none}
.ls b{display:block;font-weight:600;line-height:1.3;overflow-wrap:anywhere}.ls small{font-size:15px;color:var(--soft);display:block;margin-top:2px}
.ls em{font-style:normal;color:var(--gold);font-weight:500}
.ch{display:flex;flex-wrap:wrap;gap:8px}.ch a{display:inline-flex;align-items:center;min-height:44px;padding:4px 13px;border-radius:10px;background:var(--tint);text-decoration:none;font-weight:500;line-height:1.2}
.rw{background:var(--card);border-radius:14px;padding:12px 14px}.rw b{font-weight:600}.rw p{color:var(--soft);font-size:15.5px}.rw .ch{margin-top:8px}.ls .rw{padding:12px 14px}
.tag{background:#f3c95f;color:#2c2000;border-radius:7px;padding:2px 8px;font-weight:600;font-size:14.5px;margin-inline-end:8px}
.soft{color:var(--soft);font-size:15.5px;max-width:68ch}
@media (min-width:620px){.acts{grid-template-columns:1fr 1fr}}
'''
def page(path, title, desc, crumbs, body, index=True, lastmod=None, ld=None, warn=None):
    up = '../' * (path.count('/'))
    url = SITE + path
    bc = dict([('@context', 'https://schema.org'), ('@type', 'BreadcrumbList'), ('itemListElement', [dict([('@type', 'ListItem'), ('position', i + 1), ('name', n), ('item', SITE + p)]) for i, (n, p) in enumerate([('JobAstra', '')] + crumbs)])])
    js = ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n' for x in [bc] + ([ld] if ld else []))
    here = path.startswith('rajya/') or len(crumbs) == 1  # on job and news pages the heading right below says it already
    cr = '<span aria-hidden="true">/</span>'.join([f'<a href="{up}{p}">{e(n)}</a>' for n, p in [('JobAstra', '')] + crumbs[:-1]] + ([f'<span>{e(crumbs[-1][0])}</span>'] if here else []))
    out = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{'' if index else '<meta name="robots" content="noindex,follow">' + chr(10)}<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}icon512.png">
<meta property="og:site_name" content="JobAstra">
<meta name="theme-color" content="#0c3c96">
<link rel="icon" href="{up}icon512.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anek+Latin:wght@400;500;600;700&amp;display=swap">
<link rel="stylesheet" href="{up}page.css">
{js}</head>
<body>
<header class="top"><div><a href="{up}"><svg viewBox="0 0 28 28" aria-hidden="true"><path d="M4 24 23 5M15 4h9v9"/><path d="M4 16v8h8" opacity=".55"/></svg>JobAstra</a><a href="{up}naukri/">All jobs</a></div></header>
<main>
<nav class="crumb" aria-label="You are here">{cr}</nav>
{body}
<p class="nt">{e(warn or T('warn'))}</p>
{'<div><p class="soft">Follow JobAstra here too</p><div class="ch" style="margin-top:6px">' + ''.join(f'<a href="{e(ND["ch"][k])}" target="_blank" rel="noopener">{v}</a>' for k, v in CHN) + '</div></div>' if CHN else ''}
<p class="soft">JobAstra is not a government site. Always confirm on the official site before you fill a form. Jobs checked on {dm(CHECK)}. <a href="{up}about/">About and sources</a>, <a href="{up}privacy/">privacy policy</a>.</p>
<p class="soft">&copy; 2026 JobAstra &middot; Nandini Kalita. All rights reserved.</p>
</main>
</body>
</html>
'''
    f = DOC/path/'index.html' if path.endswith('/') else DOC/path
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(out, encoding='utf8')
    if index: MAP.append((url, lastmod or CHECK))

def when(j):
    if closed(j): return 'Form closed'
    if j['a'] == 'soon': return 'Form opens soon'
    if soon(j): return f"Opens {dm(j['a'])}"
    return f"Last date {dm(j['l'])}" if j['l'] else 'See the notice for the last date'
jl = lambda j, up: f'''<a href="{up}naukri/{JU[j['id']]}/"><b>{e(en(j['t']))}</b><small>{e(en(j['o']))}{', ' + num(j['n']) + (' post' if j['n'] == 1 else ' posts') if j['n'] else ''}, {e(sname(j['s']))}</small><small><em>{e(when(j))}</em></small></a>'''
nl = lambda n, up: f'''<a href="{up}khabar/{NU[n['id']]}/"><b>{e(n['t'][1])}</b><small>{e(sname(n['s']))}, {NTAG[n['k']]}</small></a>'''
ls = lambda a: '<div class="ls">' + ''.join(a) + '</div>'
def table(rows): return '<div class="card"><dl>' + ''.join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in rows if a and b) + '</dl></div>'
host = lambda u: urllib.parse.urlsplit(u).hostname.removeprefix('www.')
wa = lambda title, path: f'<a class="bt" href="https://wa.me/?text={urllib.parse.quote(title + chr(10) + SITE + path)}" target="_blank" rel="noopener">Share on WhatsApp</a>'
out = lambda u, c, t: f'<a class="{c}" href="{e(u)}" target="_blank" rel="noopener">{t}</a>'
from config import DEG, FLD, closure
short = lambda c: DEG[c][1]
STEP = {'online':['s1','o2','o3','o4','o5','o6'], 'offline':['s1','f2','f3','f4','f5'], 'walkin':['s1','w2','w3'], '':['s1','o2','o4','o6']}

def linkbox(j, label):
    """Official website, apply, notification and result links of one job. A link we do not have is shown as missing."""
    k = j.get('lk', {}); doc = lambda u: bool(re.search(r'\.pdf($|\?)|document-details', u, re.I))
    def tile(c, name, p, sub=''):
        if not p: return f'<span class="lt off"><b>{e(name)}</b><small>{e(sub or T("lkX"))}</small></span>'
        return f'<a class="lt {c}" href="{e(p[0])}" target="_blank" rel="noopener"><b>{e(name)}</b><small>{e(sub or host(p[0]))}{"" if p[1] else " *"}</small></a>'
    s = k.get('s'); ap = k['a'] if k.get('a') else s if j['m'] == 'online' else None
    A = (None, T('last') + ': ' + dm(j['l'])) if closed(j) else (None, T('lkO')) if j['m'] == 'offline' else (None, T('walkin')) if j['m'] == 'walkin' else (ap, '' if not (ap and j['a'] and j['a'] != 'soon' and j['a'] > TODAY) else T('opens') + ': ' + dm(j['a']))
    n = k.get('n'); r = k.get('r') or s
    h = tile('', T('lkS'), s) + tile('g', T('lkA'), *A) + tile('y', T('lkN'), n, T('lkP') + ': ' + host(n[0]) if n and len(n) > 2 else '') + tile('', T('links')[:-1] if T('links') == 'Results' else T('links'), r, T('lkR') if r else '')
    return f'<h2>{e(T("lkT"))}</h2><div class="lks">{h}</div>' + (f'<p class="soft">{e(T("lkQ"))}</p>' if ' *</small>' in h else '')

def job(j):
    x, y, up, n = j.get('x', {}), j.get('e') or j.get('x', {}), '../../', num(j['n']) if j['n'] else ''
    t2, o2 = en(j['t']), en(j['o'])
    loc = ', '.join(dict.fromkeys(z for z in (j['c'], j['d'], sname(j['s'])) if z))
    q = ', '.join(QUAL[k] for k in j['q'])
    a, l = j['a'] if j['a'] not in ('', 'soon') else '', j['l']
    how = {'online':'online', 'offline':'offline', 'walkin':'', '':''}[j['m']]
    lead = f"{j['o']} mein {j['t']}{' ki ' + n + ' post' if n else ''} ke liye bharti hai."
    lead2 = f"{o2} is hiring for {t2}{' (' + n + (' post)' if j['n'] == 1 else ' posts)') if n else ''}."
    if closed(j): lead += f" Iske form {dm(l)} ko band ho gaye."; lead2 += f" Applications closed on {dm(l)}."
    elif j['m'] == 'walkin': lead += f" Seedha interview hoga{', ' + dm(l) + ' tak' if l else ''}."; lead2 += f" It is a walk-in interview{', until ' + dm(l) if l else ''}."
    elif a and l: lead += f" Form {dm(a)} se {dm(l)} tak {how} bhar sakte hain.".replace('  ', ' '); lead2 += f" Apply {how} from {dm(a)} to {dm(l)}.".replace('  ', ' ')
    elif l: lead += f" Form ki last date {dm(l)} hai."; lead2 += f" The last date to apply is {dm(l)}."
    elif a: lead += f" Form {dm(a)} se khulega."; lead2 += f" Applications open on {dm(a)}."
    else: lead += ' Form ki tareekh abhi nahi aayi.'; lead2 += ' Application dates are not out yet.'
    src = j['r'] if j.get('r') else ['FreeJobAlert', 'https://www.freejobalert.com/government-jobs/' if j['s'] == 'IN' else 'https://www.freejobalert.com/state-government-jobs/']
    trust = (f"<p class=\"ok\">{e(T('ver'))}, {dm(j.get('ck') or CHECK)}.{' ' + out(src[1], '', 'Open the official notice') if j.get('r') else ''}</p>" if j['v'] == 1 else f"<p class=\"nt\">{e(T('rep'))} ({dm(j.get('ck') or CHECK)}). Source: {out(src[1], '', e(src[0]))}.</p>")
    u = j['u'] or src[1]
    label = 'Open the official site to apply' if j['u'] and j['m'] == 'online' else 'Open the official notice' if j['u'] else f"See the notice link ({src[0]})"
    head = 'Form closed' if closed(j) else 'Form opens soon' if j['a'] == 'soon' else f'Form opens: {dm(a)}' if soon(j) else f'Last date: {dm(l)}' if l else 'See the notice for the last date'
    rows = [('Post', j['t']), ('Vibhag', j['o']), ('Kitni post', n), ('Form kab se', dm(a) if a else ''), (H('last'), dm(l) if l else ''), (H('who'), q or H('see')), (H('age'), x.get('age')), (H('fee'), x.get('fee')), (H('sel'), x.get('sel')), (H('pay'), x.get('pay')), ('Exam', x.get('exam')), (H('loc'), x.get('loc', loc)), (H('send'), x.get('send')), (H('mode'), H(j['m'] or 'see')), ('Kaam', H('ctN') if j.get('ct') else ''), (H('note'), x.get('note')), (', '.join(H(k) for k in ('age', 'fee', 'sel', 'pay') if not x.get(k)), H('see'))]
    E = T
    rows2 = [('Post', t2), ('Organisation', o2), ('Posts', n), ('Opens', dm(a) if a else ''), (E('last'), dm(l) if l else ''), (E('who'), q or E('see')), ('Degrees that fit', ', '.join(short(z) + (f" ({num(j['dn'][z])})" if z in j.get('dn', {}) else '') for z in j.get('g', []) if z != 'iti')), (E('age'), y.get('age')), (E('fee'), y.get('fee')), (E('sel'), y.get('sel')), (E('pay'), y.get('pay')), ('Exam', y.get('exam')), (E('loc'), y.get('loc', loc.replace('Poora India', 'All India'))), (E('send'), tr(y.get('send', ''))), (E('mode'), E(j['m'] or 'see')), ('Kind of work', E('ctN') if j.get('ct') else ''), (E('note'), y.get('note')), (', '.join(E(k) for k in ('age', 'fee', 'sel', 'pay') if not y.get(k)), E('see'))]
    like = sorted((( (3 if o['k'] == j['k'] else 0) + (2 if o['s'] == j['s'] else 0) + len(set(o['q']) & set(j['q'])), o) for o in OPEN if o['id'] != j['id'] and o['s'] in (j['s'], 'IN')), key=lambda z: -z[0])[:6]
    acts = '' if closed(j) else f'<div class="acts" id="ap">{out(u, "bt p", e(label) + " (" + e(host(u)) + ")")}<a class="bt" href="{up}#{j["id"]}">Open to save this job</a>{wa(t2 + ", " + o2 + (": " + n + " posts" if n else "") + (", last date " + dm(l) if l else ""), "naukri/" + JU[j["id"]] + "/")}</div>'
    steps = '' if closed(j) else f"<h2>{e(T('how'))}</h2><div class=\"card\"><ol class=\"st\">" + ''.join(f'<li><span>{e(T(k))}</span></li>' for k in STEP[j['m']]) + '</ol></div>'
    st = [('Jobs', 'naukri/')] + ([(sname(j['s']), f"rajya/{SU[j['s']]}/")] if j['s'] != 'IN' else [])
    path = f"naukri/{JU[j['id']]}/"
    news = [z for z in LIVE if z['s'] == j['s'] and j['s'] != 'IN'][:3]
    body = f'''<div><h1>{e(t2)}</h1><p class="org">{e(o2)}</p></div>
<p>{e(lead2)}</p>
<div class="card key{' shut' if closed(j) else ''}" id="ky"{f' data-l="{l}"' if l else ''}><strong>{e(head)}</strong>{f'{n} ' + ('post' if j['n'] == 1 else 'posts') if n else ''}</div>
{trust}
{acts}
{linkbox(j, label)}
<h2>Full details</h2>
{table(rows2)}
{steps}
<section lang="hi-Latn"><h2>Hinglish mein</h2><p style="margin:6px 0 10px">{e(lead)}</p>{table(rows)}</section>
{'<h2>' + e(T('similar')) + '</h2>' + ls(jl(o, up) for _, o in like) if like else ''}
{'<h2>News from ' + e(sname(j['s'])) + '</h2>' + ls(nl(z, up) for z in news) if news else ''}
<div class="ch"><a href="{up}naukri/">All jobs</a><a href="{up}khabar/">Job news</a>{f'<a href="{up}rajya/{SU[j["s"]]}/">{e(sname(j["s"]))} page</a>' if j['s'] != 'IN' else ''}</div>
<script>(function(){{var k=document.getElementById('ky'),l=k.dataset.l;if(!l)return;var n=new Date(Date.now()+198e5).toISOString().slice(0,10);if(n>l){{k.className='card key shut';k.firstChild.textContent='Form closed';var a=document.getElementById('ap');if(a)a.hidden=true,a.style.display='none'}}}})()</script>'''
    title = f"{o2} recruitment: {t2}" + (f', {n} posts' if n else '') + (', closed' if closed(j) else f', last date {dsh(l)}' if l else '')
    ld = None
    if j['v'] == 1 and j['id'] in POSTED and j['u'] and l and not closed(j) and not soon(j):
        adr = {'@type': 'PostalAddress', 'addressCountry': 'IN'}
        if j['s'] != 'IN': adr['addressRegion'] = ename(j['s'])
        if j['c']: adr['addressLocality'] = j['c']
        ld = {'@context': 'https://schema.org', '@type': 'JobPosting', 'title': t2, 'description': '<p>' + e(lead2) + '</p><ul>' + ''.join(f'<li>{e(a_)}: {e(b_)}</li>' for a_, b_ in rows2 if b_) + '</ul>', 'datePosted': POSTED[j['id']], 'validThrough': l, 'hiringOrganization': {'@type': 'Organization', 'name': o2}, 'jobLocation': {'@type': 'Place', 'address': adr}, 'directApply': False}
    page(path, title, lead2, st + [(t2, path)], body, warn=CWARN if j['k'] == 'company' else None, index=rich(j), lastmod=max(CHECK, (D(l) + datetime.timedelta(1)).isoformat()) if closed(j) else CHECK, ld=ld)

def news(n):
    up, old = '../../', n['h'] < TODAY
    j = next((z for z in OPEN if z['id'] == n.get('j')), None)
    o = n['u'] if len(n['u']) > 1 else None
    rel = [z for z in LIVE if z['id'] != n['id'] and z['s'] == n['s']][:4]; rel += [z for z in LIVE if z['id'] != n['id'] and z not in rel][:6 - len(rel)]
    acts = (f'<a class="bt p" href="{up}naukri/{JU[j["id"]]}/">See this job</a>' if j else '') + (out(o[1], 'bt' if j else 'bt p', f'{e(o[0])}: official site') if o else '')
    acts += wa(n['t'][1], f"khabar/{NU[n['id']]}/")
    crumbs = [('Job news', 'khabar/')] + ([(sname(n['s']), f"rajya/{SU[n['s']]}/")] if n['s'] != 'IN' else [])
    path = f"khabar/{NU[n['id']]}/"
    body = f'''<div><p class="soft" style="margin-bottom:8px"><span class="tag">{NTAG[n['k']]}</span>{e(sname(n['s']))}, {dm(n['d'])}</p><h1>{e(n['t'][1])}</h1></div>
{'<p class="card key shut"><strong>This is old news</strong>See the official site for the latest.</p>' if old else ''}
<p>{e(n['b'][1])}</p>
{f'<p class="nt"><strong>{e(T("note"))}</strong>{e(n["w"][1])}</p>' if n.get('w') else ''}
{f'<p class="{"ok" if n["v"] == 1 else "nt"}">{e(T("ver" if n["v"] == 1 else "rep"))}.</p>' if n['v'] else ''}
{f'<div class="acts">{acts}</div>' if acts else ''}
{'<div><p class="soft">Source</p><div class="ch" style="margin-top:6px">' + ''.join(out(z[1], '', e(z[0])) for z in n['r']) + '</div></div>' if n['r'] else ''}
{f'<section lang="hi-Latn"><h2>{e(n["t"][0])}</h2><p style="margin-top:6px">{e(n["b"][0])}</p><p style="margin-top:8px">{e(n["w"][0])}</p></section>' if n.get('w') else ''}
{'<h2>More news</h2>' + ls(nl(z, up) for z in rel) if rel else ''}
<div class="ch"><a href="{up}khabar/">All news</a><a href="{up}naukri/">All jobs</a>{f'<a href="{up}rajya/{SU[n["s"]]}/">{e(sname(n["s"]))} page</a>' if n['s'] != 'IN' else ''}</div>'''
    page(path, n['t'][1] + ' | JobAstra', n['b'][1], crumbs + [(n['t'][1], path)], body, index=not old, lastmod=max(n['d'], CHECK))

cl = lambda c, up: f'''<a href="{up}company/{c['id'][2:]}/"><b>{e(tr(c['n']))}</b><small>{e(c['r'][1])}</small></a>'''
CSTEP = ['Keep a resume ready: name, phone, education and work experience. The NCS site makes one for free.', 'Open the company site and choose your city or state as the location.', 'Open a post that fits your education and experience, read it fully, then press Apply.', 'Check that any interview message is from the official email or number of the company. Pay nobody.']
TSTEP = ['Check the age, education, fee and place of training on the official page.', 'Ask in writing: is the job assured or only helped with, and what happens if you leave midway.', 'Register online or at the centre. Carry Aadhaar, marksheets, a photo and your bank passbook.', 'Finish the training, take the certificate, then attend company interviews.']
def comp(c):
    up, course, path = '../../', c['k'] == 'course', f"company/{c['id'][2:]}/"
    q, two = ', '.join(QUAL[k] for k in c['q']), lambda k, i: c[k][i] if c.get(k) else ''
    rows = [('Kya hai' if course else 'Kaisi naukri', c['r'][0]), (H('who'), q or 'Har post ki alag, site par dekhein'), ('Fresher', 'Apply kar sakte hain' if c['fr'] else ''), (H('loc'), two('p', 0)), (H('fee'), two('f', 0) or ('Judne se pehle poochhein' if course else '')), (H('note'), two('w', 0))]
    rows2 = [('What you get' if course else 'Kinds of jobs', c['r'][1]), ('Who can apply', q or 'Differs by post, see the site'), ('Freshers', 'Can apply' if c['fr'] else ''), ('Place', two('p', 1)), ('Fee', two('f', 1) or ('Ask before you join' if course else '')), ('Note', two('w', 1))]
    nm = tr(c['n']); lead = f"{nm}: {c['r'][1]}." + (f" {two('p', 1)}." if c.get('p') else '')
    trust = f'<p class="ok">Written from the official site on {dm(CHECK)}. Open posts change every day, so see the live list there.</p>' if c['v'] == 1 else f'<p class="nt">{e(T("rep"))}.</p>'
    like = [x for x in CO if x['k'] == c['k'] and x['id'] != c['id']][:5]
    body = f'''<div><h1>{e(nm)}{'' if course else ': jobs and apply link'}</h1><p class="org">{e(CK[c['k']])}</p></div>
{table(rows2)}
{trust}
<div class="acts">{out(c['u'], 'bt p', 'Open the official site (' + e(host(c['u'])) + ')')}<a class="bt" href="{up}#{c['id']}">Open to save</a>{wa(nm + ': ' + c['r'][1], path)}</div>
<h2>{e(T('how'))}</h2><div class="card"><ol class="st">{''.join(f'<li><span>{e(z)}</span></li>' for z in (TSTEP if course else CSTEP))}</ol></div>
<section lang="hi-Latn"><h2>Hinglish mein</h2><div style="margin-top:8px">{table(rows)}</div></section>
{'<h2>' + e(T('similar')) + '</h2>' + ls(cl(x, up) for x in like) if like else ''}
<div class="ch"><a href="{up}company/">All companies and courses</a><a href="{up}naukri/">All jobs</a></div>'''
    page(path, (f"{nm}: training and jobs" if course else f"{nm} careers: jobs, who can apply, official link") + ' | JobAstra', lead, [('Companies and courses', 'company/'), (nm, path)], body, warn=CWARN)

def ben(s):
    if s.get('b'): return s['b'][1]
    k, v = s['f']; return tr(v) if k == 'text' else T(k).replace('{x}', v)
def state(c):
    up, nm = '../../', P[c]['n']
    J = sorted((j for j in OPEN if j['s'] == c), key=lambda j: (soon(j), j['l'] or '9'))
    N, L, S = [n for n in LIVE if n['s'] == c], [l for l in LINKS if l['s'] == c], [s for s in SCH if s['s'] == c]
    path = f'rajya/{SU[c]}/'
    links = ls(f'''<div class="rw"><b>{e(tr(l['n']))}</b>{'' if l['ok'] else '<p>It did not open during our check. Try from India.</p>'}<div class="ch">{''.join(out(u, '', e(tr(a))) for a, u in l['l'])}</div></div>''' for l in L)
    sch = ls(f'''<div class="rw"><b>{e(tr(s['t']))}</b><p>{e(ben(s))}{'. ' + e(s['w'][1]) if s.get('w') else ''}</p>{'<div class="ch">' + out(s['u'], '', 'Official page') + '</div>' if s.get('u') else ''}</div>''' for s in S)
    posts = sum(j['n'] for j in J)
    lead = f"{len(J)} open {'job' if len(J) == 1 else 'jobs'} in {nm}, with last dates." if J else f'Our list has no open jobs in {nm} right now.'
    if L: lead += f" Below are official links for {nm} results and recruitment" + (', and government schemes.' if S else '.')
    body = f'''<h1>{e(nm)}: government jobs, results and schemes</h1>
<p>{e(lead)}</p>
{'<h2>News of upcoming recruitment</h2>' + ls(nl(n, up) for n in N) if N else ''}
{'<h2>Jobs</h2>' + ls(jl(j, up) for j in J) if J else ''}
<div class="ch"><a href="{up}naukri/#poora-india">Jobs open to all India</a><a href="{up}company/">Companies and courses</a></div>
{'<h2>Course, then a job</h2>' + ls(cl(c_, up) for c_ in CO if c in c_['s']) if any(c in c_['s'] for c_ in CO) else ''}
{'<h2>Official links: results, admit cards, recruitment</h2>' + links if L else ''}
{'<h2>Government schemes</h2>' + sch if S else ''}'''
    page(path, f'{nm} govt jobs, results and schemes (sarkari naukri) | JobAstra', lead, [('States', 'rajya/'), (nm, path)], body, index=bool(J or N))
    return len(J), len(N)

for d in ('naukri', 'khabar', 'rajya', 'company', 'privacy', 'about', 'contact'): shutil.rmtree(DOC/d, ignore_errors=True)
(DOC/'page.css').write_text(CSS, encoding='utf8')
for j in JOBS: job(j)
for n in NEWS: news(n)
for c in CO: comp(c)
cnt = {c: state(c) for c in P}
if CO:
    lead = f"{sum(c['k'] != 'course' for c in CO)} companies and {sum(c['k'] == 'course' for c in CO)} training courses, all with official links. It also says where freshers can apply."
    page('company/', 'Company jobs and training that leads to a job: official links | JobAstra', lead, [('Companies and courses', 'company/')], f'<h1>Company jobs, and training that leads to a job</h1><p>{e(lead)}</p>' + ''.join(f'<h2>{e(v)}</h2>' + ls(cl(c, '../') for c in CO if c['k'] == k) for k, v in CK.items()), warn=CWARN)
O = sorted(OPEN, key=lambda j: (soon(j), j['l'] or '9'))
near = [j for j in O if j['l'] and days(j['l']) <= 7 and not soon(j)]
groups = [('poora-india', 'All India', [j for j in O if j['s'] == 'IN'])] + [(SU[c], P[c]['n'], [j for j in O if j['s'] == c]) for c in sorted(P, key=lambda c: P[c]['n'])]
FI = {'airport':'airport-airline','post':'courier-post-delivery','water':'water-irrigation','agri':'agriculture-farming','vet':'veterinary-animals-fishery','forest':'forest-nature','health':'hospital-nursing-pharmacy','teach':'school-college-teaching','it':'computer-data-entry-it','office':'clerk-typist-office','police':'police-army-security-fire','rail':'railway-metro-bus-port','bank':'bank-insurance-accounts','power':'electricity-solar','oil':'oil-gas-mines-steel','engg':'engineer-construction','trade':'iti-trades-apprentice','law':'law-court','social':'social-work-women-child','sci':'science-research','lib':'library-language-media','hotel':'hotel-food-sports'}
hub = []
for k_, sl_ in FI.items():
    v_ = FLD[k_]; a_ = sorted((j for j in OPEN if k_ in j.get('f', [])), key=lambda j: j['l'] or '9'); c_ = [c for c in CO if k_ in c.get('fl', [])]
    if not a_ and not c_: continue
    nm_ = v_['n'][1]; hub.append((f'kaam/{sl_}/', nm_, len(a_)))
    page(f'kaam/{sl_}/', f'{nm_} jobs: {len(a_)} open now | JobAstra', v_['d'][1], [('Jobs', 'naukri/'), (nm_, f'kaam/{sl_}/')], f'<h1>{e(nm_)} jobs</h1><p>{e(v_["d"][1])}</p>' + (f'<div class="ch">' + ''.join(out(u, '', e(t)) for t, u in v_['l']) + '</div>' if v_['l'] else '') + (ls(jl(j, '../../') for j in a_) if a_ else '') + ('<h2>Companies</h2>' + ls(cl(c, '../../') for c in c_) if c_ else '') + f'<section lang="hi-Latn"><h2>Hinglish mein</h2><p style="margin-top:6px">{e(v_["d"][0])}</p></section>', index=len(a_) + len(c_) >= 2)
deg = []; seen_ = set()
for c_ in DEG:
    if DEG[c_][0] in ('5', '8', '10', '12') or c_ in ('grad', 'pg', 'dip'): continue
    cl_ = closure(c_) - {'grad', 'pg', 'dip', '12', '12s', '12c', '12a', '10', '8', '5'} | {c_}
    x_ = sorted((j for j in OPEN if set(j.get('g', [])) & cl_), key=lambda j: j['l'] or '9')
    if len(x_) < 2: continue
    key_ = frozenset(j['id'] for j in x_); new_ = key_ not in seen_; seen_.add(key_)  # the same list under another degree is kept out of search
    nm_, path_ = DEG[c_][1], f"padhai/{slug(DEG[c_][1])}/"
    y_ = sorted((j for j in OPEN if 'grad' in j.get('any', []) and j not in x_), key=lambda j: j['l'] or '9') if 'grad' in closure(c_) else []
    deg.append((path_, nm_, len(x_), DEG[c_][0]))
    d_ = f"{len(x_)} government jobs that accept {nm_}, with last dates and official links." + (f" {len(y_)} more are open to a graduate of any subject." if y_ else '')
    page(path_, f'Jobs for {nm_}: {len(x_)} open now | JobAstra', d_, [('Jobs', 'naukri/'), ('By degree', 'padhai/'), (nm_, path_)], f'<h1>Jobs for {e(nm_)}</h1><p>{e(d_)}</p>' + ls(jl(j, '../../') for j in x_) + ('<h2>Any graduate can apply</h2>' + ls(jl(j, '../../') for j in y_) if y_ else ''), index=new_)
LN = {'iti':'ITI','dip':'Diploma','grad':'Graduate','pg':'PG','phd':'PhD'}
page('padhai/', 'Government jobs by degree: B.V.Sc, B.Com, B.Sc Nursing, LLB, MBA | JobAstra', 'Choose your degree and see the government jobs that accept it.', [('Jobs', 'naukri/'), ('By degree', 'padhai/')], '<h1>Jobs by degree</h1><p>Choose your degree and see the government jobs that accept it.</p>' + ''.join(f'<h2>{LN[l_]}</h2>' + ls(f'<a href="../{a}"><b>{e(b)}</b><small>{n_} jobs</small></a>' for a, b, n_, z_ in deg if z_ == l_) for l_ in LN if any(z[3] == l_ for z in deg)))
lead = f"{len(O)} jobs, {num(sum(j['n'] for j in O))} posts. Last date, age, fee and how to apply for each one."
page('naukri/', f'Government jobs list: {len(O)} openings with last dates (sarkari naukri) | JobAstra', lead, [('Jobs', 'naukri/')], f'<h1>List of government jobs</h1><p>{e(lead)}</p><div class="ch"><a href="../kaam/contract/">Contract jobs</a><a href="../kaam/driver-guard-peon/">Driver, guard, peon</a><a href="../kaam/panchayat-anganwadi/">Panchayat, Anganwadi</a><a href="../padhai/">Jobs by degree</a>' + ''.join(f'<a href="../{a}">{e(b)}</a>' for a, b, _ in hub) + '</div><div class="ch">' + ''.join(f'<a href="#{i}">{e(nm)} ({len(a)})</a>' for i, nm, a in groups if a) + '</div>' + ('<h2>Closing in 7 days</h2>' + ls(jl(j, '../') for j in near) if near else '') + ''.join(f'<h2 id="{i}">{e(nm)}</h2>' + ls(jl(j, '../') for j in a) for i, nm, a in groups if a))
KIND = [('contract', 'Contract and temporary government jobs', lambda j: j.get('ct'), 'NHM, hospital, university, Mission Vatsalya, ECHS and project jobs for a fixed period. Many pay a fixed amount each month. These are not permanent jobs.', 'Contract aur temporary naukri: NHM, hospital, university aur project ka kaam. Kai jagah har mahine fixed salary milti hai. Yeh pakki naukri nahi hoti.'),
 ('driver-guard-peon', 'Driver, guard, peon, mali and helper jobs', lambda j: j.get('hp'), 'Driver, security guard, peon, mali, cook, sweeper, MTS and attendant jobs in government offices, courts, hospitals and universities.', 'Driver, guard, peon, mali, cook, safai karmchari, MTS aur attendant ki naukri, sarkari office, court, hospital aur university mein.'),
 ('panchayat-anganwadi', 'Panchayat and Anganwadi jobs', lambda j: j['k'] in ('panch', 'angan'), 'Gram Panchayat, Janpad Panchayat, Zilla Panchayat and Anganwadi jobs. Most are only for people of the same village, ward or district.', 'Gram Panchayat, Janpad Panchayat, Zilla Panchayat aur Anganwadi ki naukri. Zyadatar sirf usi gaon, ward ya zile ke logon ke liye.')]
for k_, nm_, f_, d_, h_ in KIND:
    a_ = sorted((j for j in OPEN if f_(j)), key=lambda j: j['l'] or '9')
    if a_: page(f'kaam/{k_}/', f'{nm_}: {len(a_)} open now | JobAstra', d_, [('Jobs', 'naukri/'), (nm_, f'kaam/{k_}/')], f'<h1>{e(nm_)}</h1><p>{e(d_)}</p>' + ls(jl(j, '../../') for j in a_) + f'<section lang="hi-Latn"><h2>Hinglish mein</h2><p style="margin-top:6px">{e(h_)}</p></section>')
lead = 'Which recruitment is coming, which notice is awaited and when each exam is. Every item has its source and a link to the official site.'
page('khabar/', 'Job news: upcoming government recruitment, notices and exams | JobAstra', lead, [('Job news', 'khabar/')], f'<h1>Job news</h1><p>{e(lead)}</p>' + ls(nl(n, '../') for n in LIVE))
lead = 'Choose your state. Jobs, upcoming recruitment, official result links and schemes, all on one page.'
page('rajya/', 'Government jobs, results and schemes by state | JobAstra', lead, [('States', 'rajya/')], f'<h1>Choose your state</h1><p>{e(lead)}</p>' + ls(f'<a href="{SU[c]}/"><b>{e(P[c]["n"])}</b><small>{cnt[c][0]} {"job" if cnt[c][0] == 1 else "jobs"}{", " + str(cnt[c][1]) + " news" if cnt[c][1] else ""}</small></a>' for c in sorted(P, key=lambda c: P[c]['n'])))
REPO = 'https://github.com/nandinikalita19-web/jobastra/issues'
PRIV = [
 ('No account, no name, no phone number', 'You can use JobAstra without signing in. The app does not ask for your name, phone number, email, Aadhaar or any document.'),
 ('What stays on your phone', 'Your state, district, city, education, language, saved jobs, applied jobs, quiz score and notification setting are kept inside the app on your phone. JobAstra does not receive them. If backup is on in your phone, Android may keep a copy in your own Google account.'),
 ('Location', 'Location is used only when you press "Find my location". The app asks Android for your approximate location once, finds your state and district on the phone itself, and does not send or save the location. You can say no and choose your state by hand.'),
 ('Notifications', 'If you switch notifications on, the app checks the JobAstra website about every 8 hours for new jobs and reminds you about saved jobs. You can switch this off in the Saved tab or in phone settings.'),
 ('What the internet connection shows', 'The app and website load lists from GitHub Pages, and some languages load a font from Google Fonts. Like any website, these services can see your IP address and phone type. Their own privacy policies apply.'),
 ('Links to other sites', 'Links to government sites, companies, news sites, LinkedIn, Naukri.com and WhatsApp open outside JobAstra. What you type there goes to them, not to us.'),
 ('Ads and tracking', 'JobAstra has no ads and no tracking tools today. If that changes, this page will change first.'),
 ('Children', 'JobAstra is made for people looking for work and exams. It does not knowingly collect information from anyone, including children.'),
 ('Delete everything', 'Uninstall the app, or open phone Settings, Apps, JobAstra, Storage, Clear data. We hold no copy.')]
page('privacy/', 'Privacy policy | JobAstra', 'JobAstra has no account and collects no personal information. What stays on your phone, and what location and notifications are used for.', [('Privacy policy', 'privacy/')], '<h1>Privacy policy</h1><p>This policy is for the JobAstra app (in.jobastra.app) and this website. Date: 28 December 2026.</p>' + ''.join(f'<h2>{e(a)}</h2><p>{e(b)}</p>' for a, b in PRIV) + f'<h2>Questions</h2><p>Write to us here: {out(REPO, "", "JobAstra questions")}. What you write there is public, so do not share your phone number or documents.</p><section lang="hi-Latn"><h2>Hinglish mein</h2><p style="margin-top:6px">JobAstra mein account nahi banta aur aapka naam, number ya kaagaz nahi maanga jaata. Aapka rajya, padhai aur save ki hui naukri sirf aapke phone mein rehti hai. Location sirf button dabane par, sirf rajya aur zila pata karne ke liye use hoti hai aur kahin nahi bheji jaati. App hatane par sab mit jaata hai.</p></section>')
HOSTS = sorted({host(u) for l in LINKS for _, u in l['l']} | {host(j['u']) for j in JOBS if j['u'] and j['v'] == 1})
page('about/', 'About JobAstra and its sources | JobAstra', 'JobAstra is a private, independent app. It is not a government app. See where its information comes from.', [('About and sources', 'about/')], f'<h1>About JobAstra and its sources</h1><p class="nt"><strong>JobAstra is not a government app</strong>It is private and independent. It does not represent any government, department or recruiting body, and it does not accept applications. You always apply on the official site.</p><h2>Where the information comes from</h2><p>A green mark means the details were seen on the official site of the department. Everything else says "{e(T("rep"))}" and names its source. Official notices are read from department sites twice a day.</p><h2>Official sites used ({len(HOSTS)})</h2><div class="card"><p style="font-size:16px;line-height:1.7;overflow-wrap:anywhere">{", ".join(e(h) for h in HOSTS)}</p></div><h2>Found a mistake?</h2><p>Tell us here: {out(REPO, "", "report a mistake")}. This page is public, so do not share personal details.</p>')
page('contact/', 'Contact JobAstra | JobAstra', 'How to reach JobAstra and report a wrong or closed job. JobAstra is a private, independent app, not a government app.', [('Contact', 'contact/')], f'<h1>Contact</h1><p class="nt"><strong>JobAstra is a private, independent app</strong>Made by Nandini Kalita. It is not a government app and does not accept job applications. You always apply on the official site.</p><h2>Reach us</h2><p>Message us here: {out(REPO, "", "JobAstra contact")}. This link is public, so do not share your phone number, documents or any password.</p><h2>Report a wrong or closed job</h2><p>If a job, date or link looks wrong, tell us at the same link and name the job. We check it against the official notice and fix it.</p><section lang="hi-Latn"><h2>Hinglish mein</h2><p style="margin-top:6px">JobAstra ek private app hai, Nandini Kalita ne banaya hai. Yeh sarkari app nahi hai. Koi galti ya band naukri dikhe toh upar diye link par naukri ka naam likhkar batayein. Yahan apna number, kaagaz ya password na daalein.</p></section>')
# A page for the owner: checks from a phone in India the official sites that did not open from our server. Not in the sitemap.
import hashlib
LC = sorted({l.split('|')[1] for l in (R/'data/org.txt').read_text(encoding='utf8').split('\n') if l.strip() and l.split('|')[2] == '0'} | {u for l in LINKS if not l['ok'] for _, u in l['l']} | {j['lk']['a'][0] for j in OPEN if j.get('lk', {}).get('a', [0, 1])[1] == 0})
(DOC/'jaanch').mkdir(exist_ok=True)
(DOC/'jaanch/index.html').write_text((R/'web/jaanch.html').read_text(encoding='utf8').replace('__L__', json.dumps(LC)).replace('__N__', str(len(LC))).replace('__V__', hashlib.md5(json.dumps(LC).encode()).hexdigest()[:4]), encoding='utf8')
MAP.insert(0, (SITE, CHECK))
(DOC/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>\n' for u, m in MAP) + '</urlset>\n', encoding='utf8')
(DOC/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n', encoding='utf8')
(DOC/'404.html').write_text(f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found | JobAstra</title><meta name="robots" content="noindex"><link rel="stylesheet" href="{SITE}page.css"></head><body><main style="padding-top:40px"><h1>Page not found</h1><p>This job may be old and already removed.</p><div class="acts"><a class="bt p" href="{SITE}naukri/">See all jobs</a><a class="bt" href="{SITE}khabar/">Job news</a></div></main></body></html>\n''', encoding='utf8')
print(f'{len(JOBS)} jobs ({len(OPEN)} open, {sum(not rich(j) for j in JOBS)} not for search), {len(NEWS)} news, {len(P)} states, {len(MAP)} in sitemap')
