#!/usr/bin/env python3
"""
VectaScore korner tahminlerini çeker → data/vectascore.json
Günlük ~80 maçlık "Over 8.5 corners" tahmini + model yüzdesi.
"""
import json
import re
import html as htmllib
import urllib.request
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=3))
OUT = "/home/user/korner-tahmin/data/vectascore.json"
URL = "https://vectascore.com/corners-football-predictions/"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}


def fetch():
    req = urllib.request.Request(URL, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", errors="ignore")


def parse(s):
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S)
    out = []
    for r in rows:
        cells = [htmllib.unescape(re.sub("<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if len(cells) < 5:
            continue
        utc, match, comp, pick, prob = cells[:5]
        if not prob.endswith("%"):
            continue  # başlık satırı
        # "Aurora v Independiente PetroleroMiss · 1-1" → temizle
        match_clean = re.sub(r"(Hit|Miss)\s*·\s*[\d\-–]+\s*$", "", match).strip()
        # "Home v Away" ayrımı
        if " v " in match_clean:
            home, away = match_clean.split(" v ", 1)
        else:
            home, away = match_clean, ""
        # geçmiş sonuç (Hit/Miss) — varsa
        hm = re.search(r"(Hit|Miss)\s*·\s*([\d\-–]+)", match)
        out.append({
            "utc": utc,
            "home": home.strip(),
            "away": away.strip(),
            "league": comp,
            "pick": pick,               # "Over 8.5 corners"
            "prob": int(prob.rstrip("%")),
            "past_result": hm.group(1) if hm else None,
            "past_score": hm.group(2) if hm else None,
        })
    return out


def main():
    try:
        page = fetch()
        preds = parse(page)
    except Exception as e:
        print(f"VectaScore çekilemedi: {e}")
        # önceki veriyi koru
        return None

    data = {
        "fetched_at": datetime.now(IST).isoformat(),
        "source": URL,
        "count": len(preds),
        "predictions": preds,
    }
    with open(OUT, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"VectaScore: {len(preds)} korner tahmini çekildi → {OUT}")
    return data


if __name__ == "__main__":
    main()
