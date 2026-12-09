# Modify an Android APK

## Setup first — every session

- Source the toolkit env before any Java tool, so PATH, JAVA_HOME,
  ANDROID_HOME and the proxy/truststore JVM options are set:
  `source ~/workspace/tools/apk-toolkit/env.sh`
- Make sure the local CONNECT relay is running, otherwise `sdkmanager`
  and any Java download fails:
  `~/workspace/tools/apk-toolkit/bin/start-relay`
  (checks `127.0.0.1:8888`, starts `~/workspace/tools/vm_browser_proxy.py`
  if it is down).
- All tools live in `~/workspace/tools/apk-toolkit/bin/` — never install
  them only in `/usr/local/bin` or `/tmp`, they would be lost on VM replacement.
- Full tool list, versions and test results:
  `~/workspace/tools/apk-toolkit/CHECKLIST.md` and `README.md`.

## Before you touch an APK

- Ask which APK and what exactly must change. Do not guess the change.
- Only work on an APK the user owns, built themselves, or has permission
  to modify — or an open-source APK for learning.
- Copy the APK into a work dir first; never edit the user's original file.
  Keep the original untouched so a failed rebuild can start over.
- Check the APK before decoding:
  `aapt2 dump badging app.apk` (package, label, version, permissions),
  `androguard analyze app.apk` for a quick overview.
- Tell the user up front when the change is unlikely to work: apps with
  Play Integrity / SafetyNet / signature checks / anti-tamper / server-side
  validation (most online games and banking apps) usually refuse to run
  after any modification. A rebuilt APK always has a different signature.

## Standard workflow: decode → edit → rebuild → sign → verify

- Decode: `apktool d app.apk -o decoded`
  (produces `AndroidManifest.xml`, `res/`, `smali/`, `apktool.yml`).
- Edit resources in `decoded/res/` (e.g. `res/values/strings.xml` for
  `app_name`) or logic in `decoded/smali/` — change as little as possible,
  one thing at a time, and note exactly what changed.
- Rebuild: `apktool b decoded -o rebuilt-unsigned.apk`
- Align then sign (order matters — sign AFTER zipalign):
  `zipalign -f -p 4 rebuilt-unsigned.apk rebuilt.apk`
  `apksigner sign --ks debug.keystore --ks-pass pass:android --key-pass pass:android --out rebuilt-signed.apk rebuilt.apk`
- Verify: `apksigner verify --verbose rebuilt-signed.apk` must say verified,
  and `aapt2 dump badging rebuilt-signed.apk` must show the intended change
  (e.g. the new `application-label`).
- Create a debug keystore once per work dir with keytool (never for release):
  `keytool -genkeypair -keystore debug.keystore -storepass android -keypass android -alias debug -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Debug, OU=APK Toolkit, O=Debug, L=Jakarta, ST=Jakarta, C=ID"`

## Analyse code

- Decompile dex to Java: `jadx -d jadx-out app.apk`
  (use `--no-res` when only code is needed).
- Dex to smali: `baksmali d app.apk -o smali-out`
  (328 `.smali` files on the test APK); back to dex:
  `smali a smali-out -o classes.dex`
- Dex to jar: `d2j-dex2jar classes.dex -o out.jar`, or
  `enjarify classes.dex -o out.jar` (328 classes, 0 errors on the test APK).
- AAB files: `bundletool build-apks --bundle=app.aab --output=app.apks`
  (needs an `.aab`; `bundletool version` is 1.18.3).
- One-shot align+sign alternative:
  `uber-apk-signer -a rebuilt-unsigned.apk --ks debug.keystore --ksPass android --ksKeyPass android --ksAlias debug -o signed-out/`

## Network patching and runtime inspection — own APK / permission only

- Patch network security config so the app trusts a proxy CA:
  `apk-mitm app.apk --apktool ~/workspace/tools/apk-toolkit/lib/apktool_3.0.3.jar`
  (produces `app-patched.apk`). Only for the user's own APK or one they
  are allowed to test — never to intercept someone else's traffic.
- Runtime inspection needs a connected Android device — there is none on
  this VM by default, check `adb devices` first:
  `frida-ps -U`, `objection -g <package> explore`, `mitmproxy`,
  `scrcpy` for screen mirror/control.
- The VM has NO emulator (`/dev/kvm` missing, no VMX/SVM, ~7.9 GB RAM).
  An APK can be analysed and rebuilt here, but to install and run it use
  the user's physical phone via `adb install`, or an emulator on their
  own machine. Do not download multi-GB system images trying to force it.

## Stop conditions — do not proceed

- Do not bypass licences, cheat in online games, break into banking or
  payment apps, or modify an APK the user does not own or have permission
  to change. Say so plainly and stop that part.
- Do not use anyone else's release keystore, and never sign a release
  build with the debug keystore (`test/debug.keystore`, password `android`).
- Do not log in to any account, do not pay or download paid APKs, and do
  not install anything on a device without the user's explicit approval.
- If `apktool b` fails, read the error first — usually a broken resource
  edit or a missing framework (`apktool if framework-res.apk`). Fix the
  edit, do not force it with random flags.
- If a tool fails after two different approaches, record it as failed with
  the reason in `~/workspace/tools/apk-toolkit/CHECKLIST.md` and move on
  to the next tool instead of getting stuck.

## Gotchas on this VM (already solved — do not re-debug from zero)

- Java + proxy: Java cannot reach the egress proxy directly. It needs the
  relay on `127.0.0.1:8888`, `-Djava.net.preferIPv4Stack=true` (the sandbox
  blocks Java's IPv6-mapped loopback TCP), and the truststore
  `lib/cacerts` containing the Hatch egress CA. All three are in `env.sh`.
- `npm install` inside `/home/hatch` fails with `EPERM chown` (home is
  btrfs without chown permission). Install npm packages in `/tmp` first,
  then `cp -a` them into the toolkit.
- `tar` extraction in home needs `--no-same-owner`, same chown reason.
- `smali`/`baksmali` 2.5.2 jars from Maven Central have no `Main-Class`;
  the wrappers call the main class explicitly with `lib/deps/` on the
  classpath. Do not "fix" this by downloading a random fat jar.
- `enjarify`'s bundled `.sh` hangs on this VM; the wrapper calls
  `python3 -O -m enjarify.main` directly.
- `apksigner`/`d8` are shell scripts calling `java` from PATH — source
  `env.sh` first.
- `apt-get update` on this VM takes ~15 minutes through the proxy mirrors.
  Wait for it; do not kill and retry in a loop.

## Available connectors

- Use `muse.connector_search` to find other connectors and
  `muse.skill_search` to find related skills.
- If nothing here fits, look on the web for a maintained tool and set it
  up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md),
  keeping binaries under `~/workspace/tools/apk-toolkit/`.

## Websites

- [apktool](https://apktool.org/) for decode/rebuild docs.
- [jadx](https://github.com/skylot/jadx) for dex-to-Java decompilation.
- [F-Droid](https://f-droid.org/) for legal open-source test APKs.
- [Android Developers — apksigner](https://developer.android.com/tools/apksigner)
  for signing and verification details.
