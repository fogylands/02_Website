#!/usr/bin/env python3
"""Rebuilds descriptions.js from the .txt captions of the original download (Junge-Tat/01_Archiv/01_Instagram)."""
import glob
import json
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))


def publish_time(path):
    match = re.search(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)_UTC", os.path.basename(path))
    return match and match[1]


library = {publish_time(path) for path in glob.glob("library/media/Sonne/*/*")} - {None}
captions = {}
for path in sorted(glob.glob("../../01_Archiv/01_Instagram/*/*.txt")):
    if publish_time(path) in library:
        with open(path, encoding="utf-8") as file:
            text = file.read().strip()
        if text:
            captions[publish_time(path)] = text
if not captions:
    raise SystemExit("No captions found in ../../01_Archiv/01_Instagram, descriptions.js was not changed.")

with open("descriptions.js", "w", encoding="utf-8") as file:
    file.write("// publish time of the post -> description\nwindow.archiveDescriptions = ")
    json.dump(dict(sorted(captions.items())), file, ensure_ascii=False, indent=4)
    file.write(";\n")

print(f"{len(captions)} of {len(library)} posts have a description")
for post in sorted(library - captions.keys()):
    print(f"no description: {post}")
