#!/usr/bin/env python3
"""Üst 3 maç için manuel araştırılan sakat/cezalı bilgilerini predictions.json'a işler."""
import json
import os

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "predictions.json")

INJURIES = {
    "401878749": None,  # yer tutucu (Fulham-TOT bugün, gerekirse)
    # Ajax - Den Bosch (espn id'si predictions içindeki url'den okunur, anahtar: maç adı)
}

# Maç adına göre (daha stabil)
INJ_BY_MATCH = {
    "Ajax Amsterdam - FC Den Bosch": {
        "injuries": (
            "AJAX: Mokio sakat; Marcos Leonardo ve Wijndal kadro dışı (sakat). "
            "Klaassen ve Brandt dinlendirildi/rotasyon; 17 yaşlı Abdalla ilk 11. "
            "Berghuis ilk 11'de. Kanatta Ouazane, forvet Tolu. "
            "DEN BOSCH: Önemli eksik yok; tam kadro."
        ),
        "impact": (
            "Ajax B'ye yakın bir kadroyla ama kanat-kanat hücum (Berghuis, Ouazane, Gaaei) "
            "devrede; rakip de düşük ligden ve savunması zayıf (son maçta 6-2 yedi) — "
            "korner üretimi için OLUMSUZ/olumsuz etki YOK, beklenti yüksek kalır."
        ),
        "sources": [
            "https://www.voetbalzone.nl/nieuws/ajax-begint-met-zeventienjarige-basisdebutant-in-knvb-beker-marcos-leonardo-ontbreekt/blt39b2400a6a9d19ee",
            "https://globalsportsarchive.com/en/soccer/match/2026-12-03/afc-ajax-vs-fc-den-bosch/4579476/overview",
        ],
    },
    "Celtic - St Johnstone": {
        "injuries": (
            "CELTIC: Johnston (hamstring), Baur (ayak bileği), Osmand (hamstring) yok; "
            "Høgh ve Nygren dönme aşamasında. Forvette Durán formda (16 maçta 11 gol). "
            "ST JOHNSTONE: Gullan, Boyes, Álvarez, Mitchell yok (Mitchell sezonu kapattı)."
        ),
        "impact": (
            "Celtic'in kanat bekleri değişse de Tierney-Ralston hücuma destek veren bekler; "
            "St Johnstone deplasmanda maç başına çok korner yiyor (L10: 8.3 korner yedi) — "
            "beklentiyi OLUMSUZ etkileyen eksik yok, üst beklentisi güçleniyor."
        ),
        "sources": [
            "https://www.sportsmole.co.uk/football/celtic/preview/celtic-vs-st-johnstone-prediction-team-news-lineups_610423.html",
            "https://www.fotmob.com/en-GB/matches/st-johnstone-vs-celtic/2spihd",
        ],
    },
    "Aberdeen - Dundee United": {
        "injuries": (
            "ABERDEEN: Palaversa, Cadden, Ronan, Gyamfi, Tobers, Mayo, Knoester, Lyons yok "
            "(8 eksik — büyük kayıp, özellikle orta saha ve bek rotasyonu). "
            "DUNDEE UNITED: Farrugia yok (kasık), Ferry şüpheci (kasık + disiplin sorunu)."
        ),
        "impact": (
            "Aberdeen'in 8 eksiği hücum kalitesini düşürebilir; ancak Dundee United "
            "son 2 maçta 10 gol yedi ve L10'da maç başına 7.7 korner üretiyor. "
            "Aberdeen evinde 7 maçtır Dundee Utd'ye korner üstü mates oynatıyor profili — "
            "net bir OLUMSUZ/olumsuz etki yok; toplam beklenti yine yüksek (11.5 üst makul)."
        ),
        "sources": [
            "https://www.sportsmole.co.uk/football/aberdeen/preview/aberdeen-vs-dundee-utd-prediction-team-news-lineups_610420.html",
            "https://www.livescore.com/en/news/football/scottish-premiership/predictions/scottish-premiership-predictions-all-6-matchday-17-games/",
        ],
    },
    "Dundee - Falkirk": {
        "injuries": (
            "DUNDEE: Halliday, Robertson, Wales, Murray yok; 5 maçlık yenilgi serisi "
            "(son 5 maçta 8-0 dahil ağır mağlubiyetler). "
            "FALKIRK: Spencer, Strain, McCann, Doherty, Nesbitt sakat."
        ),
        "impact": (
            "Her iki takımda da 5'şer eksik — savunma organizasyonları bozuk. "
            "Dundee L10'da maç başına 7.5 korner yiyor (çok yüksek), Falkirk de 5.0 üretiyor. "
            "Korner beklentisi OLUMSUZ etkilenmiyor, aksine savunma zaafları üstü destekliyor."
        ),
        "sources": [
            "https://www.livescore.com/en/news/football/scottish-premiership/predictions/scottish-premiership-predictions-all-6-matchday-17-games/",
            "https://www.sportsmole.co.uk/football/dundee/preview/",
        ],
    },
}


def main():
    d = json.load(open(P))
    # skor tabelasında görünen ama tespit edilemeyen maç yok
    matched = set()
    for key in ("top3", "all_eligible"):
        for m in d.get(key, []):
            name = f"{m['home']} - {m['away']}"
            if name in INJ_BY_MATCH:
                m["injury_report"] = INJ_BY_MATCH[name]
                matched.add(name)
    d["injury_research_note"] = (
        "Sakat/cezalılar üst 3 maç için 3 Des 2026 akşamı manuel olarak "
        "araştırıldı (Sports Mole, FotMob, Voetbalzone, Global Sports Archive, LiveScore)."
    )
    json.dump(d, open(P, "w"), ensure_ascii=False, indent=1)
    print("Eşleşen maçlar:", matched)


if __name__ == "__main__":
    main()
