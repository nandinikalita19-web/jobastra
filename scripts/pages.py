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
CK = {'bank':'Bank','ins':'Insurance','fin':'Finance, loan','it':'IT, office','shop':'Dukaan, delivery','care':'Hotel, airline','make':'Factory','course':'Course ke baad naukri'}
CWARN = 'Asli company naukri dene ke liye paisa nahi leti. Koi maange to mana karein aur 1930 par call karein.'
POSTED = dict(l.split('=') for l in (R/'data/posted.txt').read_text(encoding='utf8').split('\n') if '=' in l and l[0] != '#')
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5.5)))
TODAY = os.environ.get('JA_TODAY') or NOW.date().isoformat()
KEEP_JOB, KEEP_NEWS = 120, 45  # days a closed job or an old news page stays, marked as closed
T = lambda k, l='hl': I[l][k]
e = lambda s: html.escape(str(s), quote=True)
D = datetime.date.fromisoformat
days = lambda s: (D(s) - D(TODAY)).days
MON = 'January February March April May June July August September October November December'.split()
dm = lambda s: f'{D(s).day} {MON[D(s).month-1]} {D(s).year}'
dsh = lambda s: f'{D(s).day} {MON[D(s).month-1][:3]} {D(s).year}'
QUAL = {'8':'8th','10':'10th','12':'12th','iti':'ITI','dip':'Diploma','grad':'Graduate','eng':'B.Tech / B.E','pg':'PG','med':'Medical','law':'Law','phd':'PhD'}
TYPES = {'state':'State','central':'Central','bank':'Bank','railway':'Railway','police':'Police','defence':'Defence','teaching':'Teaching','medical':'Medical','psu':'PSU','court':'Court','research':'Research','company':'Company'}
NTAG = {'elaan':'Bharti ka elaan','notice':'Notice ka intezaar','form':'Form ki tareekh','exam':'Exam','cal':'Calendar','post':'JobAstra ki suchna'}

def num(n):
    s = str(n)
    if len(s) <= 3: return s
    a, b = s[:-3], s[-3:]
    return ','.join(re.findall(r'\d{1,2}(?=(?:\d\d)*$)', a)) + ',' + b
def en(s):  # the same small word list as the main page
    for a, b in ((r' aur anya', ' and others'), (r'\((\d+) post Tezpur mein\)', r'(\1 posts in Tezpur)'), (r' ki post\b', ' posts'), (r' aur ', ' and '), ('Alag-alag post', 'Various posts'), ('form dobara khula', 'form reopened'), (r'\(mahila\)', '(women)'), ('APGCL ke liye', 'for APGCL')): s = re.sub(a, b, s)
    return s
