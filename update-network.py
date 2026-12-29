#!/usr/bin/env python3
"""Rebuilds network.js from the original download (Junge-Tat/01_Archiv/01_Instagram).

Two accounts are connected when they appear in the same post: as author, co-author,
tagged person or @mention. The weight is the number of such posts.
Only the accounts listed below are shown, so private people who were only
tagged or mentioned stay out of the graph.
"""
import glob
import json
import lzma
import os
import re
from collections import Counter, defaultdict
from itertools import combinations

os.chdir(os.path.dirname(os.path.abspath(__file__)))
DOWNLOAD = "../../01_Archiv/01_Instagram"

# Junge Tat and its circle
CORE = [
    "corchia.manuel", "tobias_lingg.jt", "colin.schaffner_jt", "rechte_optik", "helvetii_felices",
    "marlon_basel", "selina_sunnetanz", "simon.corchia", "solispatrioticshop", "swissnomad_",
    "swisswhiteboy", "nord.aktiv",
    # not downloaded yet
    "marc_basel_", "hannes_jt", "urkanton.aktiv.jt", "helvera.ch", "alp.vril",
]

# Onze scene
ONZE = [
    "onzeunion", "onnzeee", "ilka_luise_edits", "leperscathedral", "aufbruch.collective", "orisonagain",
    "imtunnelblick.ch", "imtunnelblick", "thefirerisesss", "braecbant",
]

# Organisations, media and public figures outside Switzerland. Name -> label.
# Add an account here only after checking it yourself.
PUBLIC = {
    "jungetat": "Junge Tat (offizieller Account)",
    "identitaire_europe": "Generation Europe",
    "saveeuropeact": "Save Europe Act (Kampagne)",
    "actioncrewde": "Action Crew DE",
    "reconquistaes": "Reconquista España",
    "nsvibes": "NSV! (Studentenverband, Belgien)",
    "remigration.summit": "Remigration Summit",
    "infodirekt": "Info-DIREKT (Magazin)",
    "jungefreiheit": "Junge Freiheit (Zeitung)",
    "schweizerzeitverlag": "Schweizerzeit Verlag",
    "bireweichtalk": "Bireweichtalk (Podcast)",
    "martinsellnerw": "Martin Sellner",
    "eva.vlaar": "Eva Vlaardingerbroek",
    "dvanlangenhove": "Dries Van Langenhove",
    "wieland_kubitschek": "Wieland Kubitschek",
    "anianliebrand": "Anian Liebrand",
    "irmhildbossdorf.afd": "Irmhild Bossdorf (AfD, MdEP)",
    "froelich.tomasz": "Tomasz Froelich (AfD, MdEP)",
    "alexanderjungbluth": "Alexander Jungbluth (AfD, MdEP)",
}
# "jungetat" belongs to the core even though it is listed with a label above.
SCENE = {**{name: "public" for name in PUBLIC}, **{name: "core" for name in CORE + ["jungetat"]}, **{name: "onze" for name in ONZE}}

downloaded = {d for d in os.listdir(DOWNLOAD) if os.path.isfile(os.path.join(DOWNLOAD, d, "id"))}
for name in sorted(downloaded - SCENE.keys()):
    print(f"Downloaded but not in a list, so not shown: {name}")
people = defaultdict(set)  # short code -> shown accounts in that post
posts = Counter()

for path in glob.glob(f"{DOWNLOAD}/*/*.json.xz"):
    account = path.split(os.sep)[-2]
    with lzma.open(path, "rt", encoding="utf-8") as file:
        node = json.load(file).get("node", {})
    code = node.get("shortcode")
    if not code:
        continue
    posts[account] += 1
    phone = node.get("iphone_struct") or {}
    caption = node.get("caption") or (phone.get("caption") or {}).get("text") or ""
    found = {account}
    for user in (phone.get("coauthor_producers") or []) + (node.get("coauthor_producers") or []) + [node.get("owner") or {}, phone.get("user") or {}]:
        found.add(user.get("username"))
    for media in [phone] + (phone.get("carousel_media") or []):
        for tag in (media.get("usertags") or {}).get("in") or []:
            found.add(tag.get("user", {}).get("username"))
    found |= {name.rstrip(".").lower() for name in re.findall(r"(?<![\w.])@([\w.]+)", caption)}
    people[code] |= found & SCENE.keys()

links = Counter()
for accounts in people.values():
    for pair in combinations(sorted(accounts), 2):
        links[pair] += 1

connected = {name for pair in links for name in pair}
# Public accounts only appear when they are connected; core and Onze accounts always.
nodes = [
    {"id": name, "label": PUBLIC.get(name, name), "scene": scene, "downloaded": name in downloaded, "posts": posts[name]}
    for name, scene in sorted(SCENE.items())
    if scene != "public" or name in connected
]
data = {"nodes": nodes, "links": [{"source": a, "target": b, "weight": w} for (a, b), w in sorted(links.items())]}

with open("network.js", "w", encoding="utf-8") as file:
    file.write("// accounts and how often they appear in the same post\nwindow.archiveNetwork = ")
    json.dump(data, file, ensure_ascii=False, indent=4)
    file.write(";\n")

print(f"{len(nodes)} accounts, {len(links)} connections")
for (a, b), w in sorted(links.items()):
    if {SCENE[a], SCENE[b]} == {"core", "onze"}:
        print(f"overlap: {a} — {b} ({w} posts)")
