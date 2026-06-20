"""
Yazılı soru verisiyle vekil_skorlari.csv'yi zenginleştir.

Yaptıkları:
1. yazili_soru_onergeleri.csv'yi oku
2. vekiller.csv ile normalize isim eşleşmesi yap
3. Her vekil için: soru_sayisi, cevaplanmayan_sayisi, muhatap_bakanlık_listesi hesapla
4. vekil_skorlari.csv'ye join et → vekil_skorlari_v2.csv
5. Bakanlık bazlı özet → bakanlik_ozeti.json

Çalıştır: python src/enrich_with_yazili_soru.py
"""

import csv
import json
import collections
from pathlib import Path

csv.field_size_limit(10_000_000)

ROOT        = Path(__file__).parent.parent
YS_CSV      = ROOT.parent / "ZEYNEP" / "yazili_soru_onergeleri.csv"
VEKIL_CSV   = ROOT / "data" / "processed" / "vekiller.csv"
SKOR_CSV    = ROOT / "data" / "processed" / "vekil_skorlari.csv"
CIKTI_CSV   = ROOT / "data" / "processed" / "vekil_skorlari_v2.csv"
BAKANLIK_JSON = ROOT / "data" / "processed" / "bakanlik_ozeti.json"


TR_MAP = str.maketrans("İIĞÜŞÖÇ", "IIGUSOC")

def norm(s: str) -> str:
    return s.upper().strip().translate(TR_MAP)


def load_vekil_norm_map(path: Path) -> dict[str, str]:
    """normalize_isim → orijinal_isim eşlemesi"""
    m = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            v = row["vekil_adi"].strip()
            m[norm(v)] = v
    return m


