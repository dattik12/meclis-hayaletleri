"""
ZEYNEP — Adım 3: Tutanak Metninden Konuşmaları Ayrıştır

metin_arsivi/ klasöründeki .txt tutanak dosyalarını okur,
her milletvekili konuşmasını ayrı bir satır olarak parsed_speeches.csv'ye yazar.

TBMM tutanak formatı:
  VEKİL ADI (Seçim Bölgesi) – [konuşma metni]
  veya
  VEKİL ADI (Seçim Bölgesi) -

Başkan, Kâtip Üye ve kısa usul aralarındaki notlar filtrelenir.

Çalıştır: python src/parse_speeches.py
Çıktı:    parsed_speeches.csv
"""

import csv
import re
from pathlib import Path

METIN_DIR = Path(__file__).parent.parent / "metin_arsivi"
CIKTI = Path(__file__).parent.parent / "parsed_speeches.csv"

# Dosya adından tarih ve birleşim bilgisini al: tbmm28{cilt}{birlesim}.txt
DOSYA_REGEX = re.compile(r"tbmm28(\d{3})(\d{3})\.txt")

# Konuşma başlangıç paterni:
# "ADI SOYADI (Şehir) –" veya "ADI SOYADI (Şehir) -"
# Başkan, Kâtip notları hariç
KONUSMA_REGEX = re.compile(
    r"^([A-ZÇĞİÖŞÜa-zçğıöşü\s]+?)\s*\(([^)]+)\)\s*[–—-]\s*(.*)",
    re.MULTILINE,
)

# Filtrelenecek konuşmacı kalıpları (başkan, kâtip, vb.)
FILTRE_KONUSMACI = re.compile(
    r"^(BAŞKAN|KÂTİP ÜYELER?|GEÇİCİ BAŞKAN|DEVLET BAHÇELİ|"
    r"TBMM B:|OTURUM|AÇILMA|KAPANMA)",
    re.IGNORECASE,
)

MIN_KELIME = 5  # 5 kelimeden kısa konuşmalar usul konuşmasıdır, atla


def birlesim_no_coz(dosya_adi: str) -> tuple[int, int, str | None]:
    """tbmm28001007.txt → (cilt=1, birlesim=7, tarih=None)"""
    m = DOSYA_REGEX.match(dosya_adi)
    if not m:
        return 0, 0, None
    return int(m.group(1)), int(m.group(2)), None


def tarih_bul(metin: str) -> str | None:
    """Metinden 'B: DD.MM.YYYY' formatındaki tarihi çıkar."""
    m = re.search(r"B:\s*(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{4})", metin)
    if m:
        g, ay, yil = m.group(1), m.group(2), m.group(3)
        return f"{yil}-{ay.zfill(2)}-{g.zfill(2)}"
    return None


def parse_dosya(txt_path: Path) -> list[dict]:
    """Tek bir .txt dosyasından konuşma listesi döndür."""
    cilt, birlesim, _ = birlesim_no_coz(txt_path.name)
    metin = txt_path.read_text(encoding="utf-8")
    tarih = tarih_bul(metin)

    kayitlar = []
    for m in KONUSMA_REGEX.finditer(metin):
        konusmaci = m.group(1).strip().upper()
        sehir = m.group(2).strip().title()
        konusma_metni = m.group(3).strip()

        # Başkan / kâtip filtresi
        if FILTRE_KONUSMACI.match(konusmaci):
            continue

        # Çok kısa konuşmalar atla
        kelimeler = konusma_metni.split()
        if len(kelimeler) < MIN_KELIME:
            continue

        # Parti bilgisi doğrudan tutanakta olmayabilir; vekiller.csv join ile eklenecek
        kayitlar.append(
            {
                "vekil_adi": konusmaci,
                "parti": None,
                "sehir": sehir,
                "tarih": tarih,
                "birlesim_no": birlesim,
                "konusma_metni": konusma_metni,
                "kelime_sayisi": len(kelimeler),
            }
        )
    return kayitlar


def main():
    txt_dosyalari = sorted(METIN_DIR.glob("tbmm28*.txt"))
    print(f"Metin dosyası: {len(txt_dosyalari)}")

    tum_kayitlar: list[dict] = []
    for txt_path in txt_dosyalari:
        kayitlar = parse_dosya(txt_path)
        tum_kayitlar.extend(kayitlar)
        print(f"  {txt_path.name}: {len(kayitlar)} konuşma")

    # CSV'ye yaz
    alan_adlari = ["vekil_adi", "parti", "sehir", "tarih", "birlesim_no",
                   "konusma_metni", "kelime_sayisi"]
    with open(CIKTI, "w", encoding="utf-8", newline="") as f:
        yazar = csv.DictWriter(f, fieldnames=alan_adlari)
        yazar.writeheader()
        yazar.writerows(tum_kayitlar)

    print(f"\nToplam kayıt: {len(tum_kayitlar)}")
    print(f"Çıktı: {CIKTI}")
    print("\nSonraki adım: parti bilgisi için vekiller.csv ile join (CAGATAY/pipeline.py)")


if __name__ == "__main__":
    main()
