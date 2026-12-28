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
