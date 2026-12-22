"""PC 팩 폴더(스테이징된 사본)를 data/looks.json 에 넣는다.

사용: python3 tools/add_pack.py <팩 폴더> [--topic 주제어]
- SERIES_noNN_YYYYMMDD → YYYYMMDD-a, SERIES_TOPIC_x_YYYYMMDD → -b, ITEM_x_YYYYMMDD → -c, FEED_x_YYYYMMDD → -f
- 같은 id 항목만 바꾸고, 새 항목은 같은 날짜 순서(-c, -a, -b, -f)에 맞춰 넣는다.
- 사진: source/lookN.png(피드는 setN.png) → 4:5 가운데 자르기, 600x750, 품질 82 → img/YYYYMMDD_x_N.jpg
- yt 링크: yt_jobs 안의 scheduled/done 잡 videoId (withdrawn 은 건너뜀). 없으면 yt 없이 넣는다.
종료 코드 2 = 건너뜀(재사용 편 goods 부족, 피드 링크 없음 등), 사유를 출력한다.
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LOOKS = ROOT / "data" / "looks.json"
ORDER = {"c": 0, "a": 1, "b": 2, "f": 3}


def load(p):
    return json.load(open(p, encoding="utf-8"))


def skip(msg):
    print("SKIP:", msg)
    sys.exit(2)


def save_img(src: Path, dst: Path):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if w / h > 0.8:
        nw = int(h * 0.8)
        x = (w - nw) // 2
        im = im.crop((x, 0, x + nw, h))
    else:
        nh = int(w / 0.8)
        y = (h - nh) // 2
        im = im.crop((0, y, w, y + nh))
    im = im.resize((600, 750), Image.LANCZOS)
    dst.parent.mkdir(exist_ok=True)
    im.save(dst, "JPEG", quality=82)


def yt_info(pack: Path):
    best = None
    for f in sorted(glob.glob(str(pack / "yt_jobs" / "yt*.json"))):
        d = load(f)
        st = d.get("status")
        if st == "withdrawn":
            continue
        if st in ("scheduled", "done") and d.get("videoId"):
            best = d
    return best


def item(name, g):
    return {"name": name, "thumb": g.get("image", ""), "shop": g.get("shop", "무신사"), "url": g.get("url", "")}


def series(pack: Path, kind: str, date: str, eps, topic_arg):
    ep = load(pack / "episode.json")
    ref = load(pack / "reference_and_sourcing_private.json")
    refs = ref.get("items", [])
    if len(refs) != len(ep["looks"]) or any(not r.get("goods") for r in refs):
        skip(f"{pack.name}: 룩 {len(ep['looks'])}개, goods 있는 룩 {sum(1 for r in refs if r.get('goods'))}개")
    yt = yt_info(pack)
    if yt:
        title = re.sub(r"\s*#shorts\s*", " ", yt["title"]).strip()
    else:
        title = " ".join(ep["title"])
        if kind == "a" and ep.get("no"):
            title = f"{title.replace('남자 겨울 코디', '2026년 남자 겨울 코디')} no.{ep['no']}"
    if topic_arg:
        topic = topic_arg
    elif kind == "a":
        topic = next(e["topic"] for e in eps if e["id"].endswith("-a"))
    else:
        m = re.search(r"남자 (?:겨울 )?(.+?) 코디", title)
        topic = m.group(1) if m else title
        prev = [e["topic"] for e in eps if e["id"].endswith("-" + kind)]
        for t in prev:  # 예전과 같은 주제면 예전 주제어를 쓴다(스웨이드 자켓 → 스웨이드)
            if topic.startswith(t) or t.startswith(topic):
                topic = t
                break
    looks = []
    for i, (lk, r) in enumerate(zip(ep["looks"], refs), 1):
        n = date.replace("-", "")
        img = f"img/{n}_{kind}_{i}.jpg"
        save_img(pack / "source" / f"look{i}.png", ROOT / img)
        items = []
        for g in r["goods"]:
            label = g.get("label") or f"{g.get('brand', '')} {g.get('product', '')}".strip()
            items.append(item(label, g))
        L = {"name": lk["name"], "img": img, "items": items}
        if lk.get("items_plain"):
            L["plain"] = lk["items_plain"]
        looks.append(L)
    e = {"id": f"{date.replace('-', '')}-{kind}", "date": date, "title": title, "topic": topic}
    if yt:
        e["yt"] = f"https://youtube.com/shorts/{yt['videoId']}"
    e["looks"] = looks
    return e


def feed(pack: Path, date: str, topic_arg):
    fd = load(pack / "feed.json")
    rp = pack / "reference_and_sourcing_private.json"
    ref = load(rp) if rp.exists() else {}
    if not ref.get("items"):
        skip(f"{pack.name}: reference items 비어 있음(링크 없음)")
    cap = (pack / "feed_caption.txt").read_text(encoding="utf-8").splitlines()
    title = cap[1].strip() if len(cap) > 1 else " ".join(fd.get("title", []))
    couple = fd.get("kind") == "couple"
    topic = "커플룩" if couple else (topic_arg or re.sub(r".*남자 (?:겨울 )?(.+?) 코디.*", r"\1", title))
    byset = {}
    for r in ref["items"]:
        byset[str(r.get("set") or r.get("key") or r.get("look"))] = r
    looks = []
    n = date.replace("-", "")
    for i, s in enumerate(fd["sets"], 1):
        img = f"img/{n}_f_{i}.jpg"
        save_img(pack / "source" / f"set{i}.png", ROOT / img)
        items = []
        a = byset.get(f"set{i}A") or byset.get(f"{i}A") or {}
        b = byset.get(f"set{i}B") or byset.get(f"{i}B") or {}
        seen = set()
        for g in a.get("goods", []):
            items.append(item(("여 · " if couple else "A · ") + g["label"], g))
            seen.add(g.get("url"))
        for g in b.get("goods", []):
            if not couple and g.get("url") in seen:
                continue
            items.append(item(("남 · " if couple else "B · ") + g["label"], g))
        looks.append({"name": s["name"], "img": img, "items": items})
    return {"id": f"{n}-f", "date": date, "title": title, "topic": topic, "looks": looks}


def main():
    pack = Path(sys.argv[1])
    topic_arg = sys.argv[sys.argv.index("--topic") + 1] if "--topic" in sys.argv else None
    name = pack.name.replace("_flow", "")
    ymd = re.search(r"_(\d{8})$", name).group(1)
    date = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
    data = load(LOOKS)
    eps = data["episodes"]
    if name.startswith("SERIES_TOPIC_"):
        e = series(pack, "b", date, eps, topic_arg)
    elif name.startswith("SERIES_no"):
        e = series(pack, "a", date, eps, topic_arg)
    elif name.startswith("ITEM_"):
        e = series(pack, "c", date, eps, topic_arg)
    elif name.startswith("FEED_"):
        e = feed(pack, date, topic_arg)
    else:
        skip(f"{pack.name}: 사이트에 넣지 않는 팩")
    ids = [x["id"] for x in eps]
    if e["id"] in ids:
        eps[ids.index(e["id"])] = e
    else:
        key = lambda x: (x["date"], -ORDER.get(x["id"].split("-")[-1], 9))
        pos = next((k for k, x in enumerate(eps) if key(x) < key(e)), len(eps))
        eps.insert(pos, e)
    with open(LOOKS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("OK", e["id"], e["title"], e.get("yt", "(yt 없음)"))


if __name__ == "__main__":
    main()
