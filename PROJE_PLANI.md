# MECLİS HAYALETLERİ — Ana Proje Planı

> **Proje:** STAT 401 Final Project — TBMM'de En Az Konuşan Vekillerin Analizi
> **Ekip:** Çağatay (Lead), Zeynep, Bülent
> **Teslim:** Dataset + Spark kodu + Dashboard + 3-4 sayfa rapor

---

## MİMARİ ÖZET

```
┌──────────────────────┐
│      ZEYNEP          │  →  parsed_speeches.csv
│  Veri Toplama +      │  →  vekiller.csv
│  Temizleme           │
└──────────┬───────────┘
           │ (bu iki dosyayı Çağatay'a teslim)
           ▼
┌──────────────────────┐
│      ÇAĞATAY         │  →  vekil_skorlari.csv
│  Spark Pipeline +    │  →  topic_analysis.json
│  NLP Analizi         │  →  tum_bulgular.json
└──────────┬───────────┘
           │ (bu üç dosyayı Bülent'e teslim)
           ▼
┌──────────────────────┐
│      BÜLENT          │  →  Dashboard (Streamlit)
│  Dashboard +         │  →  Rapor (PDF)
│  Rapor               │
└──────────────────────┘
```

**Kritik kural:** Herkes çalışmaya MOCK VERİ ile PARALEL başlar. Bekleme yok. Gerçek veri gelince swap edilir.

---

## DOSYA YAPISI (GitHub repo)

```
meclis-hayaletleri/
├── README.md
├── PROJE_PLANI.md              ← bu dosya
├── IS_EMRI_CAGATAY.md
├── IS_EMRI_ZEYNEP.md
├── IS_EMRI_BULENT.md
├── requirements.txt
├── data/
│   ├── raw/                    ← Zeynep'in indirdigi PDF'ler
│   ├── processed/              ← Çağatay'ın ürettiği CSV'ler
│   │   ├── parsed_speeches.csv
│   │   ├── vekiller.csv
│   │   ├── vekil_skorlari.csv
│   │   └── tum_bulgular.json
│   └── mock/                   ← mock veriler (paralel çalışma için)
│       ├── mock_speeches.csv
│       └── mock_vekiller.csv
├── src/
│   ├── scrape/                 ← Zeynep
│   │   ├── download_pdfs.py
│   │   ├── extract_text.py
│   │   ├── parse_speeches.py
│   │   └── scrape_vekiller.py
│   ├── spark/                  ← Çağatay
│   │   ├── pipeline.py
│   │   ├── metrics.py
│   │   └── nlp_analysis.py
│   └── dashboard/              ← Bülent
│       ├── app.py
│       └── pages/
├── report/
│   └── rapor.md                ← Bülent
└── outputs/
    └── rapor.pdf
```

---

## BAĞIMLILIKLAR VE TESLIMAT ZINCIRI

### Teslimat 1: Zeynep → Çağatay

| Dosya | Format | İçerik | Ne zaman |
|-------|--------|--------|----------|
| `parsed_speeches.csv` | CSV, UTF-8 | Her satır bir konuşma: vekil_adi, parti, sehir, tarih, birlesim_no, konusma_metni, kelime_sayisi | Hafta 2 sonu |
| `vekiller.csv` | CSV, UTF-8 | Her satır bir vekil: vekil_adi, parti, sehir, cinsiyet, dogum_yili, egitim, meslek | Hafta 2 sonu |

**Sözleşme (Contract):**
- Sütun isimleri TAM olarak yukarıdaki gibi olacak
- `vekil_adi` formatı: "Ad SOYAD" (baş harfler büyük)
- `tarih` formatı: YYYY-MM-DD
- `kelime_sayisi` integer, boş olamaz
- Eksik veri olan satırlar `NA` yazılacak, boş bırakılmayacak
- CSV separator: `,` (virgül), quote char: `"`

### Teslimat 2: Çağatay → Bülent

| Dosya | Format | İçerik | Ne zaman |
|-------|--------|--------|----------|
| `vekil_skorlari.csv` | CSV, UTF-8 | vekil_adi, parti, sehir, konusma_sayisi, toplam_kelime, hayalet_skoru, kelime_basi_maliyet, katilim_orani | Hafta 4 sonu |
| `tum_bulgular.json` | JSON | Tüm analiz sonuçları (parti bazlı, coğrafi, demografik kırılımlar) | Hafta 4 sonu |

