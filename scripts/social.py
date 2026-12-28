"""Sends one post to every connected channel.
  prepare : reads the "Naya post" form ($BODY) or a job (/tmp/job.json), makes the picture, adds the post to the app
  send    : Telegram (bot) and Buffer (Facebook, Instagram, X, Threads, LinkedIn...). WhatsApp Channel has no official way
            to post from outside, so the reply carries a message ready to copy.
Keys come only from GitHub Secrets (TELEGRAM_BOT_TOKEN, BUFFER_API_KEY). They are never printed or written anywhere."""
import os, re, sys, json, html, base64, datetime, pathlib, subprocess, tempfile, urllib.request, urllib.error, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import SITE, url_of
R = pathlib.Path(__file__).resolve().parent.parent
TMP = pathlib.Path(os.environ.get('POST_FILE', '/tmp/post.json'))
TG, BUF = os.environ.get('TG_API', 'https://api.telegram.org'), os.environ.get('BUFFER_API', 'https://api.buffer.com')
now = lambda: datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5.5)))
MON = 'January February March April May June July August September October November December'.split()
dm = lambda s: (lambda d: f'{d.day} {MON[d.month-1]} {d.year}')(datetime.date.fromisoformat(s))
LIMIT = dict(facebook=5000, instagram=2200, twitter=280, linkedin=3000, threads=500, bluesky=300, mastodon=500, googlebusiness=1500, substack=10000)
NAME = dict(facebook='Facebook', instagram='Instagram', twitter='X (Twitter)', linkedin='LinkedIn', threads='Threads', bluesky='Bluesky', mastodon='Mastodon', googlebusiness='Google Business', substack='Substack', youtube='YouTube', tiktok='TikTok', pinterest='Pinterest', startpage='Start Page')
NOT = dict(youtube='YouTube par sirf video jaati hai, isliye yeh post wahan nahi gayi', tiktok='abhi is form se nahi jaati', pinterest='board chunna padta hai, abhi is form se nahi jaati')

def load(f, d):
    p = R/f
    return json.loads(p.read_text(encoding='utf8')) if p.exists() else d
def fields(body):
    f = {}
    for part in re.split(r'^### ', body.replace('\r', ''), flags=re.M)[1:]:
        k, _, v = part.partition('\n'); v = v.strip(); f[k.strip()] = '' if v == '_No response_' else v
    return f
