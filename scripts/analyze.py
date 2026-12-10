#!/usr/bin/env python3
"""
Korner Tahmin — Analiz motoru
Kural: SADECE TOPLAM KORNER ÜST. ALT tahmin üretilmez.
Model: İki takımın L5/L10 korner üretimi + rakibe verdiği kornerlerden
       beklenen toplam korner → Poisson dağılımı → 8.5/9.5/10.5/11.5 üst olasılıkları.
"""
import json
import os
import math
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=3))
RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw_matches.json")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "predictions.json")

LEAGUE_NAMES = {
    "all": "Çoklu Lig", "eng.1": "Premier League (İngiltere)", "eng.2": "Championship (İngiltere)",
    "eng.3": "League One (İngiltere)", "esp.1": "La Liga (İspanya)", "esp.2": "La Liga 2 (İspanya)",
    "ita.1": "Serie A (İtalya)", "ita.2": "Serie B (İtalya)", "ger.1": "Bundesliga (Almanya)",
    "ger.2": "2. Bundesliga (Almanya)", "fra.1": "Ligue 1 (Fransa)", "fra.2": "Ligue 2 (Fransa)",
    "tur.1": "Süper Lig (Türkiye)", "tur.2": "1. Lig (Türkiye)", "ned.1": "Eredivisie (Hollanda)",
    "por.1": "Primeira Liga (Portekiz)", "bel.1": "Pro League (Belçika)", "gre.1": "Super League (Yunanistan)",
    "bra.1": "Serie A (Brezilya)", "arg.1": "Liga Profesional (Arjantin)", "mex.1": "Liga MX (Meksika)",
    "usa.1": "MLS (ABD)", "jpn.1": "J1 Lig (Japonya)", "kor.1": "K Lig (Güney Kore)",
    "ksa.1": "Süper Lig (Suudi Arabistan)", "uae.1": "Birleşik Arap Emirlikleri",
    "aut.1": "Bundesliga (Avusturya)", "sui.1": "Super League (İsviçre)", "sco.1": " Premiership (İskoçya)",
    "irl.1": "Premier Division (İrlanda)", "dnk.1": "Superliga (Danimarka)", "nor.1": "Eliteserien (Norveç)",
    "swe.1": "Allsvenskan (İsveç)", "fin.1": "Veikkausliiga (Finlandiya)", "pol.1": "Ekstraklasa (Polonya)",
    "cze.1": "1. Liga (Çekya)", "rou.1": "Superliga (Romanya)", "rus.1": "Premier Lig (Rusya)",
    "ukr.1": "Premier Lig (Ukrayna)", "cyp.1": "Kıbrıs", "isr.1": "Ligat Ha'al (İsrail)",
    "svn.1": "Slovenya", "hun.1": "NB I (Macaristan)", "bgr.1": "Bulgarya", "srb.1": "Sırbistan",
    "cro.1": "Hırvatistan",
}


def poisson_p_above(lam, line):
    """P(X > line) — line her zaman .5 bitişli (8.5 → X>=9)"""
    if lam <= 0:
        return 0.0
    k_end = int(line)  # 1 - P(X <= 8)
    p_le = 0.0
    term = math.exp(-lam)
    for k in range(0, k_end + 1):
        if k > 0:
            term *= lam / k
        p_le += term
    return max(0.0, min(1.0, 1.0 - p_le))


def avg(vals):
    vals = [v for v in vals if v is not None]
    return (sum(vals) / len(vals)) if vals else None


def team_rates(hist_side, min_n=5):
    """(for5, agst5, for10, agst10, n10) — veri yoksa None"""
    l10 = hist_side.get("last10", [])
    l5 = hist_side.get("last5", [])
    f10 = [x["for"] for x in l10 if x.get("for") is not None]
    a10 = [x["against"] for x in l10 if x.get("against") is not None]
    f5 = [x["for"] for x in l5 if x.get("for") is not None]
    a5 = [x["against"] for x in l5 if x.get("against") is not None]
    if len(f10) < min_n or len(a10) < min_n:
        return None
    return {
        "for5": avg(f5), "agst5": avg(a5),
        "for10": avg(f10), "agst10": avg(a10),
        "n10": len(f10), "n5": len(f5),
    }


