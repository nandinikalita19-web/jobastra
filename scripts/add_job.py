"""Adds one job from the "Nayi naukri jodein" form (issue text in $BODY) to docs/jobs.json and data/extra.json."""
import os, re, json, hashlib, datetime, pathlib
from config import helper, fields_of, degree_codes
R = pathlib.Path(__file__).resolve().parent.parent
Q = {'8th':'8','10th':'10','12th':'12','ITI':'iti','Diploma':'dip','Graduate':'grad','B.Tech / B.E':'eng','PG':'pg','Medical':'med','Law':'law','PhD':'phd'}
M = {'Online':'online','Offline form':'offline','Seedha interview':'walkin'}
def main(body):
    f = {}
    for part in re.split(r'^### ', body.replace('\r', ''), flags=re.M)[1:]:
        k, _, v = part.partition('\n'); v = v.strip(); f[k.strip()] = '' if v == '_No response_' else v[:400]
    err = []
    def date(k):
        v = f.get(k, '')
        if not v: return ''
        m = re.fullmatch(r'(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})', v)
        try: return datetime.date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except Exception: err.append(f'{k}: "{v}" sahi tareekh nahi hai. Aise likhein: 20-01-2027'); return ''
    P = json.loads((R/'docs/places.json').read_text(encoding='utf8'))
    s = 'IN' if f.get('Rajya') == 'Poora India' else next((c for c, v in P.items() if v['n'] == f.get('Rajya')), '')
    if not s: err.append('Rajya nahi mila')
    d, c = f.get('Zila', ''), f.get('Shehar', '')
    if d and s in P:
        x = next((y for y in P[s]['d'] if y.lower() == d.lower()), None)
        if x: d = x
        else: err.append(f'Zila "{d}" list mein nahi hai. List: ' + ', '.join(P[s]['d']))
    u = f.get('Official link', '')
    if not re.fullmatch(r'https://[^\s"<>]+', u): err.append('Official link https:// se shuru hona chahiye')
    a, l = date('Form kab se'), date('Last date')
    if l and l < (datetime.datetime.utcnow() + datetime.timedelta(hours=5.5)).date().isoformat(): err.append('Last date nikal chuki hai')
    n = f.get('Kitni post', '').replace(',', '')
    if n and not n.isdigit(): err.append('Kitni post: sirf number likhein')
    q = [Q[x] for x in re.findall(r'- \[[xX]\] (.+)', f.get('Padhai', '')) if x in Q]
    if not q: err.append('Padhai mein kam se kam ek chunein')
    if err: return None, err
    t, o = f['Post ka naam'], f['Vibhag ya sansthan']
    j = dict(id='x' + hashlib.md5((t + o + l).encode()).hexdigest()[:7], t=t, o=o, n=int(n or 0), q=q, s=s, d=d, c=c, a=a, l=l, m=M[f['Apply ka tareeka']], k={'panchayat':'panch','anganwadi':'angan'}.get(f['Naukri ka prakaar'].lower(), f['Naukri ka prakaar'].lower()), v=1 if re.search(r'\[[xX]\]', f.get('Jaanch', '')) else 2, u=u)
    x = {k: f[w] for k, w in (('age', 'Umar'), ('fee', 'Fee'), ('note', 'Dhyaan dein')) if f.get(w)}
    if f.get('Pakki ya contract', '').startswith('Contract'): j['ct'] = 1
    if helper(t): j['hp'] = 1
    g = degree_codes(f.get('Khaas degree', ''))
    if g: j['g'] = g
    elif set(q) & {'8', '10', '12'}: j['any'] = [z for z in q if z in ('8', '10', '12')]
    if f.get('Kisi bhi vishay ke graduate', '').startswith('Haan'): j['any'] = j.get('any', []) + ['grad']
    j['f'] = fields_of(t + ' ~ ' + o, j['k'], j.get('hp'))
    pay = [int(z) for z in re.findall(r'\d+', f.get('Mahine ki salary', '').replace(',', ''))][:2]
    if pay: j['p'] = pay; x['pay'] = ' - '.join(f'₹{z:,}' for z in pay)
    if x: j['x'] = x
    j['r'] = ['Official notice', u]
    return j, []
if __name__ == '__main__':
    j, err = main(os.environ['BODY'])
    out = pathlib.Path(os.environ.get('OUT', 'reply.md'))
    if err: out.write_text('Naukri nahi judi. Yeh theek karke naya form bharein:\n\n- ' + '\n- '.join(err), encoding='utf8'); raise SystemExit(0)
    e = R/'data/extra.json'; ex = json.loads(e.read_text(encoding='utf8')) if e.exists() else []
    ex = [y for y in ex if y['id'] != j['id']]; ex.insert(0, j); e.write_text(json.dumps(ex, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    p = R/'docs/jobs.json'; D = json.loads(p.read_text(encoding='utf8')); D['jobs'] = [j] + [y for y in D['jobs'] if y['id'] != j['id']]
    p.write_text(json.dumps(D, ensure_ascii=False), encoding='utf8')
    out.write_text(f"Jud gayi: {j['t']}, {j['o']}. Kuch minute mein app aur website mein dikhegi.", encoding='utf8'); print('ADDED', j['id'])
    if re.search(r'^### Sab channel par bhi bhejein\?\s+Haan', os.environ['BODY'].replace('\r', ''), re.M): pathlib.Path('/tmp/job.json').write_text(json.dumps(j, ensure_ascii=False), encoding='utf8')
