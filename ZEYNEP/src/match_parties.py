"""
Parti Eşleştirme — parsed_speeches_all.csv'e parti sütununu doldur.

vekiller.csv (600 vekil, parti bilgisi tam) ile konuşmalar arasında
isim eşleştirmesi yapar. Önce exact match, sonra fuzzy match.

Çalıştır: python src/match_parties.py
"""

import csv
import re
from pathlib import Path

try:
    from rapidfuzz import process as fuzz_process, fuzz
except ImportError:
    try:
        from fuzzywuzzy import process as fuzz_process, fuzz
    except ImportError:
        print("HATA: rapidfuzz veya fuzzywuzzy kurun: pip install rapidfuzz")
        raise

ROOT = Path(__file__).parent.parent
SPEECHES = ROOT / "parsed_speeches_all.csv"
VEKILLER = ROOT / "vekiller.csv"

THRESHOLD = 85  # %85 altı eşleşmeleri reddet

# Manuel düzeltmeler: TBMM tutanağı yazımı vekiller.csv'den farklı (yazım hatası/eski soyadı/OCR)
# konuşmadaki normalize ad → vekiller.csv'deki gerçek ad
MANUEL_ESLESME = {
    "KEZBAN KONUKCU": "KEZIBAN KONUKCU KOK",
    "KEZBAN KONUKÇU": "KEZIBAN KONUKCU KOK",
    "HASANÖZT Ü RK": "HASAN ÖZTÜRK",
}


GRUP_PAT = re.compile(
    r"^(AK\s*PART[İI]|CHP|MHP|DEM\s*PART[İI]|[İI]Y[İI]\s*PART[İI]|YENDEN\s*REFAH|T[İI]P"
    r"|HEDEP|HDP|HÜDA\s*PAR)"
    r"\s+GRUBU?\s+ADINA\s+(.+)$",
    re.IGNORECASE,
)
PARTI_KISALTMA = {
    "AK PARTI": "AK Parti", "AK PART": "AK Parti",
    "CHP": "CHP",
    "MHP": "MHP",
    "DEM PARTI": "DEM Parti", "DEM PART": "DEM Parti",
    "İYİ PARTI": "İYİ Parti", "IYI PARTI": "İYİ Parti",
    "YENIDEN REFAH": "Yeniden Refah",
    "TIP": "TİP",
    "HEDEP": "DEM Parti",  # HEDEP = DEM Parti'nin eski adı
    "HDP": "DEM Parti",
    "HÜDA PAR": "HÜDA-PAR",
}


def isim_normalize(s: str) -> str:
    """Karşılaştırma için ismi normalize et.
    'AK Ç AY' → 'AKÇAY' gibi PDF ayrıştırma hatalarını da düzelt.
    """
    s = s.strip().upper()
    # PDF OCR hatası: harf-boşluk-harf-boşluk-harf dizilimi olan tek kelime parçaları
    # "AK Ç AY" → "AKÇAY",  "AKDO Ğ AN" → "AKDOĞAN"
    # Sadece her iki tarafı da varsa birleştir (word-internal), kelime başlarına dokunma
    s = re.sub(r"([A-ZÇĞİÖŞÜ])\s+([ÇĞİÖŞÜ])\s+([A-ZÇĞİÖŞÜ]{1,2})(?=\s|$)", r"\1\2\3", s)
    return re.sub(r"\s+", " ", s).strip()


def grup_adina_coz(norm_ad: str) -> tuple[str, str]:
    """'CHP GRUBU ADINA AHMET ÖNAL' → ('AHMET ÖNAL', 'CHP')"""
    m = GRUP_PAT.match(norm_ad)
    if m:
        parti_ham = re.sub(r"\s+", " ", m.group(1).strip().upper())
        gercek_ad = isim_normalize(m.group(2))
        parti = next((v for k, v in PARTI_KISALTMA.items() if k in parti_ham), "NA")
        return gercek_ad, parti
    return norm_ad, ""


