#!/usr/bin/env python3
"""
Sonuç Takipçisi — Yayınlanan tüm tahminlerin gerçek korner sonuçlarını kontrol eder.
Biten maçları data/history.json -> results listesine işler.
Çalıştır: python3 scripts/check_results.py
"""
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=3))
HIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "history.json")
UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except Exception as e:
        print(f"  !! {url[:80]} -> {e}")
        return None


def find_event_id(home, away, raw):
    """Maç adından ESPN event id'sini bul"""
    for m in raw.get("matches", []):
        n = m.get("name", "").lower()
        if home.lower() in n and away.lower() in n:
            return m["id"]
    return None


def main():
    hist = json.load(open(HIST))
    raw = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw_matches.json")))

    # Benzersiz tahminleri topla (id veya isim anahtarı)
    checked = {}
    for r in hist.get("results", []):
        checked[r.get("id") or f"{r['home']}-{r['away']}"] = True

    yeni_sonuc = 0
    for yayin in hist.get("published", []):
        for p in yayin.get("picks", []):
            key = p.get("id") or f"{p['home']}-{p['away']}"
            if key in checked:
                continue
            eid = p.get("id") or find_event_id(p["home"], p["away"], raw)
            if not eid:
                print(f"  id bulunamadı: {p['home']} - {p['away']}")
                continue
            s = get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={eid}")
            if not s:
                continue
            state = s.get("header", {}).get("competitions", [{}])[0].get("status", {}).get("type", {}).get("state", "")
            if state != "post":
                continue  # maç henüz bitmedi

            # gerçek kornerler
            corners = {}
            for tm in s.get("boxscore", {}).get("teams", []):
                for st in tm.get("statistics", []):
                    if "corner" in (st.get("name", "") + st.get("label", "")).lower():
                        try:
                            corners[tm["team"]["displayName"]] = int(st.get("displayValue", "0"))
                        except ValueError:
                            pass
            if not corners:
                print(f"  korner verisi yok: {p['home']} - {p['away']}")
                continue

            total = sum(corners.values())
            won = total > p["pick"]  # 9.5 üst → 10+ ise kazanır

            # skor
            score = ""
            try:
                comp = s["header"]["competitions"][0]
                score = "-".join(c.get("score", "?") for c in comp.get("competitors", []))
            except Exception:
                pass

            hist.setdefault("results", []).append({
                "id": eid, "home": p["home"], "away": p["away"],
                "pick": p["pick"], "pick_prob": p.get("pick_prob"),
                "final_corners": corners, "total": total,
                "won": won, "score": score,
                "checked_at": datetime.now(IST).isoformat(),
            })
            yeni_sonuc += 1
            print(f"  SONUÇ: {p['home']} - {p['away']} | korner {total} | "
                  f"{p['pick']} ÜST -> {'✅ KAZANDI' if won else '❌ KAYBETTİ'}")

    # istatistikleri hesapla
    res = hist.get("results", [])
    kazanan = sum(1 for r in res if r["won"])
    hist["stats"] = {
        "total": len(res),
        "won": kazanan,
        "lost": len(res) - kazanan,
        "rate": round(100 * kazanan / len(res)) if res else None,
        "updated_at": datetime.now(IST).isoformat(),
    }

    with open(HIST, "w") as f:
        json.dump(hist, f, ensure_ascii=False, indent=1)

    st = hist["stats"]
    print(f"\nToplam kontrol edilen: {st['total']} | Kazanan: {st['won']} | "
          f"Kaybeden: {st['lost']} | İsabet: %{st['rate'] if st['rate'] is not None else '-'}")
    if yeni_sonuc == 0:
        print("(yeni biten maç yok — henüz oynanmamış tahminler bekliyor)")


if __name__ == "__main__":
    main()
