# error-dex2c — every command you need

Error Team · v1.0.2
YouTube youtube.com/@errorop23 · Telegram t.me/Hacking_with_ERROR_group · Channel t.me/aab_ho_ga_comeback

---

## 0. What the jar needs

| Need | Notes |
|---|---|
| Java 17 | `java -version` must say 17 or newer |
| Android NDK | r25 or newer. Set `ANDROID_NDK_HOME=/path/to/ndk` |
| cmake + ninja | `pkg install cmake ninja` on Termux, or any cmake on PATH |

The jar finds the NDK, cmake, the ABI list, signing and the output name by itself.

---

## 1. The one command

```bash
java -jar error-dex2c.jar app.apk
```

That is it. It uses the rules file sitting next to `app.apk` and writes:

```
app-dex2c.apk              converted + signed
app-dex2c-report.json      which methods went native, which failed
```

Rules file name does not matter — `filter.txt`, `rules.txt`, `my rules for blackdex`,
`abc.rules`, anything. Content decides:

```bash
java -jar error-dex2c.jar app.apk "my rules for blackdex"
java -jar error-dex2c.jar app.apk /sdcard/rules/anything
```

No rules file at all? It looks for `filter.txt`, `rules.txt`, then any single text
file next to the APK whose lines look like rules.

---

## 2. Rules file format

One rule per line, `#` for comments.

| Rule | Meaning |
|---|---|
| `Lcom/example/app/` | compile every method in that package (regex) |
| `=Lcom/example/app/Foo;bar(I)V` | compile exactly this one method |
| `!Lcom/example/app/Utils;debug.*` | never compile these |
| `L` | compile everything (short, matches any method signature) |
| `.*` | compile everything, needs `--allow-global` |

Example — everything except the byte-exact pipeline:

```
L
!Lerror/encryptor/(Protector|Axm|Dex|ZipOut|Payload|ApkSigner|V1Signer|Der)
```

---

## 3. All flags

| Flag | What it does |
|---|---|
| `-a, --input APK` | input APK (same as the first argument) |
| `-o, --output APK` | output path (default `<name>-dex2c.apk`) |
| `-f, --filter FILE` | rules file, any name |
| `--filter-line REGEX` | extra rule, repeatable |
| `-x, --exclude REGEX` | never compile matching methods, repeatable |
| `--allow-global` | allow the `.*` catch-all rule |
| `--abi a,b` | ABIs to build (default: the APKs own `lib/` ABIs) |
| `--api 26` | minimum Android API for the native build (default 24) |
| `-s, --sign` | sign the output with the bundled test key |
| `-p, --obfuscate` | obfuscate string constants |
| `-d, --dynamic-register` | register natives with `RegisterNatives` instead of exported symbols |
| `--ollvm` | OLLVM passes: flattening, bogus control flow, substitution |
| `--ollvm-seed N` | seed for the OLLVM passes |
| `--pack-native` | encrypt the built `.so` on disk, decrypt to memory at load |
| `--skip-synthetic` | skip synthetic methods |
| `--ignore-unsupported-abis` | skip ABIs the NDK cannot build instead of failing |
| `--verify` | fail if a selected method still has a DEX body |
| `--report-json FILE` | write the converted/failed method report |
| `--ndk DIR` | Android NDK directory |
| `--cmake FILE` | cmake executable |
| `--llvm DIR` | clang dir for `--ollvm` |
| `--custom-loader CLASS` | loader class used when the app has no Application class |
| `--no-build` | only generate the native sources and patch the dex |
| `--source-dir DIR` | keep the generated native project here |
| `--project-archive ZIP` | write the generated sources to a zip |
| `--keep-work` | keep the temporary project |
| `--pre-r8` | reminder to run R8 before dex2c when using `-d` |
| `-v, --verbose` | verbose output |
| `-h, --help` | full help |
| `-V, --version` | version |

Anything starting with `-` switches from the one-command mode to this full CLI.

---

## 4. Recipes

**Everything, all four ABIs**
```bash
java -jar error-dex2c.jar app.apk rules.txt --abi arm64-v8a,armeabi-v7a,x86,x86_64
```

**Phones only (fastest)**
```bash
java -jar error-dex2c.jar app.apk rules.txt --abi arm64-v8a,armeabi-v7a
```

**Convert all but the byte-exact core** (for packers, encryptors, anything that
writes dex/zip/manifest/signatures — a single wrong byte there still installs but
the produced APK breaks later)
```bash
java -jar error-dex2c.jar app.apk --filter-line L \
  -x 'Lerror/encryptor/(Protector|Axm|Dex|ZipOut|Payload|ApkSigner|V1Signer|Der)'
```

**Hardened build: obfuscated strings + RegisterNatives + OLLVM**
```bash
java -jar error-dex2c.jar app.apk rules.txt -p -d --ollvm
```

**Check that nothing selected is left in the DEX**
```bash
java -jar error-dex2c.jar app.apk rules.txt --verify
```

**Generate sources only, look at them, build later**
```bash
java -jar error-dex2c.jar app.apk rules.txt --no-build --source-dir src
cmake -S src/native -B build -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-24 \
  -DANDROID_STL=c++_static -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
```

**Termux**
```bash
pkg install openjdk-17 cmake ninja
export ANDROID_NDK_HOME=$HOME/android-ndk-r27c
java -jar error-dex2c.jar app.apk rules.txt
```

**GitHub Actions** — the workflow already runs the one-command form:
```yaml
- run: java -jar error-dex2c.jar input/app.apk input/filter.txt -o output/app-dex2c.apk -s
```

---

## 5. What the output contains

```
classes.dex              method bodies replaced with native stubs
lib/<abi>/libdex2c.so    the compiled C++
assets/...               untouched, byte for byte
META-INF/*               v1 + v2 + v3 signature (with -s)
```

dex2c only ever touches `classes*.dex`. Any dex shipped as an asset (a stub
loader, a payload, a plugin) is copied through untouched.

---

## 6. If something goes wrong

| Symptom | Cause and fix |
|---|---|
| `Missing required parameter for option '--abi'` | old jar; 1.0.1+ accepts `--abi arm64-v8a,armeabi-v7a` and `--abi=...` |
| `No Android NDK found` | set `ANDROID_NDK_HOME`, or pass `--ndk /path/to/ndk` |
| `Output is unsigned` | add `-s`, or sign yourself with apksigner |
| `App not installed` | signature differs from the installed copy — uninstall the original first |
| App installs but dies on launch with `java.lang.UnsatisfiedLinkError` | the `.so` is missing for that ABI; rebuild with `--abi` covering the phone |
| Toast like `d2c: where: attach` | that string belongs to the *app's own* loader, not to dex2c; the app decrypted its payload but could not attach it — usually a payload built from wrong bytes |
| Methods skipped | `native`, `<clinit>`, abstract, and methods differing only by return type are never converted |
| Build takes very long | every method is a separate C++ file; `--abi arm64-v8a` alone is roughly 4x faster |

---

## 7. Verify a build yourself

```bash
unzip -l app-dex2c.apk | grep -E "classes|lib/"
$ANDROID_HOME/build-tools/34.0.0/apksigner verify --verbose app-dex2c.apk
python3 -c "import json;d=json.load(open('app-dex2c-report.json'));print(d['compiled'],'compiled',d['failed'],'failed')"
```
