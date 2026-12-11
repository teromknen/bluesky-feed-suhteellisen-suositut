"""Virittelydata: hakee kerätyille postauksille tykkäykset ja postaajille seuraajamäärät.

Lukee data/fi-posts.jsonl (vain alkuperäiset), kirjoittaa data/viritys.json.
Ajo: uv run scripts/viritys_hae.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://public.api.bsky.app/xrpc/"
UA = "suhteellisen-suositut-viritys/0.1"
DATA = Path(__file__).resolve().parent.parent / "data"


def get(method: str, key: str, values: list[str]) -> dict:
    qs = urllib.parse.urlencode([(key, v) for v in values])
    req = urllib.request.Request(f"{API}{method}?{qs}", headers={"User-Agent": UA})
    for yritys in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print(f"  {method} virhe {e}, yritys {yritys + 1}")
            time.sleep(2 ** yritys)
    raise RuntimeError(method)


def main():
    rivit = [json.loads(l) for l in open(DATA / "fi-posts.jsonl", encoding="utf-8")]
    rivit = [r for r in rivit if not r["reply"]]
    uris = [r["uri"] for r in rivit]
    dids = sorted({r["did"] for r in rivit})

    posts, profiles = {}, {}
    t0 = time.time()
    for i in range(0, len(uris), 25):
        for p in get("app.bsky.feed.getPosts", "uris", uris[i:i + 25])["posts"]:
            posts[p["uri"]] = {
                "likes": p.get("likeCount", 0),
                "reposts": p.get("repostCount", 0),
                "quotes": p.get("quoteCount", 0),
                "replies": p.get("replyCount", 0),
                "labels": [l["val"] for l in p.get("labels", [])],
            }
    print(f"getPosts {len(uris) // 25 + 1} kutsua, {len(posts)}/{len(uris)} löytyi, {time.time() - t0:.0f} s")

    t0 = time.time()
    for i in range(0, len(dids), 25):
        for p in get("app.bsky.actor.getProfiles", "actors", dids[i:i + 25])["profiles"]:
            profiles[p["did"]] = {
                "handle": p["handle"],
                "followers": p.get("followersCount", 0),
                "posts": p.get("postsCount", 0),
                "labels": [l["val"] for l in p.get("labels", [])],
            }
    print(f"getProfiles {len(dids) // 25 + 1} kutsua, {len(profiles)}/{len(dids)} löytyi, {time.time() - t0:.0f} s")

    for r in rivit:
        r.update(posts.get(r["uri"], {"puuttuu": True}))
        r["author"] = profiles.get(r["did"], {"puuttuu": True})
    json.dump(rivit, open(DATA / "viritys.json", "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
