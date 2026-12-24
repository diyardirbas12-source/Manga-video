#!/usr/bin/env python3
"""Normalize ClipForge 0.17.0 into one installable Android APK."""
from __future__ import annotations

import re
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
module = root / "app/build.gradle.kts"
module_text = module.read_text(encoding="utf-8")

module_text, app_count = re.subn(
    r'applicationId\\s*=\\s*"com\\.clipforge\\.ai"',
    'applicationId = "com.clipforge.ai"',
    module_text,
    count=1,
)
if app_count != 1:
    raise SystemExit("Expected exactly one base applicationId declaration")
module_text, code_count = re.subn(r"versionCode\\s*=\\s*18\\b", "versionCode = 19", module_text, count=1)
module_text, name_count = re.subn(r'versionName\\s*=\\s*"0\\.16\\.0"', 'versionName = "0.17.0"', module_text, count=1)
if code_count != 1 or name_count != 1:
    raise SystemExit("Unexpected app version; refusing a blind version bump")

optimized_pattern = re.compile(r"\\n        create\\(\\"optimized\\"\\) \\{.*?\\n        \\}\\n", re.S)
module_text, optimized_count = optimized_pattern.subn("\\n", module_text, count=1)
if optimized_count != 1:
    raise SystemExit("Could not find the duplicate optimized build type")

release_pattern = re.compile(r"        release \\{(.*?)\\n        \\}", re.S)
match = release_pattern.search(module_text)
if not match:
    raise SystemExit("Release build type not found")
release_body = match.group(1)
if 'signingConfig = signingConfigs.getByName("debug")' not in release_body:
    release_body = release_body.rstrip() + '\\n            signingConfig = signingConfigs.getByName("debug")'
    module_text = module_text[:match.start(1)] + release_body + module_text[match.end(1):]
if 'applicationIdSuffix = ".optimized"' in module_text:
    raise SystemExit("Optimized application suffix must not remain")
module.write_text(module_text, encoding="utf-8")

validator = root / "scripts/validate-release.py"
source = validator.read_text(encoding="utf-8")
old_code = r"versionCode\\s*=\\s*18\\b"
new_code = r"versionCode\\s*=\\s*19\\b"
if old_code not in source:
    raise SystemExit("Release validator versionCode 18 contract not found")
source = source.replace(old_code, new_code, 1)
source = source.replace("versionCode 18", "versionCode 19", 1)
old_name = r'versionName\\s*=\\s*"0\\.16\\.0"'
new_name = r'versionName\\s*=\\s*"0\\.17\\.0"'
if old_name not in source:
    raise SystemExit("Release validator versionName 0.16.0 contract not found")
source = source.replace(old_name, new_name, 1)
source = source.replace("versionName 0.16.0", "versionName 0.17.0", 1)
source = source.replace("clipforge-mobile-v54", "clipforge-mobile-v55", 1)
source += '''

# Single-install contract.
require('applicationId = "com.clipforge.ai"' in build_gradle, "Unified applicationId is missing")
require('signingConfig = signingConfigs.getByName("debug")' in build_gradle, "Installable release signing is missing")
require('create("optimized")' not in build_gradle, "Duplicate optimized build type remains")
'''
validator.write_text(source, encoding="utf-8")

web = root / "app/src/main/assets/www"
sw = web / "sw.js"
sw_text = sw.read_text(encoding="utf-8")
if "clipforge-mobile-v54" not in sw_text:
    raise SystemExit("Expected service worker cache v54")
sw.write_text(sw_text.replace("clipforge-mobile-v54", "clipforge-mobile-v55", 1), encoding="utf-8")

index = web / "index.html"
index_text = index.read_text(encoding="utf-8")
if "الإصدار 0.16.0 · GPU Composite Pipeline" not in index_text:
    raise SystemExit("Expected 0.16.0 footer")
