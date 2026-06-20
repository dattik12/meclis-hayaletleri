"""
ANA SPARK PIPELINE — Meclis Hayaletleri

Çalıştır: python src/pipeline.py

Yaptıkları:
1. Konuşma verisini oku (mock veya gerçek)
2. Vekil bazlı aggregasyon yap
3. Tüm metrikleri hesapla (hayalet skoru, kelime başı maliyet...)
4. Parti, coğrafi, demografik kırılımları çıkar
5. vekil_skorlari.csv + tum_bulgular.json üret

KONFİGÜRASYON: Dosyanın başındaki USE_MOCK değişkeniyle
mock/gerçek veri arasında geçiş yap.
"""

# ═══════════════════════════════════════════
# KONFİGÜRASYON
# ═══════════════════════════════════════════
USE_MOCK = False  # Gerçek veri — parsed_speeches.csv (295 benzersiz oturum, 26,308 konuşma)

if USE_MOCK:
    SPEECHES_PATH = "data/mock/mock_speeches.csv"
    VEKILLER_PATH = "data/mock/mock_vekiller.csv"
else:
    SPEECHES_PATH = "../ZEYNEP/parsed_speeches_all.csv"  # yasama_yili sütunu olan tam kaynak
    VEKILLER_PATH = "data/processed/vekiller.csv"

OUTPUT_SKOR = "data/processed/vekil_skorlari.csv"
OUTPUT_JSON = "data/processed/tum_bulgular.json"

AYLIK_MAAS = 170000      # TL (2024 milletvekili maaşı)
YILLIK_ODENEK = 700000   # TL (yaklaşık yıllık ek ödenek)
YILLIK_TOPLAM = AYLIK_MAAS * 12 + YILLIK_ODENEK  # yaklaşık 2.740.000 TL
# ═══════════════════════════════════════════

import json
from pathlib import Path

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Spark oturumu
spark = SparkSession.builder \
    .appName("MeclisHayaletleri") \
    .master("local[*]") \
    .config("spark.sql.shuffle.partitions", "4") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

print("=" * 60)
print("MECLİS HAYALETLERİ — Spark Pipeline")
print(f"Mod: {'MOCK VERİ' if USE_MOCK else 'GERÇEK VERİ'}")
print(f"Konuşmalar: {SPEECHES_PATH}")
print(f"Vekiller: {VEKILLER_PATH}")
print("=" * 60)

# ═══════════════════════════════════════════
# ADIM 1: VERİYİ YÜKLE
# ═══════════════════════════════════════════

print("\n[1/5] Veri yükleniyor...")

df = spark.read.csv(SPEECHES_PATH, header=True, inferSchema=True)
vekiller_df = spark.read.csv(VEKILLER_PATH, header=True, inferSchema=True)

# Toplam birleşim: tüm dönem için 342 (enumerated UUID sayısı).
# NOT: birlesim_no her yasama yılında sıfırlanır — (yasama_yili, birlesim_no)
# kombinasyonu gerçek session ID'dir. 295 oturumda konuşma verisi var.
TOPLAM_HEDEF_BIRLESIM = 342   # dönemin tamamı (ulaşılamayanlar dahil)
toplam_birlesim = TOPLAM_HEDEF_BIRLESIM

print(f"  Konuşma satırı: {df.count()}")
print(f"  Benzersiz vekil (konuşmalarda): {df.select('vekil_adi').distinct().count()}")
print(f"  Benzersiz vekil (listede): {vekiller_df.count()}")
print(f"  Toplam birleşim: {toplam_birlesim}")
print(f"  Partiler: {[r[0] for r in df.select('parti').distinct().collect()]}")

# ═══════════════════════════════════════════
# ADIM 2: VEKİL BAZLI AGGREGASYON
# ═══════════════════════════════════════════

print("\n[2/5] Vekil bazlı aggregasyon...")

# birlesim_no her yasama_yili'nde sıfırlanır — gerçek session için composite key kullan
df = df.withColumn("session_id",
    F.concat(F.col("yasama_yili").cast("string"), F.lit("_"),
             F.col("birlesim_no").cast("string")))

ozet_df = df.groupBy("vekil_adi", "parti", "sehir").agg(
    F.count("*").alias("konusma_sayisi"),
    F.sum("kelime_sayisi").alias("toplam_kelime"),
    F.countDistinct("session_id").alias("katildigi_birlesim"),
    F.min("tarih").alias("ilk_konusma"),
    F.max("tarih").alias("son_konusma")
)

