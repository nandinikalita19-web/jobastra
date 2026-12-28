# (c) 2026 Nandini Kalita - JobAstra. All rights reserved. See the LICENSE file.
"""Website ka address. Naya domain lene par sirf yahan badlein (aur web/index.html ki SITE)."""
import re
SITE = 'https://nandinikalita19-web.github.io/jobastra/'
def slug(s, n=80):
    s = re.sub(r'[^a-z0-9]+', '-', s.lower().replace('&', ' and ')).strip('-')
    while len(s) > n: s = s.rsplit('-', 1)[0]
    return s
def url_of(items, key):
    seen = {}
    for x in items: seen.setdefault(slug(key(x)), []).append(x)
    return {x['id']: (k if len(v) == 1 and k else f"{k}-{x['id']}".strip('-')) for k, v in seen.items() for x in v}
import re
HELP=re.compile(r'driver|guard|peon|mali\b|gardener|chowkidar|watchman|sweeper|cook\b|attendant|MTS|multi.?tasking|multi.?purpose|un-?skilled|helper|safai|cleaner|conductor|orderly|bearer|office assistant|process server|creche|mazdoor|kotwal|sahayika|poura karmika|despatch rider',re.I)
SKIP=re.compile(r'forest guard|coast guard|station attendant',re.I)
helper = lambda t: bool(HELP.search(t) and not SKIP.search(t))  # driver, guard, peon, mali and similar jobs
import pathlib
_D = pathlib.Path(__file__).resolve().parent.parent / 'data'
_rows = lambda f, s: [l.split(s) for l in (_D/f).read_text(encoding='utf8').split('\n') if l.strip() and l[0] != '#']
# Degrees: code -> [level, name, stream, codes it also counts as, other words]
DEG = {p[0]: [p[1], p[2], p[3], [x for x in p[4].split(',') if x], p[5]] for p in _rows('degrees.txt', '|')}
assert all(x in DEG for d in DEG.values() for x in d[3])
def closure(c):
    out, todo = set(), [c]
    while todo:
        x = todo.pop()
        if x not in out: out.add(x); todo += DEG[x][3]
    return out
# Fields of work (airport, courier, water ...): found from the post, the department and the kind of job
FLD = {p[0]: dict(n=[p[2], p[1]], i=p[3], kinds=re.findall(r'#(\w+)', p[4]), re=re.compile('|'.join(x for x in p[4].split('|') if x[0] != '#') or r'(?!)', re.I), d=[p[6], p[5]], l=[a.split('=', 1) for a in p[7].split(';') if a]) for p in _rows('fields.txt', '~')}
def fields_of(text, kind='', hp=0): return [k for k, v in FLD.items() if v['re'].search(text) or kind in v['kinds'] or (hp and 'hp' in v['kinds'])]
_n = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', s.lower()))
def degree_codes(text):  # "B.V.Sc, B.Com" typed in the form -> codes
    names = {}
    for c, d in DEG.items():
        for w in [c, d[1]] + d[1].split(' / '): names.setdefault(_n(w), c)
    return [names[_n(w)] for w in re.split(r'[,;\n]', text) if _n(w) in names]
