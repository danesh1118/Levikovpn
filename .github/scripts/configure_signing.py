from pathlib import Path
import re

candidates = [Path('android/app/build.gradle.kts'), Path('android/app/build.gradle')]
gradle = next((p for p in candidates if p.exists()), None)
if gradle is None:
    raise SystemExit('Android app Gradle file not found')
s = gradle.read_text(encoding='utf-8')

if gradle.suffix == '.kts':
    signing = '''    signingConfigs {
        create("release") {
            storeFile = file("keystore/leviko-release.jks")
            storePassword = System.getenv("STORE_PASSWORD")
            keyAlias = System.getenv("KEY_ALIAS")
            keyPassword = System.getenv("KEY_PASSWORD")
        }
    }
'''
    if 'create("release")' not in s:
        s = re.sub(r'(android\s*\{)', lambda m: m.group(1) + '\n' + signing, s, count=1)
    build_types = re.search(r'buildTypes\s*\{', s)
    if not build_types:
        raise SystemExit('Could not find buildTypes block')
    release = re.search(r'release\s*\{', s[build_types.end():])
    if not release:
        raise SystemExit('Could not find release buildType')
    pos = build_types.end() + release.end()
    if 'signingConfig = signingConfigs.getByName("release")' not in s:
        s = s[:pos] + '\n            signingConfig = signingConfigs.getByName("release")' + s[pos:]
else:
    signing = '''    signingConfigs {
        release {
            storeFile file("keystore/leviko-release.jks")
            storePassword System.getenv("STORE_PASSWORD")
            keyAlias System.getenv("KEY_ALIAS")
            keyPassword System.getenv("KEY_PASSWORD")
        }
    }
'''
    if 'signingConfigs {' not in s:
        s = re.sub(r'(android\s*\{)', lambda m: m.group(1) + '\n' + signing, s, count=1)
    build_types = re.search(r'buildTypes\s*\{', s)
    if not build_types:
        raise SystemExit('Could not find buildTypes block')
    release = re.search(r'release\s*\{', s[build_types.end():])
    if not release:
        raise SystemExit('Could not find release buildType')
    pos = build_types.end() + release.end()
    if 'signingConfig signingConfigs.release' not in s:
        s = s[:pos] + '\n            signingConfig signingConfigs.release' + s[pos:]

gradle.write_text(s, encoding='utf-8')
print(f'Configured permanent release signing in {gradle}')