def main():
    # vekiller.csv'yi yükle
    vekil_dict: dict[str, dict] = {}
    with open(VEKILLER, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            norm = isim_normalize(row["vekil_adi"])
            vekil_dict[norm] = {"parti": row["parti"], "sehir": row["sehir"]}

    vekil_list = list(vekil_dict.keys())
    print(f"vekiller.csv: {len(vekil_dict)} vekil yüklendi")

    # parsed_speeches_all.csv'yi oku
    with open(SPEECHES, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"parsed_speeches_all.csv: {len(rows)} konuşma")

    # Her benzersiz vekil için eşleştir (performans için)
    unique_names = {isim_normalize(r["vekil_adi"]) for r in rows}
    print(f"Benzersiz vekil adı: {len(unique_names)}")

    eslesme_cache: dict[str, tuple[str, str]] = {}  # norm_ad → (parti, sehir)
    eslesmeyen: list[str] = []

    for norm_ad in sorted(unique_names):
        # 0. "X GRUBU ADINA Y" → gerçek adı ve partiyi çöz
        arama_adi, grup_parti = grup_adina_coz(norm_ad)

        # 0b. Manuel düzeltme tablosu
        if arama_adi in MANUEL_ESLESME:
            arama_adi = MANUEL_ESLESME[arama_adi]

        # 1. Exact match
        if arama_adi in vekil_dict:
            eslesme_cache[norm_ad] = (vekil_dict[arama_adi]["parti"], vekil_dict[arama_adi]["sehir"])
            continue

        # 2. Fuzzy match
        result = fuzz_process.extractOne(arama_adi, vekil_list, scorer=fuzz.token_sort_ratio)

        # 2b. Containment match: "SEDA GÖREN" ⊂ "SEDA GÖREN BÖLÜK" (evlilik/bileşik soyadı)
        # Konuşmadaki kısa ad, vekiller.csv'deki tam adın baş kelimeleriyle örtüşüyorsa eşleştir.
        if not (result and result[1] >= THRESHOLD):
            ad_kelimeler = arama_adi.split()
            adaylar = [
                vad for vad in vekil_list
                if vad.split()[: len(ad_kelimeler)] == ad_kelimeler and len(ad_kelimeler) >= 2
            ]
            if len(adaylar) == 1:
                result = (adaylar[0], 100)

        # 2c. Ters durum: konuşmada orta ad var, vekiller.csv'de yok.
        # "MEHMET MUHARREM KASAPOĞLU" (konuşma) ⊃ "MEHMET KASAPOĞLU" (vekiller.csv)
        # vekiller.csv adının TÜM kelimeleri konuşma adında geçiyorsa ve son kelime (soyad) eşleşiyorsa kabul et.
        if not (result and result[1] >= THRESHOLD):
            ad_kelime_seti = set(ad_kelimeler)
            adaylar = [
                vad for vad in vekil_list
                if len(vad.split()) >= 2
                and set(vad.split()).issubset(ad_kelime_seti)
                and vad.split()[-1] == ad_kelimeler[-1]
            ]
            if len(adaylar) == 1:
                result = (adaylar[0], 100)

        if result and result[1] >= THRESHOLD:
            matched_name = result[0]
            eslesme_cache[norm_ad] = (vekil_dict[matched_name]["parti"], vekil_dict[matched_name]["sehir"])
        elif grup_parti:
            # Fuzzy tutmadı ama grubu biliyoruz → partiyi grup adından al, şehir bilinmiyor
            eslesme_cache[norm_ad] = (grup_parti, "NA")
        else:
            eslesme_cache[norm_ad] = ("NA", "NA")
            eslesmeyen.append(norm_ad)

    # Eşleşme istatistikleri
    eslesen = sum(1 for v in eslesme_cache.values() if v[0] != "NA")
    print(f"\nEşleşen: {eslesen}/{len(unique_names)} (%{eslesen/len(unique_names)*100:.1f})")
    if eslesmeyen:
        print(f"Eşleşmeyen ({len(eslesmeyen)} vekil):")
        for ad in eslesmeyen[:20]:
            print(f"  → {ad}")
        if len(eslesmeyen) > 20:
            print(f"  ... ve {len(eslesmeyen)-20} tane daha")

    # parti ve sehir sütunlarını güncelle
    guncellenen = 0
    for row in rows:
        norm_ad = isim_normalize(row["vekil_adi"])
        parti, sehir = eslesme_cache.get(norm_ad, ("NA", "NA"))
        if parti != "NA":
            row["parti"] = parti
            if row["sehir"] in ("", "NA"):
                row["sehir"] = sehir
            guncellenen += 1

    # Kaydet
    alanlar = ["vekil_adi", "parti", "sehir", "tarih", "birlesim_no", "yasama_yili", "konusma_metni", "kelime_sayisi"]
    with open(SPEECHES, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(rows)

    print(f"\nGüncellenen satır: {guncellenen}/{len(rows)}")
    print(f"Kaydedildi: {SPEECHES}")


if __name__ == "__main__":
    main()
