"""
ZEYNEP — Tüm TBMM 28. Dönem Tutanaklarını Çek ve Parse Et

www.tbmm.gov.tr adresinden 342 birleşimin HTML tutanaklarını indirir,
konuşmaları ayrıştırır ve birleştirilmiş CSV olarak kaydeder.

Çalıştır: python src/scrape_all_tutanaklar.py
Çıktı:    parsed_speeches_all.csv  (28. Dönem tüm YY)

Tahmini süre: ~25-35 dakika (342 birleşim)
"""

import csv
import json
import re
import time
import random
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT    = Path(__file__).parent.parent
UUID_FILE = ROOT / "birlesim_uuids.json"
CIKTI   = ROOT / "parsed_speeches_all.csv"
CACHE_DIR = ROOT / "html_cache"
CACHE_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": "https://www.tbmm.gov.tr",
}

KONUSMA_PAT = re.compile(
    r"^([A-ZÇĞÖŞÜ][A-ZÇĞÖŞÜa-zçğıöşü\s\.]{2,50}?)\s*\(([^)]{2,40})\)\s*[-–—]\s*(.{10,})",
    re.DOTALL,
)

FILTRE = re.compile(
    r"^(BAŞKAN|KÂTİP|GEÇİCİ BAŞKAN|OTURUM BAŞKANI|BİRİNCİ OTURUM|İKİNCİ OTURUM|"
    r"ÜÇÜNCÜ OTURUM|DÖRDÜNCÜ OTURUM|BEŞİNCİ OTURUM|ALTINCI OTURUM|NUMAN KURTULMUŞ"
    r"|DEVLET BAHÇELİ)",
    re.IGNORECASE,
)

TARIH_PAT = re.compile(r"(\d{1,2})\s*([A-Za-zÇĞİÖŞÜçğıöşü]+)\s*(\d{4})")
BIRLESIM_NO_PAT = re.compile(r"(\d+)\S*\s+Birle.im", re.IGNORECASE | re.UNICODE)
AY_TR = {
    "ocak": "01", "şubat": "02", "mart": "03", "nisan": "04",
    "mayıs": "05", "haziran": "06", "temmuz": "07", "ağustos": "08",
    "eylül": "09", "ekim": "10", "kasım": "11", "aralık": "12",
}


def tarih_coz(text: str) -> str:
    m = TARIH_PAT.search(text[:300])
    if m:
        gun, ay_str, yil = m.group(1), m.group(2).lower(), m.group(3)
        ay = AY_TR.get(ay_str, "00")
        return f"{yil}-{ay}-{gun.zfill(2)}"
    return ""


def birlesim_no_coz(text: str) -> int:
    """HTML başlığından birleşim numarasını çıkar: '34'üncü Birleşim' → 34"""
    m = BIRLESIM_NO_PAT.search(text[:500])
    return int(m.group(1)) if m else 0


def get_cdn_url(birlesim_uuid: str, session: requests.Session, yy: int) -> tuple[str, int]:
    """Birleşim sayfasından CDN HTML URL'ini çek."""
    url = f"https://www.tbmm.gov.tr/Tutanaklar/Tutanak?Id={birlesim_uuid}"
    try:
        r = session.get(url, timeout=20)
        soup = BeautifulSoup(r.content, "html.parser", from_encoding="windows-1254")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "cdn.tbmm.gov.tr" in href and href.endswith(".html") and ("/Tam/" in href or "/Ham/" in href):
                # Birleşim no url'den çıkar: /28/2/114/Tam/ veya /28/4/96/Ham/
                parts = href.split("/")
                try:
                    idx = next(i for i, p in enumerate(parts) if p in ("Tam", "Ham"))
                    birlesim_no = int(parts[idx - 1])
                except (StopIteration, ValueError, IndexError):
                    birlesim_no = 0
                return href, birlesim_no
    except Exception as e:
        print(f"  CDN URL hatası ({birlesim_uuid[:8]}...): {e}")
    return "", 0


def parse_html_tutanak(html_content: bytes, tarih: str, birlesim_no: int, yy: int) -> list[dict]:
    """HTML tutanaktan konuşmaları çıkar."""
    soup = BeautifulSoup(html_content, "html.parser", from_encoding="windows-1254")

    # Sayfanın başından tarih çıkar (eğer boşsa)
    if not tarih:
        full_text = soup.get_text()
        tarih = tarih_coz(full_text)

    kayitlar = []
    son_konusmaci = None

    for p in soup.find_all(["p", "span"]):
        text = p.get_text(separator=" ", strip=True)
        if len(text) < 15:
            continue

        m = KONUSMA_PAT.match(text)
        if not m:
            continue

        ad = m.group(1).strip().upper()
        sehir_raw = m.group(2).strip()
        konusma = m.group(3).strip()

        # (Devamla) → önceki konuşmacıya ekle
        if "devamla" in sehir_raw.lower():
            if son_konusmaci:
                son_konusmaci["konusma_metni"] += " " + konusma
                son_konusmaci["kelime_sayisi"] = len(son_konusmaci["konusma_metni"].split())
            continue

        # Filtrele
        if FILTRE.match(ad):
            continue

        # Kısa usul notları
        if len(konusma.split()) < 5:
            continue

        # Şehir temizle
        sehir = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşü\s]", "", sehir_raw).strip().title()
        if not sehir or len(sehir) < 2:
            continue

        if son_konusmaci:
            kayitlar.append(son_konusmaci)

        son_konusmaci = {
            "vekil_adi": ad,
            "parti": None,
            "sehir": sehir,
            "tarih": tarih,
            "birlesim_no": birlesim_no,
            "yasama_yili": yy,
            "konusma_metni": konusma,
            "kelime_sayisi": len(konusma.split()),
        }

    if son_konusmaci:
        kayitlar.append(son_konusmaci)

    return kayitlar


