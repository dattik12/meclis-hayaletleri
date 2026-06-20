"""
ZEYNEP — TBMM Yazılı Soru Önergeleri Scraper

28. Dönem tüm yazılı soru önergelerini çeker (44K+ kayıt).
AJAX / DataTables endpoint'ini kullanır — PDF'e gerek yok.

Çalıştır: python src/scrape_yazili_soru.py
Çıktı:    yazili_soru_onergeleri.csv
Süre:     ~5-10 dakika
"""

import csv
import re
import time
import random
import json
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT   = Path(__file__).parent.parent
CIKTI  = ROOT / "yazili_soru_onergeleri.csv"

HEADERS_BASE = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

FORM_URL    = "https://www.tbmm.gov.tr/denetim/yazili-soru-onergeleri"
SUBMIT_URL  = "https://www.tbmm.gov.tr/Denetim/Yazili-Soru-Onergeleri-Sonuc"
TABLE_URL   = "https://www.tbmm.gov.tr/Denetim/YaziliSoruOnergesiTable"
SAYFA_BOYUT = 100   # max rows per request


def init_session() -> tuple[requests.Session, str, str]:
    """Session başlat, CSRF token + muhatap ID'lerini al."""
    s = requests.Session()
    s.headers.update(HEADERS_BASE)

    # 1) Form sayfası → CSRF token + muhatap dropdown
    r = s.get(FORM_URL, timeout=20,
              headers={"Accept": "text/html,*/*", "Referer": "https://www.tbmm.gov.tr"})
    soup = BeautifulSoup(r.text, "html.parser")

    csrf_input = soup.find("input", {"name": lambda x: x and "CSRF" in x})
    csrf_name  = csrf_input["name"]
    csrf_val1  = csrf_input["value"]

    # Muhatap UUID → isim eşlemesi
    muhatap_map = {}
    sel = soup.find("select", {"name": "OnergeMuhatabiId"})
    if sel:
        for opt in sel.find_all("option"):
            uid = opt.get("value", "")
            label = opt.get_text(strip=True)
            if uid:
                muhatap_map[uid.upper()] = label

    # 2) POST → sonuç sayfası (cookie + yeni CSRF)
    r2 = s.post(SUBMIT_URL,
                data={csrf_name: csrf_val1, "AranacakKelime": "", "YasamaYiliId": "",
                      "OnergeSahibiId": "", "OnergeMuhatabiId": "", "DurumId": "",
                      "EsasNo": "", "BaslangicTarihi": "", "BitisTarihi": "", "IcerikArama": ""},
                headers={"Accept": "text/html,*/*", "Content-Type": "application/x-www-form-urlencoded",
                         "Referer": FORM_URL, "Origin": "https://www.tbmm.gov.tr"},
                timeout=30)

    # CSRF'i script'ten al (sonuç sayfasındaki token daha güncel)
    soup2 = BeautifulSoup(r2.text, "html.parser")
    for script in soup2.find_all("script"):
        text = script.get_text()
        if "YaziliSoruOnergesiTable" in text:
            m = re.search(r'"X-CSRF-TOKEN[^"]+\":\s*\"([^"]+)"', text)
            if m:
                csrf_val1 = m.group(1)
            break

    return s, csrf_name, csrf_val1, muhatap_map


