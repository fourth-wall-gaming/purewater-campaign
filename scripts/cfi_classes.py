"""Classic Fantasy Imperative class rules, as the campaign's sheets must follow them.

Class abilities are CFI's (ORC licensed, vendored in the engine at vendor/cfi-srd,
chapter 3), and nothing from the full Classic Fantasy book such as Backstab. The
campaign amalgamates CFI with Mythras Imperative, so classes are not exclusive (a
sheet may hold a second class in `extras.second_class`) and combat styles are free:
a Berserker or a Druid style is a style, not a class.

A sheet built in a class carries, in `extras`:

    class        Fighter | Rogue | Cleric | Magic-User
    rank         0-5, worked out from class skills (`rank_of`), never asserted
    rank_title   the class's title for that rank
    abilities    "Name -- what it does" strings: every automatic ability for the rank,
                 the chosen Ranked Abilities, and any racial or setting traits

A Non-Player Character built as a career has no class and no special abilities
(CFI chapter 1, "A Note on Class Abilities and Rank"). Such sheets keep their
description of what they do in `extras.career`.

`problems(sheet)` lists everything about a sheet that breaks these rules; the
campaign's tests require it to be empty for every sheet.
"""
import re

CLASSES = ("Fighter", "Rogue", "Cleric", "Magic-User")

# Class skills. COMBAT is the class Combat Skill: the sheet's best combat style.
# "Lore", "Language" and "Culture" alone mean any specialisation.
CLASS_SKILLS = {
    "Fighter": ["Athletics", "Boating", "Ride", "Brawn", "COMBAT", "Endurance", "Evade",
                "Unarmed", "Craft", "Engineering", "Gambling", "Intimidation",
                "Lore (Military History)", "Lore (Strategy and Tactics)", "Oratory",
                "Survival", "Navigate"],
    "Rogue": ["Athletics", "COMBAT", "Deceit", "Evade", "Insight", "Perception", "Stealth",
              "Lockpicking", "Mechanisms", "Acrobatics", "Acting", "Commerce", "Disguise",
              "Intimidation", "Seduction", "Sleight", "Streetwise"],
    "Cleric": ["COMBAT", "First Aid", "Influence", "Insight", "Locale", "Sing", "Willpower",
               "Channel", "Devotion", "Bureaucracy", "Courtesy", "Culture", "Healing",
               "Language", "Lore", "Oratory"],
    "Magic-User": ["Evade", "First Aid", "Influence", "Insight", "Locale", "Perception",
                   "Willpower", "Arcane Casting", "Arcane Knowledge", "Culture", "Language",
                   "Lore"],
}
ANY_SPECIALISATION = {"Lore", "Language", "Culture", "Craft"}
NEVER_COUNT = {"Customs", "Native Tongue"}  # the +40 skills never count toward Rank

TITLES = {
    "Fighter": ["Warrior Trainee", "Warrior", "Fighter", "Hero", "Champion", "Lord"],
    "Rogue": ["Scamp", "Scoundrel", "Rogue", "Master Rogue", "Grand Master Rogue", "Legendary Rogue"],
    "Thief": ["Cutpurse", "Burglar", "Thief", "Master Thief", "Grand Master Thief", "Legendary Thief"],
    "Cleric": ["Lay Member", "Initiate", "Cleric", "Priest", "High Priest", "Grand Priest"],
    "Magic-User": ["Apprentice", "Journeyman", "Mage", "Adept Mage", "Arch Mage", "Grand Arch Mage"],
}
# (Rank, number of class skills, level)
ADVANCEMENT = [(1, 5, 40), (2, 5, 70), (3, 4, 90), (4, 3, 110), (5, 2, 130)]
ACTION_POINT_BONUS = [0, 0, 1, 1, 2, 2]


def _skills(sheet):
    out = {}
    for k, v in (sheet.get("skills") or {}).items():
        if isinstance(v, (int, float)):
            out[k.replace("Strategy & Tactics", "Strategy and Tactics").replace("Slight", "Sleight")] = v
    return out


def combat_skill(sheet):
    return max((sheet.get("combat_styles") or {}).values(), default=0)


