# /// script
# requires-python = ">=3.12"
# dependencies = ["websockets>=13", "lingua-language-detector>=2"]
# ///
"""Mittaus: kuinka moni suomenkielinen postaus jää langs == ["fi"] -rajauksen ulkopuolelle.

Toistaa Jetstreamin replayn, tunnistaa kielen tekstistä (lingua) ja ryhmittelee
suomeksi tunnistetut postaukset langs-merkinnän mukaan.

Ajo: uv run scripts/mittaa_kieli.py --hours 4 --end-hours-ago 0
"""
import argparse
import asyncio
import json
import sys
import time
from collections import Counter
from pathlib import Path

import websockets
from lingua import Language, LanguageDetectorBuilder

URL = "wss://jetstream.us-east.bsky.network/subscribe"
MIN_LEN = 15  # lyhyemmistä tunnistus on arvailua
BATCH = 5000


def langs_key(langs) -> str:
    if not langs:
        return "ei merkintää"
    if langs == ["fi"]:
        return '["fi"]'
    if "fi" in langs:
        return "fi + muu"
    return json.dumps(langs)


async def run(args):
    det = LanguageDetectorBuilder.from_all_languages().with_preloaded_language_models().build()
    now_us = int(time.time() * 1e6)
    tip_us = now_us - int(args.end_hours_ago * 3600e6)
    start_us = tip_us - int(args.hours * 3600e6)
    cursor = start_us
    t0 = time.time()

    c = Counter()
    by_langs = Counter()  # suomeksi tunnistetut, langs-merkinnän mukaan
    fi_tagged_detected = Counter()  # ["fi"]-merkityt, tunnistettu kieli
    dids_fi_tag, dids_missed = set(), set()
    missed_out = open(args.out, "w", encoding="utf-8")
    buf = []

    def flush():
        langs_res = det.detect_languages_in_parallel_of([b["text"] for b in buf])
        for b, lang in zip(buf, langs_res):
            k = langs_key(b["langs"])
            if b["langs"] == ["fi"]:
                fi_tagged_detected[lang.name if lang else "?"] += 1
            if lang != Language.FINNISH:
                continue
            by_langs[k] += 1
            if not b["reply"]:
                c["fi_detected_originals"] += 1
            if b["langs"] == ["fi"]:
                dids_fi_tag.add(b["did"])
            else:
                dids_missed.add(b["did"])
                missed_out.write(json.dumps(b, ensure_ascii=False) + "\n")
        buf.clear()

    fails, last_fail = 0, None
    done = False
    while not done:
        url = f"{URL}?wantedCollections=app.bsky.feed.post&cursor={cursor}"
        try:
            async with websockets.connect(url, max_size=None, open_timeout=30, ping_interval=None) as ws:
                async for raw in ws:
                    m = json.loads(raw)
                    cursor = m.get("cursor", cursor)
                    if m["time_us"] >= tip_us:
                        done = True
                        break
                    if m.get("kind") != "commit":
                        continue
                    cm = m["commit"]
                    if cm.get("operation") != "create" or cm.get("collection") != "app.bsky.feed.post":
                        continue
                    rec = cm.get("record") or {}
                    c["posts"] += 1
                    text = rec.get("text") or ""
                    if len(text) < MIN_LEN:
                        c["too_short"] += 1
                        continue
                    buf.append({"did": m["did"], "rkey": cm["rkey"], "langs": rec.get("langs"),
                                "reply": "reply" in rec, "text": text})
                    if len(buf) >= BATCH:
                        flush()
                        print(f"{(time.time()-t0)/60:5.1f} min | toistettu "
                              f"{(m['time_us']-start_us)/3600e6:4.2f}/{args.hours} h | "
                              f"suomeksi {sum(by_langs.values())}", flush=True)
        except (websockets.ConnectionClosed, OSError, asyncio.TimeoutError) as e:
            fails = fails + 1 if cursor == last_fail else 1
            last_fail = cursor
            print(f"yhteys katkesi ({e!r}), jatketaan", flush=True)
            if fails > 5:
                break
            await asyncio.sleep(2)
    if buf:
        flush()
    missed_out.close()

    total_fi = sum(by_langs.values())
    return {
        "aikavali_h": args.hours,
        "paattyy_h_sitten": args.end_hours_ago,
        "kesto_min": round((time.time() - t0) / 60, 1),
        "postauksia": c["posts"],
        "liian_lyhyita_ohitettu": c["too_short"],
        "suomeksi_tunnistettuja": total_fi,
        "suomeksi_tunnistetut_langs_mukaan": dict(by_langs.most_common()),
        "fi_osuus_tasan_fi": round(by_langs['["fi"]'] / total_fi, 3) if total_fi else None,
        "tileja_tasan_fi": len(dids_fi_tag),
        "tileja_vain_rajauksen_ulkopuolella": len(dids_missed - dids_fi_tag),
        "fi_merkittyjen_tunnistettu_kieli": dict(fi_tagged_detected.most_common(8)),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hours", type=float, default=4)
    p.add_argument("--end-hours-ago", type=float, default=0)
    p.add_argument("--out", default="data/kieli-ohi.jsonl")
    p.add_argument("--summary", default="data/kieli.json")
    args = p.parse_args()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    res = asyncio.run(run(args))
    Path(args.summary).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    json.dump(res, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
