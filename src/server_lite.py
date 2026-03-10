#!/usr/bin/env python3
"""
STS Copilot Lite — Token-optimized MCP server for Slay the Spire.

3 tools instead of 18, compact state format, batch actions, on-demand strategy.
Reduces token consumption ~60-70% compared to full server.

Usage: set .mcp.json args to ["src/server_lite.py"]
"""

import os
import sys
import json
import logging
from typing import Optional

logging.basicConfig(level=logging.INFO, format="[sts-lite] %(message)s", stream=sys.stderr)
log = logging.getLogger("sts-lite")

# Import backends and knowledge
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server import (
    MCPTheSpireBackend, CommBridgeBackend, SpireBackend,
    create_backend, SPIRE_BACKEND,
)
from knowledge import (
    get_enemy_warning, get_enemy_tactic, get_card_tier,
    get_card_tiers_for_character, get_event_guide,
    get_archetype_info, get_relic_info, query as kb_query,
    ENEMY_WARNINGS,
)
from mcp.server.fastmcp import FastMCP

backend = create_backend()

mcp = FastMCP(
    "sts-lite",
    instructions="STS expert. state()→read, act()→play, info()→strategy. Batch turns. Be concise.",
)


# ═══════════════════════════════════════════════════════════════════════════
# Tool 1: state — compact game state
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def state(view: str = "auto") -> str:
    """Compact game state. view: auto|combat|full|screen|deck|map"""
    if isinstance(backend, CommBridgeBackend):
        raw = _get_comm_raw_state()
        if not raw:
            return "[NO STATE] Game not connected or no state available."
        return _format_compact(raw, view)
    else:
        # MCPTheSpire: get text and compress
        sections = ""
        if view == "combat":
            sections = "combat,player,potions"
        elif view == "deck":
            sections = "deck,relics"
        elif view == "map":
            sections = "map"
        args = {"sections": sections} if sections else {}
        text = await backend.call_tool("get_game_state", args)
        return _compress_text(text)


# ═══════════════════════════════════════════════════════════════════════════
# Tool 2: act — execute game actions (batch supported)
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def act(cmd: str, show: bool = True) -> str:
    """Execute action(s). Semicolons batch multiple. show=True appends compact state.

    play <name> [target] | end | choose <idx|name> | skip | proceed
    potion use <slot> [target] | potion discard <slot>
    start <class> [asc] [seed] | abandon | continue

    Examples:
      "play Bash 0; play Strike 0; end"
      "choose 2"
      "skip"
      "start IRONCLAD 0"
    """
    results = []
    for c in cmd.split(";"):
        c = c.strip()
        if not c:
            continue
        tool_name, tool_args = _parse_cmd(c)
        if tool_name:
            r = await backend.call_tool(tool_name, tool_args)
            results.append(f"{c} -> {_brief(r)}")
        else:
            results.append(f"{c} -> unknown command")

    out = "\n".join(results)

    if show:
        # Append compact state after actions
        if isinstance(backend, CommBridgeBackend):
            raw = _get_comm_raw_state()
            if raw:
                out += "\n---\n" + _format_compact(raw, "auto")
        else:
            s = await backend.call_tool("get_screen_state")
            out += "\n---\n" + _compress_text(s)

    return out


# ═══════════════════════════════════════════════════════════════════════════
# Tool 3: info — on-demand strategy knowledge
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def info(topic: str) -> str:
    """On-demand strategy/card/enemy knowledge. Saves tokens vs always-loaded context.

    enemy <name> — fight tactics + warnings
    card <name> — card tier and advice
    cards <character> — full tier list for character
    event <name> — event decision guide
    arch <character> [name] — deck archetypes
    relic <name> — key relic info
    boss act1|act2|act3|act4
    char ironclad|silent|defect|watcher
    strategy combat|cards|map|rest|potions|mistakes
    data [character] — data-driven insights from local run analysis
    """
    topic_lower = topic.strip().lower()

    # Try comprehensive knowledge base first
    kb_result = kb_query(topic)
    if "not found" not in kb_result.lower() and "unknown" not in kb_result.lower():
        return kb_result

    # Fallback: card lookup via MCPTheSpire backend
    if topic_lower.startswith("card ") and isinstance(backend, MCPTheSpireBackend):
        card_name = topic[5:].strip()
        return await backend.call_tool("get_card_info", {"card_name": card_name})

    # Fallback: static strategy knowledge
    if topic_lower in _KB:
        return _KB[topic_lower]
    for key, val in _KB.items():
        if topic_lower in key or key.startswith(topic_lower):
            return f"[{key}]\n{val}"

    # Data-driven insights from local run analysis
    if topic_lower.startswith("data"):
        return _load_data_insights(topic_lower)

    return (
        f"Topic not found: '{topic}'.\n"
        "Try: enemy/card/cards/event/arch/relic <name>, "
        "boss act1-4, char <name>, strategy <topic>, data [char]"
    )


