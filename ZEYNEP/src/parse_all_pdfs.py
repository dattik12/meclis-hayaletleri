"""
ZEYNEP — Tüm Gerçek PDF Tutanaklarından Konuşma Ayrıştır

14 adet gerçek TBMM tutanak PDF'ini tarayarak milletvekili konuşmalarını çıkarır.
Çıktı: parsed_speeches_full.csv

Çalıştır: python src/parse_all_pdfs.py
"""

import re
import csv
from pathlib import Path
import fitz  # PyMuPDF

PDF_DIR = Path(__file__).parent.parent / "pdf_arsivi"
CIKTI   = Path(__file__).parent.parent / "parsed_speeches_full.csv"

# Gerçek tutanak PDF'leri: >200KB (navigasyon sayfaları 64KB, gerçek en küçük ~300KB)
MIN_BOYUT = 200_000

# Filtre: Başkan, Kâtip, Oturum bildirimleri sayılmaz
FILTRE = re.compile(
    r"^(BAŞKAN|KÂTİP ÜYE|GEÇİCİ BAŞKAN|DEVLET BAHÇELİ|NUMAN KURTULMUŞ"
    r"|TBMM BAŞKANI|OTURUM BAŞKANI|BİRİNCİ OTURUM|İKİNCİ OTURUM|ÜÇÜNCÜ OTURUM"
    r"|DÖRDÜNCÜ OTURUM|BEŞİNCİ OTURUM|ALTINCI OTURUM)",
    re.IGNORECASE
)

MIN_KELIME = 5  # Kısa usul notlarını atla

# Konuşma paterni: ISIM SOYISIM (Sehir veya Devamla) –
KONUSMA_PAT = re.compile(
    r"([A-ZÇĞÖŞÜ][A-ZÇĞÖŞÜa-zçğıöşü\s\.]+?)\s*\(([^)]+)\)\s*[-–—]\s*(.+)",
    re.DOTALL
)

# Birleşim header: "B: 14"  tarih: "12 . 7 . 2023"
BIRLESIM_PAT = re.compile(r"B\s*:\s*(\d+)")
TARIH_PAT    = re.compile(r"(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{4})")
AY_MAP = {"1":"01","2":"02","3":"03","4":"04","5":"05","6":"06",
           "7":"07","8":"08","9":"09","10":"10","11":"11","12":"12"}


def tarih_coz(metin: str) -> str | None:
    m = TARIH_PAT.search(metin)
    if m:
        g, ay, yil = m.group(1), m.group(2), m.group(3)
        return f"{yil}-{AY_MAP.get(ay, ay.zfill(2))}-{g.zfill(2)}"
    return None


def birlesim_coz(metin: str) -> int | None:
    m = BIRLESIM_PAT.search(metin)
    return int(m.group(1)) if m else None


def konusma_birles(mevcut: dict, ek_metin: str) -> dict:
    """(Devamla) konuşmalarını önceki konuşmayla birleştir."""
    mevcut["konusma_metni"] += " " + ek_metin.strip()
    mevcut["kelime_sayisi"] = len(mevcut["konusma_metni"].split())
    return mevcut


def pdf_parse(pdf_path: Path) -> list[dict]:
    kayitlar: list[dict] = []
    son_konusmaci: dict | None = None
    birlesim_no: int | None = None
    tarih: str | None = None

    print(f"  {pdf_path.name} ({pdf_path.stat().st_size//1024//1024:.0f}MB)...", end=" ", flush=True)

    try:
        doc = fitz.open(str(pdf_path))
    except Exception as e:
        print(f"HATA: {e}")
        return []

    for sayfa in doc:
        metin = sayfa.get_text("text")
        if not metin.strip():
            continue

        # Sayfa header'dan birleşim ve tarih güncelle
        b = birlesim_coz(metin[:200])
        if b:
            birlesim_no = b
        t = tarih_coz(metin[:200])
        if t:
            tarih = t

        # Satır satır konuşma bul
        for satir in metin.split("\n"):
            satir = satir.strip()
            if len(satir) < 10:
                continue

            m = KONUSMA_PAT.match(satir)
            if not m:
                continue

            konusmaci = m.group(1).strip().upper()
            sehir_raw = m.group(2).strip()
            konusma_metni = m.group(3).strip()

            # (Devamla) → önceki konuşmacıya ekle
            if "devamla" in sehir_raw.lower() and son_konusmaci:
                son_konusmaci = konusma_birles(son_konusmaci, konusma_metni)
                continue

            # Başkan / kâtip filtresi
            if FILTRE.match(konusmaci):
                continue

            # Çok kısa usul notları
            if len(konusma_metni.split()) < MIN_KELIME:
                continue

            # Sehir temizle (rakam, noktalama kaldır)
            sehir = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşü\s]", "", sehir_raw).strip().title()
            if not sehir or len(sehir) < 2:
                continue

            # Önceki konuşmayı kaydet
            if son_konusmaci:
                kayitlar.append(son_konusmaci)

            son_konusmaci = {
                "vekil_adi": konusmaci,
                "parti": None,
                "sehir": sehir,
                "tarih": tarih,
                "birlesim_no": birlesim_no,
                "konusma_metni": konusma_metni,
                "kelime_sayisi": len(konusma_metni.split()),
            }

    # Son konuşmayı kaydet
    if son_konusmaci:
        kayitlar.append(son_konusmaci)

    doc.close()
    print(f"{len(kayitlar)} konuşma")
    return kayitlar


def main():
    print("=" * 60)
    print("TBMM 28. DÖNEM — FULL PDF PARSER")
    print("=" * 60)

    gercek_pdfs = sorted(
        [p for p in PDF_DIR.glob("*.pdf") if p.stat().st_size > MIN_BOYUT],
        key=lambda p: p.name
    )
    print(f"\nGerçek PDF sayısı: {len(gercek_pdfs)}\n")

    tum_kayitlar: list[dict] = []
    for pdf in gercek_pdfs:
        kayitlar = pdf_parse(pdf)
        tum_kayitlar.extend(kayitlar)

    # Yinelenen kayıtları temizle (aynı vekil+birleşim+konuşma ilk 50 karakter)
    gorulen = set()
    benzersiz = []
    for k in tum_kayitlar:
        anahtar = (k["vekil_adi"], k["birlesim_no"], k["konusma_metni"][:50])
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            benzersiz.append(k)

    alanlar = ["vekil_adi", "parti", "sehir", "tarih", "birlesim_no",
               "konusma_metni", "kelime_sayisi"]
    with open(CIKTI, "w", encoding="utf-8", newline="") as f:
        yazar = csv.DictWriter(f, fieldnames=alanlar)
        yazar.writeheader()
        yazar.writerows(benzersiz)

    print(f"\n{'='*60}")
    print(f"TAMAMLANDI")
    print(f"  Ham kayıt:    {len(tum_kayitlar)}")
    print(f"  Benzersiz:    {len(benzersiz)}")
    print(f"  Çıktı:        {CIKTI}")


if __name__ == "__main__":
    main()
