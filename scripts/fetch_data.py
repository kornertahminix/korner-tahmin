#!/usr/bin/env python3
"""
Korner Tahmin — Veri çekici (ESPN açık API)
1. Günün tüm maçlarını çeker (dünya geneli)
2. Yaklaşan maçlar için iki takımın son 5/10 maç korner ortalamalarını çeker
3. Bitmiş maçlarda gerçek korner verisini çeker
4. JSON olarak kaydeder
"""
import json
import os
import urllib.request
import urllib.error
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"


def get(url, retries=2):
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.load(r)
        except Exception as e:
            if i == retries:
                print(f"  !! başarısız: {url[:90]} -> {e}")
                return None


# ESPN lig slug'lari — "all" akışının atladığı ligler için ayrıca çekeriz
LEAGUES = [
    "all",
    "eng.1", "eng.2", "eng.3",
    "esp.1", "esp.2",
    "ita.1", "ita.2",
    "ger.1", "ger.2",
    "fra.1", "fra.2",
    "tur.1", "tur.2",
    "ned.1", "por.1", "bel.1", "gre.1",
    "bra.1", "arg.1", "mex.1", "usa.1",
    "jpn.1", "kor.1", "ksa.1", "uae.1",
    "aut.1", "sui.1", "sco.1", "irl.1",
    "dnk.1", "nor.1", "swe.1", "fin.1",
    "pol.1", "cze.1", "rou.1", "rus.1",
    "ukr.1", "cyp.1", "isr.1", "svn.1",
    "hun.1", "bgr.1", "srb.1", "cro.1",
]


def scoreboard():
    """Günün tüm maçları — 'all' + ayrı lig akışları birleştirilir"""
    seen = {}
    for lg in LEAGUES:
        data = get(f"{BASE}/{lg}/scoreboard")
        if not data:
            continue
        for e in data.get("events", []):
            seen[e["id"]] = e
    return {"events": list(seen.values())}


def summary(event_id):
    return get(f"{BASE}/all/summary?event={event_id}")


def team_schedule(team_id, season=2026):
    return get(f"{BASE}/all/teams/{team_id}/schedule?season={season}")


def extract_corners_from_summary(s):
    """Bitmiş maçın kornerlerini al"""
    out = {}
    for t in s.get("boxscore", {}).get("teams", []):
        name = t.get("team", {}).get("displayName")
        for st in t.get("statistics", []):
            if (st.get("name", "") + st.get("label", "")).lower().find("corner") >= 0:
                try:
                    out[name] = int(st.get("displayValue", "0"))
                except ValueError:
                    out[name] = None
    return out


def team_corner_history(team_id, n=10):
    """Takımın son n bitmiş maçındaki kornerleri (kendi + rakip)"""
    sched = team_schedule(team_id)
    if not sched:
        return []
    games = []
    now = datetime.now(timezone.utc)
    for e in sched.get("events", []):
        state = e.get("status", {}).get("type", {}).get("state", "")
        # state alan bazen None gelir — tarihe de bakarak bitmiş maçları seç
        d = e.get("date", "")
        past = False
        if state == "post":
            past = True
        elif d:
            try:
                past = datetime.fromisoformat(d.replace("Z", "+00:00")) < now
            except ValueError:
                past = False
        if not past:
            continue
        games.append(e)
        if len(games) >= n:
            break
    results = []
    for e in games:
        s = summary(e["id"])
        if not s:
            continue
        corners = extract_corners_from_summary(s)
        if not corners:
            continue
        # bu takımın adını bul
        teams_info = []
        for c in s.get("boxscore", {}).get("teams", []):
            teams_info.append(c.get("team", {}).get("displayName"))
        if len(teams_info) != 2:
            continue
        # skor
        score = None
        for c in s.get("header", {}).get("competitions", [{}])[0].get("competitors", []):
            pass
        own, opp = None, None
        # team id ile eşleştir
        for c in s.get("boxscore", {}).get("teams", []):
            tid = str(c.get("team", {}).get("id"))
            nm = c.get("team", {}).get("displayName")
            if tid == str(team_id):
                own = corners.get(nm)
                opp_name = [x for x in teams_info if x != nm]
                opp = corners.get(opp_name[0]) if opp_name else None
        if own is not None:
            results.append({"match": e.get("name"), "date": e.get("date"),
                            "for": own, "against": opp})
    return results


def main():
    print("=== Günün maçları çekiliyor (ESPN dünya geneli) ===")
    sb = scoreboard()
    events = sb.get("events", [])
    print(f"Toplam maç: {len(events)}")

    out = {"fetched_at": datetime.now(timezone.utc).isoformat(), "matches": []}

    for i, e in enumerate(events):
        eid = e["id"]
        name = e.get("name", "")
        state = e.get("status", {}).get("type", {}).get("state", "")
        date = e.get("date", "")
        print(f"[{i+1}/{len(events)}] {name} ({state})")

        rec = {"id": eid, "name": name, "date": date, "state": state,
               "leagues": [], "home": None, "away": None,
               "corners_final": None, "odds": None}

        s = summary(eid)
        if not s:
            out["matches"].append(rec)
            continue

        # lig bilgisi
        for l in s.get("meta", {}).get("event", []) if isinstance(s.get("meta", {}).get("event"), list) else []:
            pass
        # header'dan lig/competitors
        comp = s.get("header", {}).get("competitions", [{}])[0]
        for c in comp.get("competitors", []):
            side = c.get("homeAway")
            t = c.get("team", {})
            entry = {"id": t.get("id"), "name": t.get("displayName")}
            if side == "home":
                rec["home"] = entry
            else:
                rec["away"] = entry

        # odds
        odds = s.get("odds", [])
        if odds:
            rec["odds"] = [{"details": o.get("details"), "overUnder": o.get("overUnder"),
                            "provider": o.get("provider", {}).get("name")} for o in odds[:3]]

        # bitmişse gerçek kornerler
        if state == "post":
            rec["corners_final"] = extract_corners_from_summary(s)
            print(f"    korner: {rec['corners_final']}")
            out["matches"].append(rec)
            continue

        # yaklaşan maç: takımların korner geçmişi (son 10 çek, 5'i oradan böl)
        hist = {}
        for side in ("home", "away"):
            t = rec[side]
            if not t or not t.get("id"):
                continue
            h10 = team_corner_history(t["id"], n=10)
            h5 = h10[:5]
            hist[side] = {"team": t["name"], "last5": h5, "last10": h10}
            f5 = [x["for"] for x in h5 if x["for"] is not None]
            a5 = [x["against"] for x in h5 if x["against"] is not None]
            f10 = [x["for"] for x in h10 if x["for"] is not None]
            a10 = [x["against"] for x in h10 if x["against"] is not None]
            m5 = f"{sum(f5)/len(f5):.1f}" if f5 else "?"
            a5m = f"{sum(a5)/len(a5):.1f}" if a5 else "?"
            m10 = f"{sum(f10)/len(f10):.1f}" if f10 else "?"
            a10m = f"{sum(a10)/len(a10):.1f}" if a10 else "?"
            print(f"    {t['name']}: L5 ort {m5} for / {a5m} against | "
                  f"L10 ort {m10} for / {a10m} against")
        rec["corner_history"] = hist
        out["matches"].append(rec)

    os.makedirs(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"), exist_ok=True)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw_matches.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"\nKaydedildi: data/raw_matches.json ({len(out['matches'])} maç)")


if __name__ == "__main__":
    main()
