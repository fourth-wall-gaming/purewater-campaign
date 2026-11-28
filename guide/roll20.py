"""Convert a Mythras sheet to the JSON the Roll20 Mythras sheet imports: the
shape the Mythras Encounter Generator exports (https://mythras.skoll.xyz/instructions/).

    uv run --with pyyaml --with pillow python guide/roll20.py                   every sheet, as one list, to stdout
    ... roll20.py randall blau                        just those
    ... roll20.py --out roll20/                       one <slug>.json per sheet, plus all.json

The build calls `write_all` to publish the same files under `_site/roll20/`, and
every stat block links to its own. Like statblock.py, nothing here invents a
number: what the sheet does not carry is left empty.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from statblock import LOC_ORDER, NO_DM

STATS = ("STR", "CON", "SIZ", "DEX", "INT", "POW", "CHA")
TWO_HANDED = re.compile(r"staff|great|halberd|longspear|pike|maul|pole|glaive|two-hand", re.I)


def _range(r):
    if not r:
        return ""
    a, b = r[0], r[-1]
    return f"{a:02d}" if a == b else f"{a:02d}-{b:02d}"


def _movement(m):
    m = str(m or "").strip()
    hit = re.fullmatch(r"(\d+(?:\.\d+)?)\s*m?", m)
    return f"{float(hit.group(1)):g}" if hit else m


def _features(sheet):
    ab = (sheet.get("extras") or {}).get("abilities") or []
    out = [a for a in ab if "see powers" not in a.lower()]
    for p in sheet.get("powers") or []:
        if isinstance(p, dict) and p.get("name"):
            boosts = p.get("boosts") or []
            out.append(f"{p['name']} ({', '.join(boosts)})" if boosts else p["name"])
    return out


def _spells(sheet):
    sp = sheet.get("spells") or {}
    out = {"folk_spells": [], "theism_spells": [], "sorcery_spells": [], "mysticism_spells": []}
    if isinstance(sp, dict):
        for kind, names in sp.items():
            key = {"arcane": "sorcery_spells", "memorized": "theism_spells", "divine": "theism_spells",
                   "folk": "folk_spells", "mysticism": "mysticism_spells"}.get(kind, "sorcery_spells")
            out[key] += [n if isinstance(n, str) else n.get("name", "") for n in names or []]
    return out


def _weapons(sheet):
    out = []
    for e in sheet.get("equipment") or []:
        if not isinstance(e, dict) or e.get("armor") or not e.get("damage"):
            continue
        ap, hp = e.get("ap"), e.get("hp")
        if (ap is None or hp is None) and "/" in str(e.get("ap_hp") or ""):
            ap, hp = (int(x) if x.strip().isdigit() else x.strip() for x in e["ap_hp"].split("/", 1))
        ranged = e.get("type") == "ranged" or bool(e.get("range"))
        if ranged:
            kind = "ranged"
        elif "shield" in e["name"].lower():
            kind = "shield"
        else:
            kind = "2h-melee" if TWO_HANDED.search(e["name"]) else "1h-melee"
        out.append({"name": e["name"], "damage": str(e["damage"]),
                    "ap": ap if ap is not None else 0, "hp": hp if hp is not None else 0,
                    "size": e.get("size") or e.get("force") or "",
                    "add_damage_modifier": not NO_DM.search(e["name"]),
                    "reach": "" if ranged else e.get("reach") or "",
                    "effects": e.get("effects") or e.get("notes") or "",
                    "range": e.get("range") or "" if ranged else "",
                    "type": kind})
    return out


def _notes(sheet):
    # A player character's description is written for the Games Master and
    # carries the secrets, so the player's own sheet goes without it.
    parts = [] if sheet.get("_kind") == "pcs" else [sheet.get("description") or ""]
    passions = sheet.get("passions") or {}
    if passions:
        parts.append("Passions: " + ", ".join(f"{k} {v}%" for k, v in passions.items()))
    armour = [e["name"] for e in sheet.get("equipment") or [] if isinstance(e, dict) and e.get("armor") and e.get("ap")]
    if armour:
        parts.append("Armour: " + "; ".join(armour))
    return "\n\n".join(p for p in parts if p)


def to_roll20(sheet):
    a = sheet.get("attributes") or {}
    ex = sheet.get("extras") or {}
    c = sheet.get("characteristics") or {}
    hl = {h["name"]: h for h in sheet.get("hit_locations") or []}
    locs = [hl[n] for n in LOC_ORDER if n in hl] + [h for n, h in hl.items() if n not in LOC_ORDER]
    worn = any(isinstance(e, dict) and e.get("armor") for e in sheet.get("equipment") or [])
    weapons = _weapons(sheet)
    styles = [{"weapons": weapons if i == 0 else [], "name": name, "value": value}
              for i, (name, value) in enumerate((sheet.get("combat_styles") or {}).items())]
    init = a.get("initiative_bonus")
    deity = ex.get("deity")
    return {
        "name": sheet["name"],
        "cult_rank": "None",
        "stats": [{k: c[k]} for k in STATS if k in c],
        "skills": [{k: v} for k, v in (sheet.get("skills") or {}).items()],
        **_spells(sheet),
        "hit_locations": [{"name": h["name"].capitalize(), "range": _range(h.get("range")),
                           "hp": h.get("hp", 0), "ap": h.get("ap", 0)} for h in locs],
        "combat_styles": styles,
        "attributes": {
            "action_points": a.get("action_points", ""),
            "damage_modifier": a.get("damage_modifier", ""),
            "magic_points": a.get("magic_points", ""),
            "strike_rank": f"{init}({init}-0)" if isinstance(init, int) else "",
            "movement": _movement(a.get("movement")),
        },
        "notes": _notes(sheet),
        "features": _features(sheet),
        "cults": [deity] if deity else [],
        "spirits": [],
        "natural_armor": not worn and any(h.get("ap") for h in locs),
    }


def write_all(sheets, out):
    """Write <slug>.json (a one-sheet list, as Roll20 imports it) and all.json."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    everything = []
    for slug, sheet in sorted(sheets.items()):
        r = to_roll20(sheet)
        (out / f"{slug}.json").write_text(json.dumps([r], indent=2, ensure_ascii=False) + "\n")
        everything.append(r)
    (out / "all.json").write_text(json.dumps(everything, indent=2, ensure_ascii=False) + "\n")
    return len(everything)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    import build

    ap = argparse.ArgumentParser(description="Export sheets in Roll20's Mythras import format.")
    ap.add_argument("slugs", nargs="*", help="sheet file names without .json (default: all)")
    ap.add_argument("--out", help="write one file per sheet into this folder instead of printing")
    args = ap.parse_args()
    sheets = build.load()["sheets"]
    if args.slugs:
        missing = [s for s in args.slugs if s not in sheets]
        if missing:
            raise SystemExit(f"no sheet: {', '.join(missing)}")
        sheets = {s: sheets[s] for s in args.slugs}
    if args.out:
        print(f"wrote {write_all(sheets, args.out)} sheets -> {args.out}")
    else:
        print(json.dumps([to_roll20(s) for _, s in sorted(sheets.items())], indent=2, ensure_ascii=False))
