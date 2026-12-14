"""Full-chain websocket smoke test for Open-LLM-VTuber.

Connects, waits for start-mic, sends a text chat, and verifies:
  1. control signals arrive (start-mic)
  2. audio events arrive carrying display_text
  3. synth-complete / playback-complete fire
  4. no [emotion-tag] tokens leak into display_text
"""
import asyncio
import json
import re
import sys

import websockets

URI = "ws://localhost:12393"
TAG_RE = re.compile(r"\[[a-z_]{2,20}\]")


async def main() -> int:
    events = []
    display_texts = []
    synth_complete = False
    playback_complete = False
    saw_start_mic = False

    async with websockets.connect(URI, max_size=50 * 1024 * 1024) as ws:
        # Wait for the server's start-mic signal
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=30)
            msg = json.loads(raw)
            if msg.get("type") == "control" and "start-mic" in str(msg.get("text", "")):
                saw_start_mic = True
        except asyncio.TimeoutError:
            pass

        # Send a chat message
        await ws.send(json.dumps({
            "type": "user",
            "text": "Hello Mei! Please introduce yourself in one short sentence.",
        }))

        deadline = asyncio.get_event_loop().time() + 180
        while asyncio.get_event_loop().time() < deadline:
            if synth_complete and playback_complete:
                break
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=30)
            except asyncio.TimeoutError:
                continue
            events.append(raw[:200])
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            mtype = msg.get("type", "")
            if mtype == "control":
                text = str(msg.get("text", ""))
                if "synth-complete" in text:
                    synth_complete = True
                elif "playback-complete" in text:
                    playback_complete = True
                elif "start-mic" in text:
                    saw_start_mic = True
            elif mtype == "audio":
                dt = msg.get("display_text", "")
                if dt and dt != "full-text-placeholder":
                    display_texts.append(dt)

    print(f"saw_start_mic: {saw_start_mic}")
    print(f"display_texts: {display_texts}")
    leaked = [t for t in display_texts if TAG_RE.search(t)]
    print(f"tag_leaks: {leaked}")
    print(f"synth_complete: {synth_complete}")
    print(f"playback_complete: {playback_complete}")
    print(f"events_received: {len(events)}")

    ok = saw_start_mic and display_texts and not leaked and synth_complete and playback_complete
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))