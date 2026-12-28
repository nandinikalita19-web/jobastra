# JobAstra

Sarkari naukri, result ke official link aur sarkari yojana ek jagah.

© 2026 Nandini Kalita (GitHub: nandinikalita19). Sab haq surakshit. Yeh JobAstra ka asli, copyright wala kaam hai — code, text, data aur design. Project public hai lekin iska matlab yeh nahi ki koi bhi copy kar sakta hai. Bina likhit anumati ke copy, republish, re-brand ya bechna mana hai. Nakli copy apne aap pehchani jaati hai. Dekhein: [`LICENSE`](LICENSE).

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
3. App ke liye GitHub ke Actions tab mein "app" workflow chalayein. Woh app banata hai, Android 11 aur 16 par test karta hai aur files `app-build` branch mein rakhta hai. Phir `android/sign.sh <folder>` se sign karein. App ki key is project mein nahi hai aur kabhi nahi daalni hai.

JobAstra sarkari site nahi hai. Form bharne se pehle official site par zaroor milayein.

- `data/news.txt`: swipe wali naukri ki khabar. Har line ek khabar hai, `~` se alag. Paanchwi jagah ki tareekh ke baad khabar khud hat jaati hai.

## Google ke liye alag page

`scripts/pages.py` har naukri (`naukri/`), har khabar (`khabar/`) aur har rajya (`rajya/`) ka alag page aur `sitemap.xml` banata hai. GitHub par website publish hote waqt yeh apne aap chalta hai, isliye yeh page yahan save nahi hote.

- Last date nikalne par page par "Form band ho gaya" aa jata hai, 120 din baad page hat jata hai.
- Jis naukri ka official ya seedha link nahi hai, uska page Google ko nahi diya jata (`noindex`).
- `data/posted.txt`: official notice ki tareekh. Sirf in naukriyon par Google job box ka code lagta hai.
- Naya domain lene par address `scripts/config.py` aur `web/index.html` ki `SITE` mein badlein.
- Cloudflare Pages par build command: `python3 scripts/pages.py`, folder: `docs`.

## Jagah, company aur course

- App pehli baar jagah poochta hai (apne aap ya haath se) aur yaad rakhta hai. Phir usi rajya ki aur poore India ki naukri, khabar, result aur yojana dikhti hai.
- `data/jobs.txt` ke andar: `only=TN,KL` (sirf in rajyon ke log apply kar sakte hain), `wide=1` (Central sansthan, doosre rajya wale bhi apply kar sakte hain), `per=AS:12` (kis rajya mein kitni post).
- `data/company.txt`: company aur training course, sirf unki official site ke link ke saath.
- `docs/geo.json`: location se zila pata karne ka naksha, `data/geo.py` se banta hai. Location phone se bahar nahi jaati. Naksha: Pathways Data (ODbL 1.0) aur DataMeet India (CC BY 2.5 IN), geoBoundaries ke zariye.

## Ek post, sab channel

[Naya post](https://github.com/nandinikalita19-web/jobastra/issues/new?template=post.yml) form bharein. Post app, website, Telegram aur Buffer se jude channel (Facebook, Instagram, X) par jaati hai. "Nayi naukri" form mein bhi yahi chunaav hai.

- Channel ke link: `data/channels.json`. Khaali link app mein nahi dikhta.
- Key sirf GitHub Secrets mein: `TELEGRAM_BOT_TOKEN`, `BUFFER_API_KEY`. Kabhi file, issue ya chat mein na likhein.
- WhatsApp Channel ka official raasta nahi hai, isliye wahan message copy karke khud daalna hota hai.
- Kaam `scripts/social.py` karta hai. Photo na ho to JobAstra ki photo khud banti hai.
