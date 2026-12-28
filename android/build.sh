#!/bin/bash
# Needs: aapt, dalvik-exchange, zipalign, apksigner, libandroid-23-java, a JDK. Run: ./build.sh
set -e; cd "$(dirname "$0")"; unset JAVA_TOOL_OPTIONS
J=/usr/lib/android-sdk/platforms/android-23/android.jar; rm -rf build; mkdir -p build/cls
[ -f jobastra.keystore ] || { head -c 18 /dev/urandom | base64 | tr -d '/+=' > keystore-password.txt; keytool -genkeypair -keystore jobastra.keystore -alias jobastra -keyalg RSA -keysize 2048 -validity 10950 -storepass "$(cat keystore-password.txt)" -dname "CN=JobAstra, C=IN" 2>/dev/null; }
mkdir -p build/gen && aapt package -f -m -J build/gen -M AndroidManifest.xml -S res -I $J
javac -nowarn -source 8 -target 8 -bootclasspath $J -d build/cls $(find src build/gen -name '*.java') 2>&1 | grep -v warning || true
dalvik-exchange --dex --min-sdk-version=24 --output=build/classes.dex build/cls
aapt package -f -M AndroidManifest.xml -S res -A assets -I $J -F build/a.apk
(cd build && aapt add a.apk classes.dex >/dev/null)
zipalign -f 4 build/a.apk build/b.apk
apksigner sign --ks jobastra.keystore --ks-pass file:keystore-password.txt --out build/JobAstra.apk build/b.apk