def _load_data_insights(topic: str) -> str:
    """Load data-driven insights from analysis JSON files."""
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "knowledge")
    parts = topic.split()
    char = parts[1] if len(parts) > 1 else "all"

    json_file = os.path.join(data_dir, f"{char.lower()}_analysis.json")
    if not os.path.exists(json_file):
        available = []
        if os.path.isdir(data_dir):
            available = [f.replace("_analysis.json", "")
                         for f in os.listdir(data_dir) if f.endswith("_analysis.json")]
        if available:
            return f"No analysis for '{char}'. Available: {', '.join(available)}.\nRun: python scripts/analyze_runs.py"
        return (
            "No run analysis data found. Run the analysis pipeline first:\n"
            "  python scripts/analyze_runs.py\n"
            "This will analyze your local STS run history and generate data-driven insights."
        )

    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data.get("meta", {})
    lines = [
        f"=== Data Insights: {meta.get('character', char)} ===",
        f"Runs: {meta.get('total_runs', 0)} ({meta.get('wins', 0)}W, "
        f"{meta.get('win_rate', 0):.0%} WR, A{meta.get('min_ascension', 0)}+)",
    ]

    deck = data.get("deck_stats", {})
    if deck:
        lines.append(f"Deck: win avg {deck.get('avg_size_win', 0):.0f}, "
                      f"loss avg {deck.get('avg_size_loss', 0):.0f}")

    path = data.get("path_stats", {})
    if path:
        lines.append(f"Elites: win avg {path.get('avg_elites_win', 0):.1f}, "
                      f"loss avg {path.get('avg_elites_loss', 0):.1f}")

    cards = data.get("card_tiers", {})
    if cards:
        top = list(cards.items())[:10]
        lines.append("\nTop cards (win delta):")
        for name, stats in top:
            lines.append(f"  {name}: pick={stats['pick_rate']:.0%} delta={stats['win_delta']:+.1%}")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════
# Command Parser
# ═══════════════════════════════════════════════════════════════════════════

def _parse_cmd(cmd: str) -> tuple[Optional[str], dict]:
    """Parse a simple command string into (tool_name, args)."""
    parts = cmd.strip().split()
    if not parts:
        return None, {}
    verb = parts[0].lower()

    if verb == "play":
        card = parts[1] if len(parts) > 1 else ""
        target = _int_or(parts, 2, -1)
        args = {"card_name": card}
        if target >= 0:
            args["target_index"] = target
        return "play_card", args

    if verb == "end":
        return "end_turn", {}

    if verb == "choose":
        if len(parts) > 1:
            if parts[1].isdigit():
                return "choose", {"choice_index": int(parts[1])}
            return "choose", {"choice_name": " ".join(parts[1:])}
        return "choose", {"choice_index": 0}

    if verb in ("skip", "return"):
        return "skip", {}

    if verb in ("proceed", "confirm"):
        return "proceed", {}

    if verb == "cancel":
        return "cancel", {}

    if verb == "potion":
        sub = parts[1].lower() if len(parts) > 1 else ""
        if sub == "use":
            slot = _int_or(parts, 2, 0)
            target = _int_or(parts, 3, -1)
            args = {"potion_index": slot}
            if target >= 0:
                args["target_index"] = target
            return "use_potion", args
        if sub == "discard":
            return "discard_potion", {"potion_index": _int_or(parts, 2, 0)}

    if verb == "start":
        char = parts[1].upper() if len(parts) > 1 else "IRONCLAD"
        asc = _int_or(parts, 2, 0)
        seed = parts[3] if len(parts) > 3 else ""
        args = {"character": char, "ascension": asc}
        if seed:
            args["seed"] = seed
        return "start_game", args

    if verb == "abandon":
        return "abandon_run", {}

    if verb == "continue":
        return "continue_game", {}

    return None, {}


