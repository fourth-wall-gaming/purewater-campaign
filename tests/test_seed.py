"""The seed must stay a seed, and the docs must stop contradicting each other.

Every assertion here is a bug that actually happened in this repository.
"""
import glob
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SEED_ID = "myth-campaign-purewater-s1"


def _yaml_field(text, key):
    m = re.search(rf'^{key}:\s*"?([^"\n]+)"?\s*$', text, re.M)
    return m.group(1).strip() if m else None


@pytest.fixture(scope="module")
def manifest():
    return (ROOT / "campaign.yaml").read_text()


def test_the_seed_has_not_been_played(manifest):
    """The root was once a half-played export whose opening scene named a
    specific PC, which meant a fresh install started mid-story."""
    assert _yaml_field(manifest, "id") == SEED_ID
    assert _yaml_field(manifest, "session_number") == "0"
    assert _yaml_field(manifest, "time_index") == "52", "seed must sit at d-3/dawn"

    events = json.loads((ROOT / "journal" / "events.json").read_text())
    assert len(events) == 1, f"a seed carries one seed note, not {len(events)}"
    assert events[0]["type"] == "gm-note"

    beats = glob.glob(str(ROOT / "beats" / "*.md"))
    assert beats, "no beats found"
    for b in beats:
        assert 'status: "pending"' in Path(b).read_text(), f"{Path(b).name} is not pending"


def test_the_opening_scene_names_no_character(manifest):
    """It used to read 'Conall Bjornlasch is riding in beside his patron...'."""
    scene = _yaml_field(manifest, "current_scene") or ""
    for name in ("Conall", "Gardwen", "Magda", "Randall", "Kag"):
        assert name not in scene, f"the seed's opening scene names {name}"
    assert "/purewater:start" in scene, "the scene should stop the GM and point at the command"


def test_kag_is_an_npc_and_not_a_pc():
    """She was the player character for run 4 and is canon now. She ships as an
    NPC so a new party can meet her; if she reappears as a PC the seed is dirty."""
    assert (ROOT / "characters" / "npcs" / "kag.json").exists()
    assert not (ROOT / "characters" / "pcs" / "kag.json").exists()
    kag = json.loads((ROOT / "characters" / "npcs" / "kag.json").read_text())
    assert kag["type"] == "npc"
    assert "Killing is the last resort" not in kag.get("passions", {}), \
        "that passion is earned in play, not shipped"


def test_only_one_campaign_id_is_ever_offered():
    """Three documents once claimed three different live campaign ids, and the
    one CLAUDE.md called 'the live game' was a whole run out of date."""
    shipped = ["campaign.yaml", "README.md", "skills/purewater/SKILL.md",
               "skills/purewater-start/SKILL.md", "scripts/session-start.sh"]
    for rel in shipped:
        f = ROOT / rel
        # No skip-if-missing. A renamed file used to drop out of this check
        # silently, which is how a document naming a dead campaign id would
        # survive the very test written to catch it.
        assert f.exists(), f"{rel} is in the shipped list but not on disk"
        found = set(re.findall(r"myth-campaign-[a-z0-9-]+", f.read_text()))
        assert found <= {SEED_ID}, f"{rel} names other campaign ids: {found - {SEED_ID}}"


def test_the_plugin_declares_the_engine_as_a_dependency():
    p = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    assert p["name"] == "purewater"
    assert "mythras-gm" in p.get("dependencies", []), \
        "the campaign cannot run without the engine; say so in the manifest"
    assert (ROOT / "hooks" / "hooks.json").exists()
    assert (ROOT / "scripts" / "engine.sh").exists(), \
        "a plugin cannot resolve a sibling's root, so the resolver is required"


def test_the_start_command_guards_against_resetting_a_live_game():
    """The worst thing this plugin could ship: a returning player types
    /purewater:start and loses their campaign."""
    cmd = (ROOT / "skills" / "purewater-start" / "SKILL.md").read_text()
    assert "session number above 0" in cmd
    assert "/mythras-gm:play" in cmd, "an in-progress game must be handed to play"
    assert "do not re-seed" in cmd.lower() or "do not import" in cmd.lower()


