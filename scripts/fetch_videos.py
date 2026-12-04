#!/usr/bin/env python3
"""Add new long videos from the channel's public YouTube feeds to data/videos.json.

The GitHub Action runs this every few hours, then rebuilds the site.
- New uploads come from the channel's long-video feed (Shorts are left out).
- Series come from the playlists listed in data/series.json: a video added to
  a playlist on YouTube moves into that series on the site.
- Durations: YouTube's feeds don't give them. If the repository has a secret
  named YT_API_KEY (a free YouTube Data API key), they are filled in; without
  it, new videos simply show no duration.
On any network problem the list is left as it was, so the site still builds.

Test without network:  python scripts/fetch_videos.py --offline feed.xml
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from describe import parse  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}
FEED = "https://www.youtube.com/feeds/videos.xml?"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; site-builder)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def utc(stamp):
    """2026-12-02T14:30:27+00:00 -> 2026-12-02T14:30:27Z"""
    return re.sub(r"(\.\d+)?\+00:00$", "Z", stamp.strip())


def entries(xml_bytes):
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.findall("a:entry", NS):
        vid = (e.findtext("yt:videoId", namespaces=NS) or "").strip()
        link = e.find("a:link[@rel='alternate']", NS)
        out.append({
            "id": vid,
            "title": (e.findtext("a:title", namespaces=NS) or "").strip(),
            "published": utc(e.findtext("a:published", namespaces=NS) or ""),
            "short": link is not None and "/shorts/" in link.get("href", ""),
            "description": e.findtext("m:group/m:description", namespaces=NS) or "",
        })
    return [x for x in out if x["id"]]


def iso_seconds(d):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    days, h, mi, s = (int(x or 0) for x in m.groups())
    return days * 86400 + h * 3600 + mi * 60 + s


def durations(ids, key):
    found = {}
    for i in range(0, len(ids), 50):
        q = urllib.parse.urlencode({"part": "contentDetails", "id": ",".join(ids[i:i + 50]), "key": key})
        data = json.loads(get("https://www.googleapis.com/youtube/v3/videos?" + q))
        for item in data.get("items", []):
            found[item["id"]] = iso_seconds(item["contentDetails"].get("duration"))
    return found


def main(argv):
    site = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))
    series = json.loads((ROOT / "data/series.json").read_text(encoding="utf-8"))
    path = ROOT / "data/videos.json"
    videos = json.loads(path.read_text(encoding="utf-8"))
    by_id = {v["id"]: v for v in videos}
    hide = set(series.get("hide", []))
    offline = argv[2] if len(argv) > 2 and argv[1] == "--offline" else None
    channel = site["channel_id"]

    uploads = []
    if offline:
        uploads = entries(Path(offline).read_bytes())
    else:
        try:
            # UULF... is YouTube's list of the channel's long videos (no Shorts, no lives)
            uploads = entries(get(FEED + "playlist_id=UULF" + channel[2:]))
        except Exception as ex:  # fall back to the full channel feed
            print("long-video feed unavailable:", ex)
            try:
                uploads = entries(get(FEED + "channel_id=" + channel))
            except Exception as ex2:
                print("channel feed unavailable:", ex2)

    added, renamed = [], 0
    for e in uploads:
        if e["short"] or e["id"] in hide:
            continue
        v = by_id.get(e["id"])
        if v is None:
            v = {"id": e["id"], "title": e["title"], "published": e["published"], "seconds": None, "playlists": []}
            by_id[e["id"]] = v
            added.append(e["id"])
        elif e["title"] and v["title"] != e["title"]:
            v["title"] = e["title"]
            renamed += 1
        if "summary" not in v and e["description"]:
            v["summary"], v["chapters"] = parse(e["description"])

    moved = 0
    if not offline:
        for p in series["playlists"]:
            try:
                ids = [x["id"] for x in entries(get(FEED + "playlist_id=" + p["id"]))]
            except Exception as ex:
                print("playlist", p["key"], "unavailable:", ex)
                continue
            for i in ids:
                v = by_id.get(i)
                if v is not None and p["key"] not in v["playlists"]:
                    v["playlists"].append(p["key"])
                    moved += 1

    key = os.environ.get("YT_API_KEY", "").strip()
    missing = [v["id"] for v in by_id.values() if v.get("seconds") is None]
    if key and missing and not offline:
        try:
            for i, s in durations(missing, key).items():
                by_id[i]["seconds"] = s
        except Exception as ex:
            print("durations unavailable:", ex)

    out = sorted(by_id.values(), key=lambda v: v["published"], reverse=True)
    text = "[\n" + ",\n".join(json.dumps(v, ensure_ascii=False) for v in out) + "\n]\n"
    if text != path.read_text(encoding="utf-8"):
        path.write_text(text, encoding="utf-8")
    print(f"{len(added)} new, {renamed} renamed, {moved} playlist moves, {len(out)} videos in all")


if __name__ == "__main__":
    main(sys.argv)