def class_skill_values(sheet, cls):
    """The values of the sheet's skills that count as class skills for `cls`."""
    sk, vals, used = _skills(sheet), [], set()
    for want in CLASS_SKILLS[cls]:
        if want == "COMBAT":
            vals.append(("Combat Skill", combat_skill(sheet)))
            continue
        for k, v in sk.items():
            base = k.split(" (")[0]
            if k in used or base in NEVER_COUNT:
                continue
            if k == want or ("(" not in want and base == want):
                vals.append((k, v))
                used.add(k)
                if base not in ANY_SPECIALISATION:
                    break
    return vals


def rank_of(sheet, cls):
    """Rank as the class skills support it, rising one Rank at a time."""
    xs = [v for _, v in class_skill_values(sheet, cls)]
    rank = 0
    for r, n, level in ADVANCEMENT:
        if sum(1 for x in xs if x >= level) < n:
            break
        rank = r
    return rank


def title(cls, rank, thief=False):
    return TITLES["Thief" if thief and cls == "Rogue" else cls][rank]


# ------------------------------------------------------------------ abilities

def _need(**req):
    """Prerequisite: each named skill at or above its level. COMBAT is the Combat Skill."""
    def ok(sk, cs, have):
        for k, lvl in req.items():
            key = k.replace("_", " ")
            if key == "COMBAT":
                if cs < lvl:
                    return False
            elif key == "Evade or Acrobatics":
                if max(sk.get("Evade", 0), sk.get("Acrobatics", 0)) < lvl:
                    return False
            elif key.startswith("has "):
                if key[4:] not in have:
                    return False
            elif _best(sk, key) < lvl:
                return False
        return True
    return ok


def _best(sk, name):
    """A skill's value, counting a specialised form ("Arcane Casting (water)") as the skill."""
    return max([v for k, v in sk.items() if k == name or k.split(" (")[0] == name], default=0)


ANY = lambda sk, cs, have: True  # noqa: E731

