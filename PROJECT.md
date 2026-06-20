# 👻 MECLİS HAYALETLERİ

**TBMM 28. Dönem Parlamento Aktivite Analizi**

STAT 401 Big Data Final Project · Çağatay (Lead) · Zeynep · Bülent

---

## 📊 Proje Özeti

Bu proje, TBMM 28. Dönem'de milletvekillerinin genel kurul konuşmalarını ve yazılı soru önergelerini analiz ederek **en az aktif** milletvekillerini ("hayaletleri") tespit eder. Her vekil için bir "Hayalet Skoru" hesaplanır ve parti, şehir, cinsiyet bazlı kırılımlar sunulur.

### Araştırma Soruları

1. TBMM 28. Dönem'de en az konuşan milletvekilleri kimlerdir?
2. Her vekilin "kelime başına maliyeti" nedir?
3. Parti, coğrafya ve cinsiyet sessizliği nasıl etkiler?

---

## 🗂️ Proje Yapısı

```
401/
├── PROJECT.md                    ← bu dosya
├── fix_everything.py             ← FULL PIPELINE (tek komutla her şey)
├── deep_eda.py                   ← EDA script'i
├── fact_check.py                 ← Scope uyumluluk kontrolü
├── STAT401_FinalProject.pdf      ← Hoca'nın proje dokümanı
│
├── ZEYNEP/                       ← Veri Toplama & İşleme
│   ├── vekiller.csv              ← 600 vekil (Wikipedia)
│   ├── parsed_speeches.csv       ← 2,658 parlamento aktivitesi
│   ├── pdf_arsivi/               ← 19 TBMM tutanak PDF'i
│   ├── metin_arsivi/             ← PDF'lerden çıkarılan metinler
│   ├── requirements.txt          ← pymupdf, bs4, fuzzywuzzy
│   └── src/                      ← scraping script'leri
│
├── CAGATAY/                      ← Big Data Pipeline
│   ├── run_all.py                ← Pipeline başlatıcı
│   ├── requirements.txt          ← pyspark, pandas, numpy
│   ├── src/
│   │   ├── pipeline.py           ← Apache Spark pipeline
│   │   └── test_with_pandas.py   ← Pandas fallback
│   └── data/processed/
│       ├── vekil_skorlari.csv    ← 600 vekil × metrikler
│       └── tum_bulgular.json     ← Tüm analiz sonuçları
│
└── BULENT/                       ← Dashboard & Rapor
    ├── src/
    │   ├── app.py                ← Streamlit dashboard (5 bölüm)
    │   └── config.py             ← MOCK_MODU kontrolü
    ├── report/
    │   └── rapor.md              ← 3-4 sayfa final rapor
    ├── vekil_skorlari.csv        ← Pipeline çıktısı (kopya)
    ├── tum_bulgular.json         ← Pipeline çıktısı (kopya)
    └── requirements.txt          ← streamlit, plotly, pandas
```

---

## 🔄 Veri Akışı (Pipeline)

```
TBMM PDF'leri (www5)          Wikipedia API
      │                            │
      ▼                            ▼
  PDF → Text (pymupdf)       MP listesi (600 vekil)
      │                            │
      ▼                            ▼
  Regex parse                  vekiller.csv
  (multiline speech)                │
      │                            │
      ▼                            ▼
  parsed_speeches.csv ──────→ MERGE ←────────┘
  (2,522 konuşma +                │
   136 yazılı soru)               ▼
                           Pipeline (Pandas)
                           • hayalet_skoru
                           • kelime_basi_maliyet
                           • katilim_orani
                                  │
                                  ▼
                           vekil_skorlari.csv
                           tum_bulgular.json
                                  │
                                  ▼
                           Streamlit Dashboard
```

---

## 📈 Metrikler

| Metrik | Formül | Açıklama |
|--------|--------|----------|
| **Hayalet Skoru** | `100 / (konuşma_sayısı + 1)` | 0 = çok aktif, 100 = hiç konuşmamış |
| **Kelime Başı Maliyet** | `2.740.000 / toplam_aktivite_puanı` | Her aktivitenin vergi mükellefine TL maliyeti |
| **Söz Alınan Birleşim Oranı** | `aktif_birleşim_sayısı / 342 × 100` | Vekilin en az bir konuşma yaptığı birleşim oranı (fiziksel katılım değil) |

---

## 🚀 Çalıştırma

### Full Pipeline (sıfırdan)

```bash
cd 401
python fix_everything.py
```

Bu script sırasıyla:
1. Wikipedia'dan 600 vekili çeker (parti, şehir, cinsiyet)
2. 19 TBMM PDF'inden konuşmaları parse eder (multiline regex)
3. Yazılı soru önergelerini çıkarır
4. Pipeline'ı çalıştırır (vekil_skorlari.csv + tum_bulgular.json)
5. Çıktıları Bülent klasörüne kopyalar

