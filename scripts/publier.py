#!/usr/bin/env python3
"""Ajoute un bloc au journal, copie les guides et fichiers liés, puis pousse sur main.
Usage : python3 scripts/publier.py entree.json [--sans-push]     (format : voir README.md)"""
import json, re, shutil, subprocess, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

R = Path(__file__).resolve().parent.parent
PUB, J = R / "public", R / "public/journal.json"
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
TYPES = {"ajout", "modif", "corr", "ret"}
LIEN = '<a href="/#%s" data-retour style="display:inline-block;padding:6px 0 10px;color:%s;font-size:16px">← Journal</a>'

def stop(m): sys.exit("ERREUR : " + m)
def git(*a, ok=False):
    r = subprocess.run(["git", "-C", str(R), *a], capture_output=True, text=True)
    if r.returncode and not ok: stop(f"git {a[0]} : {r.stderr.strip()}")
    return r

def verifie(e, j):
    for k in ("projet", "titre", "resume", "actions"):
        if not e.get(k): stop(f"champ « {k} » manquant")
    if e["projet"] not in [p["id"] for p in j["projets"]] and not e.get("nouveau_projet"):
        stop(f"projet inconnu : {e['projet']} (ajoute « nouveau_projet » : nom, description)")
    if not SLUG.fullmatch(e["projet"]): stop("identifiant de projet invalide")
    for a in e["actions"]:
        if a.get("type") not in TYPES or not a.get("texte"): stop(f"action invalide : {a}")
    for a in e.get("artefacts", []):
        if not SLUG.fullmatch(a.get("slug", "")) or a["slug"] == "fichiers": stop(f"slug invalide : {a.get('slug')}")
        if not a.get("nom") or not a.get("nouveautes"): stop("artefact : « nom » et « nouveautes » obligatoires")
        if a.get("html"):
            if "<html" not in Path(a["html"]).read_text("utf-8").lower(): stop(f"{a['html']} n'est pas une page HTML complète")
        elif not (PUB / e["projet"] / a["slug"] / "index.html").exists(): stop(f"guide {a['slug']} absent : donne « html »")
    for f in e.get("fichiers", []):
        if not Path(f).is_file(): stop(f"fichier absent : {f}")

def page(src, projet):
    t = Path(src).read_text("utf-8")
    if "data-retour" not in t:
        if '<header><div class="w">' in t:
            t = t.replace('<header><div class="w">', '<header><div class="w">' + LIEN % (projet, "#fff"), 1)
        else:
            t = re.sub(r"(<body[^>]*>)", lambda m: m[1] + '<div style="padding:4px 16px">' + LIEN % (projet, "inherit") + "</div>", t, count=1)
    if 'name="robots"' not in t:
        t = re.sub(r"(<head[^>]*>)", r'\1<meta name="robots" content="noindex,nofollow">', t, count=1)
    if "data-retour" not in t: stop(f"{src} : balise <body> introuvable")
    return t

def applique(e):
    j = json.loads(J.read_text("utf-8"))
    verifie(e, j)
    n = e.get("nouveau_projet")
    if n and e["projet"] not in [p["id"] for p in j["projets"]]:
        j["projets"].insert(0, {"id": e["projet"], "nom": n["nom"], "description": n["description"]})
    d = PUB / e["projet"]; now = datetime.now(ZoneInfo("Europe/Paris"))
    b = {"id": now.strftime("m%Y%m%d-%H%M%S"), "projet": e["projet"], "date": e.get("date") or now.isoformat(timespec="seconds"),
         "titre": e["titre"], "resume": e["resume"], "actions": e["actions"]}
    while b["id"] in [x["id"] for x in j["entrees"]]: b["id"] += "b"
    if e.get("a_faire"): b["a_faire"] = e["a_faire"]
    for a in e.get("artefacts", []):
        if a.get("html"):
            (d / a["slug"]).mkdir(parents=True, exist_ok=True)
            (d / a["slug"] / "index.html").write_text(page(a["html"], e["projet"]), "utf-8")
        b.setdefault("artefacts", []).append({"nom": a["nom"], "url": f"/{e['projet']}/{a['slug']}/", "nouveautes": a["nouveautes"]})
    for f in map(Path, e.get("fichiers", [])):
        nom = re.sub(r"[^A-Za-z0-9._-]", "_", f.name)
        (d / "fichiers").mkdir(parents=True, exist_ok=True); shutil.copyfile(f, d / "fichiers" / nom)
        b.setdefault("fichiers", []).append({"nom": nom, "url": f"/{e['projet']}/fichiers/{nom}"})
    j["entrees"].insert(0, b)
    J.write_text(json.dumps(j, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return b["id"]

def main():
    if len(sys.argv) < 2: stop(__doc__)
    e = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    if "--sans-push" in sys.argv: return print("BLOC", applique(e), "(non poussé)")
    if git("status", "--porcelain").stdout.strip(): stop("le dépôt contient des modifications non validées")
    if git("branch", "--show-current").stdout.strip() != "main": stop("il faut être sur la branche main")
    for _ in range(4):  # un autre thread peut publier en même temps : on repart de sa version
        git("fetch", "origin", "main")
        if git("rev-list", "origin/main..HEAD").stdout.strip(): stop("des commits locaux n'ont pas été poussés")
        git("merge", "--ff-only", "origin/main")
        i = applique(e)
        git("add", "public"); git("commit", "-m", "Journal : " + e["titre"])
        r = git("push", "origin", "HEAD:main", ok=True)
        if not r.returncode:
            return print(f"POUSSÉ {git('rev-parse', 'HEAD').stdout.strip()}\nBLOC {i}\nÀ VÉRIFIER https://esp32dev.abpq.cc/journal.json?v={i}")
        git("reset", "--hard", "HEAD~1")  # retire seulement le commit créé ci-dessus
        if "fetch first" not in r.stderr and "non-fast-forward" not in r.stderr: stop("push refusé : " + r.stderr.strip())
    stop("push refusé 4 fois de suite")
main()
