"""
ZEYNEP — Adım 2: PDF'ten Metin Çıkar

pdf_arsivi/ klasöründeki PDF tutanaklarını okuyarak metin dosyalarına dönüştürür.
PyMuPDF (fitz) kullanır; Türkçe karakter kodlaması korunur.

Çalıştır: python src/extract_text.py
Çıktı:    metin_arsivi/ klasörüne .txt dosyaları
Gereksinim: pip install pymupdf
"""

from pathlib import Path

import fitz  # PyMuPDF

PDF_DIR = Path(__file__).parent.parent / "pdf_arsivi"
TXT_DIR = Path(__file__).parent.parent / "metin_arsivi"
TXT_DIR.mkdir(exist_ok=True)


def pdf_to_text(pdf_path: Path) -> str:
    """PDF'ten tüm sayfa metinlerini birleştirerek döndür."""
    doc = fitz.open(str(pdf_path))
    parcalar = []
    for sayfa in doc:
        parcalar.append(sayfa.get_text("text"))
    doc.close()
    return "\n".join(parcalar)


MIN_BOYUT = 200_000  # bayt — altı navigasyon/hata sayfasıdır, atla


def main():
    tum_pdfs = sorted(PDF_DIR.glob("tbmm28*.pdf"))
    pdf_dosyalari = [p for p in tum_pdfs if p.stat().st_size >= MIN_BOYUT]
    atlanan = len(tum_pdfs) - len(pdf_dosyalari)

    print(f"PDF toplam: {len(tum_pdfs)}  |  Geçerli: {len(pdf_dosyalari)}  |  Atlandı (küçük): {atlanan}")
    print(f"Çıktı: {TXT_DIR}\n")

    basarili = 0
    for pdf_path in pdf_dosyalari:
        txt_path = TXT_DIR / (pdf_path.stem + ".txt")
        if txt_path.exists():
            print(f"  ✓ {txt_path.name} — mevcut, atlandı")
            basarili += 1
            continue
        try:
            metin = pdf_to_text(pdf_path)
            txt_path.write_text(metin, encoding="utf-8")
            print(f"  ✓ {pdf_path.name} → {txt_path.name}  ({len(metin):,} karakter)")
            basarili += 1
        except Exception as e:
            print(f"  ✗ {pdf_path.name} HATA: {e}")

    print(f"\nTamamlandı: {basarili}/{len(pdf_dosyalari)} dosya")


if __name__ == "__main__":
    main()