sname = lambda c: 'Poora India' if c == 'IN' else P[c]['n']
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
<html lang="hi-Latn">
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
<header class="top"><div><a href="{up}"><svg viewBox="0 0 28 28" aria-hidden="true"><path d="M4 24 23 5M15 4h9v9"/><path d="M4 16v8h8" opacity=".55"/></svg>JobAstra</a><a href="{up}naukri/">Sabhi naukri</a></div></header>
<main>
<nav class="crumb" aria-label="Aap yahan hain">{cr}</nav>
{body}
<p class="nt">{e(warn or T('warn'))}</p>
{'<div><p class="soft">JobAstra ko yahan bhi follow karein</p><div class="ch" style="margin-top:6px">' + ''.join(f'<a href="{e(ND["ch"][k])}" target="_blank" rel="noopener">{v}</a>' for k, v in CHN) + '</div></div>' if CHN else ''}
<p class="soft">JobAstra sarkari site nahi hai. Form bharne se pehle official site par zaroor milayein. Naukri ki list {dm(CHECK)} ko dekhi gayi.</p>
</main>
</body>
</html>
'''
    f = DOC/path/'index.html' if path.endswith('/') else DOC/path
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(out, encoding='utf8')
    if index: MAP.append((url, lastmod or CHECK))

def when(j):
    if closed(j): return 'Form band ho gaya'
    if j['a'] == 'soon': return 'Form jaldi khulega'
    if soon(j): return f"Form {dm(j['a'])} se"
    return f"Last date {dm(j['l'])}" if j['l'] else 'Last date notice mein dekhein'
jl = lambda j, up: f'''<a href="{up}naukri/{JU[j['id']]}/"><b>{e(j['t'])}</b><small>{e(j['o'])}{', ' + num(j['n']) + ' post' if j['n'] else ''}, {e(sname(j['s']))}</small><small><em>{e(when(j))}</em></small></a>'''
nl = lambda n, up: f'''<a href="{up}khabar/{NU[n['id']]}/"><b>{e(n['t'][0])}</b><small>{e(sname(n['s']))}, {NTAG[n['k']]}</small></a>'''
ls = lambda a: '<div class="ls">' + ''.join(a) + '</div>'
def table(rows): return '<div class="card"><dl>' + ''.join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in rows if a and b) + '</dl></div>'
host = lambda u: urllib.parse.urlsplit(u).hostname.removeprefix('www.')
wa = lambda title, path: f'<a class="bt" href="https://wa.me/?text={urllib.parse.quote(title + chr(10) + SITE + path)}" target="_blank" rel="noopener">WhatsApp par bhejein</a>'
out = lambda u, c, t: f'<a class="{c}" href="{e(u)}" target="_blank" rel="noopener">{t}</a>'
STEP = {'online':['s1','o2','o3','o4','o5','o6'], 'offline':['s1','f2','f3','f4','f5'], 'walkin':['s1','w2','w3']}

def job(j):
    x, y, up, n = j.get('x', {}), j.get('e') or j.get('x', {}), '../../', num(j['n']) if j['n'] else ''
    t2, o2 = en(j['t']), en(j['o'])
    loc = ', '.join(dict.fromkeys(z for z in (j['c'], j['d'], sname(j['s'])) if z))
    q = ', '.join(QUAL[k] for k in j['q'])
    a, l = j['a'] if j['a'] not in ('', 'soon') else '', j['l']
    how = {'online':'online', 'offline':'offline', 'walkin':''}[j['m']]
    lead = f"{j['o']} mein {j['t']}{' ki ' + n + ' post' if n else ''} ke liye bharti hai."
    lead2 = f"{o2} is hiring for {t2}{' (' + n + (' post)' if j['n'] == 1 else ' posts)') if n else ''}."
    if closed(j): lead += f" Iske form {dm(l)} ko band ho gaye."; lead2 += f" Applications closed on {dm(l)}."
    elif j['m'] == 'walkin': lead += f" Seedha interview hoga{', ' + dm(l) + ' tak' if l else ''}."; lead2 += f" It is a walk-in interview{', until ' + dm(l) if l else ''}."
    elif a and l: lead += f" Form {dm(a)} se {dm(l)} tak {how} bhar sakte hain."; lead2 += f" Apply {how} from {dm(a)} to {dm(l)}."
    elif l: lead += f" Form ki last date {dm(l)} hai."; lead2 += f" The last date to apply is {dm(l)}."
    elif a: lead += f" Form {dm(a)} se khulega."; lead2 += f" Applications open on {dm(a)}."
    else: lead += ' Form ki tareekh abhi nahi aayi.'; lead2 += ' Application dates are not out yet.'
    src = j['r'] if j.get('r') else ['FreeJobAlert', 'https://www.freejobalert.com/government-jobs/' if j['s'] == 'IN' else 'https://www.freejobalert.com/state-government-jobs/']
    trust = (f"<p class=\"ok\">{e(T('ver'))}, {dm(CHECK)}.{' ' + out(src[1], '', 'Official notice kholein') if j.get('r') else ''}</p>" if j['v'] == 1 else f"<p class=\"nt\">{e(T('rep'))}. Khabar ka source: {out(src[1], '', e(src[0]))}.</p>")
    u = j['u'] or src[1]
    label = 'Apply ki official site kholein' if j['u'] and j['m'] == 'online' else 'Official notice kholein' if j['u'] else f"Notice ka link dekhein ({src[0]})"
    head = 'Form band ho gaya' if closed(j) else 'Form jaldi khulega' if j['a'] == 'soon' else f'Form khulega: {dm(a)}' if soon(j) else f'Last date: {dm(l)}' if l else 'Last date notice mein dekhein'
    rows = [('Post', j['t']), ('Vibhag', j['o']), ('Kitni post', n), ('Form kab se', dm(a) if a else ''), (T('last'), dm(l) if l else ''), (T('who'), q or T('see')), (T('age'), x.get('age')), (T('fee'), x.get('fee')), (T('sel'), x.get('sel')), (T('pay'), x.get('pay')), ('Exam', x.get('exam')), (T('loc'), x.get('loc', loc)), (T('send'), x.get('send')), (T('mode'), T(j['m'])), (T('note'), x.get('note')), (', '.join(T(k) for k in ('age', 'fee', 'sel', 'pay') if not x.get(k)), T('see'))]
    E = lambda k: T(k, 'en')
    rows2 = [('Post', t2), ('Organisation', o2), ('Posts', n), ('Opens', dm(a) if a else ''), (E('last'), dm(l) if l else ''), (E('who'), q), (E('age'), y.get('age')), (E('fee'), y.get('fee')), (E('sel'), y.get('sel')), (E('pay'), y.get('pay')), ('Exam', y.get('exam')), (E('loc'), y.get('loc', loc.replace('Poora India', 'All India'))), (E('send'), y.get('send')), (E('mode'), E(j['m'])), (E('note'), y.get('note'))]
    like = sorted((( (3 if o['k'] == j['k'] else 0) + (2 if o['s'] == j['s'] else 0) + len(set(o['q']) & set(j['q'])), o) for o in OPEN if o['id'] != j['id'] and o['s'] in (j['s'], 'IN')), key=lambda z: -z[0])[:6]
    acts = '' if closed(j) else f'<div class="acts" id="ap">{out(u, "bt p", e(label) + " (" + e(host(u)) + ")")}<a class="bt" href="{up}#{j["id"]}">Save karne ke liye kholein</a>{wa(j["t"] + ", " + j["o"] + (": " + n + " post" if n else "") + (", last date " + dm(l) if l else ""), "naukri/" + JU[j["id"]] + "/")}</div>'
    steps = '' if closed(j) else f"<h2>{e(T('how'))}</h2><div class=\"card\"><ol class=\"st\">" + ''.join(f'<li><span>{e(T(k))}</span></li>' for k in STEP[j['m']]) + '</ol></div>'
    st = [('Naukri', 'naukri/')] + ([(sname(j['s']), f"rajya/{SU[j['s']]}/")] if j['s'] != 'IN' else [])
    path = f"naukri/{JU[j['id']]}/"
    news = [z for z in LIVE if z['s'] == j['s'] and j['s'] != 'IN'][:3]
    body = f'''<div><h1>{e(j['t'])}</h1><p class="org">{e(j['o'])}</p></div>
