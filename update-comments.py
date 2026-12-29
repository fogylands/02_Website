#!/usr/bin/env python3
"""Rebuilds comments.js from the Instagram scraper exports (dataset_*.json).

The exports name a post by its short code. The .json.xz files of the original download
(Junge-Tat/01_Archiv/01_Instagram) say which short code belongs to which publish time.
Usernames are left out, except for accounts that are part of the archive.
"""
import glob
import json
import lzma
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))
EXPORTS = "../../01_Archiv/01_Instagram/comments_*/*.json"
LIBRARY = "library/media/Sonne/*/*"
DOWNLOAD = "../../01_Archiv/01_Instagram/*/*.json.xz"


def publish_time(path):
    match = re.search(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)_UTC", os.path.basename(path))
    return match and match[1]


library = {publish_time(path) for path in glob.glob(LIBRARY)} - {None}
accounts = {os.path.basename(os.path.dirname(path)) for path in glob.glob(LIBRARY) + glob.glob(DOWNLOAD)}

post_by_code = {}
for path in glob.glob(DOWNLOAD):
    if publish_time(path) in library:
        with lzma.open(path, "rt", encoding="utf-8") as file:
            code = json.load(file).get("node", {}).get("shortcode")
        if code:
            post_by_code[code] = publish_time(path)
if not post_by_code:
    raise SystemExit("No post metadata found in ../../01_Archiv/01_Instagram, comments.js was not changed.")


def hide_mention(match):
    name = match[1].rstrip(".")
    return match[0] if name in accounts else "@…" + match[1][len(name):]


comments = {}
for export in sorted(glob.glob(EXPORTS)):
    with open(export, encoding="utf-8") as file:
        for item in json.load(file):
            if "postUrl" in item:
                comments[item["id"]] = item

result = {}
for item in sorted(comments.values(), key=lambda item: item["timestamp"]):
    code = re.search(r"/(?:p|reel|tv)/([\w-]+)", item["postUrl"])[1]
    # Posts of private accounts have a longer code that starts with the normal one.
    post = post_by_code.get(code) or post_by_code.get(code[:11])
    text = re.sub(r"@([\w.]+)", hide_mention, item.get("text") or "").strip()
    if not post or not text:
        continue
    entry = {"date": item["timestamp"][:10], "text": text, "likes": item.get("likesCount") or 0}
    if item.get("ownerUsername") in accounts:
        entry["account"] = item["ownerUsername"]
    result.setdefault(post, []).append(entry)

with open("comments.js", "w", encoding="utf-8") as file:
    file.write("// publish time of the post -> comments\nwindow.archiveComments = ")
    json.dump(dict(sorted(result.items())), file, ensure_ascii=False, indent=4)
    file.write(";\n")

print(f"{sum(map(len, result.values()))} of {len(comments)} comments matched to {len(result)} posts")
