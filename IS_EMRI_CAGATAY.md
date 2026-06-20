# IS EMRİ — ÇAĞATAY (Team Lead / Master CEO)

> **Rolün:** Proje mimarı, Spark pipeline sahibi, entegrasyon sorumlusu
> **Sana kim ne veriyor:** Zeynep → `parsed_speeches.csv` + `vekiller.csv`
> **Sen kime ne veriyorsun:** Bülent → `vekil_skorlari.csv` + `tum_bulgular.json`
> **Kritik:** En teknik kişi sensin. Projenin bel kemiğini sen kuruyorsun.

---

## HAFTA 1: PROJE İSKELETİ + MOCK VERİ + SPARK SKELETON

### Adım 1.1: GitHub Repo'yu Kur

```bash
mkdir meclis-hayaletleri
cd meclis-hayaletleri
git init
mkdir -p data/raw data/processed data/mock src/scrape src/spark src/dashboard report outputs
```

### Adım 1.2: requirements.txt Yaz

```txt
pymupdf==1.24.0
beautifulsoup4==4.12.0
pyspark==3.5.0
pandas==2.1.0
numpy==1.26.0
plotly==5.18.0
streamlit==1.29.0
scikit-learn==1.3.0
fuzzywuzzy==0.18.0
python-Levenshtein==0.25.0
pandoc==2.3
```

### Adım 1.3: Mock Veri Üret

Zeynep ve Bülent'in paralel başlayabilmesi için mock veri üretmen şart. `src/spark/generate_mock_data.py`:

```python
import pandas as pd
import random

# mock_speeches.csv — 30 satır yeterli
vekiller = [
    ("Ahmet YILMAZ", "AK Parti", "İstanbul"),
    ("Mehmet KAYA", "AK Parti", "Ankara"),
    ("Ayşe DEMİR", "CHP", "İzmir"),
    ("Ali ÖZTÜRK", "CHP", "İstanbul"),
    ("Fatma ÇELİK", "AK Parti", "Bursa"),
    ("Mustafa ŞAHİN", "MHP", "Ankara"),
    ("Zeynep AYDIN", "DEM Parti", "Diyarbakır"),
    ("Hüseyin ARSLAN", "İYİ Parti", "Antalya"),
    ("Emine KOÇ", "AK Parti", "Konya"),
    ("Osman YILDIZ", "CHP", "Adana"),
    ("SESSİZ VEKİL 1", "AK Parti", "Rize"),
    ("SESSİZ VEKİL 2", "AK Parti", "Erzurum"),
    ("SESSİZ VEKİL 3", "CHP", "Edirne"),
    ("SESSİZ VEKİL 4", "MHP", "Kırıkkale"),
]

rows = []
for i in range(30):
    v = random.choice(vekiller)
    # Sessiz vekiller daha az konuşma üretsin
    if "SESSİZ" in v[0]:
        konusma_sayisi = random.randint(1, 3)
    else:
        konusma_sayisi = random.randint(5, 20)

    for j in range(konusma_sayisi):
        rows.append({
            "vekil_adi": v[0],
            "parti": v[1],
            "sehir": v[2],
            "tarih": random.choice(["2024-01-15", "2024-01-16", "2024-02-01"]),
            "birlesim_no": random.randint(1, 50),
            "konusma_metni": "Sayın Başkan, değerli milletvekilleri... " * random.randint(5, 50),
            "kelime_sayisi": random.randint(50, 2000)
        })

pd.DataFrame(rows).to_csv("data/mock/mock_speeches.csv", index=False)

# mock_vekiller.csv
pd.DataFrame([
    {"vekil_adi": v[0], "parti": v[1], "sehir": v[2],
     "cinsiyet": random.choice(["Erkek", "Kadın"]),
     "dogum_yili": random.randint(1955, 1990),
     "egitim": random.choice(["Hukuk", "İşletme", "Tıp", "Mühendislik", "Siyasal Bilgiler"]),
     "meslek": random.choice(["Avukat", "Doktor", "Mühendis", "Öğretim Üyesi", "İş İnsanı"])
    } for v in vekiller
]).to_csv("data/mock/mock_vekiller.csv", index=False)

print("Mock veriler hazır. Zeynep ve Bülent'e haber ver.")
```