<p>{e(lead)}</p>
<div class="card key{' shut' if closed(j) else ''}" id="ky"{f' data-l="{l}"' if l else ''}><strong>{e(head)}</strong>{f'{n} post' if n else ''}</div>
{trust}
{acts}
<h2>Poori jaankari</h2>
{table(rows)}
{steps}
<section lang="en"><h2>In English</h2><p style="margin:6px 0 10px">{e(lead2)}</p>{table(rows2)}</section>
{'<h2>' + e(T('similar')) + '</h2>' + ls(jl(o, up) for _, o in like) if like else ''}
{'<h2>' + e(sname(j['s'])) + ' ki khabar</h2>' + ls(nl(z, up) for z in news) if news else ''}
<div class="ch"><a href="{up}naukri/">Sabhi naukri</a><a href="{up}khabar/">Naukri ki khabar</a>{f'<a href="{up}rajya/{SU[j["s"]]}/">{e(sname(j["s"]))} ka page</a>' if j['s'] != 'IN' else ''}</div>
<script>(function(){{var k=document.getElementById('ky'),l=k.dataset.l;if(!l)return;var n=new Date(Date.now()+198e5).toISOString().slice(0,10);if(n>l){{k.className='card key shut';k.firstChild.textContent='Form band ho gaya';var a=document.getElementById('ap');if(a)a.hidden=true,a.style.display='none'}}}})()</script>'''
    title = f"{j['o']} recruitment: {j['t']}" + (f', {n} post' if n else '') + (', form band' if closed(j) else f', last date {dsh(l)}' if l else '')
    ld = None
    if j['v'] == 1 and j['id'] in POSTED and j['u'] and l and not closed(j) and not soon(j):
        adr = {'@type': 'PostalAddress', 'addressCountry': 'IN'}
        if j['s'] != 'IN': adr['addressRegion'] = ename(j['s'])
        if j['c']: adr['addressLocality'] = j['c']
        ld = {'@context': 'https://schema.org', '@type': 'JobPosting', 'title': t2, 'description': '<p>' + e(lead2) + '</p><ul>' + ''.join(f'<li>{e(a_)}: {e(b_)}</li>' for a_, b_ in rows2 if b_) + '</ul>', 'datePosted': POSTED[j['id']], 'validThrough': l, 'hiringOrganization': {'@type': 'Organization', 'name': o2}, 'jobLocation': {'@type': 'Place', 'address': adr}, 'directApply': False}
    page(path, title, lead, st + [(j['t'], path)], body, warn=CWARN if j['k'] == 'company' else None, index=rich(j), lastmod=max(CHECK, (D(l) + datetime.timedelta(1)).isoformat()) if closed(j) else CHECK, ld=ld)

def news(n):
    up, old = '../../', n['h'] < TODAY
    j = next((z for z in OPEN if z['id'] == n.get('j')), None)
    o = n['u'] if len(n['u']) > 1 else None
    rel = [z for z in LIVE if z['id'] != n['id'] and z['s'] == n['s']][:4]; rel += [z for z in LIVE if z['id'] != n['id'] and z not in rel][:6 - len(rel)]
    acts = (f'<a class="bt p" href="{up}naukri/{JU[j["id"]]}/">Yeh naukri dekhein</a>' if j else '') + (out(o[1], 'bt' if j else 'bt p', f'{e(o[0])}: official site') if o else '')
    acts += wa(n['t'][0], f"khabar/{NU[n['id']]}/")
    crumbs = [('Naukri ki khabar', 'khabar/')] + ([(sname(n['s']), f"rajya/{SU[n['s']]}/")] if n['s'] != 'IN' else [])
    path = f"khabar/{NU[n['id']]}/"
    body = f'''<div><p class="soft" style="margin-bottom:8px"><span class="tag">{NTAG[n['k']]}</span>{e(sname(n['s']))}, {dm(n['d'])}</p><h1>{e(n['t'][0])}</h1></div>
{'<p class="card key shut"><strong>Yeh purani khabar hai</strong>Nayi jaankari ke liye official site dekhein.</p>' if old else ''}
<p>{e(n['b'][0])}</p>
{f'<p class="nt"><strong>{e(T("note"))}</strong>{e(n["w"][0])}</p>' if n.get('w') else ''}
{f'<p class="{"ok" if n["v"] == 1 else "nt"}">{e(T("ver" if n["v"] == 1 else "rep"))}.</p>' if n['v'] else ''}
{f'<div class="acts">{acts}</div>' if acts else ''}
{'<div><p class="soft">Khabar ka source</p><div class="ch" style="margin-top:6px">' + ''.join(out(z[1], '', e(z[0])) for z in n['r']) + '</div></div>' if n['r'] else ''}
{f'<section lang="en"><h2>{e(n["t"][1])}</h2><p style="margin-top:6px">{e(n["b"][1])}</p><p style="margin-top:8px">{e(n["w"][1])}</p></section>' if n.get('w') else ''}
{'<h2>Aur khabar</h2>' + ls(nl(z, up) for z in rel) if rel else ''}
<div class="ch"><a href="{up}khabar/">Sabhi khabar</a><a href="{up}naukri/">Sabhi naukri</a>{f'<a href="{up}rajya/{SU[n["s"]]}/">{e(sname(n["s"]))} ka page</a>' if n['s'] != 'IN' else ''}</div>'''
    page(path, n['t'][0] + ' | JobAstra', n['b'][0], crumbs + [(n['t'][0], path)], body, index=not old, lastmod=max(n['d'], CHECK))

cl = lambda c, up: f'''<a href="{up}company/{c['id'][2:]}/"><b>{e(c['n'])}</b><small>{e(c['r'][0])}</small></a>'''
CSTEP = ['Resume taiyaar rakhein: naam, phone, padhai aur kaam ka anubhav. NCS ki site par muft banta hai.', 'Company ki site kholein aur location mein apna shehar ya rajya chunein.', 'Apni padhai aur anubhav se milti post kholein, poora padhein, phir Apply dabayein.', 'Interview ka message company ke official email ya number se aaya hai ya nahi, dekh lein. Kisi ko paisa na dein.']
TSTEP = ['Official page par umar, padhai, fee aur training ki jagah dekhein.', 'Likhit mein poochhein: naukri pakki hai ya sirf madad milegi, aur beech mein chhodne par kya hoga.', 'Online register karein ya center par naam likhwayein. Aadhaar, marksheet, photo aur bank passbook saath rakhein.', 'Training poori karke certificate lein, phir company ke interview dein.']
def comp(c):
    up, course, path = '../../', c['k'] == 'course', f"company/{c['id'][2:]}/"
    q, two = ', '.join(QUAL[k] for k in c['q']), lambda k, i: c[k][i] if c.get(k) else ''
    rows = [('Kya hai' if course else 'Kaisi naukri', c['r'][0]), (T('who'), q or 'Har post ki alag, site par dekhein'), ('Fresher', 'Apply kar sakte hain' if c['fr'] else ''), (T('loc'), two('p', 0)), (T('fee'), two('f', 0) or ('Judne se pehle poochhein' if course else '')), (T('note'), two('w', 0))]
    rows2 = [('What you get' if course else 'Kinds of jobs', c['r'][1]), ('Who can apply', q or 'Differs by post, see the site'), ('Freshers', 'Can apply' if c['fr'] else ''), ('Place', two('p', 1)), ('Fee', two('f', 1) or ('Ask before you join' if course else '')), ('Note', two('w', 1))]
    lead = f"{c['n']}: {c['r'][0]}." + (f" {two('p', 0)}." if c.get('p') else '')
    trust = f'<p class="ok">{dm(CHECK)} ko official site ki jaankari se likha gaya. Khuli post roz badalti hain, isliye taza list wahin dekhein.</p>' if c['v'] == 1 else f'<p class="nt">{e(T("rep"))}.</p>'
    like = [x for x in CO if x['k'] == c['k'] and x['id'] != c['id']][:5]
    body = f'''<div><h1>{e(c['n'])}{'' if course else ': naukri aur apply link'}</h1><p class="org">{e(CK[c['k']])}</p></div>
{table(rows)}
{trust}
<div class="acts">{out(c['u'], 'bt p', 'Official site kholein (' + e(host(c['u'])) + ')')}<a class="bt" href="{up}#{c['id']}">Save karne ke liye kholein</a>{wa(c['n'] + ': ' + c['r'][0], path)}</div>
<h2>{e(T('how'))}</h2><div class="card"><ol class="st">{''.join(f'<li><span>{e(z)}</span></li>' for z in (TSTEP if course else CSTEP))}</ol></div>
<section lang="en"><h2>In English</h2><div style="margin-top:8px">{table(rows2)}</div></section>
{'<h2>' + e(T('similar')) + '</h2>' + ls(cl(x, up) for x in like) if like else ''}
<div class="ch"><a href="{up}company/">Sabhi company aur course</a><a href="{up}naukri/">Sabhi naukri</a></div>'''
    page(path, (f"{c['n']}: training aur naukri" if course else f"{c['n']} careers: naukri, kaun apply kare, official link") + ' | JobAstra', lead, [('Company aur course', 'company/'), (c['n'], path)], body, warn=CWARN)

def ben(s):
    if s.get('b'): return s['b'][0]
    k, v = s['f']; return v if k == 'text' else T(k).replace('{x}', v)
def state(c):
    up, nm = '../../', P[c]['n']
    J = sorted((j for j in OPEN if j['s'] == c), key=lambda j: (soon(j), j['l'] or '9'))
    N, L, S = [n for n in LIVE if n['s'] == c], [l for l in LINKS if l['s'] == c], [s for s in SCH if s['s'] == c]
    path = f'rajya/{SU[c]}/'
    links = ls(f'''<div class="rw"><b>{e(l['n'])}</b>{'' if l['ok'] else '<p>Hamari jaanch mein nahi khuli thi. India se kholkar dekhein.</p>'}<div class="ch">{''.join(out(u, '', e(a)) for a, u in l['l'])}</div></div>''' for l in L)
    sch = ls(f'''<div class="rw"><b>{e(s['t'])}</b><p>{e(ben(s))}{'. ' + e(s['w'][0]) if s.get('w') else ''}</p>{'<div class="ch">' + out(s['u'], '', 'Official page') + '</div>' if s.get('u') else ''}</div>''' for s in S)
    posts = sum(j['n'] for j in J)
    lead = f"{nm} ki {len(J)} naukri ki list, last date ke saath." if J else f'{nm} ki koi khuli naukri abhi hamari list mein nahi hai.'
    lead += f" Neeche {nm} ke result aur bharti ke official link" + (' aur sarkari yojana' if S else '') + ' bhi hain.' if L else ''
    body = f'''<h1>{e(nm)}: sarkari naukri, result aur yojana</h1>
