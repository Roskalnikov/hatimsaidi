"""Turn a YouTube description into a short summary and a list of chapters.

The summary is the opening paragraphs, up to the chapter list, the sources,
the hashtags or the first link. Chapters are lines that start with a time
such as 12:50 or 1:02:03.
"""
import re

TS = re.compile(r"^\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\s*[-–—:]?\s*(.+)$")
STOP = re.compile(r"^\s*(?:⏱|📌|📚|💬|⚠|#|-|•)|فصول الحلقة|^\s*الفصول|المراجع|المصادر|مصادر|حلقات السلسلة|إيقاع القناة")
HIDDEN = re.compile(r"[​-‏‪-‮⁦-⁩ ]")


def tidy(s):
    s = HIDDEN.sub(" ", s)
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r" *\n *", "\n", s).strip()


def seconds(h, m, s):
    return int(h or 0) * 3600 + int(m) * 60 + int(s)


def parse(text, max_len=520):
    text = tidy(text or "")
    summary = []
    for line in text.split("\n"):
        if not line:
            continue
        if TS.match(line) or STOP.search(line) or re.search(r"https?://", line):
            break
        summary.append(line)
    while summary and (summary[-1].endswith(":") or summary[-1].count("(") > summary[-1].count(")")):
        summary.pop()
    s = "\n".join(summary)
    if len(s) > max_len:
        cut = s[:max_len]
        k = max(cut.rfind("."), cut.rfind("؟"), cut.rfind("\n"))
        s = cut[:k + 1].strip() if k > 200 else cut.rsplit(" ", 1)[0] + "…"
    chapters = []
    for line in text.split("\n"):
        m = TS.match(line)
        if not m:
            continue
        title = re.sub(r"^(?:\d{1,2}:)?\d{1,2}:\d{2}\s*:\s*", "", m.group(4)).strip()
        if title:
            chapters.append([seconds(*m.group(1, 2, 3)), title])
    return s, chapters
