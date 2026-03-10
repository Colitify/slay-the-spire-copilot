#!/usr/bin/env python3
"""
CommunicationMod Bridge — Alternative backend (no MCPTheSpire required).

This script is launched BY CommunicationMod. It receives game state via stdin
and sends commands via stdout. It exposes game state to our MCP server via
a local TCP socket.

Architecture:
  CommunicationMod (game) <-stdin/stdout-> comm_bridge.py <-TCP:38765-> server.py

CommunicationMod protocol:
  1. Bridge sends "ready\\n" on stdout
  2. Game sends JSON game state on stdin (one line)
  3. Bridge sends command string on stdout
  4. Game executes command, sends updated state on stdin
  5. Repeat from step 3

Setup in CommunicationMod config (edit SpireConfig after first run):
  command=D:/Develop/Anaconda/python.exe
  argument=C:/Users/PC/slay-the-spire-copilot/src/comm_bridge.py
"""

import sys
import json
import socket
import threading

# TCP server for MCP bridge to connect to
BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 38765

# Shared state between stdin-reader thread and TCP server thread
_state_lock = threading.Lock()
_latest_state: dict = {}
_command_queue: list = []
_command_event = threading.Event()


def tcp_server():
    """TCP server that the MCP server connects to for game state and commands."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((BRIDGE_HOST, BRIDGE_PORT))
    srv.listen(1)
    srv.settimeout(1.0)

    log(f"TCP server listening on {BRIDGE_HOST}:{BRIDGE_PORT}")

    while True:
        try:
            conn, addr = srv.accept()
        except socket.timeout:
            continue

        log(f"MCP server connected from {addr}")
        handle_client(conn)


def handle_client(conn: socket.socket):
    """Handle a single MCP server connection."""
    conn.settimeout(5.0)
    buf = b""

    try:
        while True:
            try:
                data = conn.recv(8192)
                if not data:
                    break
                buf += data

                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        request = json.loads(line)
                        response = process_request(request)
                        conn.sendall(json.dumps(response).encode() + b"\n")
                    except json.JSONDecodeError:
                        conn.sendall(json.dumps({"error": "Invalid JSON"}).encode() + b"\n")

            except socket.timeout:
                continue
    except (ConnectionError, OSError):
        pass
    finally:
        conn.close()
        log("MCP server disconnected")


def process_request(request: dict) -> dict:
    """Process a request from the MCP server."""
    action = request.get("action", "")

    if action == "get_state":
        with _state_lock:
            return {"state": _latest_state}

    elif action == "send_command":
        command = request.get("command", "")
        if command:
            _command_queue.append(command)
            _command_event.set()
            return {"ok": True}
        return {"error": "No command provided"}

    elif action == "ping":
        with _state_lock:
            has = bool(_latest_state)
        return {"ok": True, "has_state": has}

    return {"error": f"Unknown action: {action}"}


def read_game_state():
    """Read game state from CommunicationMod via stdin (blocking main loop).

    CommunicationMod protocol:
    - We send "ready" first
    - Game sends JSON state line
    - We send back a command string
    - Game sends updated JSON state
    - Repeat
    """
    global _latest_state

    # Step 1: Signal readiness to CommunicationMod
    print("ready", flush=True)
    log("Sent 'ready' to CommunicationMod")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            state = json.loads(line)
        except json.JSONDecodeError:
            log(f"Invalid JSON from game: {line[:100]}")
            continue

        # Update shared state
        with _state_lock:
            _latest_state = state

        gs = state.get("game_state", {})
        floor = gs.get("floor", state.get("floor", "?"))
        screen = gs.get("screen_type", "?")
        log(f"State received: floor={floor}, screen={screen}")

        # Wait for a command from the MCP server (via TCP)
        _command_event.clear()
        _command_event.wait(timeout=60.0)

        # Send all queued commands
        sent = False
        while _command_queue:
            cmd = _command_queue.pop(0)
            print(cmd, flush=True)
            log(f"Sent command: {cmd}")
            sent = True

        # If no command was queued, request state again (keeps the loop alive)
        if not sent:
            print("STATE", flush=True)
            log("No command received, sent STATE to keep alive")


def log(msg: str):
    """Log to stderr (stdout is reserved for CommunicationMod protocol)."""
    print(f"[comm-bridge] {msg}", file=sys.stderr, flush=True)


def main():
    log("Starting CommunicationMod bridge")

    # Start TCP server in background thread
    tcp_thread = threading.Thread(target=tcp_server, daemon=True)
    tcp_thread.start()

    # Read game state on main thread (blocks on stdin from CommunicationMod)
    read_game_state()


if __name__ == "__main__":
    main()
