#!/bin/bash
# GitHub (app.yml) builds the app without a signature. This signs it here, because the key must never leave this computer.
# ./sign.sh <folder with app-release-unsigned.apk and app-release.aab>
set -e; cd "$(dirname "$0")"; unset JAVA_TOOL_OPTIONS; mkdir -p build; P=file:keystore-password.txt
[ -f jobastra.keystore ] || { echo 'jobastra.keystore is missing'; exit 1; }
zipalign -f -p 4 "$1/app-release-unsigned.apk" build/a.apk
apksigner sign --ks jobastra.keystore --ks-pass $P --out build/JobAstra.apk build/a.apk
jarsigner -keystore jobastra.keystore -storepass:file keystore-password.txt -sigalg SHA256withRSA -digestalg SHA-256 -signedjar build/JobAstra.aab "$1/app-release.aab" jobastra >/dev/null
ls -la build/JobAstra.apk build/JobAstra.aab
# Offer the new version on the website. Users of older versions then see an "update" note.
cp build/JobAstra.apk ../docs/JobAstra.apk
python3 - <<'PY'
import re,json
g=open('build.gradle').read()
json.dump(dict(v=int(re.search(r'versionCode (\d+)',g)[1]),n=re.search(r"versionName '([^']+)'",g)[1]),open('../docs/app.json','w'))
PY
cat ../docs/app.json; echo
