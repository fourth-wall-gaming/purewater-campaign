"""One pass that brings every sheet into line with the CFI class rules.

    python3 scripts/apply_cfi_classes.py [--write]

Without --write it prints what it would change. The rules themselves are in
cfi_classes.py; this file holds only the decisions made for particular people:
which class, which weapon, which Ranked Abilities, and the few skills raised so a
sheet's spells or standing are within its Rank.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import cfi_classes as C  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# Sheets that are careers, not classes: no class, no abilities (CFI chapter 1).
CAREERS = ["asphodel", "constantine", "emmeralda", "harbormaster-velen-deepkeel", "ila",
           "marda-blackwater", "mariarta", "marisette", "prince-emeric", "ravella", "thorne"]

# slug: (class, thieves' guild title?, specialization, [chosen Ranked Abilities])
PLAN = {
    # Fighters
    "thuban-eta": ("Fighter", False, "Spear", ["Forceful Strike", "Sweeping Strike", "Greater Sweeping Strike", "Greater Brute Strength"]),
    "temerach-nebulo": ("Fighter", False, "Longbow", ["Skirmishing", "Weapon Specialization (Longsword)", "Defensive Reflexes"]),
    "tat-atarer": ("Fighter", False, "Longsword", ["Forceful Strike", "Sweeping Strike"]),
    "cailan": ("Fighter", False, "Spear", ["Skirmishing", "Weapon Specialization (Shortbow)"]),
    "halla": ("Fighter", False, "Battleaxe", ["Forceful Strike", "Sweeping Strike"]),
    "hrill-helmdance": ("Fighter", False, "Longsword", ["Mounted Combat", "Weapon Specialization (Shields)"]),
    "murgeroch": ("Fighter", False, "Longsword", ["Mounted Combat"]),
    "magda": ("Fighter", False, "Quarterstaff", ["Forceful Strike", "Brute Strength"]),
    # Rogues
    "crowbill": ("Rogue", True, None, ["Sharp Eyed", "Defensive Reflexes"]),
    "blau": ("Rogue", False, None, ["Weapon Precision", "Defensive Reflexes"]),
    "kag": ("Rogue", True, None, ["Great Hearing", "Defensive Reflexes"]),
    "nus": ("Rogue", True, None, ["Artful Dodger"]),
    "sinnit": ("Rogue", True, None, ["Sharp Eyed"]),
    "randall": ("Rogue", True, None, ["Artful Dodger"]),
    # Clerics
    "high-priestess-nerissa": ("Cleric", False, None, ["Mental Strength I", "Mental Strength II", "Mental Strength III", "Extra Turning"]),
    "lilura-deepcurrent": ("Cleric", False, None, ["Powerful Concentration", "Extra Turning"]),
    "sister-warden-maelis-corr": ("Cleric", False, None, ["Greater Turning", "Defensive Reflexes I"]),
    "gardwen": ("Cleric", False, None, ["Mental Strength I"]),
    # Magic-Users
    "hanzo-di-teufel": ("Magic-User", False, None, ["Mental Strength", "Mental Strength II", "Characteristic Increase (CHA)"]),
    "hesper": ("Magic-User", False, None, ["Powerful Concentration", "Ranged Touch (Hold Person)", "Defensive Reflexes"]),
    "severin-kade": ("Magic-User", False, None, ["Powerful Concentration", "Mental Strength", "Defensive Reflexes"]),
    "santo-di-teufel": ("Magic-User", False, None, ["Powerful Concentration"]),
    "guildmaster-torval-bluehand": ("Magic-User", False, None, ["Powerful Concentration"]),
    "nimras": ("Magic-User", False, None, ["Mental Strength", "Powerful Concentration"]),
    "oren-vey": ("Magic-User", False, None, ["Powerful Concentration", "Mental Strength", "Mental Strength II", "Defensive Reflexes"]),
    "rennic-vaur": ("Magic-User", False, None, ["Powerful Concentration", "Mental Strength", "Defensive Reflexes"]),
    "sivren-kest": ("Magic-User", False, None, ["Powerful Concentration", "Mental Strength"]),
    "caldris": ("Magic-User", False, None, ["Powerful Concentration"]),
    "lady-ilyra-voss": ("Magic-User", False, None, ["Powerful Concentration", "Mental Strength"]),
    "mistress-ysabet-rill": ("Magic-User", False, None, ["Powerful Concentration"]),
    "ivo-calder": ("Magic-User", False, None, ["Weapon Precision"]),
    "conall-bjornlasch": ("Magic-User", False, "Rapier", ["Powerful Concentration", "Weapon Precision"]),
}

# Second classes: classes are not exclusive (CFI amalgamated with Mythras Imperative).
SECOND = {"conall-bjornlasch": "Fighter"}

# Characteristics set by a Characteristic Increase taken above.
CHARACTERISTICS = {"hanzo-di-teufel": {"CHA": 17}}

# Spells added where the sheet's notes named them and the Rank now allows them.
ADD_SPELLS = {"hanzo-di-teufel": ["Lightning Bolt", "Wall of Fire/Circle of Fire", "Charm Monster"]}

# Skills raised so the class skills reach the Rank the sheet's spells or standing need.
RAISES = {
    # the Baron: Rank 3 Mage at least
    "hanzo-di-teufel": {"Arcane Casting": 90, "Insight": 90},
    # a knight-companion of the dragon wars: Rank 4 Champion
    "thuban-eta": {"Unarmed": 110, "Lore (Strategy & Tactics)": 110, "Ride": 90},
    # Fire Shield is a Rank 3 spell
    "severin-kade": {"Arcane Casting": 90, "Arcane Knowledge": 90, "Willpower": 90, "Lore (Draconic)": 90, "Insight": 70},
    # Fear and Wizard Sight are Rank 3
    "hesper": {"Insight": 90},
    # Heal is Rank 4; the Order's head
    "high-priestess-nerissa": {"Channel": 110, "Devotion": 110, "Lore (Theology, Lake Lady)": 110, "Willpower": 90},
    # Augury, Detect Lie and Locate Object are Rank 2
    "sister-warden-maelis-corr": {"Influence": 70, "Willpower": 70, "Insight": 70},
    # Dispel Magic, Locate Object and Mirror Image are Rank 2
    "sivren-kest": {"Perception": 70, "Insight": 70},
}

# Spells off the CFI list for the caster's class, or misspelled.
SPELL_FIXES = {
    "hesper": {"Command": None, "Witchsight": None},
    "high-priestess-nerissa": {"Dry": None},
    "conall-bjornlasch": {"Witchsight": None, "Invisibility, 10 ft. Radius": "Invisibility, 10 ft. radius"},
}

# Combat styles are free (Mythras Imperative); renamed only where asked.
STYLE_RENAMES = {
    "conall-bjornlasch": "Investigator (rapier, buckler, short bow)",
}

# Abilities that are not CFI class abilities, or not this class's.
DROP = {"Backstab", "Read Languages", "Agile Defender", "Artful Dodger (CFI)", "Combat Proficiency",
        "Weapon Specialization", "Weapon Master", "Climb Walls", "Hide in Shadows", "Sneak Attack",
        "Subterfuge", "Artful Dodger", "Great Hearing", "GREAT HEARING", "Spellcaster",
        "Starting Spells", "Turn Undead"}


def fix_spells(sheet, fixes):
    sp = sheet.get("spells")

    def fix_list(xs):
        out = []
        for s in xs:
            n = s if isinstance(s, str) else s.get("name")
            if n in fixes:
                if fixes[n] is None:
                    continue
                s = fixes[n] if isinstance(s, str) else {**s, "name": fixes[n]}
            out.append(s)
        return out
    if isinstance(sp, list):
        sheet["spells"] = fix_list(sp)
    elif isinstance(sp, dict):
        for k in list(sp):
            if isinstance(sp[k], list):
                sp[k] = fix_list(sp[k])
            elif k in fixes:
                v = sp.pop(k)
                if fixes[k]:
                    sp[fixes[k]] = v


def apply(slug, sheet):
    ex = sheet.setdefault("extras", {})
    if slug in CAREERS:
        if "class" in ex:
            ex["career"] = ex.pop("class")
        return
    if slug not in PLAN:
        return
    cls, thief, weapon, chosen = PLAN[slug]
    old = ex.get("class")
    if old and old != cls:
        ex.setdefault("class_note", old)
    ex["class"] = cls
    for k, v in RAISES.get(slug, {}).items():
        sheet["skills"][k] = max(sheet["skills"].get(k, 0), v)
    fix_spells(sheet, SPELL_FIXES.get(slug, {}))
    if slug in STYLE_RENAMES:
        (old_name, val), = sheet["combat_styles"].items()
        sheet["combat_styles"] = {STYLE_RENAMES[slug]: val}
    if weapon:
        ex["specialization"] = weapon
    sheet["characteristics"].update(CHARACTERISTICS.get(slug, {}))
    for s in ADD_SPELLS.get(slug, []):
        if s not in C.spell_names(sheet):
            sheet["spells"].setdefault("arcane", []).append(s)
    rank = C.rank_of(sheet, cls)
    ex["rank"] = rank
    ex["rank_title"] = C.title(cls, rank, thief)
    ex.pop("title", None) if ex.get("title") in C.TITLES["Thief"] + C.TITLES["Rogue"] else None
    if cls in ("Cleric", "Magic-User") and "magic_rank" in ex:
        ex["magic_rank"] = rank
    def is_class_ability(a):
        base = str(a).split(" -- ")[0].split(" (")[0].strip()
        return (base in DROP or base in C.CLASS_ONLY or base.upper() == "GREAT HEARING"
                or any(base in C.RANKED[c] for c in C.CLASSES))
    traits = [a for a in ex.get("abilities") or [] if not is_class_ability(a)]
    autos, top = C.automatic(cls, rank, sheet), rank
    if slug in SECOND:
        other = SECOND[slug]
        r2 = C.rank_of(sheet, other)
        ex["second_class"] = {"class": other, "rank": r2, "rank_title": C.title(other, r2)}
        autos += C.automatic(other, r2, sheet)
        top = max(top, r2)
    owner = lambda n: cls if n.split(" (")[0] in C.RANKED[cls] else SECOND[slug]  # noqa: E731
    ex["abilities"] = autos + [C.ability_line(owner(n), n) for n in chosen] + traits
    sheet["attributes"]["action_points"] = 2 + C.ACTION_POINT_BONUS[top]


def main(write):
    for f in sorted((ROOT / "characters").glob("*/*.json")):
        sheet = json.loads(f.read_text())
        before = json.dumps(sheet, sort_keys=True)
        apply(f.stem, sheet)
        p = C.problems(sheet)
        if p:
            print(f"{f.stem}: {'; '.join(p)}")
        if write and json.dumps(sheet, sort_keys=True) != before:
            f.write_text(json.dumps(sheet, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main("--write" in sys.argv)
