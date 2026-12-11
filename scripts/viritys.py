"""Mittarin virittely: vertailee kaavoja data/viritys.json:sta (scripts/viritys_hae.py).

Ajo: PYTHONIOENCODING=utf-8 uv run python scripts/viritys.py
"""
import json, statistics as s
BAD={"porn","sexual","nudity","graphic-media","spam"}
r=[x for x in json.load(open("data/viritys.json",encoding="utf-8")) if "likes" in x]
r=[x for x in r if x["createdAt"]>="2026-12-09T17" and not BAD&set(x["labels"]) and not BAD&set(x["author"]["labels"]) and "bot" not in x["author"]["labels"]]
print("ikkuna 24h, n",len(r))
def run(name,f,minl,N=30):
    c=[x for x in r if x["likes"]>=minl]
    top=sorted(c,key=f,reverse=True)[:N]
    fo=[x["author"]["followers"] for x in top]
    print(f"\n== {name} min{minl}: ehdokkaita {len(c)}, top{N} seuraajat mediaani {s.median(fo):.0f} min {min(fo)} max {max(fo)}, eri tilejä {len({x['did'] for x in top})}, tykk. mediaani {s.median(x['likes'] for x in top):.0f}")
    for x in top[:12]: print(f"  {x['likes']:4d} {x['author']['followers']:6d} {x['author']['handle'][:28]:28s} {x['text'][:60]!r}")
run("raw likes",lambda x:x["likes"],0)
for k in (50,200,1000): run(f"k={k}",lambda x,k=k:x["likes"]/(x["author"]["followers"]+k),5)
for a in (0.5,0.7): run(f"a={a}",lambda x,a=a:x["likes"]/max(x["author"]["followers"],1)**a,5)
print("\n--- min likes topissa ja tekijätoisto")
import collections
for k in (50,200,1000):
  for minl in (0,3,5,10):
    c=sorted([x for x in r if x["likes"]>=minl],key=lambda x:x["likes"]/(x["author"]["followers"]+k),reverse=True)[:50]
    m=collections.Counter(x["did"] for x in c).most_common(1)[0][1]
    print(f"k={k} min{minl}: top50 pienin tykk {min(x['likes'] for x in c)}, pienin seuraaja {min(x['author']['followers'] for x in c)}, sama tili max {m}")