### Adım 1.4: Spark Pipeline İskeletini Yaz

`src/spark/pipeline.py` — Bu dosya hem mock veriyle hem gerçek veriyle çalışacak şekilde yazılır. Dosyanın başında bir config flag'i olur:

```python
# === KONFİGÜRASYON ===
USE_MOCK = True  # Gerçek veri gelince False yap
SPEECHES_PATH = "data/mock/mock_speeches.csv" if USE_MOCK else "data/processed/parsed_speeches.csv"
VEKILLER_PATH = "data/mock/mock_vekiller.csv" if USE_MOCK else "data/processed/vekiller.csv"
# =====================

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

spark = SparkSession.builder \
    .appName("MeclisHayaletleri") \
    .master("local[*]") \
    .getOrCreate()

# 1. Veriyi oku
df = spark.read.csv(SPEECHES_PATH, header=True, inferSchema=True)
vekiller_df = spark.read.csv(VEKILLER_PATH, header=True, inferSchema=True)
toplam_birlesim = df.select("birlesim_no").distinct().count()

print(f"Toplam konuşma satırı: {df.count()}")
print(f"Toplam birleşim: {toplam_birlesim}")

# 2. Vekil bazlı aggregasyon
ozet_df = df.groupBy("vekil_adi", "parti", "sehir").agg(
    F.count("*").alias("konusma_sayisi"),
    F.sum("kelime_sayisi").alias("toplam_kelime"),
    F.countDistinct("birlesim_no").alias("katildigi_birlesim")
)

# 3. Metrikler
AYLIK_MAAS = 170000  # TL, 2024

skor_df = ozet_df.withColumn("hayalet_skoru", 
    F.round(100.0 / (F.col("konusma_sayisi") + 1), 2)
).withColumn("kelime_basi_maliyet",
    F.round((AYLIK_MAAS * 12) / F.greatest(F.col("toplam_kelime"), F.lit(1)), 2)
).withColumn("katilim_orani",
    F.round(F.col("katildigi_birlesim") / F.lit(toplam_birlesim) * 100, 2)
)

# 4. Vekil bilgileriyle join
final_df = skor_df.join(vekiller_df, on=["vekil_adi", "parti", "sehir"], how="left")

# 5. Hayalet skoruna göre sırala
final_df.orderBy(F.col("hayalet_skoru").desc()).show(20, truncate=False)

# 6. Kaydet
final_df.coalesce(1).write.csv("data/processed/vekil_skorlari.csv", header=True, mode="overwrite")

print("Pipeline tamamlandı. Çıktı: data/processed/vekil_skorlari.csv")
```

Bu iskeleti mock veriyle çalıştır, çıktı al. Hafta 1 sonunda bu çalışıyor olmalı.

---

## HAFTA 2: GERÇEK VERİYLE BULUŞMA + METRİK TAMAMLAMA

### Adım 2.1: Gerçek Veriyi Al ve Validate Et

Zeynep `parsed_speeches.csv` + `vekiller.csv` teslim ettiğinde:

```python
# validate_data.py - HEMEN ÇALIŞTIR, hataları Zeynep'e bildir
import pandas as pd

df = pd.read_csv("data/processed/parsed_speeches.csv")
vekiller = pd.read_csv("data/processed/vekiller.csv")

# Kontroller
assert df['vekil_adi'].notna().all(), "Boş vekil adı var!"
assert df['kelime_sayisi'].notna().all(), "Boş kelime sayısı var!"
assert (df['kelime_sayisi'] > 0).all(), "0 veya negatif kelime sayısı var!"
assert df['parti'].nunique() >= 3, "Parti sayısı az, eksik veri olabilir!"

# Vekil isimleri tutuyor mu?
speech_names = set(df['vekil_adi'].unique())
vekil_names = set(vekiller['vekil_adi'].unique())
ortak = speech_names & vekil_names
sadece_konusma = speech_names - vekil_names
sadece_liste = vekil_names - speech_names

print(f"Ortak isim: {len(ortak)}")
print(f"Sadece konuşmalarda: {len(sadece_konusma)} → {list(sadece_konusma)[:10]}")
print(f"Sadece listede: {len(sadece_liste)} → {list(sadece_liste)[:10]}")
```

`fuzzywuzzy` ile eşleşmeyen isimleri match'le:

```python
from fuzzywuzzy import process

for name in sadece_konusma:
    match, score = process.extractOne(name, list(vekil_names))
    if score > 85:
        print(f"  {name} → {match} (skor: {score})")
```

Hataları WhatsApp grubuna at, Zeynep düzeltsin.

### Adım 2.2: USE_MOCK=False Yap ve Pipeline'ı Çalıştır

`pipeline.py`'da `USE_MOCK = False` yap, gerçek veriyle çalıştır. Çıktıyı kontrol et.

### Adım 2.3: Ek Metrikler Ekle

`src/spark/metrics.py`:

```python
# Parti bazlı özet
parti_df = final_df.groupBy("parti").agg(
    F.count("*").alias("vekil_sayisi"),
    F.avg("hayalet_skoru").alias("ortalama_hayalet_skoru"),
    F.avg("kelime_basi_maliyet").alias("ort_kelime_basi_maliyet"),
    F.sum("toplam_kelime").alias("parti_toplam_kelime"),
    F.count(F.when(F.col("konusma_sayisi") == 0, 1)).alias("sifir_konusmaci_sayisi")
)

# Coğrafi özet
cografi_df = final_df.groupBy("sehir").agg(
    F.count("*").alias("vekil_sayisi"),
    F.avg("hayalet_skoru").alias("ort_hayalet_skoru"),
    F.avg("konusma_sayisi").alias("ort_konusma")
)

# Demografik özet (cinsiyet)
cinsiyet_df = final_df.groupBy("cinsiyet").agg(...)
```

---

## HAFTA 3: NLP ANALİZİ

`src/spark/nlp_analysis.py`:

### Adım 3.1: TF-IDF ile Anahtar Kelime Çıkarımı

```python
from pyspark.ml.feature import Tokenizer, StopWordsRemover, HashingTF, IDF

# Tokenize
tokenizer = Tokenizer(inputCol="konusma_metni", outputCol="words")
df_token = tokenizer.transform(df)

# Türkçe stop words (internetten hazır liste indir ya da NLTK kullan)
stop_words = ["ve", "bir", "bu", "de", "da", "için", "ile", "ki", "ama", "olarak", "olarak", "çok", "daha", "her", "sonra", "gibi", "kadar"]
remover = StopWordsRemover(inputCol="words", outputCol="filtered_words", stopWords=stop_words)
df_filtered = remover.transform(df_token)

# TF-IDF
hashingTF = HashingTF(inputCol="filtered_words", outputCol="raw_features", numFeatures=5000)
idf = IDF(inputCol="raw_features", outputCol="features")
featurized = idf.fit(hashingTF.transform(df_filtered)).transform(hashingTF.transform(df_filtered))
```

### Adım 3.2: En Aktif vs En Pasif Vekillerin Karşılaştırması

En pasif 10 ve en aktif 10 vekilin konuşmalarını ayrı ayrı grupla, TF-IDF skorlarını karşılaştır. Hangi kelimeler hangi grupta daha baskın?

