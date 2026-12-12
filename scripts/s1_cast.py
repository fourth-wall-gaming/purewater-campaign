"""Read every character from the s1 save, in the package's sheet format.

    MYTHRAS_GM_ROOT=~/mythras-gm uv run --project ~/mythras-gm/skills/mythras-gm \
        python scripts/s1_cast.py [--dry-run | --archived]

With no flag it writes the s1 save's characters, places, factions and lore into
this repo; --archived adds the characters of the runs archived in git history.
It needs the live database with the s1 save in it. Run on 2026-11-28; the
records it wrote were then cleaned by hand of run events.

Used once, for the restart: the design keeps every character generated in any
run, as the person they were before that run's events.
"""
import json
import os
import sys
from pathlib import Path

ENGINE = Path(os.environ.get("MYTHRAS_GM_ROOT", Path.home() / "mythras-gm")) / "skills" / "mythras-gm"
sys.path.insert(0, str(ENGINE))
import campaign_io  # noqa: E402
import mythras_gm as gm  # noqa: E402

S1 = "myth-campaign-purewater-s1"


def s1_characters():
    with gm.get_driver() as driver:
        presence = dict(campaign_io._relation_pairs(driver, S1, "myth-presence", "located", "location",
                                                    "myth-character", "myth-location"))
        factions_of = {}
        for c, f in campaign_io._relation_pairs(driver, S1, "myth-faction-membership", "member", "faction",
                                                "myth-character", "myth-faction"):
            factions_of.setdefault(c, []).append(f)
        template_of = {c: t for t, c in campaign_io._relation_pairs(
            driver, S1, "myth-template-instance", "template", "instance",
            "myth-creature-template", "myth-character")}
        out = []
        for cid in campaign_io._member_ids(driver, S1, "myth-character"):
            c = gm._load_character(driver, cid)
            extra = gm._get_entity(driver, "myth-character", cid, ["created-at"]) or {}
            out.append({
                "id": c["id"], "name": c["name"], "type": c.get("myth-char-type"), "status": c.get("myth-status"),
                "description": c.get("description"), "narrative": c.get("content"),
                "characteristics": c.get("myth-characteristics-json"), "attributes": c.get("myth-attributes-json"),
                "skills": c.get("myth-skills-json"), "hit_locations": c.get("myth-hit-locations-json"),
                "equipment": c.get("myth-equipment-json"), "passions": c.get("myth-passions-json"),
                "combat_styles": c.get("myth-combat-styles-json"), "spells": c.get("myth-spells-json"),
                "powers": c.get("myth-powers-json"), "extras": c.get("myth-extras-json"),
                "actor_notes": c.get("myth-actor-notes"), "fatigue": c.get("myth-fatigue"),
                "luck_current": c.get("myth-luck-current"), "magic_current": c.get("myth-magic-current"),
                "experience_rolls": c.get("myth-experience-rolls"), "location": presence.get(cid),
                "factions": factions_of.get(cid, []), "from_template": template_of.get(cid),
                "created_at": campaign_io._ts(extra.get("created-at") or gm.get_timestamp()),
            })
        return out




def s1_records(etype, attrs):
    with gm.get_driver() as driver:
        return [gm._get_entity(driver, etype, i, attrs) for i in campaign_io._member_ids(driver, S1, etype)]


# ---------------------------------------------------------------- writing the package

ROOT = Path(__file__).resolve().parent.parent
SKIP_IDS = {"myth-char-c431f1aea355", "myth-char-fcfb7401ec8a", "myth-char-03a0a9deea56"}  # setup errors, a duplicate
SKIP_NAMES = {"Jory Flint"}  # created in error, replaced by Cobb Larrow
SKIP_LOCATION_TYPES = {"offstage", "offstage-berth"}  # where somebody was mid-run, not a place


