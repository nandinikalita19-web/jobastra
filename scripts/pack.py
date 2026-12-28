"""Builds docs/ (website) and android/assets/ (app) from web/index.html and the data files."""
import shutil, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
s = (R/'web/index.html').read_text(encoding='utf8')
FONT = '<link id="ff" rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anek+Latin:wght@400;500;600;700&display=swap">\n<style>'
assert FONT in s
SITE = 'https://nandinikalita19-web.github.io/jobastra/'
D = 'Sarkari naukri, result ke official link aur sarkari yojana ek jagah. Rajya, zila, padhai aur last date se dhoondhein.'
head = f'''<meta name="description" content="{D}">
<link rel="canonical" href="{SITE}">
<meta property="og:title" content="JobAstra">
<meta property="og:description" content="{D}">
<meta property="og:image" content="{SITE}icon512.png">
<meta property="og:url" content="{SITE}">
<meta name="theme-color" content="#0c3c96">
<link rel="icon" href="icon512.png"><link rel="apple-touch-icon" href="icon512.png">
<link rel="manifest" href="manifest.webmanifest">
'''
(R/'docs/index.html').write_text(s.replace('<link rel="preconnect"', head + '<link rel="preconnect"', 1), encoding='utf8')
a = s.replace(FONT, '<link id="ff" rel="stylesheet">\n<style>\n@font-face{font-family:"Anek Latin";src:url(anek.woff2) format("woff2");font-weight:100 800;font-display:swap}')
a = a.replace('<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n', '').replace('css2?family=Anek+Latin:wght@400;500;600;700&family=${f}', 'css2?family=${f}')
(R/'android/assets').mkdir(exist_ok=True)
(R/'android/assets/index.html').write_text(a, encoding='utf8')
for f in ('jobs', 'schemes', 'places', 'i18n', 'notices', 'news', 'quiz'):
    if (R/f'docs/{f}.json').exists(): shutil.copy(R/f'docs/{f}.json', R/'android/assets/')
print('docs/ and android/assets/ are ready')
