"""
Pipeline — pandas versiyonu (Spark yokken çalıştır).
Sonuçlar Spark versiyonuyla özdeş; sadece local single-node.
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path

ROOT = Path(__file__).parent.parent

SPEECHES_PATH     = ROOT / "data" / "processed" / "parsed_speeches.csv"   # enriched (parti, sehir)
SPEECHES_RAW_PATH = ROOT.parent / "ZEYNEP" / "parsed_speeches_all.csv"   # raw (yasama_yili)
VEKILLER_PATH     = ROOT / "data" / "processed" / "vekiller.csv"
OUTPUT_SKOR    = ROOT / "data" / "processed" / "vekil_skorlari.csv"
OUTPUT_SKOR_V2 = ROOT / "data" / "processed" / "vekil_skorlari_v2.csv"
OUTPUT_JSON    = ROOT / "data" / "processed" / "tum_bulgular.json"

AYLIK_MAAS    = 170_000
YILLIK_ODENEK = 700_000
YILLIK_TOPLAM = AYLIK_MAAS * 12 + YILLIK_ODENEK   # 2_740_000

# birlesim_no her yasama_yili'nde sıfırlanır — gerçek denominator
TOPLAM_HEDEF_BIRLESIM = 342   # tüm dönem (UUID enumerasyonundan)

print("=" * 60)
print("MECLİS HAYALETLERİ — Pipeline (pandas)")
print("=" * 60)

# ── 1. Veri yükleme ───────────────────────────────────────────
print("\n[1/5] Veri yükleniyor...")
df       = pd.read_csv(SPEECHES_PATH)       # enriched (parti, sehir normalize)
raw      = pd.read_csv(SPEECHES_RAW_PATH)   # raw (yasama_yili var)
vekiller = pd.read_csv(VEKILLER_PATH)

# yasama_yili'yi enriched df'ye ekle — (vekil_adi, birlesim_no, tarih) üzerinden join
# İki df'nin satır sayısı yakın ama tam aynı değil; merge ile kalanlar null kalır
yy_map = raw[["vekil_adi", "birlesim_no", "tarih", "yasama_yili"]].drop_duplicates()
df = df.merge(yy_map, on=["vekil_adi", "birlesim_no", "tarih"], how="left")

# Eşleşemeyen satırlar için yasama_yili'yi tarihten tahmin et
def yil_from_tarih(tarih_str):
    try:
        yil = int(str(tarih_str)[:4])
        if yil <= 2023: return 1
        if yil == 2024: return 2
        if yil == 2025: return 3
        return 4
    except:
        return np.nan

mask = df["yasama_yili"].isna()
df.loc[mask, "yasama_yili"] = df.loc[mask, "tarih"].apply(yil_from_tarih)

# Composite session ID
df["session_id"] = df["yasama_yili"].astype(str) + "_" + df["birlesim_no"].astype(str)

print(f"  Konuşma: {len(df):,}")
print(f"  Benzersiz oturum: {df['session_id'].nunique()}  (hedef: {TOPLAM_HEDEF_BIRLESIM})")
print(f"  Vekil listesi: {len(vekiller)}")

# ── 2. Vekil bazlı aggregasyon ────────────────────────────────
print("\n[2/5] Aggregasyon...")
ozet = df.groupby(["vekil_adi", "parti", "sehir"], dropna=False).agg(
    konusma_sayisi   = ("vekil_adi",   "count"),
    toplam_kelime    = ("kelime_sayisi","sum"),
    katildigi_birlesim = ("session_id", "nunique"),
    ilk_konusma      = ("tarih",       "min"),
    son_konusma      = ("tarih",       "max"),
).reset_index()

# ── 3. Metrikler ──────────────────────────────────────────────
print("\n[3/5] Metrikler...")
ozet["hayalet_skoru"]       = (100.0 / (ozet["konusma_sayisi"] + 1)).round(2)
ozet["kelime_basi_maliyet"] = (YILLIK_TOPLAM / ozet["toplam_kelime"].clip(lower=1)).round(2)
ozet["aktif_birlesim_orani"]       = (ozet["katildigi_birlesim"] / TOPLAM_HEDEF_BIRLESIM * 100).round(2)

# ── 4. Vekil listesiyle left-join ─────────────────────────────
# Hiç konuşmayan vekillerin de dahil edilmesi için vekiller sol tarafta
# parti/sehir join yerine sadece vekil_adi ile (isimlerde normalize fark olabilir)
final = vekiller.merge(ozet, on=["vekil_adi", "parti", "sehir"], how="left")

# Null → 0 / varsayılan
for col in ["konusma_sayisi","toplam_kelime","katildigi_birlesim","aktif_birlesim_orani"]:
    final[col] = final[col].fillna(0)
final["hayalet_skoru"]       = final["hayalet_skoru"].fillna(100.0)
final["kelime_basi_maliyet"] = final["kelime_basi_maliyet"].fillna(float(YILLIK_TOPLAM))

final = final.sort_values("hayalet_skoru", ascending=False).reset_index(drop=True)

# ── 5. Parti / coğrafi / cinsiyet kırılımları ─────────────────
print("\n[4/5] Kırılım analizleri...")

parti = final.groupby("parti").agg(
    vekil_sayisi           = ("vekil_adi",         "count"),
    ortalama_hayalet_skoru = ("hayalet_skoru",      "mean"),
    ort_kelime_basi_maliyet= ("kelime_basi_maliyet","mean"),
    parti_toplam_kelime    = ("toplam_kelime",      "sum"),
    sifir_konusmaci_sayisi = ("konusma_sayisi",     lambda x: (x==0).sum()),
).round(2).reset_index()

cografi = final.groupby("sehir").agg(
    vekil_sayisi    = ("vekil_adi",       "count"),
    ort_hayalet_skoru=("hayalet_skoru",   "mean"),
    ort_konusma     = ("konusma_sayisi",  "mean"),
).round(2).reset_index().sort_values("ort_hayalet_skoru", ascending=False)

cinsiyet = final.groupby("cinsiyet").agg(
    vekil_sayisi    = ("vekil_adi",       "count"),
    ort_hayalet_skoru=("hayalet_skoru",   "mean"),
    ort_konusma     = ("konusma_sayisi",  "mean"),
).round(2).reset_index()

sifir_konusmaci = int((final["konusma_sayisi"] == 0).sum())

# ── 6. Kaydet ─────────────────────────────────────────────────
print("\n[5/5] Kaydediliyor...")

OUTPUT_SKOR.parent.mkdir(parents=True, exist_ok=True)
final.to_csv(OUTPUT_SKOR, index=False, encoding="utf-8")
print(f"  ✓ {OUTPUT_SKOR.name}  ({len(final)} vekil)")

bulgular = {
    "en_hayalet_20": final.head(20)[
        ["vekil_adi","parti","sehir","hayalet_skoru","kelime_basi_maliyet",
         "konusma_sayisi","toplam_kelime"]
    ].to_dict("records"),
    "en_aktif_20": final.tail(20).sort_values("hayalet_skoru")[
        ["vekil_adi","parti","sehir","hayalet_skoru","kelime_basi_maliyet",
         "konusma_sayisi","toplam_kelime"]
    ].to_dict("records"),
    "parti_bazli":  parti.to_dict("records"),
    "cografi":      cografi.to_dict("records"),
    "cinsiyet_bazli": cinsiyet.to_dict("records"),
    "istatistikler": {
        "toplam_vekil":          int(len(final)),
        "toplam_konusma":        int(len(df)),
        "toplam_kelime":         int(final["toplam_kelime"].sum()),
        "sifir_konusmaci":       sifir_konusmaci,
        "ortalama_hayalet_skoru":round(float(final["hayalet_skoru"].mean()), 2),
        "analiz_edilen_birlesim":int(df["session_id"].nunique()),
        "hedef_birlesim":        TOPLAM_HEDEF_BIRLESIM,
        "kapsam_yuzdesi":        round(df["session_id"].nunique() / TOPLAM_HEDEF_BIRLESIM * 100, 1),
    }
}

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(bulgular, f, ensure_ascii=False, indent=2)
print(f"  ✓ {OUTPUT_JSON.name}")

# ── Özet ──────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("ÖZET")
print("=" * 60)
s = bulgular["istatistikler"]
print(f"  Toplam vekil:          {s['toplam_vekil']}")
print(f"  Toplam konuşma:        {s['toplam_konusma']:,}")
print(f"  Analiz edilen oturum:  {s['analiz_edilen_birlesim']} / {s['hedef_birlesim']}  (%{s['kapsam_yuzdesi']})")
print(f"  Hiç konuşmayan:        {s['sifir_konusmaci']}")
print(f"  Ort. katılım skoru:    {s['ortalama_hayalet_skoru']:.2f}")

print("\n🏆 EN DÜŞÜK KATILIMLI 5:")
for _, r in final.head(5).iterrows():
    print(f"  {r['vekil_adi']:25s} | {r['parti']:12s} | konuşma: {int(r['konusma_sayisi'])}")

print("\n✅ EN AKTİF 5:")
for _, r in final.sort_values("hayalet_skoru").head(5).iterrows():
    print(f"  {r['vekil_adi']:25s} | {r['parti']:12s} | konuşma: {int(r['konusma_sayisi'])}")

print("\n📊 PARTİ BAZLI:")
for _, r in parti.sort_values("ortalama_hayalet_skoru", ascending=False).iterrows():
    print(f"  {r['parti']:15s}: {int(r['vekil_sayisi'])} vekil | "
          f"0-konuşmacı: {int(r['sifir_konusmaci_sayisi'])} | "
          f"ort skor: {r['ortalama_hayalet_skoru']:.1f}")

print("\n✓ Bitti.")