**Sözleşme:**
- `hayalet_skoru`: 0-100 float
- `kelime_basi_maliyet`: TL cinsinden float
- JSON yapısı: `{"parti_bazli": {...}, "cografi": {...}, "top_20_hayalet": [...], "top_20_aktif": [...]}`

### Teslimat 3: Bülent → Hoca (Final)

| Dosya | Format | Açıklama |
|-------|--------|----------|
| `app.py` | Python (Streamlit) | Çalışan dashboard |
| `rapor.pdf` | PDF | 3-4 sayfa final rapor |

---

## ZAMAN ÇİZELGESİ

| Hafta | Zeynep | Çağatay | Bülent |
|-------|--------|---------|--------|
| **H1** | Scraping script'leri yaz, testim amaçlı 5 PDF indir ve text çıkar | Proje iskeletini kur (GitHub, klasör yapısı, requirements.txt). Mock data üret. Spark pipeline skeleton'ı yaz. | Streamlit skeleton kur. Mock data ile dashboard iskeletini oluştur. Rapor taslağını yaz (boş başlıklar). |
| **H2** | Tüm PDF'leri indir, text extraction, konuşma parse. Vekil listesini çıkar. **Çağatay'a CSV'leri teslim et.** | Gerçek veriyi al, pipeline'ı çalıştır. Parse hatalarını Zeynep'e bildir. Metrik hesaplamalarını yap. | Dashboard sayfalarını mock data ile tamamla (5 sayfa). Raporun metodoloji kısmını yaz. |
| **H3** | Çağatay'dan gelen parse hatalarını düzelt. Eksik veri varsa tamamla. | NLP analizi (topic modeling). Tüm metrikleri hesapla. **Bülent'e skor ve bulgu dosyalarını teslim et.** | Gerçek veriyle dashboard'u güncelle. Görselleri üret. |
| **H4** | Code review, dokümantasyon, scraping bölümünün rapor kısmını yaz (Bülent'e ilet). | Pipeline optimizasyonu. Ek analizler. | Tüm görseller dashboard'da. Raporun bulgular kısmını yaz. |
| **H5** | Test, bug fix. | Test, bug fix. | Raporu tamamla. Dashboard son rötuş. |
| **H6** | Sunum hazırlığı (opsiyonel). | Sunum hazırlığı (opsiyonel). | **PDF raporu teslim et.** Demo videosu (istenirse). |

---

## İLETİŞİM KURALLARI

1. **GitHub:** Tüm kod burada. Herkes kendi branch'inde çalışır, Çağatay merge eder.
2. **WhatsApp grubu:** Günlük hızlı iletişim.
3. **CSV sözleşmesi kutsaldır:** Sütun ismi, format, encoding değişirse HEMEN herkese haber ver.
4. **Blokaj durumu:** Bir şey eksikse ve ilerleyemiyorsan, AYNI GÜN yaz. "Hallederim" deyip 3 gün kaybolma.

---

## MOCK VERİ (Paralel Başlangıç İçin)

Herkesin H1'de başlayabilmesi için Çağatay şu mock dosyaları oluşturacak:

### mock_speeches.csv (20 satır yeterli)
```csv
vekil_adi,parti,sehir,tarih,birlesim_no,konusma_metni,kelime_sayisi
Ahmet YILMAZ,AK Parti,İstanbul,2024-01-15,1,"Sayın Başkan değerli milletvekilleri...",342
Ayşe DEMİR,CHP,Ankara,2024-01-15,1,"Bu konuda grubum adına söz aldım...",218
...
```

### mock_vekiller.csv (10 satır yeterli)
```csv
vekil_adi,parti,sehir,cinsiyet,dogum_yili,egitim,meslek
Ahmet YILMAZ,AK Parti,İstanbul,Erkek,1975,Hukuk,Avukat
Ayşe DEMİR,CHP,Ankara,Kadın,1982,Siyasal Bilgiler,Öğretim Üyesi
...
```

---

**Son söz:** Bu planın ruhu şu: Herkes 1. haftadan itibaren kendi işinde ilerler. Zeynep veriyi toplarken Çağatay mock veriyle pipeline yazar, Bülent mock veriyle dashboard çatar. Gerçek veri gelince "swap" yapılır, 1 günde entegre edilir. Kimse "Zeynep'in işi bitsin de başlayayım" demez. Herkesin IS_EMRI_*.md dosyasında adım adım ne yapacağı yazıyor.
