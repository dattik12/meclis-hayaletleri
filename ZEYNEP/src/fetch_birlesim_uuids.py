"""
ZEYNEP — Ön Adım: TBMM Birleşim UUID Listesini Çek

scrape_all_tutanaklar.py, her birleşimi UUID üzerinden erişiyor.
Bu script önce TBMM'nin listing API'sinden dönem 28'in tüm
birleşim UUID'lerini çekip birlesim_uuids.json'a yazar.

Çalıştır: python src/fetch_birlesim_uuids.py
Çıktı:    birlesim_uuids.json  (ZEYNEP klasöründe)
Süre:     ~1-2 dakika
"""

import json
import time
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

CIKTI = Path(__file__).parent.parent / "birlesim_uuids.json"

DONEM = 28
MAX_YASAMA_YILI = 5   # 28. Dönem en fazla 5 yasama yılı sürer

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "tr-TR,tr;q=0.9",
}

# TBMM modern site — tutanak listeleme endpoint'leri
# NOT: query param adları "Donem" / "YasamaYili" (büyük harf), "donemNo"/"yasmaYiliNo" DEĞİL.
# Yanlış param adı WAF tarafından "Request Rejected" ile engelleniyor.
LIST_URL   = "https://www.tbmm.gov.tr/Tutanaklar/DoneminTutanakMetinleri"
DETAIL_URL = "https://www.tbmm.gov.tr/Tutanaklar/Tutanak"

# UUID formatı: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def fetch_yy_page(session: requests.Session, yy: int) -> str | None:
    """Belirli bir yasama yılına ait birleşim listesi HTML'ini döndür."""
    params = {"Donem": DONEM, "YasamaYili": yy}
    try:
        r = session.get(LIST_URL, params=params, timeout=20, headers=HEADERS)
        if r.status_code == 200 and len(r.text) > 500 and "Request Rejected" not in r.text:
            return r.text
    except Exception as e:
        print(f"  YY{yy} sayfa hatası: {e}")
    return None


def extract_uuids_from_html(html: str) -> list[str]:
    """HTML listesinden birleşim UUID'lerini çıkar."""
    uuids = []
    soup = BeautifulSoup(html, "html.parser")

    # Tutanak bağlantıları: href="/Tutanaklar/Tutanak?Id=UUID"
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "Tutanak?Id=" in href or "tutanak?id=" in href.lower():
            m = UUID_RE.search(href)
            if m:
                uuids.append(m.group(0))

    # Alternatif: data-id attribute
    if not uuids:
        for tag in soup.find_all(attrs={"data-id": UUID_RE}):
            uuids.append(tag["data-id"])

    # Alternatif: onclick içinde UUID
    if not uuids:
        for tag in soup.find_all(onclick=True):
            m = UUID_RE.search(tag["onclick"])
            if m:
                uuids.append(m.group(0))

    return list(dict.fromkeys(uuids))   # deduplicate, sıra koru


def fetch_api_json(session: requests.Session, yy: int) -> list[str]:
    """TBMM JSON API varsa dene (bazı dönemlerde mevcut)."""
    endpoints = [
        f"https://www.tbmm.gov.tr/api/tutanak/getList?donemNo={DONEM}&yyNo={yy}",
        f"https://www.tbmm.gov.tr/api/GkTutanak/GetList?donemNo={DONEM}&yasmaYiliNo={yy}",
    ]
    for url in endpoints:
        try:
            r = session.get(url, timeout=15, headers=HEADERS)
            if r.status_code == 200:
                data = r.json()
                # JSON yanıtta UUID içeren alanları bul
                uuids = []
                items = data if isinstance(data, list) else data.get("data", data.get("items", []))
                for item in items:
                    if isinstance(item, dict):
                        for key in ("id", "Id", "uuid", "birlesimId"):
                            val = item.get(key, "")
                            if UUID_RE.match(str(val)):
                                uuids.append(str(val))
                                break
                if uuids:
                    return uuids
        except Exception:
            continue
    return []


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    sonuc: dict[str, list[str]] = {}
    toplam = 0

    print("=" * 60)
    print(f"TBMM {DONEM}. Dönem Birleşim UUID Toplayıcı")
    print("=" * 60)

    for yy in range(1, MAX_YASAMA_YILI + 1):
        print(f"\nYasama Yılı {yy} taranıyor...")

        # Önce JSON API dene
        uuids = fetch_api_json(session, yy)

        # Yoksa HTML parse et
        if not uuids:
            html = fetch_yy_page(session, yy)
            if html:
                uuids = extract_uuids_from_html(html)

        if not uuids:
            print(f"  YY{yy}: UUID bulunamadı — dönem burada bitmiş olabilir, duruyorum.")
            break

        sonuc[str(yy)] = uuids
        toplam += len(uuids)
        print(f"  YY{yy}: {len(uuids)} birleşim UUID bulundu")
        time.sleep(1.0)

    if not sonuc:
        print("\nHİÇ UUID BULUNAMADI.")
        print("Olası nedenler:")
        print("  1. TBMM sitesi bağlantı kesti → tekrar dene")
        print("  2. URL yapısı değişti → TBMM sitesini manuel kontrol et")
        print("  3. VPN / güvenlik duvarı engeli")
        return

    CIKTI.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"TAMAMLANDI")
    print(f"  Yasama yılı sayısı : {len(sonuc)}")
    print(f"  Toplam birleşim    : {toplam}")
    print(f"  Çıktı              : {CIKTI}")
    print(f"\nSıradaki adım: python src/scrape_all_tutanaklar.py")


if __name__ == "__main__":
    main()