def test_the_new_player_path_briefs_before_it_asks():
    """Knowing that Passions matter changes what a player writes down, so the
    Mythras briefing has to come before character creation."""
    cmd = (ROOT / "skills" / "purewater-start" / "SKILL.md").read_text()
    assert "NEW-TO-MYTHRAS.md" in cmd
    i_brief = cmd.index("NEW-TO-MYTHRAS.md")
    i_choose = cmd.index("choosing-a-character.md")
    assert i_brief < i_choose, "brief the player before offering the characters"
    assert "welcome-to-purewater.md" in cmd, "the setting briefing is missing"
    assert "rolling-your-own.md" in cmd, "the roll-your-own path is missing"
    assert "entry-points" in cmd, "the chosen character's backstory is never delivered"


def test_the_player_briefing_keeps_its_secrets():
    """A player-visible file once gave away the twins, the parentage and the
    carving in four bullet points."""
    for f in (ROOT / "lore" / "player-briefing").glob("*.md"):
        text = f.read_text()
        assert 'visibility: "player"' in text, f"{f.name} should be player-visible"
        low = text.lower()
        for spoiler in ("twin", "possess", "baron's son", "soul-knife"):
            assert spoiler not in low, f"{f.name} leaks: {spoiler}"

    companions = ROOT / "lore" / "character-creation" / "the-four-companions.md"
    assert 'visibility: "gm"' in companions.read_text(), \
        "the-four-companions gives away most of two acts and must be GM-only"


def test_the_readme_counts_match_the_disk():
    """The contents table drifted by up to 22 beats."""
    readme = (ROOT / "README.md").read_text()
    for label, pattern in (("Locations", "locations/*.md"),
                           ("Factions", "factions/*.md"),
                           ("Agendas", "agendas/*.md"),
                           ("Beats", "beats/*.md"),
                           ("Facts", "facts/*.md"),
                           ("Adventure templates", "adventures/*.md")):
        actual = len(glob.glob(str(ROOT / pattern)))
        m = re.search(rf"\|\s*{label}\s*\|\s*(\d+)", readme)
        assert m, f"README has no {label} row"
        assert int(m.group(1)) == actual, f"README says {label} {m.group(1)}, disk says {actual}"


def test_no_documented_directory_is_missing():
    """README documented an `encounters/` directory that does not exist."""
    readme = (ROOT / "README.md").read_text()
    for d in re.findall(r"\|\s*`([a-z-]+)/`\s*\|", readme):
        assert (ROOT / d).is_dir(), f"README documents {d}/ which does not exist"


# --- the release tree carries no playthrough records --------------------
#
# These three directories shipped inside the installable plugin: ~25MB of raw
# transcripts, novelisations with every ending, and four campaigns' end states.
# The only thing keeping an installed GM out of them was a "do not read" table
# in skills/purewater/SKILL.md, which is a prose lock on the answer. They live
# on the `playthroughs` branch now, and these tests are what stops them coming
# back onto a release.

SPOILER_DIRS = ("session-logs", "novels", "archive")


def _tracked():
    import subprocess
    return subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.splitlines()


@pytest.mark.parametrize("d", SPOILER_DIRS)
def test_playthrough_records_are_not_in_the_release_tree(d):
    """Tracked, not on-disk: a contributor's leftover build artefacts are
    nobody's business, but a tracked file is one an install receives."""
    found = [f for f in _tracked() if f.startswith(d + "/")]
    assert not found, (
        f"{len(found)} file(s) under {d}/ are tracked on this branch, starting "
        f"with {found[0]}. They belong on `playthroughs`: a release must not "
        f"ship the record of four finished games to the player.")


@pytest.mark.parametrize("d", SPOILER_DIRS)
def test_gitignore_keeps_them_out(d):
    """Removing them once is not enough -- export-campaign writes to archive/."""
    ignored = (ROOT / ".gitignore").read_text()
    assert re.search(rf"^{re.escape(d)}/\s*$", ignored, re.M), \
        f"{d}/ is not in .gitignore; an export could put it back into a release"


