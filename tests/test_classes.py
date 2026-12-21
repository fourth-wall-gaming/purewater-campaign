"""Every sheet follows the Classic Fantasy Imperative class rules, out of the box.

A class-built sheet's Rank is what its class skills support, it has every
automatic ability for that Rank, its chosen Ranked Abilities are its class's,
within its Rank and with their prerequisites met, its spells are on its class's
list and within its Rank, and its Action Points are 2 plus the Rank bonus.
Career sheets have no class abilities. Classes are not exclusive (CFI amalgamated
with Mythras Imperative), so a sheet may hold a second class, and combat styles
are free. The rules are in scripts/cfi_classes.py.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cfi_classes  # noqa: E402

SHEETS = sorted((ROOT / "characters").glob("*/*.json"))


@pytest.mark.parametrize("path", SHEETS, ids=lambda p: p.stem)
def test_sheet_follows_the_cfi_class_rules(path):
    assert cfi_classes.problems(json.loads(path.read_text())) == []