<p>{e(lead)}</p>
{'<h2>Aane wali bharti ki khabar</h2>' + ls(nl(n, up) for n in N) if N else ''}
{'<h2>Naukri</h2>' + ls(jl(j, up) for j in J) if J else ''}
<div class="ch"><a href="{up}naukri/#poora-india">Poore India ki naukri</a><a href="{up}company/">Company aur course</a></div>
{'<h2>Course ke baad naukri</h2>' + ls(cl(c_, up) for c_ in CO if c in c_['s']) if any(c in c_['s'] for c_ in CO) else ''}
{'<h2>Result, admit card aur bharti ke official link</h2>' + links if L else ''}
{'<h2>Sarkari yojana</h2>' + sch if S else ''}'''
    page(path, f'{nm} govt jobs: sarkari naukri, result aur yojana | JobAstra', lead, [('Rajya', 'rajya/'), (nm, path)], body, index=bool(J or N))
    return len(J), len(N)

for d in ('naukri', 'khabar', 'rajya', 'company'): shutil.rmtree(DOC/d, ignore_errors=True)
(DOC/'page.css').write_text(CSS, encoding='utf8')
for j in JOBS: job(j)
for n in NEWS: news(n)
for c in CO: comp(c)
cnt = {c: state(c) for c in P}
if CO:
    lead = f"{sum(c['k'] != 'course' for c in CO)} company aur {sum(c['k'] == 'course' for c in CO)} training course, sabke official link ke saath. Fresher kahan apply kar sakte hain, yeh bhi likha hai."
    page('company/', 'Company ki naukri aur course ke baad naukri: official link | JobAstra', lead, [('Company aur course', 'company/')], f'<h1>Company ki naukri aur course ke baad naukri</h1><p>{e(lead)}</p>' + ''.join(f'<h2>{e(v)}</h2>' + ls(cl(c, '../') for c in CO if c['k'] == k) for k, v in CK.items()), warn=CWARN)
O = sorted(OPEN, key=lambda j: (soon(j), j['l'] or '9'))
near = [j for j in O if j['l'] and days(j['l']) <= 7 and not soon(j)]
groups = [('poora-india', 'Poora India', [j for j in O if j['s'] == 'IN'])] + [(SU[c], P[c]['n'], [j for j in O if j['s'] == c]) for c in sorted(P, key=lambda c: P[c]['n'])]
lead = f"{len(O)} naukri, {num(sum(j['n'] for j in O))} post. Har naukri ki last date, umar, fee aur apply karne ka tareeka."
page('naukri/', f'Sarkari naukri ki list: {len(O)} bharti, last date ke saath | JobAstra', lead, [('Naukri', 'naukri/')], f'<h1>Sarkari naukri ki list</h1><p>{e(lead)}</p><div class="ch">' + ''.join(f'<a href="#{i}">{e(nm)} ({len(a)})</a>' for i, nm, a in groups if a) + '</div>' + ('<h2>7 din mein band hone wali</h2>' + ls(jl(j, '../') for j in near) if near else '') + ''.join(f'<h2 id="{i}">{e(nm)}</h2>' + ls(jl(j, '../') for j in a) for i, nm, a in groups if a))
lead = 'Kaun si bharti aane wali hai, kiska notice baaki hai aur kaun sa exam kab hai. Har khabar ke saath source aur official site ka link.'
page('khabar/', 'Naukri ki khabar: aane wali sarkari bharti, notice aur exam | JobAstra', lead, [('Naukri ki khabar', 'khabar/')], f'<h1>Naukri ki khabar</h1><p>{e(lead)}</p>' + ls(nl(n, '../') for n in LIVE))
lead = 'Apna rajya chunein. Wahan ki naukri, aane wali bharti, result ke official link aur yojana ek page par.'
page('rajya/', 'Rajya ke hisaab se sarkari naukri, result aur yojana | JobAstra', lead, [('Rajya', 'rajya/')], f'<h1>Apna rajya chunein</h1><p>{e(lead)}</p>' + ls(f'<a href="{SU[c]}/"><b>{e(P[c]["n"])}</b><small>{cnt[c][0]} naukri{", " + str(cnt[c][1]) + " khabar" if cnt[c][1] else ""}</small></a>' for c in sorted(P, key=lambda c: P[c]['n'])))
MAP.insert(0, (SITE, CHECK))
(DOC/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>\n' for u, m in MAP) + '</urlset>\n', encoding='utf8')
(DOC/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n', encoding='utf8')
(DOC/'404.html').write_text(f'''<!DOCTYPE html><html lang="hi-Latn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Yeh page nahi mila | JobAstra</title><meta name="robots" content="noindex"><link rel="stylesheet" href="{SITE}page.css"></head><body><main style="padding-top:40px"><h1>Yeh page nahi mila</h1><p>Ho sakta hai yeh bharti purani ho gayi ho aur hata di gayi ho.</p><div class="acts"><a class="bt p" href="{SITE}naukri/">Sabhi naukri dekhein</a><a class="bt" href="{SITE}khabar/">Naukri ki khabar</a></div></main></body></html>\n''', encoding='utf8')
print(f'{len(JOBS)} jobs ({len(OPEN)} open, {sum(not rich(j) for j in JOBS)} not for search), {len(NEWS)} news, {len(P)} states, {len(MAP)} in sitemap')