def _int_or(parts: list, idx: int, default: int) -> int:
    if idx < len(parts):
        s = parts[idx]
        if s.lstrip("-").isdigit():
            return int(s)
    return default


def _brief(text: str, max_len: int = 120) -> str:
    """Truncate to first meaningful content."""
    text = text.strip()
    if len(text) <= max_len:
        return text
    # First line or first max_len chars
    first_line = text.split("\n")[0]
    if len(first_line) <= max_len:
        return first_line + "..."
    return text[:max_len] + "..."


# ═══════════════════════════════════════════════════════════════════════════
# CommunicationMod Raw State Access
# ═══════════════════════════════════════════════════════════════════════════

def _get_comm_raw_state() -> dict:
    """Get raw JSON state from CommBridge (bypasses text formatting)."""
    try:
        resp = backend._send_recv({"action": "get_state"})
        return resp.get("state", {})
    except Exception:
        return {}


# ═══════════════════════════════════════════════════════════════════════════
# Compact State Formatter (CommunicationMod)
# ═══════════════════════════════════════════════════════════════════════════

def _format_compact(state: dict, view: str) -> str:
    """Format CommunicationMod JSON into ultra-compact text."""
    gs = state.get("game_state", state)
    screen = gs.get("screen_type", "?")
    available = state.get("available_commands", [])

    if view == "auto":
        if gs.get("combat_state"):
            view = "combat"
        elif screen == "MAP":
            view = "map"
        else:
            view = "screen"

    lines = []

    # Header: always show
    floor = gs.get("floor", "?")
    act_num = gs.get("act", "?")
    hp = gs.get("current_hp", "?")
    max_hp = gs.get("max_hp", "?")
    gold = gs.get("gold", "?")
    lines.append(f"[{screen}] F{floor}/A{act_num} HP:{hp}/{max_hp} G:{gold}")

    # Potions (always compact)
    potions = gs.get("potions", [])
    if potions:
        pots = []
        for p in potions:
            pid = p.get("id", "Potion Slot")
            if pid == "Potion Slot":
                pots.append("-")
            else:
                pots.append(p.get("name", pid).replace(" ", "_"))
        lines.append(f"Pot: {','.join(pots)}")

    # Combat view
    combat = gs.get("combat_state")
    if combat and view in ("combat", "full", "auto"):
        player = combat.get("player", {})
        energy = player.get("energy", "?")
        block = player.get("block", 0)
        draw_n = len(combat.get("draw_pile", []))
        disc_n = len(combat.get("discard_pile", []))
        lines.append(f"E:{energy} B:{block} Draw:{draw_n} Disc:{disc_n}")

        # Player buffs/debuffs (compact)
        ppow = player.get("powers", [])
        if ppow:
            ps = [f"{p.get('id','?')}:{p.get('amount','?')}" for p in ppow]
            lines.append(f"Buffs: {' '.join(ps)}")

        # Hand
        hand = combat.get("hand", [])
        if hand:
            cards = []
            for c in hand:
                name = c.get("name", "?").replace(" ", "_")
                cost = c.get("cost", "?")
                upg = "+" if c.get("upgrades", 0) > 0 else ""
                tgt = ",T" if c.get("has_target") else ""
                play = "" if c.get("is_playable", True) else ",X"
                cards.append(f"{name}{upg}({cost}{tgt}{play})")
            lines.append(f"Hand: {' '.join(cards)}")

        # Enemies
        monsters = combat.get("monsters", [])
        if monsters:
            for i, m in enumerate(monsters):
                if m.get("is_gone") or (m.get("current_hp", 0) <= 0 and not m.get("half_dead")):
                    continue
                name = m.get("name", "?").replace(" ", "_")
                mhp = m.get("current_hp", "?")
                mmhp = m.get("max_hp", "?")
                mblock = m.get("block", 0)
                intent = m.get("intent", "?")
                dmg = m.get("move_adjusted_damage", "")
                hit_count = m.get("move_hits", 1)

                e_str = f"[{i}]{name} {mhp}/{mmhp}"
                if mblock:
                    e_str += f" B:{mblock}"
                e_str += f" ->{intent}"
                if dmg:
                    if hit_count > 1:
                        e_str += f":{dmg}x{hit_count}"
                    else:
                        e_str += f":{dmg}"

                mpow = m.get("powers", [])
                if mpow:
                    ps = [f"{p.get('id','?')}:{p.get('amount','?')}" for p in mpow]
                    e_str += f" [{' '.join(ps)}]"

                lines.append(e_str)

            # Auto-inject enemy warnings for critical enemies
            warned = set()
            for m in monsters:
                if m.get("is_gone"):
                    continue
                ename = m.get("name", "")
                if ename and ename not in warned:
                    warning = get_enemy_warning(ename)
                    if warning:
                        lines.append(warning)
                        warned.add(ename)

    # Screen-specific content
    if screen == "MAP" and view in ("map", "full", "auto"):
        map_data = gs.get("map", [])
        next_floor = gs.get("floor", 0)
        # Show next available nodes
        if map_data:
            # map is a list of nodes; filter to next floor
            nexts = [n for n in map_data if n.get("y") == next_floor]
            if nexts:
                node_strs = []
                for n in nexts:
                    symbol = n.get("symbol", "?")
                    node_strs.append(f"[{n.get('x','?')}]{symbol}")
                lines.append(f"Next: {' '.join(node_strs)}")

    if screen == "EVENT":
        ss = gs.get("screen_state", {})
        body = ss.get("body_text", "")
        if body:
            # Strip HTML tags if present
            import re
            body = re.sub(r"<[^>]+>", "", body)
            lines.append(f"Event: {body[:150]}")

    # Choices
    choices = gs.get("choice_list", [])
    if choices:
        ch_strs = [f"[{i}]{c}" for i, c in enumerate(choices)]
        lines.append(f"Choices: {' '.join(ch_strs)}")

    # Deck summary (only in full/deck view)
    if view in ("full", "deck"):
        deck = gs.get("deck", [])
        if deck:
            # Group by name
            counts: dict[str, int] = {}
            for c in deck:
                name = c.get("name", "?")
                if c.get("upgrades", 0) > 0:
                    name += "+"
                counts[name] = counts.get(name, 0) + 1
            parts = []
            for name, cnt in sorted(counts.items()):
                parts.append(f"{name}x{cnt}" if cnt > 1 else name)
            lines.append(f"Deck({len(deck)}): {' '.join(parts)}")

        relics = gs.get("relics", [])
        if relics:
            rnames = [r.get("name", r.get("id", "?")).replace(" ", "_") for r in relics]
            lines.append(f"Relics: {','.join(rnames)}")

    # Available commands (abbreviated)
    if available:
        lines.append(f"Cmds: {','.join(available)}")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════