def analyze_match(m, league_of):
    if m.get("state") != "pre":
        return None
    hist = m.get("corner_history") or {}
    if not hist.get("home") or not hist.get("away"):
        return None

    H = team_rates(hist["home"])
    A = team_rates(hist["away"])
    if not H or not A:
        return None

    # Veri güvenliği: korner üretimi yok denecek kadar düşükse ESPN verisi eksik demektir
    if (H["for10"] + H["agst10"]) < 4 or (A["for10"] + A["agst10"]) < 4:
        return {"match": m, "skip": "Veri güvenilmez (korner kayıtları eksik/asgari)"}

    # Beklenen kornerler (L10 ana, L5 ağırlıklı güncel form)
    # Home'un kazanacağı: (home for + away against)/2 ; away'ın: (away for + home against)/2
    def lambdas(fr, ag, fa, aa):
        return (fr + aa) / 2.0, (fa + ag) / 2.0

    hL10, aL10 = lambdas(H["for10"], H["agst10"], A["for10"], A["agst10"])
    hL5, aL5 = lambdas(H["for5"], H["agst5"], A["for5"], A["agst5"])
    lam10 = hL10 + aL10
    lam5 = hL5 + aL5
    lam = 0.6 * lam10 + 0.4 * lam5  # güncel form biraz daha ağır

    if lam < 6 or lam > 16:
        return {"match": m, "skip": f"Beklenen toplam model dışı ({lam:.1f})"}

    probs = {line: poisson_p_above(lam, line) for line in (8.5, 9.5, 10.5, 11.5)}

    # Güven kuralları
    min_n = min(H["n10"], A["n10"])
    form_tension = abs(lam5 - lam10)
    p85 = probs[8.5]

    # Önerilen çizgi: P>=0.60 olan en yüksek çizgi (önce 8.5 şartı ayrıca)
    pick = None
    for line in (11.5, 10.5, 9.5, 8.5):
        if probs[line] >= 0.60:
            pick = line
            break

    confidence = None
    reasons = []
    if p85 >= 0.75 and min_n >= 8 and form_tension <= 1.5:
        confidence = "Yüksek"
    elif p85 >= 0.68 and min_n >= 6:
        confidence = "Orta"
    else:
        confidence = "Düşük"

    reasons.append(f"Son 10: {hist['home']['team']} {H['for10']:.1f} korner kazandı / {H['agst10']:.1f} verdi; "
                   f"{hist['away']['team']} {A['for10']:.1f} kazandı / {A['agst10']:.1f} verdi")
    reasons.append(f"Son 5 form ağırlığı: beklenen {lam5:.1f} vs sezon-10 ort {lam10:.1f} → birleşik {lam:.1f}")
    reasons.append(f"Veri derinliği: {min_n} maç (min takımda)")

    dt = datetime.fromisoformat(m["date"].replace("Z", "+00:00")).astimezone(IST)
    today_ist = datetime.now(IST).date()
    is_today = dt.date() == today_ist

    return {
        "id": m["id"],
        "home": hist["home"]["team"],
        "away": hist["away"]["team"],
        "date_utc": m["date"],
        "kickoff_ist": dt.strftime("%d.%m.%Y %H:%M"),
        "is_today": is_today,
        "league": LEAGUE_NAMES.get(league_of.get(m["id"], ""), league_of.get(m["id"], "")),
        "expected_total": round(lam, 1),
        "expected_range": f"{int(math.floor(lam))}-{int(math.ceil(lam))}",
        "probs": {str(k): round(v * 100) for k, v in probs.items()},
        "pick": pick,
        "pick_prob": round(probs[pick] * 100) if pick else None,
        "confidence": confidence,
        "reasons": reasons,
        "min_data_matches": min_n,
        "form_tension": round(form_tension, 1),
        "rates": {
            "home": {k: (round(v, 1) if isinstance(v, float) else v) for k, v in H.items()},
            "away": {k: (round(v, 1) if isinstance(v, float) else v) for k, v in A.items()},
        },
        "url": f"https://www.espn.com/soccer/match/_/gameId/{m['id']}",
        "skip": None,
    }


