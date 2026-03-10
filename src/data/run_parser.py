"""
Parse Slay the Spire local run history files.

Run files are JSON, stored by the game after each run.
Locations (Windows/Steam):
  - <Steam>/steamapps/common/SlayTheSpire/runs/<CHARACTER>/
  - <UserProfile>/AppData/Local/Slay the Spire/runs/<CHARACTER>/
  - Steam userdata/<id>/646570/remote/ (cloud saves)
"""

import os
import json
import glob
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CardChoice:
    floor: int
    picked: str          # Card name or "SKIP"
    not_picked: list[str]  # Cards offered but not picked


@dataclass
class CampfireChoice:
    floor: int
    action: str          # "SMITH" (upgrade), "REST", "DIG", "TOKE", "RECALL"
    data: str = ""       # Card upgraded (for SMITH)


@dataclass
class DamageTaken:
    floor: int
    enemies: str         # Enemy name(s)
    damage: int
    turns: int


@dataclass
class RunData:
    """Parsed data from a single STS run."""
    # Meta
    file_path: str = ""
    character: str = ""
    ascension: int = 0
    victory: bool = False
    floor_reached: int = 0
    score: int = 0
    seed: str = ""
    timestamp: str = ""

    # Deck & Items
    master_deck: list[str] = field(default_factory=list)
    relics: list[str] = field(default_factory=list)
    gold: int = 0

    # Choices
    card_choices: list[CardChoice] = field(default_factory=list)
    campfire_choices: list[CampfireChoice] = field(default_factory=list)
    damage_taken: list[DamageTaken] = field(default_factory=list)

    # Path
    path_taken: list[str] = field(default_factory=list)  # M/?/E/R/$/T/B
    path_per_floor: list[str] = field(default_factory=list)

    # HP tracking
    current_hp_per_floor: list[int] = field(default_factory=list)
    max_hp_per_floor: list[int] = field(default_factory=list)

    # Purchases & removals
    items_purchased: list[str] = field(default_factory=list)
    items_purged: list[str] = field(default_factory=list)  # Cards removed

    # Boss relics
    boss_relics: list[str] = field(default_factory=list)

    # Neow bonus
    neow_bonus: str = ""


def find_run_directories() -> list[str]:
    """Find STS run data directories on the system."""
    candidates = []

    # Common Steam install paths
    steam_paths = [
        "C:/Program Files (x86)/Steam",
        "C:/Program Files/Steam",
        "D:/Steam",
        "D:/Games/Steam",
        "E:/Steam",
        "D:/SteamLibrary",
    ]

    for steam in steam_paths:
        # Direct game directory
        runs_dir = os.path.join(steam, "steamapps/common/SlayTheSpire/runs")
        if os.path.isdir(runs_dir):
            candidates.append(runs_dir)

        # Steam userdata (cloud saves)
        userdata = os.path.join(steam, "userdata")
        if os.path.isdir(userdata):
            for uid in os.listdir(userdata):
                remote = os.path.join(userdata, uid, "646570/remote/runs")
                if os.path.isdir(remote):
                    candidates.append(remote)

    # AppData local
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        sts_local = os.path.join(local, "Slay the Spire/runs")
        if os.path.isdir(sts_local):
            candidates.append(sts_local)

    # Also check user home for common patterns
    home = os.path.expanduser("~")
    sts_home = os.path.join(home, ".local/share/SlayTheSpire/runs")
    if os.path.isdir(sts_home):
        candidates.append(sts_home)

    return candidates


def find_run_files(run_dir: str = None, character: str = None) -> list[str]:
    """Find all .run files in the given directory or auto-detected directories."""
    dirs = [run_dir] if run_dir else find_run_directories()
    files = []

    for d in dirs:
        if character:
            pattern = os.path.join(d, character.upper(), "*.run")
            files.extend(glob.glob(pattern))
        else:
            for char in ["IRONCLAD", "THE_SILENT", "DEFECT", "WATCHER"]:
                pattern = os.path.join(d, char, "*.run")
                files.extend(glob.glob(pattern))
            # Also check direct directory (no character subfolder)
            files.extend(glob.glob(os.path.join(d, "*.run")))

    return sorted(files)


def parse_run_file(file_path: str) -> Optional[RunData]:
    """Parse a single .run file into RunData."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError, UnicodeDecodeError):
        return None

    run = RunData(file_path=file_path)

    # Meta
    run.character = data.get("character_chosen", "")
    run.ascension = data.get("ascension_level", 0)
    run.victory = data.get("victory", False)
    run.floor_reached = data.get("floor_reached", 0)
    run.score = data.get("score", 0)
    run.seed = str(data.get("seed_played", ""))
    run.timestamp = data.get("local_time", "")

    # Deck & Items
    run.master_deck = data.get("master_deck", [])
    run.relics = data.get("relics", [])
    run.gold = data.get("gold", 0)

    # Card choices
    for cc in data.get("card_choices", []):
        run.card_choices.append(CardChoice(
            floor=cc.get("floor", 0),
            picked=cc.get("picked", "SKIP"),
            not_picked=cc.get("not_picked", []),
        ))

    # Campfire choices
    for cf in data.get("campfire_choices", []):
        run.campfire_choices.append(CampfireChoice(
            floor=cf.get("floor", 0),
            action=cf.get("key", ""),
            data=cf.get("data", ""),
        ))

    # Damage taken
    for dt in data.get("damage_taken", []):
        run.damage_taken.append(DamageTaken(
            floor=dt.get("floor", 0),
            enemies=dt.get("enemies", ""),
            damage=dt.get("damage", 0),
            turns=dt.get("turns", 0),
        ))

    # Path
    run.path_taken = data.get("path_taken", [])
    run.path_per_floor = data.get("path_per_floor", [])
    run.current_hp_per_floor = data.get("current_hp_per_floor", [])
    run.max_hp_per_floor = data.get("max_hp_per_floor", [])

    # Purchases & removals
    run.items_purchased = data.get("items_purchased", [])
    run.items_purged = data.get("items_purged", [])
    run.boss_relics = [
        r.get("picked", "") if isinstance(r, dict) else str(r)
        for r in data.get("boss_relics", [])
    ]
    run.neow_bonus = data.get("neow_bonus", "")

    return run


def load_runs(run_dir: str = None, character: str = None,
              min_ascension: int = 0) -> list[RunData]:
    """Load and parse all run files matching criteria."""
    files = find_run_files(run_dir, character)
    runs = []

    for f in files:
        run = parse_run_file(f)
        if run and run.ascension >= min_ascension:
            runs.append(run)

    return runs
