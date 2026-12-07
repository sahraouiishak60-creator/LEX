#!/usr/bin/env python3
"""Safely replace only the existing audio-tab branch in LEX MainActivity.kt."""
from pathlib import Path
import re
import shutil
import sys

target = Path("app/src/main/java/com/lex/videoeditor/MainActivity.kt")
if not target.is_file():
    sys.exit("ERROR: Run from the LEX repository root; MainActivity.kt was not found.")

source = target.read_text(encoding="utf-8")
import_line = "import com.lex.videoeditor.voice.MagpieVoiceStudio"
if import_line not in source:
    anchor = "import com.lex.videoeditor.voice.VoicePreview"
    if anchor not in source:
        sys.exit("ERROR: Expected VoicePreview import not found. No file changed.")

# Require the exact current audio-tab structure. Refuse ambiguous or changed files.
pattern = re.compile(
    r"(?ms)^                    3 -> \{\n.*?^                    \}\n"
    r"(?=                \}\n                Spacer\(Modifier\.height\(10\.dp\)\))"
)
matches = list(pattern.finditer(source))
if len(matches) != 1:
    sys.exit(f"ERROR: Expected exactly one known audio-tab branch; found {len(matches)}. No file changed.")

updated = source
if import_line not in updated:
    updated = updated.replace(anchor, anchor + "\n" + import_line, 1)
updated = pattern.sub(
    "                    3 -> {\n                        MagpieVoiceStudio()\n                    }\n",
    updated,
    count=1
)

backup = target.with_suffix(".kt.before-magpie.bak")
if not backup.exists():
    shutil.copy2(target, backup)

target.write_text(updated, encoding="utf-8")
print(f"Updated {target}")
print(f"Backup: {backup}")