def test_the_skill_still_names_the_spoilers_it_does_ship():
    """Dropping the three directories must not quietly drop the whole warning:
    the GM-side files that DO ship are still spoilers."""
    skill = (ROOT / "skills" / "purewater" / "SKILL.md").read_text()
    for path in ("lore/gm-secret/", "setting/adventure.md",
                 "lore/character-creation/the-four-companions.md"):
        assert path in skill, f"SKILL.md no longer warns about {path}"
    assert "playthroughs" in skill, \
        "SKILL.md should say where the removed records went"


def test_docs_do_not_point_at_directories_the_release_lacks():
    """CLAUDE.md and README referenced archive/ paths as if they were here.

    Checked per paragraph, not per line: the sentence that explains where these
    went is naturally longer than one line, and a per-line rule would only
    teach us to write worse prose.
    """
    for name in ("README.md", "CLAUDE.md"):
        text = (ROOT / name).read_text()
        for para in re.split(r"\n\s*\n", text):
            if not any(f"`{d}/" in para for d in SPOILER_DIRS):
                continue
            assert "playthroughs" in para, (
                f"{name} mentions a playthrough directory without saying it "
                f"lives on the playthroughs branch:\n{para.strip()[:300]}")


# --- the campaign's starting rank ----------------------------------------

PCS = sorted(glob.glob(str(ROOT / "characters" / "pcs" / "*.json")))
CAMPAIGN_RANK = 2


def test_there_are_pre_generated_characters():
    """Every test below iterates them."""
    assert len(PCS) >= 4, f"found {len(PCS)} pre-gens"


@pytest.mark.parametrize("path", PCS, ids=lambda p: Path(p).stem)
def test_every_pre_gen_is_the_campaign_rank(path):
    """Purewater starts at CFI Rank 2, and it was recorded four different ways.

    Conall and Gardwen carried `magic_rank: 2` plus prose ("Rank 2 Mage",
    "CFI cleric, Rank 2"). Randall carried only a hedge in prose -- "roughly
    Rogue Rank 2 (Thief); confirm against the Rogue class-skill list if exact
    rank matters". Magda, a Fighter, carried nothing at all, because a Fighter
    has no magic rank and that was the only field anyone had been filling in.

    So the campaign's starting rank was unstated and unqueryable: a GM rolling
    a new character at the table had nothing to match, and the obvious default
    is Rank 1. `extras.rank` is the class rank for every PC, caster or not.
    `magic_rank` stays what it is -- spell access for the two casters.
    """
    ex = json.load(open(path)).get("extras") or {}
    assert ex.get("rank") == CAMPAIGN_RANK, (
        f"{Path(path).stem} has extras.rank={ex.get('rank')!r}; every PC in "
        f"this campaign is Rank {CAMPAIGN_RANK}")


@pytest.mark.parametrize("path", PCS, ids=lambda p: Path(p).stem)
def test_a_caster_s_magic_rank_agrees_with_its_class_rank(path):
    """Two fields that must not drift. A Rank 2 cleric with magic_rank 1 would
    have access to a spell list its own sheet says it cannot reach."""
    ex = json.load(open(path)).get("extras") or {}
    if ex.get("magic_rank") is None:
        pytest.skip(f"{Path(path).stem} is not a caster")
    assert ex["magic_rank"] == ex.get("rank"), (
        f"{Path(path).stem}: magic_rank={ex['magic_rank']} but rank={ex.get('rank')}")


def test_the_campaign_states_its_rank_where_a_gm_will_look():
    """A convention nobody can find is not a convention. It belongs in the
    campaign skill's conventions list AND in the ritual that builds a
    character, because that is the moment it is needed."""
    conv = (ROOT / "skills" / "purewater" / "SKILL.md").read_text().lower()
    start = (ROOT / "skills" / "purewater-start" / "SKILL.md").read_text().lower()
    for name, text in (("the campaign skill", conv), ("purewater-start", start)):
        assert "rank 2" in text, f"{name} never states the campaign's starting rank"