# MCPTheSpire Text Compressor
# ═══════════════════════════════════════════════════════════════════════════

def _compress_text(text: str) -> str:
    """Compress MCPTheSpire text response by removing fluff."""
    lines = text.strip().split("\n")
    out = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Remove decorative lines
        if all(c in "-=~#*" for c in line):
            continue
        out.append(line)
    return "\n".join(out)


# ═══════════════════════════════════════════════════════════════════════════
# Knowledge Base (loaded on-demand via info() tool)
# ═══════════════════════════════════════════════════════════════════════════

_KB = {
    "strategy combat": (
        "Priority: 1.Block lethal 2.Kill enemy 3.AoE if 3+ 4.Scale if safe 5.Max value/energy\n"
        "Check intents FIRST. Use potions in elites/bosses. Don't over-block.\n"
        "Kill order: buffers > multi-hitters > scalers > rest."
    ),
    "strategy cards": (
        "ADD: solves weakness(no AoE/scaling/block), high synergy, deck<20.\n"
        "SKIP: no synergy, deck>25, mediocre, doesn't improve avg hand.\n"
        "REMOVE Strikes > adding mediocre cards.\n"
        "S=run-winning A=always good B=with synergy C=skip."
    ),
    "strategy map": (
        "A1: 1-2 elites if able. ? safe. Rest before boss.\n"
        "A2: Harder. Value shops(removal). Avoid bad matchups.\n"
        "A3: Strong deck, elites worth relics. Final rest: upgrade if HP>60%.\n"
        "Elites=relics=compound value. HP is a resource."
    ),
    "strategy rest": (
        "Upgrade > Rest unless HP<40%.\n"
        "Priority: key scaling > key block > AoE.\n"
        "Dig(Shovel)=usually good. Toke(Girya)=if need Str scaling."
    ),
    "strategy potions": (
        "Don't hoard. Use in elites+bosses.\n"
        "ATK pots=kill faster. Block pots=survive lethal.\n"
        "Fairy=emergency. Smoke Bomb=skip impossible fights."
    ),
    "strategy mistakes": (
        "1.Deck bloat 2.Never skip 3.Always rest(upgrade!) 4.Avoid elites "
        "5.Hoard potions 6.Play all cards 7.Ignore intents 8.Over-block "
        "9.No scaling 10.Don't read events."
    ),
    "boss act1": (
        "Guardian: Burst past mode shift, don't chip.\n"
        "Hexaghost: Block T1(6x6=36dmg). Need consistent defense.\n"
        "Slime Boss: Burst to kill halves + AoE for splits."
    ),
    "boss act2": (
        "Champ: Burst from >50% to 0, avoids Execute phase.\n"
        "Automaton: Hyper Beam kills powers. Reliable block needed.\n"
        "Collector: AoE for minions + single target for boss."
    ),
    "boss act3": (
        "Awakened One: NO POWERS phase 1 (gains Str). Save for phase 2.\n"
        "Time Eater: ≤12 cards/turn. No 0-cost spam.\n"
        "Donu&Deca: Kill Donu first(scales Str). Deca blocks."
    ),
    "boss act4": (
        "Shield&Spear: Kill Spear first(attacks). Shield buffs.\n"
        "Heart: 200+dmg, 60+block/turn, artifact removal needed."
    ),
    "char ironclad": (
        "Heal 6/fight. Str scaling + Exhaust + Heavy Blade.\n"
        "Key: Offering(S) Demon_Form Reaper Feel_No_Pain Corruption.\n"
        "Upgrade Bash first. Str+Heavy_Blade=burst."
    ),
    "char silent": (
        "Poison / Shiv / Discard / Wraith_Form stall.\n"
        "Key: Wraith_Form(S) Catalyst Noxious_Fumes Footwork Malaise.\n"
        "Upgrade Neutralize(3→4 weak). Footwork=core scaling."
    ),
    "char defect": (
        "Orbs: Lightning(dmg) Frost(block) Dark(scale) Plasma(energy).\n"
        "Key: Defragment(S) Glacier Capacitor Echo_Form Electrodynamics.\n"
        "Focus=primary scaling. Upgrade Zap, Defragment."
    ),
    "char watcher": (
        "Calm(+2E exit) Wrath(2x dmg+taken). Wrath→burst→Calm.\n"
        "Key: Tantrum Rushdown Blasphemy(S) Mental_Fortress Talk_to_the_Hand.\n"
        "Upgrade Eruption(2→1). Divinity(3x)=boss killer."
    ),
    "event living_wall": "Remove > Upgrade. Thinning is very valuable early.",
    "event council_of_ghosts": "Take Apparitions(5 intangible). Best event in game.",
    "event vampires": "Replace Strikes w/ Bites. Good if deck has other damage.",
    "event golden_idol": "Take if you can handle curse or have removal.",
    "event shining_light": "Upgrade 2 random. Always take.",
    "event big_fish": "Eat(heal 5) unless card is great for deck.",
    "event scrap_ooze": "Usually worth HP cost for a relic.",
    "event knowing_skull": "Good if HP is high. 1 gold per HP is efficient.",
    "event moai_head": "Heal if needed. Max HP loss is usually fine.",
}


# ═══════════════════════════════════════════════════════════════════════════
# Entry Point
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    log.info("Starting STS Copilot Lite (token-optimized)")
    mcp.run()