# ═══════════════════════════════════════════
# ADIM 3: METRİK HESAPLAMALARI
# ═══════════════════════════════════════════

print("\n[3/5] Metrikler hesaplanıyor...")

skor_df = ozet_df \
    .withColumn("hayalet_skoru",
        F.round(100.0 / (F.col("konusma_sayisi") + 1), 2)
    ) \
    .withColumn("kelime_basi_maliyet",
        F.round(
            F.lit(YILLIK_TOPLAM) / F.greatest(F.col("toplam_kelime"), F.lit(1)),
            2
        )
    ) \
    .withColumn("aktif_birlesim_orani",
        F.round(F.col("katildigi_birlesim") / F.lit(toplam_birlesim) * 100, 2)
    )

# Sol taraf vekiller_df olmalı — konuşması olmayan vekillerin de dahil edilmesi için
# skor_df.join(vekiller_df, how="left") yanlış: sadece konuşanları kapsar
final_df = vekiller_df.join(skor_df, on=["vekil_adi", "parti", "sehir"], how="left")

# Hiç konuşmayan vekillerin null alanlarını varsayılanlarla doldur
final_df = final_df.fillna({
    "cinsiyet": "NA",
    "dogum_yili": 0,
    "egitim": "NA",
    "meslek": "NA",
    "konusma_sayisi": 0,
    "toplam_kelime": 0,
    "katildigi_birlesim": 0,
    "aktif_birlesim_orani": 0.0,
})
# 0-konuşmalı vekiller için skoru ve maliyeti ayrıca ata
final_df = final_df \
    .withColumn("hayalet_skoru",
        F.when(F.col("hayalet_skoru").isNull(), F.lit(100.0))
         .otherwise(F.col("hayalet_skoru"))
    ) \
    .withColumn("kelime_basi_maliyet",
        F.when(F.col("kelime_basi_maliyet").isNull(), F.lit(float(YILLIK_TOPLAM)))
         .otherwise(F.col("kelime_basi_maliyet"))
    )

# Cache'le (birden fazla kullanacağız)
final_df.cache()

# ═══════════════════════════════════════════
# ADIM 4: ÖZET ANALİZLER
# ═══════════════════════════════════════════

print("\n[4/5] Özet analizler...")

# --- En hayalet 20 ---
en_hayalet_20 = final_df \
    .orderBy(F.col("hayalet_skoru").desc()) \
    .limit(20) \
    .select("vekil_adi", "parti", "sehir", "hayalet_skoru", "kelime_basi_maliyet",
            "konusma_sayisi", "toplam_kelime")

# --- En aktif 20 ---
en_aktif_20 = final_df \
    .orderBy(F.col("hayalet_skoru").asc()) \
    .limit(20) \
    .select("vekil_adi", "parti", "sehir", "hayalet_skoru", "kelime_basi_maliyet",
            "konusma_sayisi", "toplam_kelime")

# --- Parti bazlı ---
parti_bazli = final_df.groupBy("parti").agg(
    F.count("*").alias("vekil_sayisi"),
    F.round(F.avg("hayalet_skoru"), 2).alias("ortalama_hayalet_skoru"),
    F.round(F.avg("kelime_basi_maliyet"), 2).alias("ort_kelime_basi_maliyet"),
    F.sum("toplam_kelime").alias("parti_toplam_kelime"),
    F.sum(F.when(F.col("konusma_sayisi") == 0, 1).otherwise(0)).alias("sifir_konusmaci_sayisi")
)

# --- Coğrafi ---
cografi_bazli = final_df.groupBy("sehir").agg(
    F.count("*").alias("vekil_sayisi"),
    F.round(F.avg("hayalet_skoru"), 2).alias("ort_hayalet_skoru"),
    F.round(F.avg("konusma_sayisi"), 2).alias("ort_konusma")
)

# --- Cinsiyet bazlı ---
cinsiyet_bazli = final_df.groupBy("cinsiyet").agg(
    F.count("*").alias("vekil_sayisi"),
    F.round(F.avg("hayalet_skoru"), 2).alias("ort_hayalet_skoru"),
    F.round(F.avg("konusma_sayisi"), 2).alias("ort_konusma")
)

