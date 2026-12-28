#!/bin/bash
# Runs inside the Android emulator job: opens the real app, taps through it and saves pictures. $1 = folder for results
O="$1"; mkdir -p "$O"; P=in.jobastra.app; F=0
adb logcat -c; adb install -r app-debug.apk >/dev/null
shot(){ adb exec-out screencap -p > "$O/$1.png"; }
ui(){ for i in 1 2 3 4; do adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1 && adb pull /sdcard/u.xml /tmp/u.xml >/dev/null 2>&1 && return; sleep 2; done; }
has(){ for i in $(seq 1 ${2:-8}); do ui; grep -qiE "$1" /tmp/u.xml && return 0; sleep 2; done; return 1; }
ok(){ if [ "$2" = 0 ]; then echo "OK   $1"; else echo "FAIL $1"; F=1; fi | tee -a "$O/result.txt"; }
tap(){ ui; python3 - "$1" <<'PY'
import re,sys,subprocess
x=open('/tmp/u.xml',encoding='utf8').read()
for n in re.findall(r'<node [^>]*>',x):
    t=re.search(r' text="([^"]*)"',n)[1]+'|'+re.search(r'content-desc="([^"]*)"',n)[1]
    if re.search(sys.argv[1],t+'|'+re.search(r'class="([^"]*)"',n)[1],re.I):
        a,b,c,d=map(int,re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',n).groups())
        if c>a and d>b: subprocess.run(['adb','shell','input','tap',str((a+c)//2),str((b+d)//2)]);sys.exit(0)
sys.exit(1)
PY
r=$?; sleep 2; return $r; }
top(){ adb shell dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' | head -1; }
adb emu geo fix 91.7362 26.1445 >/dev/null 2>&1; adb shell settings put secure location_mode 3 >/dev/null 2>&1
adb shell am start -W -n $P/.MainActivity > /dev/null; sleep 6
has 'Where do you want jobs' 25; ok 'first start asks for the place, in English' $?; shot 1-place
tap 'Find my location'; sleep 2; shot 2-permission; tap 'While using the app'; has 'You are here' 20; ok 'location found by itself' $?; has 'Kamrup' 2; ok 'place is Kamrup, Assam' $?; shot 3-found
tap '^Search a degree'; has 'Diploma' 5; ok 'degree list opens' $?; tap 'EditText'; sleep 1; adb shell input text bvsc; sleep 1; tap '^B.V.Sc'; shot 13-degree; tap '^OK[|]'; sleep 1; has 'Where do you want jobs' 4; ok 'back to the place list with the degree' $?
tap 'Keep this place'; has 'Job news' 6; ok 'home page opens' $?; shot 4-home
adb shell input swipe 500 1500 500 500 300; sleep 1; shot 5-list
for i in 1 2 3; do has 'For B.V.Sc' 1 && break; adb shell input swipe 500 1500 500 700 300; sleep 1; done; has 'For B.V.Sc' 2; ok 'jobs for the chosen degree' $?; shot 14-degree-jobs
tap '^All fields|[|]All fields' || { adb shell input swipe 500 700 500 1700 300; sleep 1; tap 'All fields'; }; has 'Animals, dairy' 4; ok 'list of fields opens' $?; shot 15-fields; adb shell input keyevent 4; sleep 1
adb shell am force-stop $P; adb shell am start -W -n $P/.MainActivity >/dev/null; sleep 5; has 'Job news' 10; ok 'place is remembered after closing the app' $?
tap 'EditText'; sleep 2; adb shell input text upsc; sleep 2; shot 6-keyboard; adb shell input keyevent 66; sleep 1; has 'UPSC' 4; ok 'search with the keyboard' $?
adb shell input keyevent 4; sleep 2; top | grep -q $P && has 'Job news' 4; ok 'Back clears the search first' $?; tap '^English|[|]English[|]'; has 'Hinglish' 4; ok 'language list opens' $?; shot 12-language
adb shell am start -n $P/.MainActivity --es go j92e7403 >/dev/null; has 'Technical Assistant' 6; ok 'a job opens from a notification' $?; shot 7-job
adb shell input keyevent 4; sleep 2; top | grep -q $P; ok 'Back from a job stays in the app' $?; has 'Jobs' 3; shot 8-back
tap '^Saved[|]|^[|]Saved[|]'; has 'Notif|notif' 4; ok 'Saved tab' $?; tap 'Notify me'; sleep 2; shot 9-notif; tap '^Allow[|]'; sleep 2; shot 10-notif-on
adb shell dumpsys jobscheduler | grep -q "$P/.Check"; ok 'notification check is planned' $?
adb shell input keyevent 4; sleep 2; top | grep -q $P; ok 'Back goes to the Jobs tab first' $?
adb shell input keyevent 4; sleep 3; if top | grep -q $P; then false; else true; fi; ok 'Back on the first page leaves the app' $?
adb shell cmd uimode night yes >/dev/null 2>&1; adb shell am start -W -n $P/.MainActivity >/dev/null; sleep 5; shot 11-dark; adb shell cmd uimode night no >/dev/null 2>&1
adb logcat -d | grep -E 'FATAL EXCEPTION|AndroidRuntime: .*jobastra|chromium.*(Uncaught|Error)' | head -20 > "$O/errors.txt"; [ ! -s "$O/errors.txt" ]; ok 'no crash and no page error' $?
adb shell dumpsys webviewupdate 2>/dev/null | grep -i 'current webview' >> "$O/result.txt"
exit 0