# Ranked Abilities: name -> (rank, prerequisite, effect). Names are CFI's own.
RANKED = {
    "Fighter": {
        "Forceful Strike": (1, _need(Brawn=50, COMBAT=50), "take one grade harder on the next melee attack to raise Damage Modifier two grades"),
        "Just a Scratch": (1, _need(Endurance=50), "once a day, after an hour's rest, regain Healing Rate in one location (not Major Wounds)"),
        "Mounted Combat": (1, _need(Ride=50), "combat skills not capped by Ride, no penalty to a mounted charge, ignore the first penalty grade on Ride in combat"),
        "Second Wind": (1, _need(Endurance=50), "once a day, after an hour's rest, recover up to 3 extra levels of Fatigue"),
        "Skirmishing": (1, _need(Athletics=50, COMBAT=50), "ranged attack while running (not sprinting), capped by Athletics"),
        "Weapon Precision": (1, ANY, "Damage Modifier from STR+DEX with small weapons, capped by the weapon's die"),
        "Weapon Specialization": (1, _need(COMBAT=50), "a further specialization"),
        "Brute Strength": (2, ANY, "once a day Brawn is one grade easier for one Action, then lose a level of Fatigue"),
        "Sweeping Strike": (2, _need(COMBAT=70, has_Forceful_Strike=1), "one melee attack roll against two targets in reach, once a Round"),
        "Defensive Reflexes": (3, ANY, "unburdened and in light armour or less, re-roll one failed Parry or Evade a combat without Luck"),
        "Greater Sweeping Strike": (3, _need(COMBAT=90, has_Sweeping_Strike=1), "Sweeping Strike against every enemy in reach, once a Round"),
        "Greater Brute Strength": (4, ANY, "Brute Strength twice a day, the first use costing no Fatigue"),
        "Defensive Reflexes II": (5, _need(has_Defensive_Reflexes=1), "Defensive Reflexes twice a combat"),
    },
    "Rogue": {
        "Agile": (1, _need(Evade_or_Acrobatics=60), "unburdened and in light armour or less, +4 Initiative"),
        "Artful Dodger": (1, _need(Evade=50), "unburdened and in light armour or less, Evade a melee attack without going prone; prone against a ranged attack only on a failure"),
        "Great Hearing": (1, _need(Perception=50), "Perception for hearing is one grade easier"),
        "Sharp Eyed": (1, _need(Perception=50), "Perception for sight is one grade easier"),
        "Skirmishing": (1, _need(Athletics=50, COMBAT=50), "ranged attack while running (not sprinting), capped by Athletics"),
        "Swashbuckling": (1, _need(COMBAT=50), "attacks and evades while jumping or swinging are not capped by Athletics"),
        "Unarmored Defense": (1, _need(Evade_or_Acrobatics=50, has_Artful_Dodger=1), "unburdened and unarmoured, Evade is one grade easier"),
        "Vaulting": (1, _need(Acrobatics=50), "pole-vault with Acrobatics"),
        "Weapon Precision": (1, ANY, "Damage Modifier from STR+DEX with small weapons, capped at double the weapon's die"),
        "Defensive Reflexes": (2, ANY, "unburdened and in light armour or less, re-roll one failed Parry or Evade a combat without Luck"),
        "Read Languages": (2, lambda sk, cs, have: "Thieves' Guild Oath" in have, "thieves' guild members with Oath 70%+: read any language a little, INTx2 base"),
        "Defensive Reflexes II": (3, _need(has_Defensive_Reflexes=1), "Defensive Reflexes twice a combat"),
        "Use Arcane Scrolls": (3, lambda sk, cs, have: "Thieves' Guild Oath" in have, "thieves' guild members with Oath 90%+: cast from a mage's scroll at INTx5"),
        "Defensive Reflexes III": (4, _need(has_Defensive_Reflexes_II=1), "Defensive Reflexes three times a combat"),
        "Defensive Reflexes IV": (5, _need(has_Defensive_Reflexes_III=1), "Defensive Reflexes four times a combat"),
    },
    "Cleric": {
        "Powerful Concentration": (1, _need(Devotion=50), "Willpower to keep Concentration on spells is one grade easier"),
        "Greater Turning": (1, _need(Willpower=60), "Turning Power may be re-rolled, the new roll standing"),
        "Holy Smite": (1, _need(Devotion=50, Willpower=50), "+1 grade Damage Modifier against undead, demons and devils, once a day per Rank"),
        "Mental Strength I": (1, _need(Devotion=60), "once a day, Willpower against mind-affecting magic two grades easier; disbelieve illusions one grade easier"),
        "Weapon Precision": (1, ANY, "Damage Modifier from STR+DEX with small weapons, capped by the weapon's die"),
        "Defensive Reflexes I": (2, ANY, "unburdened and in light armour or less, re-roll one failed Parry or Evade a combat without Luck"),
        "Extra Turning": (2, _need(Devotion=80, Willpower=80), "Turn twice as often between rests"),
        "Mental Strength II": (2, _need(Devotion=80, has_Mental_Strength_I=1), "Mental Strength twice a day"),
        "Ranged Touch": (2, _need(Willpower=80), "a chosen Touch spell reaches 30 feet, memorized one Rank higher"),
        "Improved Holy Smite": (3, _need(Devotion=90, Willpower=90, has_Holy_Smite=1), "Holy Smite at +2 grades"),
        "Mental Strength III": (3, _need(Devotion=100, has_Mental_Strength_II=1), "Mental Strength three times a day"),
        "Defensive Reflexes II": (4, _need(has_Defensive_Reflexes_I=1), "Defensive Reflexes twice a combat"),
        "Mental Strength IV": (4, _need(Devotion=120, has_Mental_Strength_III=1), "Mental Strength four times a day"),
        "Greater Holy Smite": (5, _need(Devotion=130, Willpower=130, has_Improved_Holy_Smite=1), "Holy Smite at +4 grades"),
    },
    "Magic-User": {
        "Powerful Concentration": (1, _need(Arcane_Casting=50), "Willpower to keep Concentration on spells is one grade easier"),
        "Mental Strength": (1, _need(Arcane_Casting=60), "once a day, Willpower against mind-affecting magic two grades easier"),
        "Weapon Precision": (1, ANY, "Damage Modifier from STR+DEX with small weapons, capped by the weapon's die"),
        "Mental Strength II": (2, _need(Arcane_Knowledge=80, has_Mental_Strength=1), "Mental Strength twice a day"),
        "Ranged Touch": (2, _need(Willpower=80), "a chosen Touch spell reaches 30 feet, memorized one Rank higher"),
        "Defensive Reflexes": (3, ANY, "unburdened and in light armour or less, re-roll one failed Parry or Evade a combat without Luck"),
        "Mental Strength III": (3, _need(Arcane_Knowledge=100, has_Mental_Strength_II=1), "Mental Strength three times a day"),
        "Mental Strength IV": (4, _need(Arcane_Knowledge=120, has_Mental_Strength_III=1), "Mental Strength four times a day"),
        "Defensive Reflexes II": (5, _need(has_Defensive_Reflexes=1), "Defensive Reflexes twice a combat"),
        "Mental Strength V": (5, _need(Arcane_Knowledge=140, has_Mental_Strength_IV=1), "Mental Strength five times a day"),
    },
}
for _cls in CLASSES:  # open to every class from Rank 2 (Fighter, Rogue, Cleric, Mage)
    RANKED[_cls].setdefault("Characteristic Increase", (2, ANY, "+1 to a Characteristic, within racial maximum"))

