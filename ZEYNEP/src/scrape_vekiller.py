"""
ZEYNEP — Adım 4: Wikipedia'dan 28. Dönem Milletvekili Listesi

https://tr.wikipedia.org/wiki/TBMM_28._dönem_milletvekilleri_listesi
adresindeki tablodan vekil adı, parti, seçim bölgesi ve cinsiyet bilgilerini çeker.
Tablo rowspan yapısını doğru ayrıştırır (il ve parti rowspan kullanır).

Çalıştır: python src/scrape_vekiller.py
Çıktı:    vekiller.csv
Gereksinim: pip install requests beautifulsoup4
"""

import csv
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://tr.wikipedia.org/wiki/TBMM_28._d%C3%B6nem_milletvekilleri_listesi"
CIKTI = Path(__file__).parent.parent / "vekiller.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (TBMM Research Bot)"}

PARTI_MAP = {
    "Adalet ve Kalkınma Partisi": "AK Parti",
    "Cumhuriyet Halk Partisi": "CHP",
    "Milliyetçi Hareket Partisi": "MHP",
    "Halkların Demokratik Partisi": "HDP",
    "Halkların Eşitlik ve Demokrasi Partisi": "DEM Parti",
    "Halkların Eşitlik ve Demokrasi Partisi (HEDEP)": "DEM Parti",
    "İYİ Parti": "İYİ Parti",
    "Demokratik Parti": "DP",
    "Bağımsız": "Bağımsız",
    "Yeni Yol": "Yeni Yol",
    "Demokratik Sol Parti": "DSP",
    "Türkiye İşçi Partisi": "TİP",
    "Yeniden Refah Partisi": "Yeniden Refah",
}

KADIN_SONEKLER = (
    "ş", "e", "a", "nur", "gül", "aye", "iye", "han",
    "naz", "sen", "lin", "lem", "can", "yan",
)


def cinsiyet_tahmin(ad: str) -> str:
    ilk = ad.strip().split()[0].lower() if ad.strip() else ""
    for s in KADIN_SONEKLER:
        if ilk.endswith(s):
            return "Kadın"
    return "Erkek"


def parse_table_with_rowspan(tablo) -> list[dict]:
    """Rowspan'i doğru yöneten tablo ayrıştırıcı."""
    rows = tablo.find_all("tr")[1:]  # başlık satırını atla
    carry: dict[int, tuple[int, str]] = {}  # col -> (remaining, value)
    grid = []

    for row in rows:
        cells = list(row.find_all(["td", "th"]))
        new_cells: list[tuple[int, str]] = []
        cc = 0
        qi = 0

        while True:
            if cc in carry and carry[cc][0] > 0:
                new_cells.append((cc, carry[cc][1]))
                carry[cc] = (carry[cc][0] - 1, carry[cc][1])
                if carry[cc][0] == 0:
                    del carry[cc]
                cc += 1
            elif qi < len(cells):
                cell = cells[qi]
                qi += 1
                val = cell.get_text(strip=True)
                rs = int(cell.get("rowspan", 1))
                new_cells.append((cc, val))
                if rs > 1:
                    carry[cc] = (rs - 1, val)
                cc += 1
            else:
                break

        grid.append(new_cells)

    return grid


def main():
    print(f"Wikipedia'dan çekiliyor: {URL}")
    try:
        r = requests.get(URL, headers=HEADERS, timeout=20)
        r.raise_for_status()
        r.encoding = "utf-8"
    except Exception as e:
        print(f"HATA: {e}")
        return

    soup = BeautifulSoup(r.text, "html.parser")
    tablolar = soup.find_all("table", class_=re.compile("wikitable"))

    # Tablo 5 (687 satır): Seçim bölgesi | Milletvekili | Seçildiği parti | Değişiklik
    tablo = None
    for t in tablolar:
        rows = t.find_all("tr")
        if len(rows) > 600:
            tablo = t
            break

    if tablo is None:
        print("Milletvekili tablosu bulunamadı.")
        return

    grid = parse_table_with_rowspan(tablo)

    vekiller = []
    seen: set[tuple[str, str]] = set()

    for row_cells in grid:
        col_map = dict(row_cells)
        sehir = col_map.get(0, "").strip()
        vekil = col_map.get(1, "").strip()
        parti_tam = col_map.get(3, col_map.get(2, "")).strip()

        if not vekil or len(vekil) < 3:
            continue
        if vekil in ("Milletvekili", "Seçim bölgesi"):
            continue

        anahtar = (vekil.upper(), sehir)
        if anahtar in seen:
            continue
        seen.add(anahtar)

        parti = PARTI_MAP.get(parti_tam, parti_tam)

        vekiller.append({
            "vekil_adi": vekil.upper().strip(),
            "parti": parti,
            "sehir": sehir,
            "cinsiyet": cinsiyet_tahmin(vekil),
            "dogum_yili": None,
            "egitim": None,
            "meslek": None,
        })

    if not vekiller:
        print("Vekil bulunamadı.")
        return

    alanlar = ["vekil_adi", "parti", "sehir", "cinsiyet", "dogum_yili", "egitim", "meslek"]
    with open(CIKTI, "w", encoding="utf-8", newline="") as f:
        yazar = csv.DictWriter(f, fieldnames=alanlar)
        yazar.writeheader()
        yazar.writerows(vekiller)

    print(f"Toplam vekil: {len(vekiller)}")
    print(f"Çıktı: {CIKTI}")


if __name__ == "__main__":
    main()