def build_league_map():
    """Her event'in hangi lig slug'ından geldiğini yeniden çıkar (hızlı scoreboard taraması)"""
    import urllib.request
    UA = {"User-Agent": "Mozilla/5.0"}
    mapping = {}
    # "all" önce gelmesin: spesifik lig slug'ı varsa o kazansın
    slugs = [s for s in LEAGUE_NAMES if s != "all"] + ["all"]
    for slug in slugs:
        try:
            req = urllib.request.Request(
                f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard", headers=UA)
            with urllib.request.urlopen(req, timeout=12) as r:
                data = json.load(r)
            for e in data.get("events", []):
                if slug == "all":
                    mapping.setdefault(e["id"], slug)
                else:
                    mapping[e["id"]] = slug
        except Exception:
            continue
    return mapping


def resolve_league_from_summary(event_id):
    """'all' akışındaki maçlar için summary'den lig adını çek"""
    import urllib.request
    UA = {"User-Agent": "Mozilla/5.0"}
    try:
        req = urllib.request.Request(
            f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={event_id}", headers=UA)
        with urllib.request.urlopen(req, timeout=12) as r:
            s = json.load(r)
        name = s.get("header", {}).get("season", {}).get("name", "")
        return name or None
    except Exception:
        return None


def main():
    raw = json.load(open(RAW))
    print("Lig eşlemesi alınıyor...")
    league_of = build_league_map()
    print(f"{len(league_of)} maç eşleşti")

    results = []
    for m in raw["matches"]:
        r = analyze_match(m, league_of)
        if r:
            results.append(r)

    # "all"/bilinmeyen ligli analiz edilmiş maçlar için summary'den lig adını tamamla
    for r in results:
        if r.get("skip"):
            continue
        if r["league"] in ("Çoklu Lig", "", None):
            full = resolve_league_from_summary(r["id"])
            if full:
                r["league"] = full
                print(f"  lig düzeltildi: {r['home']} - {r['away']} -> {full}")

    eligible = [r for r in results if not r.get("skip")]
    skipped = [r for r in results if r.get("skip")]

    # Sadece GÜVENLİ üst tahminler: pick var ve güven Düşük değil, ya da p85>=0.68
    confident = [r for r in eligible
                 if r["pick"] and r["confidence"] in ("Yüksek", "Orta")]
    confident.sort(key=lambda r: (r["confidence"] != "Yüksek", -r["pick_prob"]))

    # === GÜN FİLTRESİ: tahminler SADECE bugünün maçlarından ===
    today_ist = datetime.now(IST).date()
    today_all = [r for r in results if r.get("is_today")]           # bugünün analiz edilen maçları
    today_eligible = [r for r in eligible if r.get("is_today")]
    today_confident = [r for r in confident if r.get("is_today")]

    top3 = today_confident[:3]
    best = top3[0] if top3 else None

    # Günün taranan maç sayısı (ham veride bugünün tarihindeki tüm maçlar)
    today_scanned = 0
    for m in raw["matches"]:
        try:
            d = datetime.fromisoformat(m["date"].replace("Z", "+00:00")).astimezone(IST)
            if d.date() == today_ist:
                today_scanned += 1
        except Exception:
            pass

    out = {
        "generated_at": datetime.now(IST).isoformat(),
        "today": today_ist.isoformat(),
        "model": "Poisson(L5+L10 birleşik korner üretimi) — SADECE ÜST",
        "counts": {
            "scanned": len(raw["matches"]),
            "today_scanned": today_scanned,
            "analyzed": len(results),
            "eligible": len(eligible),
            "confident": len(confident),
            "skipped": len(skipped),
            "today_analyzed": len(today_all),
            "today_eligible": len(today_eligible),
            "today_confident": len(today_confident),
        },
        "top3": top3,
        "best_pick": best,
        "all_eligible": sorted(eligible, key=lambda r: -(r["pick_prob"] or 0)),
        "today_eligible": sorted(today_eligible, key=lambda r: -(r["pick_prob"] or 0)),
        "skipped": [{"name": r["match"]["name"], "reason": r["skip"]} for r in skipped],
        "limitations": [
            "Korner verileri ESPN açık API'sinden; bazı liglerde eksik kayıt olabilir (bu maçlar elendi).",
            "H2H (karşılıklı maç) korner geçmişi bu veri setinde YOK — modül hesaba katılmadı.",
            "Sakat/cezalı listesi ESPN API'sinde yapısal olarak yok — üst 3 maç için ayrıca manuel araştırma yapılır.",
            "Olasmalar model çıktısıdır; bahis garantisi değildir.",
        ],
    }
    with open(OUT, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"Kaydedildi: {OUT}")

    # Yayınlanan tahminleri geçmişe otomatik ekle (sonuç takibi için)
    HIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "history.json")
    try:
        hist = json.load(open(HIST))
    except FileNotFoundError:
        hist = {"published": [], "results": []}
    new_picks = []
    for t in top3:
        new_picks.append({
            "id": t["id"], "home": t["home"], "away": t["away"],
            "kickoff_ist": t["kickoff_ist"], "league": t["league"],
            "pick": t["pick"], "pick_prob": t["pick_prob"],
            "confidence": t["confidence"], "expected_range": t["expected_range"],
            "url": t["url"],
        })
    # Aynı maç (isimle) zaten kayıtlıysa tekrarlama — id'li/id'siz kayıt karışmasın
    existing = {f"{p.get('home')} - {p.get('away')}"
                for y in hist.get("published", []) for p in y.get("picks", [])}
    fresh = [p for p in new_picks if f"{p['home']} - {p['away']}" not in existing]
    if fresh:
        hist.setdefault("published", []).append({
            "published_at": datetime.now(IST).isoformat(),
            "note": f"Analiz: {len(fresh)} tahmin",
            "picks": fresh,
        })
        with open(HIST, "w") as f:
            json.dump(hist, f, ensure_ascii=False, indent=1)
        print(f"Geçmişe {len(fresh)} tahmin kaydedildi")

    print(f"\nTüm günler: {out['counts']['scanned']} taranan | "
          f"BUGÜN ({today_ist}): {today_scanned} maç tarandı → "
          f"{out['counts']['today_analyzed']} analiz → "
          f"{out['counts']['today_eligible']} uygun → "
          f"{out['counts']['today_confident']} güvenli")
    print(f"Elelenen: {out['counts']['skipped']}")
    print("\n=== BUGÜNÜN EN GÜVENİLİR 3 MAÇI ===")
    for i, t in enumerate(top3, 1):
        print(f"{i}. {t['home']} - {t['away']} | {t['kickoff_ist']} | {t['league']}")
        print(f"   Tahmin: {t['pick']} ÜST | %{t['pick_prob']} | Beklenen: {t['expected_range']} | Güven: {t['confidence']}")
    if not top3:
        print("BUGÜN İÇİN YETERLİ GÜVEN YOK – bugünün maçlarında eşik geçen tahmin bulunamadı.")


if __name__ == "__main__":
    main()