### Sadece Dashboard

```bash
cd BULENT
pip install -r requirements.txt
streamlit run src/app.py
```

---

## 📊 Nihai Rakamlar

| Metrik | Değer |
|--------|-------|
| Veri kaynağı | 19 TBMM PDF + Wikipedia |
| Vekil sayısı | 600 |
| Genel kurul konuşması | 2,522 |
| Yazılı soru önergesi | 136 |
| Toplam aktivite | 2,658 |
| Sıfır aktiviteli vekil | 284 (%47) |
| Aktif vekil | 316 (%53) |
| Ortalama Hayalet Skoru | 62 |
| En aktif vekil | MERAL DANIŞ BEŞTAŞ (124 aktivite) |
| Tarih aralığı | 2 Haziran — 10 Ekim 2023 |
| Kapsanan birleşim | 14 / ~130 (%11) |
| Kadın vekil | 74 (%12.3) |

### Parti Bazlı

| Parti | Vekil | Sıfır % | Ort. Skor |
|-------|-------|---------|-----------|
| AK Parti | 312 | %55 | 68 |
| CHP | 168 | %36 | 54 |
| DEM Parti | 67 | %46 | 60 |
| İYİ Parti | 27 | %48 | 60 |
| MHP | 20 | %35 | 58 |
| Yeni Yol | 6 | %33 | 59 |

---

## 🛠️ Teknik Detaylar

### Veri Toplama (Zeynep)

- **Kaynak:** www5.tbmm.gov.tr (eski TBMM sunucusu — yeni site React SPA, scrape edilemez)
- **Yöntem:** Direkt PDF URL'lerine HTTP GET (6 cilt × 250 birleşim taranarak)
- **Text çıkarma:** pymupdf (PyMuPDF)
- **Konuşma parse:** Multiline regex (`AD SOYAD (Şehir) – metin...`)
- **Vekil listesi:** Wikipedia raw markup'tan `{{Siyasi parti renk}}` template'leri
- **Parti eşleştirme:** fuzzywuzzy (token sort ratio, threshold ≥85)

### Pipeline (Çağatay)

- **Primary:** Apache Spark (pyspark) — `pipeline.py`
- **Fallback:** Pandas — `test_with_pandas.py`
- **Merge stratejisi:** `vekiller LEFT JOIN konuşmalar` (tüm 600 vekil korunur)
- **Null handling:** Konuşması olmayan → hayalet=100, maliyet=2.740.000₺

### Dashboard (Bülent)

- **Framework:** Streamlit
- **Grafik:** Plotly (bar, scatter, go.Figure)
- **Tema:** Karanlık (custom CSS)
- **Bölümler:** Hero · Duvar · Yıldızlar · Parti · Maliyet · Coğrafi

---

## ⚠️ Bilinen Limitasyonlar

1. **Birleşim kapsamı %11:** TBMM 28. Dönem ~130 birleşimden sadece 14'üne erişilebildi. Yeni TBMM sitesi React SPA olduğu için browser'sız scrape edilemiyor.
2. **Kadın vekil tespiti %12:** İsim bazlı cinsiyet tahmini yapıldı, gerçek oran ~%20.
3. **Vekil detayları eksik:** Doğum yılı, eğitim, meslek bilgileri Wikipedia'dan çekilemedi (NA).

---

## 📝 Scope Uyumluluğu

| Gereksinim | Durum |
|-----------|-------|
| Kendi dataset'ini oluştur (scraping) | ✅ TBMM PDF + Wikipedia |
| Big data tool (Spark) | ✅ Spark + Pandas fallback |
| CSV/JSON formatında dataset | ✅ 4 dosya |
| Dashboard | ✅ Streamlit (5 bölüm, Plotly) |
| 3-4 sayfa rapor | ✅ report/rapor.md |
| Kaynak kod | ✅ Hepsi repo'da |
| MP-bazlı analiz | ✅ Hayalet skoru, maliyet |
| Parti-bazlı analiz | ✅ Karşılaştırmalı metrikler |
| Coğrafi analiz | ✅ Şehir bazlı kırılım |
| Demografik analiz | ✅ Cinsiyet bazlı |

---

## 👥 Ekip

| Üye | Rol | Sorumluluk |
|-----|-----|------------|
| **Çağatay** | Team Lead | Proje mimarisi, Spark pipeline, entegrasyon |
| **Zeynep** | Veri Mühendisi | TBMM scraping, PDF parse, vekil listesi |
| **Bülent** | Dashboard & Rapor | Streamlit dashboard, final rapor |

---

*STAT 401 — Big Data · 2025-2026 Bahar Dönemi*
