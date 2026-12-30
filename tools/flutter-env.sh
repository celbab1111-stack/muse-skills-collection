# source ~/workspace/tools/flutter-env.sh — env Flutter+Android terverifikasi 18 Des 2026
# Relay proxy Java (Gradle/sdkmanager) harus hidup: ~/workspace/tools/apk-toolkit/bin/start-relay
source "$HOME/workspace/tools/apk-toolkit/env.sh"   # ANDROID_HOME + JDK_JAVA_OPTIONS (proxy relay 127.0.0.1:8888 + CA)
export JAVA_HOME="$HOME/workspace/tools/jdk"        # Temurin 21.0.13.1
export ANDROID_HOME="$HOME/workspace/tools/apk-toolkit/android-sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PUB_CACHE="$HOME/workspace/tools/pub-cache"
# Egress MITM memutus TLS Dart/Java tanpa ALPN http/1.1 -> pub.dev via mirror lokal
# (nyalakan bila mati: nohup python3 ~/workspace/tools/pub-mirror.py >~/workspace/.tmp/pub-mirror.log 2>&1 &)
export PUB_HOSTED_URL="http://127.0.0.1:8899"
export TMPDIR="$HOME/workspace/.tmp"
export GRADLE_USER_HOME="$HOME/workspace/tools/gradle-home"
export PATH="$HOME/workspace/tools/flutter/bin:$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/build-tools/35.0.0:$PATH"
mkdir -p "$TMPDIR" "$PUB_CACHE" "$GRADLE_USER_HOME"