SNEAK_ATTACK_DAMAGE = ["", "", "+1d2 melee", "+1d4 melee, +1d2 ranged", "+1d6 melee, +1d4 ranged", "+1d8 melee, +1d6 ranged"]
MASTERY = [(2, "Weapon Master", 70, "Critical chance doubled; Damage Modifier one step better (ranged: within Close Range)"),
           (3, "High Master", 90, "melee: riposte after a successful Parry, weapon a size larger to parry; ranged: Marksman within Close Range"),
           (4, "Grand Master", 110, "melee: a further step of Damage Modifier; ranged: reload a further point faster"),
           (5, "Legendary Master", 130, "melee: weapon two sizes larger to parry; ranged: two or three missiles at once within Close Range")]


def automatic(cls, rank, sheet):
    """Abilities a sheet of this class and Rank has without choosing them."""
    if rank < 1:
        return []
    if cls == "Fighter":
        weapon = (sheet.get("extras") or {}).get("specialization") or "?"
        out = ["Combat Proficiency -- +5% Combat Skill and Unarmed",
               f"Weapon Specialization ({weapon}) -- melee: +5% and a bonus Parry; ranged: fires first, faster aim and reload; shields: +10% and parry a size larger"]
        cs = combat_skill(sheet)
        for r, name, lvl, effect in MASTERY:
            if rank >= r and cs >= lvl:
                out.append(f"{name} ({weapon}) -- {effect}")
        return out
    if cls == "Rogue":
        dmg = SNEAK_ATTACK_DAMAGE[rank]
        return ["Climb Walls -- unburdened and in light armour or less, climbing is one grade easier and ignores the armour penalty to movement",
                "Hide in Shadows -- in shadow, Perception to spot them is one grade harder",
                "Sneak Attack -- from outside the victim's field of vision with a small or medium weapon (or ranged within 30 feet): Choose Location free; to head, chest or abdomen, Bypass Armor and Maximize Damage need no critical"
                + (f"; {dmg} damage" if dmg else ""),
                "Subterfuge -- Lockpicking, Mechanisms and Sleight one grade easier"]
    if cls == "Cleric":
        return ["Spellcaster -- Divine spells of their Rank or below, cast with Channel; armour does not hinder",
                "Starting Spells -- may pray for any cleric spell of their Rank or below when memorizing",
                "Turn Undead -- drive undead away by faith"]
    return ["Spellcaster -- Arcane spells from a spell book, cast with Arcane Casting; hindered by armour",
            "Starting Spells -- Read Magic, two cantrips per tenth of Arcane Knowledge, and at Rank 1 one Rank 1 spell per tenth"]


def ability_line(cls, name):
    base = name.split(" (")[0]
    _, _, effect = RANKED[cls][base]
    return f"{name} -- {effect}"


def ability_names(sheet):
    return [str(a).split(" -- ")[0].strip() for a in (sheet.get("extras") or {}).get("abilities") or []]


# ------------------------------------------------------------------ spells

SPELL_RANKS = {}  # filled from cfi_spell_ranks.json beside this file (CFI chapter 3 spell lists)


def _load_spell_ranks():
    import json
    from pathlib import Path
    SPELL_RANKS.update(json.loads((Path(__file__).with_name("cfi_spell_ranks.json")).read_text()))


def spell_names(sheet):
    sp = sheet.get("spells")
    if not sp:
        return []
    if isinstance(sp, list):
        return [s if isinstance(s, str) else s.get("name") for s in sp]
    out = []
    for k, v in sp.items():
        if isinstance(v, list):
            out += [s if isinstance(s, str) else s.get("name") for s in v]
        else:
            out.append(k)
    return out


# ------------------------------------------------------------------ the check