# --- Genel istatistikler ---
toplam_vekil = final_df.count()
toplam_konusma = df.count()
toplam_kelime = final_df.agg(F.sum("toplam_kelime")).collect()[0][0] or 0
sifir_konusmaci = final_df.filter(F.col("konusma_sayisi") == 0).count()
ort_hayalet = final_df.agg(F.avg("hayalet_skoru")).collect()[0][0] or 0

# ═══════════════════════════════════════════
# ADIM 5: ÇIKTILARI KAYDET
# ═══════════════════════════════════════════

print("\n[5/5] Çıktılar kaydediliyor...")

# --- vekil_skorlari.csv ---
Path(OUTPUT_SKOR).parent.mkdir(parents=True, exist_ok=True)

final_pd = final_df.orderBy(F.col("hayalet_skoru").desc()).toPandas()
final_pd.to_csv(OUTPUT_SKOR, index=False, encoding="utf-8")
print(f"  ✓ {OUTPUT_SKOR} — {len(final_pd)} vekil")

# --- tum_bulgular.json ---
bulgular = {
    "en_hayalet_20": [row.asDict() for row in en_hayalet_20.collect()],
    "en_aktif_20": [row.asDict() for row in en_aktif_20.collect()],
    "parti_bazli": [row.asDict() for row in parti_bazli.collect()],
    "cografi": sorted(
        [row.asDict() for row in cografi_bazli.collect()],
        key=lambda x: x.get("ort_hayalet_skoru", 0), reverse=True
    ),
    "cinsiyet_bazli": [row.asDict() for row in cinsiyet_bazli.collect()],
    "istatistikler": {
        "toplam_vekil": int(toplam_vekil),
        "toplam_konusma": int(toplam_konusma),
        "toplam_kelime": int(toplam_kelime),
        "sifir_konusmaci": int(sifir_konusmaci),
        "ortalama_hayalet_skoru": round(float(ort_hayalet), 2)
    }
}

with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(bulgular, f, ensure_ascii=False, indent=2)
print(f"  ✓ {OUTPUT_JSON}")

# ═══════════════════════════════════════════
# ÖZET RAPOR
# ═══════════════════════════════════════════

print("\n" + "=" * 60)
print("PIPELINE TAMAMLANDI — ÖZET")
print("=" * 60)
print(f"  Mod:              {'MOCK' if USE_MOCK else 'GERÇEK'}")
print(f"  Toplam vekil:     {toplam_vekil}")
print(f"  Toplam konuşma:   {toplam_konusma}")
print(f"  Toplam kelime:    {toplam_kelime:,}")
print(f"  Hiç konuşmayan:   {sifir_konusmaci} 👻")
print(f"  Ort. hayalet sk:  {ort_hayalet:.2f}")
print(f"  Yıllık maliyet:   {YILLIK_TOPLAM:,} TL/varsayılan")

print("\n🏆 EN SESSİZ 5 VEKİL:")
hayalet_5 = final_df.orderBy(F.col("hayalet_skoru").desc()).limit(5)
for row in hayalet_5.collect():
    print(f"  {row['vekil_adi']:20s} | {row['parti']:12s} | "
          f"Skor: {row['hayalet_skoru']:6.1f} | "
          f"Konuşma: {row['konusma_sayisi']:3d} | "
          f"TL/Kelime: {row['kelime_basi_maliyet']:>10,.0f}")

print("\n✅ EN AKTİF 5 VEKİL:")
aktif_5 = final_df.orderBy(F.col("hayalet_skoru").asc()).limit(5)
for row in aktif_5.collect():
    print(f"  {row['vekil_adi']:20s} | {row['parti']:12s} | "
          f"Skor: {row['hayalet_skoru']:6.1f} | "
          f"Konuşma: {row['konusma_sayisi']:3d} | "
          f"Kelime: {int(row['toplam_kelime']):,}")

print("\n📊 PARTİ BAZLI:")
for row in parti_bazli.orderBy(F.col("ortalama_hayalet_skoru").desc()).collect():
    print(f"  {row['parti']:15s}: {row['vekil_sayisi']:3d} vekil | "
          f"Ort Hayalet: {row['ortalama_hayalet_skoru']:6.1f} | "
          f"0-konuşmacı: {row['sifir_konusmaci_sayisi']}")

print("\n✓ Bitti. Çıktılar data/processed/ altında.")
print("  → Bülent'e gönder: vekil_skorlari.csv + tum_bulgular.json")

spark.stop()