```python
# Top 10 hayalet vs Top 10 aktif
top_hayalet = final_df.orderBy("hayalet_skoru", ascending=False).limit(10)
top_aktif = final_df.orderBy("hayalet_skoru", ascending=True).limit(10)

# Onların konuşmalarını filtrele ve kelime frekansı çıkar
hayalet_konusmalar = df.join(top_hayalet.select("vekil_adi"), "vekil_adi")
aktif_konusmalar = df.join(top_aktif.select("vekil_adi"), "vekil_adi")
```

### Adım 3.3: Bülent'e Teslim Edilecek JSON'u Üret

```python
import json

bulgular = {
    "en_hayalet_20": final_df.orderBy("hayalet_skoru", ascending=False).limit(20)
        .select("vekil_adi", "parti", "sehir", "hayalet_skoru", "kelime_basi_maliyet", 
                "konusma_sayisi", "toplam_kelime").toPandas().to_dict("records"),
    "en_aktif_20": final_df.orderBy("hayalet_skoru", ascending=True).limit(20)
        .select(...).toPandas().to_dict("records"),
    "parti_bazli": parti_df.toPandas().to_dict("records"),
    "cografi": cografi_df.toPandas().to_dict("records"),
    "cinsiyet_bazli": cinsiyet_df.toPandas().to_dict("records"),
    "istatistikler": {
        "toplam_vekil": final_df.count(),
        "toplam_konusma": df.count(),
        "toplam_kelime": int(final_df.agg(F.sum("toplam_kelime")).collect()[0][0]),
        "sifir_konusmaci": int(final_df.filter(F.col("konusma_sayisi") == 0).count()),
        "ortalama_hayalet_skoru": float(final_df.agg(F.avg("hayalet_skoru")).collect()[0][0]),
    }
}

with open("data/processed/tum_bulgular.json", "w", encoding="utf-8") as f:
    json.dump(bulgular, f, ensure_ascii=False, indent=2)

# CSV'yi de kaydet (zaten pipeline'da kaydettin)
# data/processed/vekil_skorlari.csv
```

---

## HAFTA 4-5: ENTEGRASYON + OPTİMİZASYON

- Zeynep'ten gelen güncel verilerle pipeline'ı tekrar çalıştır
- Bülent'in dashboard'unu çalıştırıp test et
- Hata varsa düzelt
- Performans optimizasyonu: Spark partition sayısını ayarla, cache kullan

---

## SANA ÖZEL KONTROL LİSTESİ

- [ ] H1: GitHub repo kuruldu, mock data üretildi, pipeline iskeleti çalışıyor
- [ ] H2: Zeynep'ten veri alındı, validate edildi, hatalar iletildi
- [ ] H2: Gerçek veriyle pipeline çalıştı, `vekil_skorlari.csv` üretildi
- [ ] H3: NLP analizi tamam, `tum_bulgular.json` üretildi
- [ ] H3: **BÜLENT'E TESLİMAT YAPILDI** (CSV + JSON)
- [ ] H5: Dashboard + rapor kontrol edildi, final onay verildi

---

## KRİTİK HATIRLATMALAR

1. **Mock veriyi H1'de mutlaka üret.** Yoksa Bülent ve Zeynep seni bekler, zincir kırılır.
2. **CSV sözleşmesine sadık kal.** Zeynep'in ürettiği CSV'de sütun ismi `vekil_adi` değil de `isim` olursa pipeline patlar. Validate et, hemen söyle.
3. **USE_MOCK flag'ini unutma.** Mock'tan gerçek veriye geçerken sadece bu flag'i değiştir, kodda başka değişiklik yapma.
4. **Bülent'e JSON yapısını erkenden göster.** Mock JSON üretip H1'de Bülent'e ver ki dashboard'u ona göre yazsın.
5. **Spark'ı local[*] modda çalıştır.** Cluster kurmana gerek yok, 600 vekil × 130 birleşim = tek node'da rahat işler.
