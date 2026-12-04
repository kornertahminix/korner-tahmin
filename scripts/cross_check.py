#!/usr/bin/env python3
"""
Çapraz doğrulama: bizim tahminlerimiz (predictions.json) ile
VectaScore tahminlerini eşleştirir → eşleşenlere cross_check ekler.
Ayrıca data/vcross.json üretir (site için).
"""
import json
import os
import re
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=3))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRED = os.path.join(ROOT, "data", "predictions.json")
VS = os.path.join(ROOT, "data", "vectascore.json")
OUT = os.path.join(ROOT, "data", "vcross.json")


def norm(s):
    """Karşılaştırma için normalizasyon: küçük harf, aksan/emoji temizle"""
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s]", "", s)
    # yaygın kısaltmalar
    s = s.replace("fc ", "").replace("cf ", "").replace("afc ", "")
    s = re.sub(r"\s+", " ", s)
    return s


def teams_match(ours_home, ours_away, vs_home, vs_away):
    """İki yönlü eşleşme dene (ev/deplasman yer değişmiş olabilir)"""
    oh, oa = norm(ours_home), norm(ours_away)
    vh, va = norm(vs_home), norm(vs_away)
    direct = (oh == vh and oa == va) or (oh == va and oa == vh)
    if direct:
        return True
    # kısmi eşleşme: takım adlarının başı (minimum 4 harf)
    def tok(a, b):
        if len(a) < 4 or len(b) < 4:
            return False
        return a.startswith(b[:6]) or b.startswith(a[:6]) or a in b or b in a
    return (tok(oh, vh) and tok(oa, va)) or (tok(oh, va) and tok(oa, vh))


def parse_vs_pick(pick):
    """'Over 8.5 corners' → 8.5"""
    m = re.search(r"([\d.]+)", pick or "")
    return float(m.group(1)) if m else None


def main():
    if not (os.path.exists(PRED) and os.path.exists(VS)):
        print("predictions.json veya vectascore.json yok")
        return
    pred = json.load(open(PRED))
    vs = json.load(open(VS))
    vs_preds = vs.get("predictions", [])

    results = []
    matched_vs = set()

    for t in pred.get("all_eligible", []):
        best = None
        for i, v in enumerate(vs_preds):
            if i in matched_vs:
                continue
            if teams_match(t["home"], t["away"], v["home"], v["away"]):
                best = (i, v)
                break
        entry = {
            "id": t["id"],
            "home": t["home"],
            "away": t["away"],
            "kickoff_ist": t["kickoff_ist"],
            "league": t["league"],
            "our_pick": t["pick"],
            "our_prob": t["pick_prob"],
            "confidence": t["confidence"],
            "url": t.get("url"),
        }
        if best and t.get("pick") is not None:
            i, v = best
            matched_vs.add(i)
            vs_line = parse_vs_pick(v["pick"])
            # uyum: ikisi de üst çizgisi benzer mi + ikisi de üst mü diyor
            line_gap = abs((vs_line or 0) - t["pick"]) if vs_line else 99
            agrees = v["prob"] >= 55 and t.get("pick_prob") and t["pick_prob"] >= 55
            same_zone = line_gap <= 1.5  # 8.5 vs 9.5 vb. yakın çizgiler
            entry["cross"] = {
                "vs_pick": v["pick"],
                "vs_prob": v["prob"],
                "agrees": bool(agrees and same_zone),
                "double_approved": bool(agrees and same_zone and t["confidence"] in ("Yüksek", "Orta")),
            }
        else:
            if best:
                matched_vs.add(best[0])
            entry["cross"] = None
        results.append(entry)

    double = [r for r in results if r["cross"] and r["cross"]["double_approved"]]
    out = {
        "generated_at": datetime.now(IST).isoformat(),
        "vectascore_count": vs.get("count", 0),
        "matched": sum(1 for r in results if r["cross"]),
        "double_approved": len(double),
        "matches": results,
    }
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"Çapraz kontrol: {out['matched']} eşleşme | "
          f"✅ Çifte onaylı: {len(double)} | VectaScore havuzu: {out['vectascore_count']}")
    for d in double:
        print(f"  ✅ {d['home']} - {d['away']}: biz {d['our_pick']}Ü %d{d['our_prob']}, "
              f"VS {d['cross']['vs_pick']} %{d['cross']['vs_prob']}")


if __name__ == "__main__":
    main()
