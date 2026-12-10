# /// script
# requires-python = ">=3.12"
# dependencies = ["websockets>=13", "lingua-language-detector>=2.2,<3"]
# ///
"""Mittaus: toistaa Jetstreamin replayn ja laskee suomenkieliset postaukset.

Vastaa suunnitelman avoimiin kohtiin 1-3:
1. suomenkielisiä postauksia tunnissa ja vuorokaudessa (rajaus: ADR-001, kieli.py)
2. replayn nopeus (toistettua tuntia per seinäkellominuutti)
3. replayn takaisinulottuma (ensimmäisen tapahtuman ikä)

Ajo: uv run scripts/mittaa.py --hours 24
"""
import argparse
import asyncio
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import websockets

from kieli import on_suomea_erä

HOSTS = {
    "us-east": "wss://jetstream.us-east.bsky.network/subscribe",
    "us-west": "wss://jetstream.us-west.bsky.network/subscribe",
}


def iso(us: int) -> str:
    return datetime.fromtimestamp(us / 1e6, timezone.utc).strftime("%Y-%m-%d %H:%M")


async def run(args) -> dict:
    start_wall = time.time()
    tip_us = int(start_wall * 1e6)  # replay päättyy, kun saavutetaan ajon alkuhetki
    start_us = tip_us - int(args.hours * 3600 * 1e6)
    cursor = start_us  # >= 1e15 tulkitaan aikaleimaksi
    out = open(args.out, "w", encoding="utf-8")

    c = Counter()
    fi_per_hour = Counter()
    first_us = None
    last_us = start_us
    reconnects = 0
    failed_in_row, last_fail_cursor = 0, None
    next_report = time.time() + 15
    buf = []

    def flush():
        for b, ok in zip(buf, on_suomea_erä([(b["text"], b["langs"]) for b in buf])):
            if not ok:
                continue
            c["fi_replies" if b["reply"] else "fi_originals"] += 1
            fi_per_hour[iso(b["time_us"])[:13]] += 1
            out.write(json.dumps(b, ensure_ascii=False) + "\n")
        buf.clear()

    while True:
        url = f"{HOSTS[args.host]}?wantedCollections=app.bsky.feed.post&cursor={cursor}"
        try:
            async with websockets.connect(url, max_size=None, open_timeout=30, ping_interval=None) as ws:
                async for raw in ws:
                    m = json.loads(raw)
                    c["events"] += 1
                    cursor = m.get("cursor", cursor)
                    last_us = m["time_us"]
                    if first_us is None:
                        first_us = last_us
                    if last_us >= tip_us:
                        raise StopAsyncIteration
                    if m.get("kind") != "commit":
                        continue
                    cm = m["commit"]
                    if cm.get("operation") != "create" or cm.get("collection") != "app.bsky.feed.post":
                        continue
                    rec = cm.get("record") or {}
                    c["posts"] += 1
                    buf.append({
                        "uri": f"at://{m['did']}/app.bsky.feed.post/{cm['rkey']}",
                        "did": m["did"],
                        "time_us": last_us,
                        "createdAt": rec.get("createdAt"),
                        "reply": "reply" in rec,
                        "langs": rec.get("langs"),
                        "text": rec.get("text", ""),
                    })
                    if len(buf) >= 5000:
                        flush()
                    if time.time() >= next_report:
                        next_report = time.time() + 15
                        el = time.time() - start_wall
                        done = (last_us - start_us) / 3600e6
                        print(f"{el/60:5.1f} min | toistettu {done:5.2f} h / {args.hours} h "
                              f"| {c['events']/el:6.0f} tap/s | fi {c['fi_originals']}+{c['fi_replies']}",
                              flush=True)
                    if args.max_minutes and time.time() - start_wall > args.max_minutes * 60:
                        print("max-minutes täyttyi, keskeytetään", flush=True)
                        raise StopAsyncIteration
        except StopAsyncIteration:
            break
        except (websockets.ConnectionClosed, OSError, asyncio.TimeoutError) as e:
            reconnects += 1
            failed_in_row = failed_in_row + 1 if cursor == last_fail_cursor else 1
            last_fail_cursor = cursor
            print(f"yhteys katkesi ({e!r}), jatketaan cursorista {cursor}", flush=True)
            if failed_in_row > 5:
                break
            await asyncio.sleep(2)

    flush()
    out.close()
    el = time.time() - start_wall
    replayed_h = (last_us - (first_us or start_us)) / 3600e6
    fi_total = c["fi_originals"] + c["fi_replies"]
    return {
        "ajettu": iso(tip_us),
        "host": args.host,
        "pyydetty_h": args.hours,
        "ensimmainen_tapahtuma": iso(first_us) if first_us else None,
        "takaisinulottuma_h": round((tip_us - first_us) / 3600e6, 2) if first_us else None,
        "toistettu_h": round(replayed_h, 2),
        "kesto_min": round(el / 60, 1),
        "toistettua_h_per_min": round(replayed_h / (el / 60), 3) if el else None,
        "tapahtumia": c["events"],
        "tapahtumia_s": round(c["events"] / el) if el else None,
        "postauksia": c["posts"],
        "fi_alkuperaiset": c["fi_originals"],
        "fi_vastaukset": c["fi_replies"],
        "fi_per_h_keskiarvo": round(fi_total / replayed_h, 1) if replayed_h else None,
        "fi_alkuperaiset_per_24h": round(c["fi_originals"] / replayed_h * 24) if replayed_h else None,
        "fi_per_tunti_utc": dict(sorted(fi_per_hour.items())),
        "reconnects": reconnects,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hours", type=float, default=24)
    p.add_argument("--host", choices=HOSTS, default="us-east")
    p.add_argument("--max-minutes", type=float, default=0, help="0 = ei rajaa")
    p.add_argument("--out", default="data/fi-posts.jsonl")
    p.add_argument("--summary", default="data/mittaus.json")
    args = p.parse_args()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    res = asyncio.run(run(args))
    Path(args.summary).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    json.dump(res, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
