from pathlib import Path
import re

candidates = [Path('android/app/build.gradle.kts'), Path('android/app/build.gradle')]
gradle = next((p for p in candidates if p.exists()), None)
if gradle is None:
    raise SystemExit('Android app Gradle file not found')
s = gradle.read_text(encoding='utf-8')
is_kts = gradle.suffix == '.kts'

if is_kts:
    signing_block = '''    signingConfigs {
        create("release") {
            storeFile = file("keystore/leviko-release.jks")
            storePassword = System.getenv("STORE_PASSWORD")
            keyAlias = System.getenv("KEY_ALIAS")
            keyPassword = System.getenv("KEY_PASSWORD")
        }
    }
'''
    has_config = bool(re.search(r'create\(["\']release["\']\)', s))
else:
    signing_block = '''    signingConfigs {
        release {
            storeFile file("keystore/leviko-release.jks")
            storePassword System.getenv("STORE_PASSWORD")
            keyAlias System.getenv("KEY_ALIAS")
            keyPassword System.getenv("KEY_PASSWORD")
        }
    }
'''
    has_config = bool(re.search(r'(?m)^\s*release\s*\{', s))

if not has_config:
    m = re.search(r'(?m)^\s*buildTypes\s*\{', s)
    if not m:
        raise SystemExit('Could not find buildTypes block')
    s = s[:m.start()] + signing_block + '\n' + s[m.start():]

# Remove every existing signingConfig assignment in release, including Flutter's
# default debug assignment, then add exactly one permanent release assignment.
def matching_brace(text, start):
    depth = 0
    quote = None
    escaped = False
    for i in range(start, len(text)):
        c = text[i]
        if quote:
            if escaped:
                escaped = False
            elif c == '\\':
                escaped = True
            elif c == quote:
                quote = None
            continue
        if c in ('"', "'"):
            quote = c
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return i
    raise SystemExit('Unbalanced Gradle braces')

bt = re.search(r'(?m)^\s*buildTypes\s*\{', s)
if not bt:
    raise SystemExit('Could not find buildTypes block')
bt_open = s.find('{', bt.start())
bt_end = matching_brace(s, bt_open)
inside = s[bt_open + 1:bt_end]
release = re.search(r'(?m)^\s*(?:getByName\(["\']release["\']\)|release)\s*\{', inside)
if not release:
    raise SystemExit('Could not find release buildType')
rel_open = bt_open + 1 + inside.find('{', release.start())
rel_end = matching_brace(s, rel_open)
body = s[rel_open + 1:rel_end]
if is_kts:
    body = re.sub(r'(?m)^\s*signingConfig\s*=.*(?:\n|$)', '', body)
    assignment = '\n            signingConfig = signingConfigs.getByName("release")\n'
else:
    body = re.sub(r'(?m)^\s*signingConfig\s+.*(?:\n|$)', '', body)
    assignment = '\n            signingConfig signingConfigs.release\n'
body = assignment + body
s = s[:rel_open + 1] + body + s[rel_end:]
gradle.write_text(s, encoding='utf-8')
print(f'Configured permanent release signing in {gradle}')
print('Removed any debug signing override from release buildType')