def classes_of(sheet):
    """[(class, rank field, rank_title field)] for the sheet's class and any second class."""
    ex = sheet.get("extras") or {}
    out = []
    if ex.get("class") is not None:
        out.append((ex["class"], ex.get("rank"), ex.get("rank_title")))
    second = ex.get("second_class")
    if second:
        out.append((second.get("class"), second.get("rank"), second.get("rank_title")))
    return out


BANNED = {"Backstab"}  # full Classic Fantasy, not CFI
CLASS_ONLY = {"Climb Walls", "Hide in Shadows", "Sneak Attack", "Subterfuge", "Combat Proficiency",
              "Weapon Master", "High Master", "Grand Master", "Legendary Master", "Spellcaster",
              "Starting Spells", "Turn Undead"}


def problems(sheet):
    """Every way this sheet breaks the CFI class rules. Empty means consistent.

    Classes are not exclusive: a sheet may hold a second class (`extras.second_class`,
    with its own class, rank and rank_title), and combat styles are free, as in
    Mythras Imperative. Each class's Rank is still what its class skills support.
    """
    if not SPELL_RANKS:
        _load_spell_ranks()
    ex = sheet.get("extras") or {}
    out, spells = [], spell_names(sheet)
    have = ability_names(sheet)
    for n in have:
        if n.split(" (")[0] in BANNED:
            out.append(f"{n} is not a CFI ability")
    held = classes_of(sheet)
    if not held:
        if spells:
            out.append(f"casts {len(spells)} spells but has no class (spells need Rank 1 in a casting class)")
        named = [n for n in have if n.split(" (")[0] in CLASS_ONLY
                 or any(n.split(" (")[0] in RANKED[c] for c in CLASSES)]
        if named:
            out.append(f"class abilities without a class: {named}")
        return out
    ranks, autos = {}, set()
    lines = [str(a) for a in ex.get("abilities") or []]
    for cls, stated, stated_title in held:
        if cls not in CLASSES:
            out.append(f"class {cls!r} is not a CFI class {CLASSES}")
            continue
        rank = ranks[cls] = rank_of(sheet, cls)
        if stated != rank:
            out.append(f"{cls} rank {stated!r} but its class skills support Rank {rank}")
        thief = stated_title in TITLES["Thief"]
        if stated_title != title(cls, rank, thief):
            out.append(f"{cls} rank_title {stated_title!r}, expected {title(cls, rank, thief)!r}")
        if cls == "Fighter" and rank >= 1 and not ex.get("specialization"):
            out.append("a Fighter of Rank 1+ needs extras.specialization (the weapon)")
        for a in automatic(cls, rank, sheet):
            autos.add(a.split(" -- ")[0])
            if a not in lines:
                out.append(f"missing automatic ability: {a.split(' -- ')[0]}")
    sk, cs = _skills(sheet), combat_skill(sheet)
    passions = set((sheet.get("passions") or {}).keys())
    owned = set(have) | {p for p in passions if p.startswith("Thieves' Guild Oath")}
    for n in have:
        base = n.split(" (")[0]
        if n in autos or base in BANNED:
            continue
        options = [(c, RANKED[c][base]) for c in ranks if base in RANKED[c]]
        if options:
            if not any(r <= ranks[c] and ok(sk, cs, owned) for c, (r, ok, _) in options):
                out.append(f"{n}: above the sheet's Rank or prerequisites not met")
        elif base in CLASS_ONLY or any(base in RANKED[c] for c in CLASSES):
            out.append(f"{n} is not an ability of {'/'.join(ranks)} at its Rank in CFI")
    if spells:
        casters = [c for c in ranks if c in ("Cleric", "Magic-User")]
        if not casters:
            out.append(f"{'/'.join(ranks)} cannot cast spells")
        for s in spells:
            fits = [SPELL_RANKS[c][s] for c in casters if s in SPELL_RANKS[c]]
            if casters and not fits:
                out.append(f"spell {s!r} is not on the CFI {'/'.join(casters)} list")
            elif fits and not any(SPELL_RANKS[c].get(s, 99) <= ranks[c] for c in casters):
                out.append(f"spell {s!r} is Rank {min(fits)}; caster Rank is lower")
    top = max(ranks.values(), default=0)
    ap = (sheet.get("attributes") or {}).get("action_points")
    if ap != 2 + ACTION_POINT_BONUS[top]:
        out.append(f"action_points {ap}, expected {2 + ACTION_POINT_BONUS[top]} at Rank {top}")
    return out
