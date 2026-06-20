"""
ZEYNEP — Adım 1: TBMM Genel Kurul Tutanak PDF'lerini İndir

TBMM 28. Dönem tutanakları www5.tbmm.gov.tr adresinde şu formatta:
  /tutanaklar/TUTANAK/TBMM/d28/c{CILT}/tbmm28{CILT}{BIRLESIM}.pdf

KRİTİK NOT — URL MANTIĞI:
  Birleşim numarası TÜM ciltler boyunca kümülatif artar (cilt değişince
  sıfırlanmaz). Cilt 1 birleşim 1-4, cilt 2 birleşim 5-14, vs.
  Bu yüzden belirli bir birleşim numarası için hangi ciltte olduğunu
  bulmak için tüm cilt seçeneklerini deniyoruz.

  YANLIŞ (eski): her cilt için birleşim 1'den başlamak
  DOĞRU  (bu):   her birleşim için doğru cildi aramak

  Ayrıca TBMM, var olmayan URL'lere 64 KB'lık navigasyon sayfasını
  HTTP 200 ile döndürüyor. Boyut kontrolü şart.

Çalıştır: python src/download_pdfs.py
Çıktı:    pdf_arsivi/ klasörüne PDF dosyaları
"""

import time
import requests
from pathlib import Path

BASE_URL  = "https://www5.tbmm.gov.tr/tutanaklar/TUTANAK/TBMM/d28"
OUTPUT_DIR = Path(__file__).parent.parent / "pdf_arsivi"
OUTPUT_DIR.mkdir(exist_ok=True)

DONEM      = 28
MAX_CILT   = 12    # 28. dönem için yeterli üst sınır
MAX_BIR    = 300   # kümülatif birleşim üst sınırı
MAX_MISS   = 15    # art arda bu kadar birleşim yoksa dur
MIN_BOYUT  = 200_000  # bayt — altı navigasyon/hata sayfasıdır
GECIKME    = 0.6   # saniye
HEADERS    = {"User-Agent": "Mozilla/5.0 (academic-research)"}


def url_ve_dosya(cilt: int, birlesim: int) -> tuple[str, Path]:
    dosya_adi = f"tbmm{DONEM:02d}{cilt:03d}{birlesim:03d}.pdf"
    url = f"{BASE_URL}/c{cilt:03d}/{dosya_adi}"
    return url, OUTPUT_DIR / dosya_adi


def boyut_kontrol(url: str, session: requests.Session) -> int:
    """HEAD isteğiyle Content-Length döndürür; hata veya 404'te 0."""
    try:
        r = session.head(url, timeout=15, headers=HEADERS, allow_redirects=True)
        if r.status_code != 200:
            return 0
        return int(r.headers.get("content-length", 0))
    except Exception:
        return 0


def indir(url: str, hedef: Path, session: requests.Session) -> bool:
    try:
        r = session.get(url, timeout=60, headers=HEADERS, stream=True)
        if r.status_code != 200:
            return False
        veri = r.content
        if len(veri) < MIN_BOYUT:
            return False
        hedef.write_bytes(veri)
        return True
    except Exception as e:
        print(f" İndirme hatası: {e}")
        return False


def main():
    session = requests.Session()

    yeni_indirilen = 0
    mevcut = 0
    art_arda_miss = 0

    print("=" * 60)
    print(f"TBMM {DONEM}. DÖNEM TUTANAK PDF İNDİRİCİ (Düzeltilmiş)")
    print(f"Hedef: {OUTPUT_DIR.resolve()}")
    print("=" * 60)

    for birlesim in range(1, MAX_BIR + 1):
        bulundu = False

        for cilt in range(1, MAX_CILT + 1):
            url, hedef = url_ve_dosya(cilt, birlesim)

            # Zaten indirilmiş ve geçerliyse atla
            if hedef.exists() and hedef.stat().st_size >= MIN_BOYUT:
                print(f"  [MEVCUT]       {hedef.name}  ({hedef.stat().st_size // 1024} KB)")
                mevcut += 1
                bulundu = True
                break

            # Önce boyut kontrol et — gereksiz indirmeyi engeller
            boyut = boyut_kontrol(url, session)
            if boyut < MIN_BOYUT:
                time.sleep(0.1)
                continue  # Bu cilt/birleşim yok veya navigasyon sayfası

            # Gerçek tutanak bulundu
            print(f"  [İNDİRİLİYOR]  {hedef.name}  ({boyut // 1024} KB)...", end=" ", flush=True)
            time.sleep(GECIKME)

            if indir(url, hedef, session):
                gercek = hedef.stat().st_size
                print(f"OK ({gercek // 1024} KB)")
                yeni_indirilen += 1
                bulundu = True
            else:
                print("BAŞARISIZ")
                hedef.unlink(missing_ok=True)

            break  # Bu birleşim için cilt bulundu, sonraki birleşime geç

        if bulundu:
            art_arda_miss = 0
        else:
            art_arda_miss += 1
            if art_arda_miss >= MAX_MISS:
                print(f"\nArt arda {MAX_MISS} birleşim bulunamadı "
                      f"(son deneme: birleşim {birlesim}). Tamamlandı.")
                break

    toplam = len(list(OUTPUT_DIR.glob("*.pdf")))
    print("\n" + "=" * 60)
    print(f"Yeni indirilen : {yeni_indirilen}")
    print(f"Zaten mevcuttu : {mevcut}")
    print(f"Toplam geçerli : {toplam} PDF")
    print(f"\nSıradaki adım: python src/extract_text.py")


if __name__ == "__main__":
    main()
