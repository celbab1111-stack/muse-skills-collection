# Toolchain penutup batas Python — cara pakai

Semua terpasang persisten di `~/workspace/tools/` (bukan /usr, aman dari ganti VM).
Selalu set `TMPDIR=~/workspace/.tmp` (/tmp cuma 512 MB).
Diverifikasi 18 Des 2026.

## JDK + Kotlin (aplikasi Android native / JVM)

- JDK: Temurin OpenJDK 21.0.13.1 LTS di `~/workspace/tools/jdk`
- Kotlin: kotlinc-jvm 2.2.21 di `~/workspace/tools/kotlinc`
- WAJIB: `JAVA_HOME` menunjuk JDK itu, kalau tidak kotlinc gagal "java: command not found".
  Perhatian: set JAVA_HOME dan PATH dalam dua export terpisah (satu export yang sama
  membuat $JAVA_HOME di PATH masih kosong).

```bash
export JAVA_HOME=$HOME/workspace/tools/jdk
export PATH="$JAVA_HOME/bin:$HOME/workspace/tools/kotlinc/bin:$PATH"
export TMPDIR=$HOME/workspace/.tmp
kotlinc Halo.kt -include-runtime -d halo.jar && java -jar halo.jar
```

Bukti tes: compile 14 dtk, `halo.jar` 5,1 MB, output "Halo dari Kotlin".

## Go (server/proxy ribuan koneksi)

- Go 1.27.5 linux/amd64 resmi go.dev, SHA-256 terverifikasi, di `~/workspace/tools/go` (276 MB)

```bash
export PATH=$HOME/workspace/tools/go/bin:$PATH
export GOPATH=$HOME/workspace/tools/gopath
export GOCACHE=$HOME/workspace/.tmp/go-build
export TMPDIR=$HOME/workspace/.tmp
go version
```

Bukti tes: build + server HTTP mini di 127.0.0.1:18099 menjawab curl
"server Go menjawab", lalu dimatikan.

## Flutter + Dart (aplikasi Android/iOS satu kode)

- Flutter 3.50.3 stable, Dart SDK 3.14.3, di `~/workspace/tools/flutter`

```bash
export PATH=$HOME/workspace/tools/flutter/bin:$PATH
export PUB_CACHE=$HOME/workspace/tools/pub-cache
export TMPDIR=$HOME/workspace/.tmp
flutter --version
dart run halo.dart
```

Bukti tes: `flutter --version` OK; Dart run "Halo dari Dart";
`dart analyze` No issues found.
Catatan: `flutter doctor` belum tuntas (update paketnya menunggu persetujuan
yang kedaluwarsa) dan Android SDK/emulator memang belum ada — build APK
belum bisa, tes aplikasi tetap di HP asli (emulator VM tidak layak, tanpa KVM).

## Godot (game 2D/3D)

- Godot 4.8.stable.official di `~/workspace/tools/godot/Godot_v4.8-stable_linux.x86_64`

```bash
~/workspace/tools/godot/Godot_v4.8-stable_linux.x86_64 --headless --script halo.gd
```

Bukti tes: script GDScript headless jalan, output "Halo dari Godot headless", exit 0.
Editor GUI tidak bisa dibuka dari VM ini (tanpa display); ekspor game butuh
export templates terpisah bila nanti diperlukan.

## Sudah ada dari pekerjaan lain (jangan install ganda)

Blender, GIMP, Inkscape, Krita, Audacity, Kdenlive, Shotcut, FreeCAD,
Calibre, drawio, MuseScore, Obsidian, Joplin, Zotero, Ollama — semua di
`~/workspace/tools/`. Rust: rust-anything (lihat catatan ai-tools-infra).
