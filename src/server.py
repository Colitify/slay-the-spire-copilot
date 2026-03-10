#!/usr/bin/env python3
"""
Slay the Spire Copilot — MCP Server for Claude Code

Bridges Claude Code ↔ Slay the Spire, enabling AI-assisted gameplay.

Supports two backends:
  1. MCPTheSpire (default): HTTP connection to MCPTheSpire mod at localhost:8080
  2. CommunicationMod: TCP connection to comm_bridge.py at localhost:38765

Set SPIRE_BACKEND=comm to use CommunicationMod backend.
"""

import os
import sys
import json
import logging
import socket
from typing import Optional

import httpx
from mcp.server.fastmcp import FastMCP

# ── Configuration ────────────────────────────────────────────────────────────

SPIRE_BACKEND = os.environ.get("SPIRE_BACKEND", "mcp")  # "mcp" or "comm"
SPIRE_MCP_URL = os.environ.get("SPIRE_URL", "http://127.0.0.1:8080/mcp")
COMM_BRIDGE_HOST = os.environ.get("COMM_HOST", "127.0.0.1")
COMM_BRIDGE_PORT = int(os.environ.get("COMM_PORT", "38765"))

# Log to stderr (stdout is reserved for MCP protocol)
logging.basicConfig(
    level=logging.INFO,
    format="[sts-copilot] %(message)s",
    stream=sys.stderr,
)
log = logging.getLogger("sts-copilot")


# ── Backend Interface ────────────────────────────────────────────────────────

class SpireBackend:
    """Abstract backend for communicating with Slay the Spire."""

    async def call_tool(self, name: str, arguments: dict = None) -> str:
        raise NotImplementedError

    async def check_connection(self) -> tuple[bool, str]:
        raise NotImplementedError


# ── MCPTheSpire HTTP Backend ─────────────────────────────────────────────────

class MCPTheSpireBackend(SpireBackend):
    """Communicates with MCPTheSpire via MCP Streamable-HTTP transport."""

    def __init__(self, url: str = SPIRE_MCP_URL):
        self.url = url
        self.session_id: Optional[str] = None
        self._id = 0
        self._initialized = False
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=60.0)
        return self._client

    async def _post(self, body: dict) -> httpx.Response:
        client = await self._get_client()
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id

        resp = await client.post(self.url, json=body, headers=headers)

        if "mcp-session-id" in resp.headers:
            self.session_id = resp.headers["mcp-session-id"]

        return resp

    async def _request(self, method: str, params: dict = None) -> dict:
        """Send a JSON-RPC request and return parsed response."""
        self._id += 1
        body: dict = {"jsonrpc": "2.0", "method": method, "id": str(self._id)}
        if params is not None:
            body["params"] = params

        resp = await self._post(body)

        if resp.status_code >= 400:
            raise ConnectionError(f"HTTP {resp.status_code}: {resp.text[:500]}")

        # Handle SSE response format
        ct = resp.headers.get("content-type", "")
        if "text/event-stream" in ct:
            last_data = None
            for line in resp.text.split("\n"):
                if line.startswith("data: "):
                    last_data = line[6:]
            if last_data:
                return json.loads(last_data)
            return {}

        return resp.json()

    async def _notify(self, method: str, params: dict = None):
        """Send a JSON-RPC notification (no id, no response expected)."""
        body: dict = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        await self._post(body)

    async def ensure_initialized(self):
        """Initialize MCP session with MCPTheSpire if not already done."""
        if self._initialized:
            return

        result = await self._request("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "sts-copilot", "version": "1.0.0"},
        })
        await self._notify("notifications/initialized")
        self._initialized = True
        log.info("Connected to MCPTheSpire at %s", self.url)

    async def call_tool(self, name: str, arguments: dict = None) -> str:
        """Call an MCPTheSpire tool, return text result."""
        await self.ensure_initialized()

        data = await self._request("tools/call", {
            "name": name,
            "arguments": arguments or {},
        })

        if "error" in data:
            err = data["error"]
            msg = err.get("message", str(err)) if isinstance(err, dict) else str(err)
            return f"[MCPTheSpire Error] {msg}"

        result = data.get("result", data)

        # MCP tool result format: {content: [{type:"text", text:"..."}]}
        if isinstance(result, dict) and "content" in result:
            texts = []
            for item in result["content"]:
                if isinstance(item, dict):
                    texts.append(item.get("text", json.dumps(item, ensure_ascii=False)))
                else:
                    texts.append(str(item))
            return "\n".join(texts)

        if isinstance(result, str):
            return result
        return json.dumps(result, indent=2, ensure_ascii=False)

    async def check_connection(self) -> tuple[bool, str]:
        """Check if MCPTheSpire is reachable."""
        try:
            await self.ensure_initialized()
            return True, "Connected"
        except Exception as e:
            return False, str(e)

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# ── CommunicationMod TCP Backend ────────────────────────────────────────────

