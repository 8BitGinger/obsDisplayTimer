"""
Podcast Timer WebSocket Server
-------------------------------
Requirements:
    pip install websockets

Usage:
    python timer_server.py

WebSocket server runs on ws://localhost:8765
TinyWeb serves your HTML files separately (no changes needed there).
Control the timer manually from timer_control.html
"""

import asyncio
import json
import time
import websockets

# ─── CONFIG ───────────────────────────────────────────────────────────────────
WS_HOST = "0.0.0.0"   # listens on all interfaces so the TV can reach it
WS_PORT = 8765

# ─── TIMER STATE ──────────────────────────────────────────────────────────────
timer_state = {
    "running": False,
    "paused":  False,
    "elapsed": 0.0,
    "label":   "RECORDING"
}

start_time        = None
connected_clients = set()

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def get_elapsed():
    if timer_state["running"] and not timer_state["paused"] and start_time is not None:
        return timer_state["elapsed"] + (time.monotonic() - start_time)
    return timer_state["elapsed"]

def format_time(seconds):
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"

async def broadcast_state():
    if not connected_clients:
        return
    elapsed = get_elapsed()
    msg = json.dumps({
        "type":    "state",
        "running": timer_state["running"],
        "paused":  timer_state["paused"],
        "elapsed": elapsed,
        "display": format_time(elapsed),
        "label":   timer_state["label"]
    })
    for client in list(connected_clients):
        try:
            await client.send(msg)
        except Exception:
            connected_clients.discard(client)

# ─── TIMER COMMANDS ───────────────────────────────────────────────────────────

async def handle_command(command, label=None):
    global start_time

    if command == "start":
        if not timer_state["running"]:
            timer_state["running"] = True
            timer_state["paused"]  = False
            start_time = time.monotonic()
            print("[Timer] Started")
        elif timer_state["paused"]:
            timer_state["paused"] = False
            start_time = time.monotonic()
            print("[Timer] Resumed")
        if label:
            timer_state["label"] = label

    elif command == "pause":
        if timer_state["running"] and not timer_state["paused"]:
            timer_state["elapsed"] += time.monotonic() - start_time
            timer_state["paused"]   = True
            start_time = None
            print("[Timer] Paused")

    elif command == "stop":
        if timer_state["running"]:
            if not timer_state["paused"]:
                timer_state["elapsed"] += time.monotonic() - start_time
            timer_state["running"] = False
            timer_state["paused"]  = False
            start_time = None
            print("[Timer] Stopped")

    elif command == "reset":
        timer_state["running"] = False
        timer_state["paused"]  = False
        timer_state["elapsed"] = 0.0
        start_time = None
        print("[Timer] Reset")

    await broadcast_state()

# ─── TICK LOOP ────────────────────────────────────────────────────────────────

async def tick_loop():
    while True:
        if timer_state["running"] and not timer_state["paused"]:
            await broadcast_state()
        await asyncio.sleep(1)

# ─── WEBSOCKET HANDLER ────────────────────────────────────────────────────────

async def ws_handler(websocket):
    connected_clients.add(websocket)
    print(f"[WS] Client connected — {len(connected_clients)} total")
    await broadcast_state()  # send current state immediately on connect

    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                cmd  = data.get("command")
                lbl  = data.get("label")
                typ  = data.get("type")
                if cmd:
                    print(f"[WS] Command received: {cmd}")
                    await handle_command(cmd, lbl)
                elif typ in ("orientation", "bgmode", "logo"):
                    # Relay display control messages to all OTHER clients (the display page)
                    print(f"[WS] Display message: {typ} = {data.get('value')}")
                    relay = json.dumps(data)
                    for client in list(connected_clients):
                        if client != websocket:
                            try:
                                await client.send(relay)
                            except Exception:
                                connected_clients.discard(client)
            except json.JSONDecodeError:
                pass
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        connected_clients.discard(websocket)
        print(f"[WS] Client disconnected — {len(connected_clients)} total")

# ─── MAIN ─────────────────────────────────────────────────────────────────────

async def main():
    asyncio.create_task(tick_loop())
    print(f"[Server] WebSocket server running on ws://{WS_HOST}:{WS_PORT}")
    print(f"[Server] Open timer_control.html to control the timer.")
    async with websockets.serve(ws_handler, WS_HOST, WS_PORT):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())