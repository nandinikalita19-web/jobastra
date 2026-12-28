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
