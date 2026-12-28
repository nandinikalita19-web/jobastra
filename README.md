# JobAstra

Sarkari naukri, result ke official link aur sarkari yojana ek jagah.

- **Website:** `docs/` (page `web/index.html` se banta hai)
- **Android app:** `android/`
- **Naukri, yojana aur link ka data:** `data/`

## Auto-update

`.github/workflows/update.yml` din mein do baar (subah aur shaam) official sites ke notice page padhta hai aur nayi suchna `docs/notices.json` mein jodta hai. Suchna ke shabd wahi rehte hain jo official site par hain. Tareekh, post ya fee ka andaaza nahi lagaya jata. Har site ki `robots.txt` maani jaati hai.

`docs/jobs.json` (poori detail wali naukri) `data/jobs.txt` se banta hai. Ise jaanch kar haath se badla jata hai.

## Nayi naukri jodna (phone se)

[Yeh form](https://github.com/nandinikalita19-web/jobastra/issues/new?template=naukri.yml) kholein, bharein aur **Create** dabayein. Naukri kuch minute mein jud jayegi. Sirf project ka malik jod sakta hai.

## Badlaav karna

1. `data/` ya `web/index.html` badlein.
2. `python3 data/build.py` (data badla ho to), phir `python3 scripts/pack.py`.
3. App ke liye `android/build.sh`. App ki key is project mein nahi hai aur kabhi nahi daalni hai.

JobAstra sarkari site nahi hai. Form bharne se pehle official site par zaroor milayein.

- `data/news.txt`: swipe wali naukri ki khabar. Har line ek khabar hai, `~` se alag. Paanchwi jagah ki tareekh ke baad khabar khud hat jaati hai.

## Google ke liye alag page

`scripts/pages.py` har naukri (`naukri/`), har khabar (`khabar/`) aur har rajya (`rajya/`) ka alag page aur `sitemap.xml` banata hai. GitHub par website publish hote waqt yeh apne aap chalta hai, isliye yeh page yahan save nahi hote.

- Last date nikalne par page par "Form band ho gaya" aa jata hai, 120 din baad page hat jata hai.
- Jis naukri ka official ya seedha link nahi hai, uska page Google ko nahi diya jata (`noindex`).
- `data/posted.txt`: official notice ki tareekh. Sirf in naukriyon par Google job box ka code lagta hai.
- Naya domain lene par address `scripts/config.py` aur `web/index.html` ki `SITE` mein badlein.
- Cloudflare Pages par build command: `python3 scripts/pages.py`, folder: `docs`.