class CommBridgeBackend(SpireBackend):
    """Communicates with CommunicationMod via comm_bridge.py TCP socket.

    comm_bridge.py is launched by CommunicationMod and exposes game state
    via a TCP server at localhost:38765.
    """

    def __init__(self, host: str = COMM_BRIDGE_HOST, port: int = COMM_BRIDGE_PORT):
        self.host = host
        self.port = port

    def _send_recv(self, request: dict) -> dict:
        """Send a request to comm_bridge and get response."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10.0)
        try:
            sock.connect((self.host, self.port))
            sock.sendall(json.dumps(request).encode() + b"\n")
            buf = b""
            while b"\n" not in buf:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf += chunk
            if buf:
                return json.loads(buf.strip())
            return {"error": "No response from bridge"}
        finally:
            sock.close()

    async def check_connection(self) -> tuple[bool, str]:
        try:
            resp = self._send_recv({"action": "ping"})
            if resp.get("ok"):
                has = "with" if resp.get("has_state") else "without"
                return True, f"Connected ({has} game state)"
            return False, resp.get("error", "Unknown error")
        except Exception as e:
            return False, str(e)

    async def call_tool(self, name: str, arguments: dict = None) -> str:
        """Translate MCP tool calls to CommunicationMod commands."""
        arguments = arguments or {}

        # Read-only tools → get state from bridge
        if name in ("get_game_state", "get_screen_state", "get_available_commands",
                     "get_card_info"):
            resp = self._send_recv({"action": "get_state"})
            state = resp.get("state", {})
            if not state:
                return "No game state available. Is the game running?"
            return self._format_comm_state(state, name, arguments)

        # Action tools → build CommunicationMod command and send
        command = self._build_command(name, arguments)
        if command:
            resp = self._send_recv({"action": "send_command", "command": command})
            if resp.get("ok"):
                return f"Command sent: {command}"
            return f"Error: {resp.get('error', 'Unknown')}"

        return f"Unsupported tool for CommunicationMod backend: {name}"

    def _find_card_index(self, card_name: str) -> int:
        """Find 1-based card index in hand by name (CommunicationMod uses 1-indexed)."""
        try:
            resp = self._send_recv({"action": "get_state"})
            state = resp.get("state", {})
            gs = state.get("game_state", state)
            combat = gs.get("combat_state", {})
            hand = combat.get("hand", [])
            for i, card in enumerate(hand):
                name = card.get("name", card.get("id", ""))
                if name.lower() == card_name.lower():
                    return i + 1  # CommunicationMod is 1-indexed!
        except Exception:
            pass
        return -1

    def _build_command(self, tool: str, args: dict) -> str:
        """Convert MCP tool name + args to a CommunicationMod command string.

        CommunicationMod commands (case-insensitive):
          PLAY <1-indexed card> [target_index]
          END
          CHOOSE <index_or_name>
          POTION Use <slot> [target] | POTION Discard <slot>
          PROCEED / RETURN
          START <class> [ascension] [seed]
          STATE / KEY / CLICK / WAIT
        """
        if tool == "play_card":
            card_name = args.get("card_name", "")
            target = args.get("target_index", -1)
            if card_name:
                # Find 1-based index in hand
                idx = self._find_card_index(card_name)
                if idx < 0:
                    return ""
                return f"PLAY {idx} {target}" if target >= 0 else f"PLAY {idx}"
            return ""
        elif tool == "end_turn":
            return "END"
        elif tool == "choose":
            idx = args.get("choice_index", -1)
            name = args.get("choice_name", "")
            if name:
                return f"CHOOSE {name}"
            elif idx >= 0:
                return f"CHOOSE {idx}"
            return ""
        elif tool == "use_potion":
            slot = args.get("potion_index", 0)
            target = args.get("target_index", -1)
            if target >= 0:
                return f"POTION Use {slot} {target}"
            return f"POTION Use {slot}"
        elif tool == "discard_potion":
            return f"POTION Discard {args.get('potion_index', 0)}"
        elif tool == "proceed":
            return "PROCEED"
        elif tool == "confirm":
            return "PROCEED"  # PROCEED = CONFIRM in CommunicationMod
        elif tool == "skip":
            return "RETURN"   # RETURN = SKIP/CANCEL/LEAVE
        elif tool == "cancel":
            return "RETURN"
        elif tool == "start_game":
            char = args.get("character", "IRONCLAD")
            # CommunicationMod uses SILENT not THE_SILENT
            if char == "THE_SILENT":
                char = "SILENT"
            asc = args.get("ascension", 0)
            seed = args.get("seed", "")
            cmd = f"START {char} {asc}"
            if seed:
                cmd += f" {seed}"
            return cmd
        elif tool == "execute_actions":
            # Not directly supported; caller should use individual tools
            return ""
        return ""

    def _format_comm_state(self, state: dict, tool: str, args: dict) -> str:
        """Format CommunicationMod game state as readable text.

        CommunicationMod JSON structure:
        {
            "available_commands": [...],
            "ready_for_command": true,
            "in_game": true,
            "game_state": {
                "screen_type": "...",
                "combat_state": {...},
                "floor": N, "gold": N, "current_hp": N, "max_hp": N,
                "deck": [...], "potions": [...], "relics": [...],
                "map": [...], "choice_list": [...], ...
            }
        }
        """
        lines = []
        available = state.get("available_commands", [])
        in_game = state.get("in_game", False)
        gs = state.get("game_state", state)  # Fallback to state itself

        if tool == "get_available_commands":
            lines.append("Available commands:")
            for cmd in available:
                lines.append(f"  - {cmd}")
            if gs.get("choice_list"):
                lines.append("\nChoices:")
                for i, choice in enumerate(gs["choice_list"]):
                    lines.append(f"  [{i}] {choice}")
            return "\n".join(lines) if lines else "No commands available"

        if tool == "get_card_info":
            card_name = args.get("card_name", "")
            return f"Card info lookup not available in CommunicationMod backend. Card: {card_name}"

        # Screen & floor
        screen = gs.get("screen_type", "UNKNOWN")
        floor_num = gs.get("floor", "?")
        act = gs.get("act", "?")
        lines.append(f"Screen: {screen} | Act {act}, Floor {floor_num}")

        # Player stats
        hp = gs.get("current_hp", "?")
        max_hp = gs.get("max_hp", "?")
        gold = gs.get("gold", "?")
        lines.append(f"HP: {hp}/{max_hp} | Gold: {gold}")

        # Potions
        potions = gs.get("potions", [])
        if potions:
            pot_names = [p.get("name", p.get("id", "?")) for p in potions
                         if p.get("id") != "Potion Slot"]
            if pot_names:
                lines.append(f"Potions: {', '.join(pot_names)}")

        # Combat state
        combat = gs.get("combat_state")
        if combat:
            hand = combat.get("hand", [])
            if hand:
                lines.append(f"\nHand ({len(hand)} cards):")
                for i, card in enumerate(hand):
                    name = card.get("name", card.get("id", "?"))
                    cost = card.get("cost", "?")
                    upgraded = "+" if card.get("upgrades", 0) > 0 else ""
                    playable = " [playable]" if card.get("is_playable") else ""
                    has_target = " (needs target)" if card.get("has_target") else ""
                    lines.append(
                        f"  [{i+1}] {name}{upgraded} (cost: {cost}){playable}{has_target}"
                    )

            monsters = combat.get("monsters", [])
            if monsters:
                lines.append(f"\nEnemies ({len(monsters)}):")
                for i, m in enumerate(monsters):
                    name = m.get("name", "?")
                    mhp = m.get("current_hp", "?")
                    mmhp = m.get("max_hp", "?")
                    intent = m.get("intent", "?")
                    block = m.get("block", 0)
                    powers = m.get("powers", [])
                    line = f"  [{i}] {name}: {mhp}/{mmhp} HP"
                    if block:
                        line += f", block: {block}"
                    line += f", intent: {intent}"
                    if powers:
                        pwr_strs = [f"{p.get('name','?')}({p.get('amount','?')})"
                                    for p in powers]
                        line += f" | buffs: {', '.join(pwr_strs)}"
                    lines.append(line)

            # Player combat info
            player = combat.get("player", {})
            energy = player.get("energy", "?")
            block = player.get("block", 0)
            lines.append(f"\nEnergy: {energy} | Block: {block}")
            p_powers = player.get("powers", [])
            if p_powers:
                pwr_strs = [f"{p.get('name','?')}({p.get('amount','?')})" for p in p_powers]
                lines.append(f"Player buffs: {', '.join(pwr_strs)}")

            draw_count = len(combat.get("draw_pile", []))
            discard_count = len(combat.get("discard_pile", []))
            lines.append(f"Draw: {draw_count} | Discard: {discard_count}")

        # Screen-specific info
        if screen == "EVENT":
            screen_state = gs.get("screen_state", {})
            body = screen_state.get("body_text", "")
            if body:
                lines.append(f"\nEvent: {body[:200]}")

        choices = gs.get("choice_list", [])
        if choices:
            lines.append(f"\nChoices:")
            for i, c in enumerate(choices):
                lines.append(f"  [{i}] {c}")

        # Deck summary (only for full state, not screen state)
        if tool == "get_game_state":
            deck = gs.get("deck", [])
            if deck:
                lines.append(f"\nDeck ({len(deck)} cards):")
                for card in deck:
                    name = card.get("name", card.get("id", "?"))
                    upgraded = "+" if card.get("upgrades", 0) > 0 else ""
                    lines.append(f"  - {name}{upgraded}")

            relics = gs.get("relics", [])
            if relics:
                lines.append(f"\nRelics ({len(relics)}):")
                for r in relics:
                    lines.append(f"  - {r.get('name', r.get('id', '?'))}")

        # Available commands
        if available:
            lines.append(f"\nAvailable commands: {', '.join(available)}")

        return "\n".join(lines)


# ── Global Backend ───────────────────────────────────────────────────────────

def create_backend() -> SpireBackend:
    if SPIRE_BACKEND == "comm":
        log.info("Using CommunicationMod backend (TCP %s:%d)", COMM_BRIDGE_HOST, COMM_BRIDGE_PORT)
        return CommBridgeBackend()
    log.info("Using MCPTheSpire backend (%s)", SPIRE_MCP_URL)
    return MCPTheSpireBackend()

spire = create_backend()


# ── MCP Server ───────────────────────────────────────────────────────────────

mcp = FastMCP(
    "slay-the-spire-copilot",
    instructions=(
        "You are a Slay the Spire expert advisor. Use the tools to read "
        "game state, analyze the situation, and suggest or execute optimal plays. "
        "Always check game state before making suggestions. Refer to the strategy "
        "knowledge in CLAUDE.md for decision-making guidelines."
    ),
)


# ── State Query Tools ────────────────────────────────────────────────────────

@mcp.tool()
async def check_connection() -> str:
    """Check if the game is running and reachable.
    Call this first to verify connectivity before other tools."""
    ok, msg = await spire.check_connection()
    if ok:
        backend = "MCPTheSpire" if SPIRE_BACKEND != "comm" else "CommunicationMod"
        return f"Connected to Slay the Spire ({backend})"
    return (
        f"Cannot reach game.\n"
        f"  Error: {msg}\n\n"
        "Make sure:\n"
        "1. Slay the Spire is running\n"
        "2. The game mod (MCPTheSpire or CommunicationMod) is installed and enabled\n"
        "3. The connection endpoint is reachable"
    )


@mcp.tool()
async def get_game_state(sections: str = "") -> str:
    """Get comprehensive game state from Slay the Spire.

    Args:
        sections: Comma-separated sections to include.
                  Options: player, deck, relics, potions, combat, screen, map
                  Leave empty for full state overview.

    Returns structured info about the current game: HP, gold, floor,
    deck composition, relics, potions, combat state, map, etc.
    """
    args = {}
    if sections:
        args["sections"] = sections
    return await spire.call_tool("get_game_state", args)


@mcp.tool()
async def get_screen_state() -> str:
    """Get a lightweight snapshot of the current screen.

    Returns screen type (combat, map, event, shop, rest, reward, etc.),
    available choices, and relevant context. Faster than get_game_state.
    Use this for quick decision-making at each game step.
    """
    return await spire.call_tool("get_screen_state")


@mcp.tool()
async def get_available_actions() -> str:
    """Get the list of actions available right now.

    Returns context-aware list of what you can do at the current screen.
    For combat: playable cards, potions, end turn.
    For rewards: card choices, skip, proceed.
    For map: available path nodes.
    For events: available choices.
    """
    return await spire.call_tool("get_available_commands")


@mcp.tool()
async def get_card_info(card_name: str) -> str:
    """Look up detailed information about a card.

    Args:
        card_name: Name of the card (e.g., "Bash", "Whirlwind", "Catalyst")

    Returns card description, cost, type, rarity, and upgraded version.
    """
    return await spire.call_tool("get_card_info", {"card_name": card_name})


# ── Action Execution Tools ───────────────────────────────────────────────────

@mcp.tool()
async def execute_actions(actions: str) -> str:
    """Execute a batch of game actions with stable indexing.

    Args:
        actions: JSON string of action list. Each action is an object with
                 "type" and relevant params. Card positions are locked at
                 call time so they stay valid even as cards move.

    Example actions JSON:
        [
            {"type": "play_card", "card_name": "Bash", "target_index": 0},
            {"type": "play_card", "card_name": "Strike", "target_index": 0},
            {"type": "end_turn"}
        ]

    Action types: play_card, end_turn, choose, use_potion, discard_potion,
                  proceed, confirm, skip, cancel

    Prefer this over individual action tools when doing multiple actions
    in a single turn (stable indexing prevents position errors).
    """
    try:
        action_list = json.loads(actions)
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}\nExpected a JSON array of action objects."

    return await spire.call_tool("execute_actions", {"actions": action_list})


@mcp.tool()
async def play_card(card_name: str, target_index: int = -1) -> str:
    """Play a card from hand.

    Args:
        card_name: Name of the card to play (e.g., "Bash", "Strike").
                   Name-based matching is recommended over index.
        target_index: Enemy index to target (0-based). Required for
                      targeted attack/debuff cards. Use -1 for untargeted.

    Returns the result of playing the card, including updated game state.
    """
    args = {"card_name": card_name}
    if target_index >= 0:
        args["target_index"] = target_index
    return await spire.call_tool("play_card", args)


@mcp.tool()
async def end_turn() -> str:
    """End the current turn in combat.

    Call this after playing all desired cards. Enemies will then act.
    """
    return await spire.call_tool("end_turn")


@mcp.tool()
async def choose(choice_index: int = -1, choice_name: str = "") -> str:
    """Make a selection/choice in the game.

    Used for: card rewards, event choices, map node selection,
    shop purchases, grid selections, hand card selection, etc.

    Args:
        choice_index: Index of the choice (0-based).
        choice_name: Name-based selection (alternative to index).

    Provide either choice_index or choice_name, not both.
    """
    args = {}
    if choice_name:
        args["choice_name"] = choice_name
    elif choice_index >= 0:
        args["choice_index"] = choice_index
    return await spire.call_tool("choose", args)


@mcp.tool()
async def use_potion(potion_index: int, target_index: int = -1) -> str:
    """Use a potion from the potion belt.

    Args:
        potion_index: Index of the potion (0-based, left to right).
        target_index: Enemy to target (0-based). Required for targeted potions.
    """
    args = {"potion_index": potion_index}
    if target_index >= 0:
        args["target_index"] = target_index
    return await spire.call_tool("use_potion", args)


@mcp.tool()
async def discard_potion(potion_index: int) -> str:
    """Discard a potion to free up a slot.

    Args:
        potion_index: Index of the potion to discard (0-based).
    """
    return await spire.call_tool("discard_potion", {"potion_index": potion_index})


@mcp.tool()
async def proceed() -> str:
    """Proceed / continue / confirm at the current screen.

    Used after combat rewards, event outcomes, boss rewards, etc.
    Equivalent to clicking the 'proceed' button.
    """
    return await spire.call_tool("proceed")


@mcp.tool()
async def skip() -> str:
    """Skip the current reward or selection.

    Used to skip card rewards, boss relic selection, etc.
    Sometimes skipping is the optimal play (don't bloat your deck).
    """
    return await spire.call_tool("skip")


@mcp.tool()
async def confirm() -> str:
    """Confirm the current action/selection."""
    return await spire.call_tool("confirm")


@mcp.tool()
async def cancel() -> str:
    """Cancel the current action and go back."""
    return await spire.call_tool("cancel")


# ── Game Management ──────────────────────────────────────────────────────────

@mcp.tool()
async def start_game(
    character: str = "IRONCLAD",
    ascension: int = 0,
    seed: str = "",
) -> str:
    """Start a new Slay the Spire run.

    Args:
        character: IRONCLAD, THE_SILENT, DEFECT, or WATCHER
        ascension: Ascension level (0-20). 0 for normal difficulty.
        seed: Optional seed string for reproducible runs.

    Starts a new game and returns the initial state.
    """
    args = {"character": character, "ascension": ascension}
    if seed:
        args["seed"] = seed
    return await spire.call_tool("start_game", args)


@mcp.tool()
async def continue_game() -> str:
    """Continue a saved run from the main menu."""
    return await spire.call_tool("continue_game")


@mcp.tool()
async def abandon_run() -> str:
    """Abandon the current run and return to main menu."""
    return await spire.call_tool("abandon_run")


# ── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("Starting Slay the Spire Copilot MCP Server")
    log.info("MCPTheSpire URL: %s", SPIRE_MCP_URL)
    mcp.run()
