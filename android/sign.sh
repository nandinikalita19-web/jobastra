#!/bin/bash
# GitHub (app.yml) builds the app without a signature. This signs it here, because the key must never leave this computer.
# ./sign.sh <folder with app-release-unsigned.apk and app-release.aab>
set -e; cd "$(dirname "$0")"; unset JAVA_TOOL_OPTIONS; mkdir -p build; P=file:keystore-password.txt
[ -f jobastra.keystore ] || { echo 'jobastra.keystore is missing'; exit 1; }
zipalign -f -p 4 "$1/app-release-unsigned.apk" build/a.apk
apksigner sign --ks jobastra.keystore --ks-pass $P --out build/JobAstra.apk build/a.apk
jarsigner -keystore jobastra.keystore -storepass:file keystore-password.txt -sigalg SHA256withRSA -digestalg SHA-256 -signedjar build/JobAstra.aab "$1/app-release.aab" jobastra >/dev/null
ls -la build/JobAstra.apk build/JobAstra.aab