def _pkg_ids(sub, pattern):
    import re
    out = {}
    for f in ROOT.joinpath(sub).rglob(pattern):
        if f.suffix == ".json":
            d = json.loads(f.read_text())
            out[d["id"]] = d["name"]
        else:
            fm = f.read_text().split("---", 2)[1]
            i = re.search(r'^id: *"?([^"\n]+)', fm, re.M).group(1)
            n = re.search(r'^(?:name|title): *"?(.+?)"?\s*$', fm, re.M).group(1)
            out[i] = n
    return out


def _used(folder):
    return {f.stem for f in ROOT.joinpath(folder).rglob("*") if f.is_file()}


def _reset(c):
    """The person as they were before the run: whole, rested, at full magic, no Luck."""
    for h in c.get("hit_locations") or []:
        if "hp" in h:
            h["current_hp"] = h["hp"]
    c["fatigue"] = "Fresh"
    c["luck_current"] = 0
    c["magic_current"] = (c.get("attributes") or {}).get("magic_points", c.get("magic_current"))
    c["experience_rolls"] = 0
    c["status"] = "active"
    return c


def write(dry=False):
    pkg_chars = _pkg_ids("characters", "*.json")
    pkg_locs = _pkg_ids("locations", "*.md")
    pkg_facs = _pkg_ids("factions", "*.md")
    pkg_lore = _pkg_ids("lore", "*.md")
    pkg_tpls = _pkg_ids("templates", "*.json")
    loc_by_name = {v: k for k, v in pkg_locs.items()}
    fac_by_name = {v: k for k, v in pkg_facs.items()}
    tpl_by_name = {v: k for k, v in pkg_tpls.items()}
    counts = {}

    # places, factions and lore first, so the characters' links resolve
    loc_map, fac_map = {}, {}
    locs = s1_records("myth-location", ["description", "content", "myth-location-type", "created-at"])
    used, n = _used("locations"), 0
    for l in locs:
        if l["name"] in loc_by_name:
            loc_map[l["id"]] = loc_by_name[l["name"]]
            continue
        if l.get("myth-location-type") in SKIP_LOCATION_TYPES:
            loc_map[l["id"]] = None
            continue
        loc_map[l["id"]] = l["id"]
        meta = {"id": l["id"], "name": l["name"], "type": l.get("myth-location-type"),
                "summary": l.get("description"), "created_at": campaign_io._ts(l.get("created-at"))}
        if not dry:
            campaign_io._write(str(ROOT / "locations" / (campaign_io._slugify(l["name"], used) + ".md")),
                               campaign_io._emit_frontmatter(meta) + "\n\n" + (l.get("content") or ""))
        n += 1
    counts["locations"] = n

    facs = s1_records("myth-faction", ["description", "content", "created-at"])
    used, n = _used("factions"), 0
    for f in facs:
        if f["name"] in fac_by_name:
            fac_map[f["id"]] = fac_by_name[f["name"]]
            continue
        fac_map[f["id"]] = f["id"]
        meta = {"id": f["id"], "name": f["name"], "summary": f.get("description"),
                "created_at": campaign_io._ts(f.get("created-at"))}
        if not dry:
            campaign_io._write(str(ROOT / "factions" / (campaign_io._slugify(f["name"], used) + ".md")),
                               campaign_io._emit_frontmatter(meta) + "\n\n" + (f.get("content") or ""))
        n += 1
    counts["factions"] = n

    chars = [c for c in s1_characters() if c["id"] not in SKIP_IDS and c["name"] not in SKIP_NAMES]
    new_chars = [c for c in chars if c["id"] not in pkg_chars]
    keep_ids = set(pkg_chars) | {c["id"] for c in new_chars} | set(loc_map.values()) | set(fac_map.values())

    with gm.get_driver() as driver:
        lore = []
        for lid in campaign_io._member_ids(driver, S1, "myth-lore"):
            l = gm._get_entity(driver, "myth-lore", lid, ["description", "content", "myth-lore-category",
                                                         "myth-lore-visibility", "myth-canon-status", "created-at"])
            subj = gm._fetch(driver, f'''
                match $l isa myth-lore, has id "{gm.escape_string(lid)}";
                  (lore: $l, subject: $s) isa myth-lore-about; $s has id $si;
                fetch {{ "si": $si }};''')
            l["about"] = sorted({loc_map.get(r["si"], fac_map.get(r["si"], r["si"])) for r in subj} & keep_ids)
            lore.append(l)
    pkg_lore_names = set(pkg_lore.values())
    n = 0
    for l in lore:
        if l["id"] in pkg_lore or l["name"] in pkg_lore_names:
            continue
        cat = l.get("myth-lore-category") or "general"
        meta = {"id": l["id"], "title": l["name"], "category": cat,
                "visibility": l.get("myth-lore-visibility") or "gm", "summary": l.get("description"),
                "canon": l.get("myth-canon-status"), "about": l["about"] or None,
                "created_at": campaign_io._ts(l.get("created-at"))}
        meta = {k: v for k, v in meta.items() if v is not None}
        if not dry:
            folder = ROOT / "lore" / cat
            folder.mkdir(parents=True, exist_ok=True)
            campaign_io._write(str(folder / (campaign_io._slugify(l["name"], _used(f"lore/{cat}")) + ".md")),
                               campaign_io._emit_frontmatter(meta) + "\n\n" + (l.get("content") or ""))
        n += 1
    counts["lore"] = n

    used = _used("characters")
    sub = {"npc": "npcs", "pc": "npcs", "creature": "creatures"}
    n = 0
    for c in new_chars:
        kind = sub.get(c["type"], "npcs")
        if c["type"] == "pc":
            c["type"] = "npc"  # Halla, Hrill and Nimras are the world's now
        _reset(c)
        c["location"] = loc_map.get(c["location"], c["location"]) if c["location"] else None
        c["factions"] = [fac_map.get(f, f) for f in c["factions"] if fac_map.get(f, f)]
        if c.get("from_template"):
            c["from_template"] = c["from_template"] if c["from_template"] in pkg_tpls else None
        ex = c.get("extras") if isinstance(c.get("extras"), dict) else {}
        ex.setdefault("origin", "kept from the s1 runs (Halla, Hrill, Nimras), as they were before them")
        c["extras"] = ex
        if not dry:
            campaign_io._write_json(str(ROOT / "characters" / kind / (campaign_io._slugify(c["name"], used) + ".json")), c)
        n += 1
    counts["characters"] = n
    return counts