def fetch_page(session: requests.Session, csrf_name: str, csrf_val: str,
               start: int) -> dict:
    """Tek bir DataTables sayfasını çek, JSON döndür."""
    payload = {
        "draw": str(start // SAYFA_BOYUT + 1),
        "start": str(start),
        "length": str(SAYFA_BOYUT),
        "search[value]": "",
        "search[regex]": "false",
        "order[0][column]": "3",
        "order[0][dir]": "desc",
        # kolon tanımları
        "columns[0][data]": "taksimveEsasNo",   "columns[0][name]": "TaksimveEsasNo",
        "columns[0][searchable]": "false",       "columns[0][orderable]": "true",
        "columns[0][search][value]": "",         "columns[0][search][regex]": "false",
        "columns[1][data]": "donemveYasamaYili", "columns[1][name]": "YasamaYili",
        "columns[1][searchable]": "true",        "columns[1][orderable]": "true",
        "columns[1][search][value]": "",         "columns[1][search][regex]": "false",
        "columns[2][data]": "taksimveEsasNo",    "columns[2][name]": "EsasNo",
        "columns[2][searchable]": "true",        "columns[2][orderable]": "true",
        "columns[2][search][value]": "",         "columns[2][search][regex]": "false",
        "columns[3][data]": "baskanligaGelisTarihi", "columns[3][name]": "BaskanligaGelisTarihiDt",
        "columns[3][searchable]": "true",        "columns[3][orderable]": "true",
        "columns[3][search][value]": "",         "columns[3][search][regex]": "false",
        "columns[4][data]": "onergeninSahibiveOzeti", "columns[4][name]": "OnergeninSahibiveOzeti",
        "columns[4][searchable]": "true",        "columns[4][orderable]": "false",
        "columns[4][search][value]": "",         "columns[4][search][regex]": "false",
        # filtre alanları (tüm dönem)
        "AranacakKelime": "", "YasamaYiliId": "", "OrtakDonemId": "",
        "OnergeSahibiId": "", "IlkImzaSahibi": "false",
        "OnergeMuhatabiId": "", "DurumId": "", "EsasNo": "",
        "BaslangicTarihi": "", "BitisTarihi": "",
        "SonDonemMi": "true",   # 28. Dönem
        "OnergeTipKodu": "",
    }

    r = session.post(TABLE_URL, data=payload,
                     headers={"Accept": "application/json, */*; q=0.01",
                               "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                               "X-Requested-With": "XMLHttpRequest",
                               "Referer": SUBMIT_URL,
                               "Origin": "https://www.tbmm.gov.tr",
                               csrf_name: csrf_val},
                     timeout=30)
    r.raise_for_status()
    return r.json()


DURUM_PAT   = re.compile(r"Son Durumu\s*:\s*([^<\n]+)", re.IGNORECASE)
OZET_PAT    = re.compile(r"<span class=\"line\"></span>(.*?)<span class=\"line\">", re.DOTALL)


def parse_row(row: dict, muhatap_map: dict) -> dict:
    """Ham API satırından temiz dict üret."""
    ad   = (row.get("onergeSahibiAdi") or "").strip().upper()
    soy  = (row.get("onergeSahibiSoyadi") or "").strip().upper()
    vekil_adi = f"{ad} {soy}".strip()

    muhatap_id  = (row.get("onergeMuhatabiId") or "").upper()
    muhatap_adi = muhatap_map.get(muhatap_id, muhatap_id[:20] if muhatap_id else "")

    html = row.get("onergeninSahibiveOzeti") or ""
    # durum
    m_durum = DURUM_PAT.search(html)
    durum = m_durum.group(1).strip() if m_durum else ""
    durum = re.sub(r"<[^>]+>", "", durum).strip()  # HTML tag'lerini temizle

    # özet (kısa konu başlığı)
    m_ozet = OZET_PAT.search(html)
    ozet = m_ozet.group(1).strip() if m_ozet else ""
    ozet = re.sub(r"<[^>]+>", "", ozet).strip()
    ozet = re.sub(r"\s+", " ", ozet)[:200]

    return {
        "vekil_adi":         vekil_adi,
        "il":                (row.get("ilAdi") or "").strip(),
        "donem_yy":          row.get("donemveYasamaYili", ""),
        "esas_no":           row.get("taksimveEsasNo", ""),
        "tarih":             row.get("baskanligaGelisTarihi", ""),
        "muhatap":           muhatap_adi,
        "durum":             durum,
        "ozet":              ozet,
    }


def main():
    print("=" * 60)
    print("TBMM 28. DÖNEM — YAZILI SORU ÖNERGELERİ SCRAPER")
    print("=" * 60)

    print("\n[1/3] Session başlatılıyor...")
    session, csrf_name, csrf_val, muhatap_map = init_session()
    print(f"  Muhatap eşlemesi: {len(muhatap_map)} bakanlık/kurum")

    # Toplam kayıt sayısını öğren
    ilk = fetch_page(session, csrf_name, csrf_val, 0)
    if not ilk:
        print("  HATA: İlk sayfa null döndü!")
        return

    toplam = ilk.get("recordsTotal", 0)
    print(f"  Toplam kayıt: {toplam:,}")

    print(f"\n[2/3] {toplam:,} kayıt çekiliyor ({toplam // SAYFA_BOYUT + 1} sayfa)...")

    alanlar = ["vekil_adi", "il", "donem_yy", "esas_no", "tarih", "muhatap", "durum", "ozet"]
    hata = 0
    kayit_sayisi = 0

    with open(CIKTI, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=alanlar)
        writer.writeheader()

        # İlk sayfayı işle
        for row in ilk.get("data", []):
            writer.writerow(parse_row(row, muhatap_map))
            kayit_sayisi += 1

        # Kalan sayfalar
        for start in range(SAYFA_BOYUT, toplam, SAYFA_BOYUT):
            try:
                data = fetch_page(session, csrf_name, csrf_val, start)
                if not data:
                    print(f"  [{start:>6}/{toplam}] null yanıt, yeniden deneniyor...")
                    time.sleep(3)
                    data = fetch_page(session, csrf_name, csrf_val, start)
                    if not data:
                        hata += 1
                        continue

                rows = data.get("data", [])
                for row in rows:
                    writer.writerow(parse_row(row, muhatap_map))
                    kayit_sayisi += 1

                if start % 1000 == 0 or start < 200:
                    print(f"  [{start:>6}/{toplam}] {kayit_sayisi:,} kayıt yazıldı")

                time.sleep(random.uniform(0.3, 0.7))

            except Exception as e:
                hata += 1
                print(f"  [{start}] HATA: {e}")
                time.sleep(2)

    print(f"\n[3/3] Tamamlandı!")
    print(f"  Kaydedilen: {kayit_sayisi:,}")
    print(f"  Hata:       {hata}")
    print(f"  Çıktı:      {CIKTI}")

    # Hızlı özet
    print("\n--- ÖZET İSTATİSTİK ---")
    import collections
    vekil_sayac = collections.Counter()
    with open(CIKTI, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["vekil_adi"].strip():
                vekil_sayac[row["vekil_adi"]] += 1

    print(f"  Benzersiz vekil: {len(vekil_sayac)}")
    print("  En aktif 10 vekil:")
    for isim, sayi in vekil_sayac.most_common(10):
        print(f"    {isim:30s} {sayi:5d} önerge")


if __name__ == "__main__":
    main()