index.write_text(index_text.replace("الإصدار 0.16.0 · GPU Composite Pipeline", "الإصدار 0.17.0 · Unified GPU Build", 1), encoding="utf-8")

for relative in ("gpu-renderer.js", "gpu-mask-refinement.js"):
    path = web / relative
    data = path.read_text(encoding="utf-8")
    if "0.16.0" not in data:
        raise SystemExit(f"Expected 0.16.0 engine version in {relative}")
    path.write_text(data.replace("0.16.0", "0.17.0", 1), encoding="utf-8")

native = root / "app/src/main/java/com/clipforge/ai/NativeSegmentationEngine.kt"
native_text = native.read_text(encoding="utf-8")
if "ClipForge-AI-Studio/0.16.0" in native_text:
    native.write_text(native_text.replace("ClipForge-AI-Studio/0.16.0", "ClipForge-AI-Studio/0.17.0", 1), encoding="utf-8")

readme = root / "README_AR.md"
readme_text = readme.read_text(encoding="utf-8")
release_note = """# ClipForge AI Studio — Android 0.17.0

## الإصدار 0.17.0 — تطبيق واحد وحزمة تثبيت واحدة

- أصبح الناتج المنشور ملف APK واحداً باسم حزمة `com.clipforge.ai`؛ لا تُنشأ نسختا Debug وOptimized للمستخدم.
- يستخدم APK مسار Release المحسّناً مع R8 وتقليص الموارد، وموقّعاً بمفتاح Debug الخاص ببيئة البناء كي يمكن تثبيته مباشرة. هذا التوقيع مناسب للتثبيت والاختبار اليدوي، وليس مفتاح نشر تجاري ثابتاً لمتجر Play.
- يستمر محرك WebGL الموحد بمشاركة السياق بين معالجة الإطار والانتقالات وتحسين القناع. عند تعذّر WebGL أو فقدان السياق، يحافظ التطبيق على الإطار ولا يسمح لخطأ GPU بإغلاق المحرر؛ تبقى مسارات Canvas الأصلية كحماية داخلية، وليست تطبيقاً ثانياً أو APK بديلاً.
- نجاح اختبارات CI لا يثبت الأداء الفعلي أو الحرارة أو استقرار GPU على كل جهاز؛ يلزم اختبار ميداني على الهاتف المستهدف.

"""
if "الإصدار 0.17.0 — تطبيق واحد وحزمة تثبيت واحدة" not in readme_text:
    readme.write_text(release_note + readme_text, encoding="utf-8")

changelog = root / "CHANGELOG_AR.md"
changelog_text = changelog.read_text(encoding="utf-8")
entry = """## 0.17.0 — حزمة واحدة موحدة

- توحيد هوية التطبيق في `com.clipforge.ai` وإخراج APK واحد فقط من مسار Release المحسّن.
- إلغاء حزمة `optimized` المنفصلة ومنع نشر APK Debug كخيار ثانٍ.
- تحديث ملفات تعريف التطبيق ومحرك GPU وذاكرة الخدمة إلى 0.17.0.
- إبقاء حماية داخلية تمنع انهيار المحرر عند فقدان WebGL أو تعذّر إنشاء Shader؛ هذه الحماية لا تنشئ تطبيقاً أو حزمة تثبيت أخرى.

"""
if "## 0.17.0 — حزمة واحدة موحدة" not in changelog_text:
    changelog.write_text(entry + changelog_text, encoding="utf-8")

final_gradle = module.read_text(encoding="utf-8")
assert 'applicationId = "com.clipforge.ai"' in final_gradle
assert "versionCode = 19" in final_gradle and 'versionName = "0.17.0"' in final_gradle
assert 'create("optimized")' not in final_gradle
assert 'signingConfig = signingConfigs.getByName("debug")' in final_gradle
assert "clipforge-mobile-v55" in sw.read_text(encoding="utf-8")
print("Single APK 0.17.0 source normalization: OK")