E2 = lambda s: re.sub(r' aur anya', ' and others', s).replace(' aur ', ' and ')
def cut(text, link, n):
    """Shortens the text to a network's limit and always keeps the link."""
    tail = '\n\n' + link if link else ''
    if len(text) + len(tail) <= n: return text + tail
    room = n - len(tail) - 1
    t = text[:room]
    return (t[:t.rfind(' ')] if ' ' in t[room//2:] else t).rstrip(' ,.;:\n') + '…' + tail

# ---- picture
def card(title, rest, out):
    font = base64.b64encode((R/'android/assets/anek.woff2').read_bytes()).decode()
    fam = '&family='.join(f'Anek+{x}:wght@400;500;700' for x in ('Bangla', 'Devanagari', 'Gujarati', 'Gurmukhi', 'Kannada', 'Malayalam', 'Odia', 'Tamil', 'Telugu'))
    host = urllib.parse.urlsplit(SITE); shown = (host.netloc + host.path).rstrip('/')
    E = lambda s: html.escape(s).replace('\n', '<br>')
    page = f'''<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fam}&display=block"><style>
@font-face{{font-family:AL;src:url(data:font/woff2;base64,{font}) format("woff2");font-weight:100 800}}
*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1080px;overflow:hidden;background:#0c3c96;color:#fff;font-family:AL,"Anek Bangla","Anek Devanagari","Anek Gujarati","Anek Gurmukhi","Anek Kannada","Anek Malayalam","Anek Odia","Anek Tamil","Anek Telugu","Noto Sans",sans-serif;display:flex;flex-direction:column;padding:76px 76px 64px}}
#b{{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:.45em}}
h1{{font-size:1.45em;line-height:1.15;font-weight:700;overflow-wrap:anywhere}}p{{font-size:1em;line-height:1.38;color:#dfe8fb;overflow-wrap:anywhere}}
footer{{display:flex;align-items:center;justify-content:space-between;gap:30px;border-top:3px solid #3b66bb;padding-top:34px;font-size:32px;color:#cfdcf7}}footer b{{display:flex;align-items:center;gap:18px;font-size:52px;color:#fff}}</style>
<div id="b"><h1>{E(title)}</h1>{f"<p>{E(rest)}</p>" if rest else ""}</div>
<footer><b><svg width="58" height="58" viewBox="0 0 28 28" fill="none" stroke="#f3c95f" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M4 24 23 5M15 4h9v9"/><path d="M4 16v8h8" opacity=".55"/></svg>JobAstra</b><span>{E(shown)}</span></footer>
<script>document.fonts.ready.then(()=>{{const b=document.getElementById('b');let s=66;do{{b.style.fontSize=s+'px';s-=2}}while(s>24&&b.scrollHeight>b.clientHeight)}})</script>'''
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d)/'c.html'; f.write_text(page, encoding='utf8'); png = pathlib.Path(d)/'c.png'
        subprocess.run([os.environ.get('CHROME', 'google-chrome'), '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--virtual-time-budget=12000', '--window-size=1080,1080', f'--screenshot={png}', f.as_uri()], check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Image.open(png).convert('RGB').crop((0, 0, 1080, 1080)).save(out, quality=90)
def photo(url, out):
    """The owner's own photo. Saved again as a new file, so place and camera details inside it are dropped."""
    from PIL import Image, ImageOps
    import io
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'JobAstra'}), timeout=60) as r: raw = r.read(15_000_001)
    if len(raw) > 15_000_000: raise ValueError('photo 15 MB se badi hai')
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB'); im.thumbnail((1440, 1440))
    w, h = im.size  # Instagram takes shapes between 4:5 and 1.91:1
    W, H = max(w, -(-h*4//5)), max(h, -(-w*100//191))
    if (W, H) != (w, h):
        bg = Image.new('RGB', (W, H), '#0c3c96'); bg.paste(im, ((W-w)//2, (H-h)//2)); im = bg
    im.save(out, quality=90)

# ---- step 1
def prepare():
    job = pathlib.Path('/tmp/job.json'); num = re.sub(r'\D', '', os.environ.get('NUM', '')) or '0'; pic = ''
    if job.exists():
        j = json.loads(job.read_text(encoding='utf8')); J = load('docs/jobs.json', {})['jobs']
        Q = {'8':'8th','10':'10th','12':'12th','iti':'ITI','dip':'Diploma','grad':'Graduate','eng':'B.Tech / B.E','pg':'PG','med':'Medical','law':'Law','phd':'PhD'}
        text = '\n'.join(x for x in (f"{E2(j['t'])}: {j['n']} posts" if j['n'] else E2(j['t']), E2(j['o']), 'Who can apply: ' + ', '.join(Q[q] for q in j['q']), f"Last date: {dm(j['l'])}" if j['l'] else '') if x)
        link, state, preview, app = SITE + 'naukri/' + url_of(J, lambda x: x['o'] + ' ' + x['t'])[j['id']] + '/', j['s'], False, False
    else:
        f = fields(os.environ.get('BODY', '')); P = load('docs/places.json', {})
        text = re.sub(r'\n{3,}', '\n\n', f.get('Kya likhna hai', '')).strip()[:3500]; link = f.get('Link', '').strip()
        err = []
        if not text: err.append('Kya likhna hai: khaali hai')
        if link and not re.fullmatch(r'https://[^\s"<>]+', link): err.append('Link https:// se shuru hona chahiye')
        m = re.search(r'https://(?:github\.com/user-attachments/assets/[\w-]+|user-images\.githubusercontent\.com/[\w./-]+)', f.get('Photo', ''))
        if f.get('Photo') and not m: err.append('Photo nahi mili. Photo wale khaane mein photo upload hone tak rukein, phir form bhejein')
        if err: return finish(dict(err=err))
        pic = m[0] if m else ''; link = link or SITE
        state = next((c for c, v in P.items() if v['n'] == f.get('Rajya')), 'IN'); preview = f.get('Abhi bhejna hai?', '').startswith('Nahi'); app = not preview
    title, _, rest = text.partition('\n'); (R/'docs/post').mkdir(exist_ok=True); img = f'docs/post/{num}.jpg'
    try: photo(pic, R/img) if pic else card(title, rest.strip(), R/img)
    except Exception as x: return finish(dict(err=['Photo nahi ban payi: ' + (str(x) if isinstance(x, ValueError) else type(x).__name__)]))
    if app:
        d = now().date(); n = dict(id=f'n-p{num}', s=state, k='post', d=d.isoformat(), h=(d + datetime.timedelta(10)).isoformat(), v=0, t=[title[:160]]*2, b=[rest.strip() or title]*2, r=[], u=['Link', link] if link != SITE else [''])
        for p, key in ((R/'data/posts.json', None), (R/'docs/news.json', 'news')):
            D = json.loads(p.read_text(encoding='utf8')) if p.exists() else []; L = D[key] if key else D
            L[:] = ([n] + [x for x in L if x['id'] != n['id']])[:None if key else 60]
            p.write_text(json.dumps(D, ensure_ascii=False, **({} if key else dict(indent=1))) + ('' if key else '\n'), encoding='utf8')
    finish(dict(text=text, link=link, img=img, preview=preview))
def finish(d): TMP.write_text(json.dumps(d, ensure_ascii=False), encoding='utf8')

# ---- step 2
def call(url, data, key=None):
    """Returns (answer, short reason). The address holds the Telegram key, so errors never repeat it."""
    h = {'Content-Type': 'application/json', 'User-Agent': 'JobAstra'}
    if key: h['Authorization'] = 'Bearer ' + key
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(data).encode(), h), timeout=60) as r: return json.loads(r.read()), ''
    except urllib.error.HTTPError as x:
        try: return json.loads(x.read()), f'error {x.code}'
        except Exception: return {}, f'error {x.code}'
    except Exception as x: return {}, type(x).__name__
def telegram(p, img, key, chat):
    full = cut(p['text'], p['link'], 4096); b = f'{TG}/bot{key}/'
    if len(full) <= 1024: a, e = call(b + 'sendPhoto', dict(chat_id=chat, photo=img, caption=full))
    else:
        a, e = call(b + 'sendPhoto', dict(chat_id=chat, photo=img))
        if a.get('ok'): a, e = call(b + 'sendMessage', dict(chat_id=chat, text=full, link_preview_options=dict(is_disabled=True)))
    if a.get('ok'): return 'ho gaya'
    why = str(a.get('description') or e)
    hint = ' (bot ko channel ka admin banayein)' if re.search(r'admin|rights|not a member|chat not found', why, re.I) else ' (bot ka token galat hai)' if 'Unauthorized' in why else ''
    return 'nahi gaya: ' + why[:120] + hint
class E(str): pass  # a word that GraphQL wants without quotes
def gq(v):
    if isinstance(v, dict): return '{' + ', '.join(f'{k}: {gq(x)}' for k, x in v.items()) + '}'
    if isinstance(v, list): return '[' + ', '.join(map(gq, v)) + ']'
    return str(v) if isinstance(v, E) else json.dumps(v, ensure_ascii=False)
def buffer(p, img, key):
    q = lambda query: call(BUF, dict(query=query), key)
    a, e = q('query { account { organizations { id } } }')
    orgs = (((a.get('data') or {}).get('account') or {}).get('organizations')) or []
    if not orgs: return [('Buffer', 'nahi juda: ' + (a['errors'][0].get('message', '')[:120] if a.get('errors') else e or 'key check karein'))]
    out = []
    for o in orgs:
        a, e = q('query { channels(input: ' + gq(dict(organizationId=o['id'])) + ') { id name service } }')
        for c in ((a.get('data') or {}).get('channels')) or []:
            s = c['service'].lower(); n = f"{NAME.get(s, c['service'])} ({c['name']})"
            if s not in LIMIT: out.append((n, NOT.get(s, 'abhi is form se nahi jaati'))); continue
            i = dict(text=cut(p['text'], p['link'], LIMIT[s]), channelId=c['id'], schedulingType=E('automatic'), mode=E('shareNow'), assets=[dict(image=dict(url=img))])
            if s == 'facebook': i['metadata'] = dict(facebook=dict(type=E('post')))
            if s == 'instagram': i['metadata'] = dict(instagram=dict(type=E('post'), shouldShareToFeed=True))
            if s == 'googlebusiness': i['metadata'] = dict(google=dict(type=E('whats_new')))
            a, e = q('mutation { createPost(input: ' + gq(i) + ') { ... on PostActionSuccess { post { id } } ... on MutationError { message } } }')
            r = (a.get('data') or {}).get('createPost') or {}
            out.append((n, 'ho gaya' if r.get('post') else 'nahi gaya: ' + str(r.get('message') or (a['errors'][0].get('message') if a.get('errors') else e) or 'wajah nahi mili')[:160]))
    return out or [('Buffer', 'koi channel nahi juda hai')]
def reply(p, done, img, ch):
    if p.get('err'): return 'Post nahi gayi. Yeh theek karke naya form bharein:\n\n- ' + '\n- '.join(p['err'])
    msg = cut(p['text'], p['link'], 4000).replace('```', "'''")
    top = '### Yeh sirf dikhane ke liye hai, kahin nahi bheja gaya' if p['preview'] else '### Post ka haal\n' + '\n'.join(f'- **{re.sub(r"[*_`<>@]", "", a)}:** {re.sub(r"[*_`<>@]", "", b)}' for a, b in done)
    wa = '' if p['preview'] else f"\n\n### WhatsApp Channel (yeh khud daalna hai)\n1. Neeche message ke kone mein copy ka nishaan dabayein.\n2. {'[Apna channel kholein](' + ch['whatsapp'] + ')' if ch.get('whatsapp') else 'WhatsApp mein apna channel kholein'}, photo lagayein aur message paste karke bhejein."
    return f'{top}{wa}\n\n```text\n{msg}\n```\n\n![Photo]({img})\n'
def send():
    p = json.loads(TMP.read_text(encoding='utf8')); ch = load('data/channels.json', {}); done = []; img = ''
    if not p.get('err'):
        img = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['SHA']}/{p['img']}"
        if not p['preview']:
            if os.environ.get('IN_APP') == '1': done.append(('JobAstra app aur website', 'kuch minute mein dikhegi'))
            t, b = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip(), os.environ.get('BUFFER_API_KEY', '').strip()
            m = re.search(r't\.me/([A-Za-z]\w{3,})', ch.get('telegram', ''))
            done.append(('Telegram', telegram(p, img, t, '@' + m[1]) if t and m else 'abhi juda nahi hai' + (' (channel ka link nahi mila)' if t else '')))
            done += buffer(p, img, b) if b else [('Facebook, Instagram, X', 'abhi jude nahi hain')]
    pathlib.Path(os.environ.get('OUT', '/tmp/reply.md')).write_text(reply(p, done, img, ch), encoding='utf8')
    print('sent' if done else 'nothing sent', [(a, b.split(':')[0]) for a, b in done])
if __name__ == '__main__': dict(prepare=prepare, send=send)[sys.argv[1]]()