def main():
    print("=" * 60)
    print("YAZILI SORU ENTEGRASYONu")
    print("=" * 60)

    print("\n[1/4] Vekil normalize haritası yükleniyor...")
    norm_map = load_vekil_norm_map(VEKIL_CSV)
    print(f"  {len(norm_map)} vekil")

    print("\n[2/4] Yazılı soru önergeleri işleniyor...")
    # vekil_adi → {soru_sayisi, cevapsiz, bakanlik_sayaci}
    vekil_ys: dict[str, dict] = {}
    bakanlik_genel: dict[str, dict] = collections.defaultdict(lambda: {"toplam": 0, "cevapsiz": 0})
    eslesmeyen = collections.Counter()
    toplam = 0

    with open(YS_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            toplam += 1
            v_raw  = row["vekil_adi"].strip()
            v_norm = norm(v_raw)

            # Normalize eşleşme
            gercek_isim = norm_map.get(v_norm)
            if not gercek_isim:
                eslesmeyen[v_raw] += 1
                gercek_isim = v_raw   # olduğu gibi ekle

            durum   = row.get("durum", "").strip()
            muhatap = row.get("muhatap", "").strip()
            cevapsiz = "cevaplanmadi" in durum.lower() or "cevaplanmadigi" in durum.lower()

            # Vekil bazlı
            if gercek_isim not in vekil_ys:
                vekil_ys[gercek_isim] = {"soru_sayisi": 0, "cevapsiz": 0, "bakanliklar": collections.Counter()}
            vekil_ys[gercek_isim]["soru_sayisi"] += 1
            if cevapsiz:
                vekil_ys[gercek_isim]["cevapsiz"] += 1
            if muhatap:
                vekil_ys[gercek_isim]["bakanliklar"][muhatap] += 1

            # Genel bakanlık sayacı
            if muhatap:
                bakanlik_genel[muhatap]["toplam"] += 1
                if cevapsiz:
                    bakanlik_genel[muhatap]["cevapsiz"] += 1

    print(f"  İşlenen kayıt: {toplam:,}")
    print(f"  Benzersiz vekil: {len(vekil_ys)}")
    print(f"  Eşleşmeyen vekil: {len(eslesmeyen)} ({sum(eslesmeyen.values())} kayıt)")

    print("\n[3/4] vekil_skorlari.csv'ye ekleniyor...")
    rows_out = []
    yeni_alanlar = ["soru_sayisi", "cevapsiz_soru", "cevapsiz_oran", "en_cok_soru_bakanligi", "toplam_aktivite"]

    with open(SKOR_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        mevcut_alanlar = reader.fieldnames
        for row in reader:
            isim = row["vekil_adi"].strip()
            ys   = vekil_ys.get(isim, {})

            soru     = ys.get("soru_sayisi", 0)
            cevapsiz = ys.get("cevapsiz", 0)
            oran     = round(cevapsiz / soru * 100, 1) if soru > 0 else 0.0
            en_cok_bak = ""
            if ys.get("bakanliklar"):
                en_cok_bak = ys["bakanliklar"].most_common(1)[0][0]
                # Bakanlık adını kısalt
                en_cok_bak = en_cok_bak.replace("x Önceki - ", "").strip()
                # "Adalet Bakanı Yılmaz TUNÇ" → "Adalet"
                en_cok_bak = en_cok_bak.split("Bakanı")[0].strip().split("Bakanlığı")[0].strip()

            konusma = float(row.get("konusma_sayisi") or 0)
            toplam_aktivite = konusma + soru

            row.update({
                "soru_sayisi":          soru,
                "cevapsiz_soru":        cevapsiz,
                "cevapsiz_oran":        oran,
                "en_cok_soru_bakanligi": en_cok_bak,
                "toplam_aktivite":      toplam_aktivite,
            })
            rows_out.append(row)

    tum_alanlar = mevcut_alanlar + yeni_alanlar
    with open(CIKTI_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=tum_alanlar)
        writer.writeheader()
        writer.writerows(rows_out)
    print(f"  Kaydedildi: {CIKTI_CSV} ({len(rows_out)} vekil)")

    print("\n[4/4] Bakanlık özeti kaydediliyor...")
    bakanlik_liste = []
    for bak, stats in sorted(bakanlik_genel.items(), key=lambda x: -x[1]["toplam"]):
        bak_kisa = bak.replace("x Önceki - ", "").strip()
        bakanlik_liste.append({
            "bakanlik":         bak_kisa,
            "toplam_soru":      stats["toplam"],
            "cevapsiz":         stats["cevapsiz"],
            "cevapsiz_oran":    round(stats["cevapsiz"] / stats["toplam"] * 100, 1) if stats["toplam"] > 0 else 0,
        })

    with open(BAKANLIK_JSON, "w", encoding="utf-8") as f:
        json.dump(bakanlik_liste, f, ensure_ascii=False, indent=2)
    print(f"  {len(bakanlik_liste)} bakanlık → {BAKANLIK_JSON}")

    # Özet
    print("\n" + "=" * 60)
    print("ÖZET")
    print("=" * 60)
    soru_var = [r for r in rows_out if float(r["soru_sayisi"]) > 0]
    konusma_var = [r for r in rows_out if float(r.get("konusma_sayisi") or 0) > 0]
    sadece_soru = [r for r in rows_out if float(r["soru_sayisi"]) > 0 and float(r.get("konusma_sayisi") or 0) == 0]
    print(f"  Genel kurulda konuşan:      {len(konusma_var):3d} vekil")
    print(f"  Yazılı soru veren:          {len(soru_var):3d} vekil")
    print(f"  Sadece yazılı soru (sessiz genel kurulda): {len(sadece_soru):3d} vekil")
    print(f"  Her ikisinde de sıfır:      {600 - len({r['vekil_adi'] for r in rows_out if float(r['soru_sayisi'])>0 or float(r.get('konusma_sayisi') or 0)>0}):3d} vekil")
    print()
    print("  En fazla soru veren 5 vekil:")
    for r in sorted(rows_out, key=lambda x: -float(x["soru_sayisi"]))[:5]:
        print(f"    {r['vekil_adi']:35s} {r['soru_sayisi']:5} soru | {r.get('konusma_sayisi',0):5} konuşma")


if __name__ == "__main__":
    main()