def main():
    if not UUID_FILE.exists():
        print(f"UUID dosyası bulunamadı: {UUID_FILE}")
        print("Önce birlesim_uuids.json oluşturun.")
        return

    uuids = json.load(open(UUID_FILE))

    print("=" * 60)
    print("TBMM 28. DÖNEM — TÜM TUTANAK SCRAPER")
    print("=" * 60)

    total = sum(len(v) for v in uuids.values())
    print(f"Toplam birleşim: {total}")
    print(f"HTML cache: {CACHE_DIR}")
    print()

    session = requests.Session()
    session.headers.update(HEADERS)

    tum_konusmalar = []
    hata_sayisi = 0

    for yy_str, uuid_list in sorted(uuids.items(), key=lambda x: int(x[0])):
        yy = int(yy_str)
        print(f"\n📅 Yasama Yılı {yy} ({len(uuid_list)} birleşim)")

        for i, birlesim_uuid in enumerate(uuid_list):
            cache_file = CACHE_DIR / f"yy{yy}_{birlesim_uuid[:8]}.html"

            birlesim_no = 0
            tarih = ""

            if cache_file.exists():
                html_content = cache_file.read_bytes()
                page_text = BeautifulSoup(html_content, "html.parser", from_encoding="windows-1254").get_text()[:500]
                birlesim_no = birlesim_no_coz(page_text)
                tarih = tarih_coz(page_text)
            else:
                # 1. CDN URL al
                cdn_url, birlesim_no = get_cdn_url(birlesim_uuid, session, yy)
                if not cdn_url:
                    print(f"  [{i+1}/{len(uuid_list)}] UUID {birlesim_uuid[:8]}... CDN URL alınamadı")
                    hata_sayisi += 1
                    time.sleep(1)
                    continue

                # 2. HTML indir
                try:
                    r2 = session.get(cdn_url, timeout=30)
                    if r2.status_code != 200:
                        print(f"  [{i+1}/{len(uuid_list)}] HTTP {r2.status_code}: {cdn_url[:60]}")
                        hata_sayisi += 1
                        time.sleep(1)
                        continue
                    html_content = r2.content
                    cache_file.write_bytes(html_content)
                except Exception as e:
                    print(f"  [{i+1}/{len(uuid_list)}] İndirme hatası: {e}")
                    hata_sayisi += 1
                    time.sleep(2)
                    continue

                # Sunucuya nazik ol
                time.sleep(random.uniform(0.8, 1.5))

            # 3. Parse et
            konusmalar = parse_html_tutanak(html_content, tarih, birlesim_no, yy)
            tum_konusmalar.extend(konusmalar)

            if (i + 1) % 10 == 0 or i == 0:
                print(f"  [{i+1}/{len(uuid_list)}] YY{yy} B{birlesim_no}: {len(konusmalar)} konuşma (toplam: {len(tum_konusmalar):,})")

    # Deduplikasyon: aynı birleşimde aynı vekil+metin = HTML'de p/span iç içe parse
    # birlesim_no + yasama_yili dahil edilmezse farklı oturumlardaki aynı açılış cümleleri
    # yanlışlıkla silinir
    gorulen = set()
    benzersiz = []
    for k in tum_konusmalar:
        anahtar = (k["vekil_adi"], k["birlesim_no"], k["yasama_yili"], k["konusma_metni"][:150])
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            benzersiz.append(k)

    # Mevcut CSV'de parti bilgisi varsa koru (match_parties.py çıktısını ezme)
    mevcut_parti: dict[tuple, str] = {}
    if CIKTI.exists():
        with open(CIKTI, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("parti") and row["parti"] not in ("", "NA", "None"):
                    anahtar = (row["vekil_adi"], row["birlesim_no"], row["yasama_yili"], row["konusma_metni"][:150])
                    mevcut_parti[anahtar] = row["parti"]

    for k in benzersiz:
        anahtar = (k["vekil_adi"], str(k["birlesim_no"]), str(k["yasama_yili"]), k["konusma_metni"][:150])
        if not k.get("parti") and anahtar in mevcut_parti:
            k["parti"] = mevcut_parti[anahtar]

    # Kaydet
    alanlar = ["vekil_adi", "parti", "sehir", "tarih", "birlesim_no", "yasama_yili", "konusma_metni", "kelime_sayisi"]
    with open(CIKTI, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(benzersiz)

    print(f"\n{'='*60}")
    print(f"TAMAMLANDI")
    print(f"  Ham konuşma:  {len(tum_konusmalar):,}")
    print(f"  Benzersiz:    {len(benzersiz):,}")
    print(f"  Hata:         {hata_sayisi}")
    print(f"  Çıktı:        {CIKTI}")


if __name__ == "__main__":
    main()