def write_archived(commit="2217b9f^"):
    """The archived runs (Magda, Conall, Gardwen, Kag), which left the release tree in 2217b9f."""
    import subprocess
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    have = _pkg_ids("characters", "*.json")
    names = set(have.values())
    used = _used("characters")
    pkg_locs = _pkg_ids("locations", "*.md")
    n = 0
    for f in git("ls-tree", "-r", "--name-only", commit).split():
        if not (f.startswith("archive/") and "/characters/" in f and f.endswith(".json")):
            continue
        c = json.loads(git("show", f"{commit}:{f}"))
        if c["id"] in have or c["name"] in names:
            continue
        _reset(c)
        if c.get("location") not in pkg_locs:
            c["location"] = None
        ex = c.get("extras") if isinstance(c.get("extras"), dict) else {}
        ex.setdefault("origin", f"kept from the archived run {f.split('/')[1]}, as they were before it")
        c["extras"] = ex
        kind = "creatures" if c.get("type") == "creature" else "npcs"
        c["type"] = "creature" if kind == "creatures" else "npc"
        campaign_io._write_json(str(ROOT / "characters" / kind / (campaign_io._slugify(c["name"], used) + ".json")), c)
        have[c["id"]] = c["name"]
        names.add(c["name"])
        n += 1
    return n


if __name__ == "__main__":
    if sys.argv[1:] == ["--archived"]:
        print(write_archived())
    else:
        print(json.dumps(write(dry=sys.argv[1:] == ["--dry-run"])))
