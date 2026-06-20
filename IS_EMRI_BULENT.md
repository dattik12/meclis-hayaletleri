# İŞ EMRİ — BÜLENT (Dashboard & Rapor)

> **Rolün:** Veriyi görselleştir, hikayeleştir, sun. Teknik derinlik değil, anlatım ve tasarım senden.
> **Sana kim ne veriyor:** Çağatay → `vekil_skorlari.csv` + `tum_bulgular.json`
> **Sen kime ne veriyorsun:** Hoca → Dashboard (Streamlit) + Rapor (PDF)
> **Kritik:** Kod yazmayı en basit seviyede tut. Streamlit sürükle-bırak gibidir. Bol bol kopyala-yapıştır yapacaksın.

---

## SENİN ÜRETECEĞİN İKİ ŞEY

### 1. Dashboard — Streamlit Uygulaması

Çalışan, interaktif, 5 sayfalı web uygulaması. Çağatay'ın verdiği CSV ve JSON dosyalarını okuyup gösterir.

### 2. Rapor — 3-4 Sayfa PDF

Akademik formatta, bulguları özetleyen, görseller içeren final raporu.

---

## HAFTA 1: MOCK VERİ İLE BAŞLA

Çağatay H1'de sana iki şey verecek:
1. `data/mock/mock_vekiller.csv` — sahte vekil listesi (10 satır)
2. `data/mock/mock_speeches.csv` — sahte konuşma verisi (30 satır)

VEYA Çağatay daha da iyisini yapıp mock `tum_bulgular.json` da verebilir.

### Adım 1.1: Streamlit'i Kur

```bash
pip install streamlit plotly pandas
```

### Adım 1.2: Dashboard İskeletini Yaz

`src/dashboard/app.py`:

```python
import streamlit as st
import pandas as pd
import plotly.express as px
import json

st.set_page_config(page_title="Meclis Hayaletleri", layout="wide")
st.title("👻 MECLİS HAYALETLERİ")
st.subheader("TBMM'de En Az Konuşan Milletvekilleri")

# === VERİYİ YÜKLE ===
# Önce mock, sonra gerçek veriyle değiştir
@st.cache_data
def load_data():
    df = pd.read_csv("data/mock/vekil_skorlari.csv")  # Çağatay üretince yolu güncelle
    return df

df = load_data()

# === SIDEBAR ===
st.sidebar.header("Filtreler")
partiler = st.sidebar.multiselect("Parti seç", df['parti'].unique(), default=df['parti'].unique())
sehirler = st.sidebar.multiselect("Şehir seç", df['sehir'].unique())

# Filtrele
filtered = df[df['parti'].isin(partiler)]
if sehirler:
    filtered = filtered[filtered['sehir'].isin(sehirler)]

# === ANA TABLO: HAYALET LİDERLİK TABLOSU ===
st.header("🏆 Hayalet Liderlik Tablosu")

# En sessizden en aktife sırala
sorted_df = filtered.sort_values("hayalet_skoru", ascending=False)

# Tabloyu göster (önce en önemli sütunlar)
st.dataframe(
    sorted_df[['vekil_adi', 'parti', 'sehir', 'konusma_sayisi', 
               'toplam_kelime', 'hayalet_skoru', 'kelime_basi_maliyet']],
    use_container_width=True,
    column_config={
        "hayalet_skoru": st.column_config.NumberColumn("Hayalet Skoru", format="%.1f"),
        "kelime_basi_maliyet": st.column_config.NumberColumn("Kelime Başı Maliyet (TL)", format="%.2f"),
    }
)

# === METRİK KARTLARI ===
col1, col2, col3, col4 = st.columns(4)
col1.metric("Toplam Vekil", len(df))
col2.metric("Hiç Konuşmayan", len(df[df['konusma_sayisi'] == 0]))
col3.metric("Ortalama Hayalet Skoru", f"{df['hayalet_skoru'].mean():.1f}")
col4.metric("En Pahalı Kelime", f"{df['kelime_basi_maliyet'].max():.0f} TL")
```

### Adım 1.3: Sayfaları Oluştur

Streamlit'te çok sayfalı uygulama için `src/dashboard/pages/` klasörü:

**Sayfa 1 — Genel Bakış (`pages/1_Genel_Bakis.py`):**
Yukarıdaki tablo + metrik kartları. Bu zaten `app.py`'de var. Aynı sayfaya koy.

**Sayfa 2 — Parti Karnesi (`pages/2_Parti_Karnesi.py`):**

```python
import streamlit as st
import pandas as pd
import plotly.express as px

df = pd.read_csv("data/processed/vekil_skorlari.csv")  # Çağatay'ın dosyası

st.header("📊 Parti Bazlı Analiz")

# Box plot: her partinin konuşma sayısı dağılımı
fig = px.box(df, x="parti", y="konusma_sayisi", 
             color="parti", title="Partilere Göre Konuşma Sayısı Dağılımı",
             labels={"konusma_sayisi": "Konuşma Sayısı", "parti": "Parti"})
st.plotly_chart(fig, use_container_width=True)

# Bar chart: her partinin ortalama hayalet skoru
parti_ort = df.groupby("parti")["hayalet_skoru"].mean().sort_values(ascending=False).reset_index()
fig2 = px.bar(parti_ort, x="parti", y="hayalet_skoru", 
              color="parti", title="Parti Ortalama Hayalet Skoru",
              labels={"hayalet_skoru": "Ortalama Hayalet Skoru"})
st.plotly_chart(fig2, use_container_width=True)

# Her partideki zero-speaker sayısı
sifir = df[df['konusma_sayisi'] == 0].groupby("parti").size().reset_index(name="sifir_konusmaci")
st.dataframe(sifir)
```

**Sayfa 3 — Coğrafi Harita (`pages/3_Cografi_Harita.py`):**

```python
import streamlit as st
import pandas as pd
import plotly.express as px

df = pd.read_csv("data/processed/vekil_skorlari.csv")

st.header("🗺️ Seçim Bölgesine Göre Sessizlik Haritası")

# Şehir bazlı ortalama
sehir_df = df.groupby("sehir").agg(
    ortalama_hayalet=("hayalet_skoru", "mean"),
    vekil_sayisi=("vekil_adi", "count"),
    ortalama_konusma=("konusma_sayisi", "mean")
).reset_index()

# Türkiye haritası (Plotly choropleth)
# NOT: Plotly'nin Türkiye haritası için GeoJSON gerek. 
# Kolay alternatif: Bar chart yap.

fig = px.bar(sehir_df.sort_values("ortalama_hayalet", ascending=True).head(20),
             x="sehir", y="ortalama_hayalet",
             color="ortalama_hayalet",
             title="En Sessiz 20 Seçim Bölgesi",
             color_continuous_scale="Reds")
st.plotly_chart(fig, use_container_width=True)

# Ankara'ya uzaklık vs konuşma (opsiyonel — veri varsa scatter plot)
```

**Sayfa 4 — Vekil Profili (`pages/4_Vekil_Profili.py`):**

```python
import streamlit as st
import pandas as pd

df = pd.read_csv("data/processed/vekil_skorlari.csv")

st.header("🔍 Vekil Profili")

vekil = st.selectbox("Vekil seç", df['vekil_adi'].unique())

if vekil:
    row = df[df['vekil_adi'] == vekil].iloc[0]
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Hayalet Skoru", f"{row['hayalet_skoru']:.1f}")
    col2.metric("Konuşma Sayısı", int(row['konusma_sayisi']))
    col3.metric("Kelime Başı Maliyet", f"{row['kelime_basi_maliyet']:.0f} TL")
    
    # Parti ortalamasıyla karşılaştır
    parti_ort = df[df['parti'] == row['parti']]['hayalet_skoru'].mean()
    st.write(f"Parti ortalaması: {parti_ort:.1f} — Bu vekil {'daha sessiz' if row['hayalet_skoru'] > parti_ort else 'daha aktif'}")
```

**Sayfa 5 — Maliyet Analizi (`pages/5_Maliyet_Analizi.py`):**

```python
import streamlit as st
import pandas as pd
import plotly.express as px

df = pd.read_csv("data/processed/vekil_skorlari.csv")

st.header("💰 Kelime Başı Maliyet Analizi")

# En pahalı kelimeler
en_pahali = df.sort_values("kelime_basi_maliyet", ascending=False).head(20)

fig = px.bar(en_pahali, x="vekil_adi", y="kelime_basi_maliyet",
             color="parti", title="En Pahalı 20 Vekil (Kelime Başı)",
             labels={"kelime_basi_maliyet": "Kelime Başı Maliyet (TL)"})
fig.update_xaxes(tickangle=45)
st.plotly_chart(fig, use_container_width=True)

# Toplam maliyet hesabı
# En sessiz 50 vekilin toplam maaşı
en_sessiz_50 = df.sort_values("hayalet_skoru", ascending=False).head(50)
en_aktif_50 = df.sort_values("hayalet_skoru", ascending=True).head(50)

# Varsayalım her vekil yıllık ~2M TL alıyor (maaş + ödenek)
YILLIK_MALIYET = 2000000
st.metric("En sessiz 50 vekilin yıllık toplam maliyeti", f"{50 * YILLIK_MALIYET / 1e6:.0f} Milyon TL")

# En sessiz 50 vs en aktif 50 toplam kelime karşılaştırması
sessiz_kelime = en_sessiz_50['toplam_kelime'].sum()
aktif_kelime = en_aktif_50['toplam_kelime'].sum()
st.write(f"En sessiz 50'nin toplam kelimesi: {sessiz_kelime:,}")
st.write(f"En aktif 50'nin toplam kelimesi: {aktif_kelime:,}")
st.write(f"Oran: aktifler {aktif_kelime / max(sessiz_kelime, 1):.0f}x daha fazla konuşmuş")
```

---

## HAFTA 2-3: GERÇEK VERİYLE DASHBOARD'U TAMAMLA

Çağatay H3'te sana şunları verecek:
- `data/processed/vekil_skorlari.csv`
- `data/processed/tum_bulgular.json`

### Adım 2.1: Dosya Yollarını Güncelle

Tüm sayfalardaki `pd.read_csv(...)` yolunu `data/mock/...` → `data/processed/...` olarak değiştir.

### Adım 2.2: JSON'daki Bulguları Dashboard'a Ekle

Çağatay'ın verdiği `tum_bulgular.json` şu yapıda olacak:

```json
{
  "en_hayalet_20": [{...}, ...],
  "en_aktif_20": [{...}, ...],
  "parti_bazli": [{...}, ...],
  "cografi": [{...}, ...],
  "istatistikler": {
    "toplam_vekil": 600,
    "sifir_konusmaci": 12,
    "ortalama_hayalet_skoru": 45.3
  }
}
```

Bunu dashboard'da şöyle kullan:

```python
with open("data/processed/tum_bulgular.json", "r", encoding="utf-8") as f:
    bulgular = json.load(f)

# İstatistik kartları
col1, col2, col3 = st.columns(3)
col1.metric("Toplam Vekil", bulgular["istatistikler"]["toplam_vekil"])
col2.metric("Hiç Konuşmayan", bulgular["istatistikler"]["sifir_konusmaci"])
col3.metric("Ortalama Hayalet Skoru", bulgular["istatistikler"]["ortalama_hayalet_skoru"])

# En hayalet 20 tablosu
st.subheader("En Sessiz 20 Vekil")
st.dataframe(pd.DataFrame(bulgular["en_hayalet_20"]))
```

### Adım 2.3: Görsel Tasarım ve Son Rötuşlar

- Renk paleti: Koyu tema, kırmızı-siyah (hayalet teması)
- Emoji kullanımı: 👻 (hayalet), 🤫 (sessizlik), 💰 (maliyet), 🔴 (en sessiz), 🟢 (en aktif)
- Her sayfaya açıklama metni ekle (1-2 cümle)
- Sidebar'a "Hakkında" bölümü ekle

---

## HAFTA 3-6: RAPOR YAZIMI

### Rapor Formatı

**Dosya:** `report/rapor.md` → `outputs/rapor.pdf` (pandoc ile dönüştür)

**Sayfa limiti:** 3-4 sayfa (ödevin istediği bu)

### Rapor Taslağı

```markdown
# Meclis Hayaletleri: TBMM'de En Az Konuşan Milletvekillerinin Analizi

## 1. Giriş ve Motivasyon (≈0.5 sayfa)

Parlamenter demokrasinin temel işleyişi, seçilmiş temsilcilerin halk
adına söz söylemesi, tartışması ve karar üretmesi üzerine kuruludur. 
Ancak her milletvekili bu sürece eşit katılım göstermez.

Bu proje, geleneksel "en çok konuşan vekil" analizinin aksine, 
TBMM'deki **sessizliği** merkeze alır. Amacımız en az konuşan, 
genel kurulda en az görünen milletvekillerini tespit etmek ve bu 
sessizliğin ardındaki yapısal faktörleri ortaya çıkarmaktır.

Araştırma sorularımız:
1. TBMM 28. Dönem'de en az konuşan vekiller kimlerdir?
2. Her bir vekilin "kelime başına maliyeti" nedir?
3. Parti, coğrafya ve demografik faktörler sessizliği nasıl etkiler?

## 2. Veri ve Metodoloji (≈1 sayfa)

### 2.1 Veri Kaynakları
- TBMM Genel Kurul Tutanakları (28. Dönem): www5.tbmm.gov.tr 
  adresinden [X] adet PDF formatında tutanak indirilmiştir.
- Milletvekili bilgileri: Wikipedia ve TBMM resmi sitesi.

### 2.2 Veri İşleme Pipeline'ı
1. Web scraping ile PDF'lerin toplanması (Python, requests)
2. PDF'ten metin çıkarımı (pymupdf)
3. Konuşma segmentlerinin regex ile ayrıştırılması
4. Apache Spark ile büyük ölçekli veri işleme ve metrik hesaplama

### 2.3 Metrikler
- **Hayalet Skoru:** 100 / (konuşma_sayısı + 1) → 0-100 arası
- **Kelime Başı Maliyet:** (yıllık maaş + ödenek) / toplam kelime
- **Katılım Oranı:** Söz alınan birleşim / toplam birleşim

## 3. Bulgular (≈1.5 sayfa)

### 3.1 Hayalet Liderlik Tablosu
[Buraya tablo gelir — en sessiz 10 vekil]

28. Dönem TBMM'de [X] milletvekilinin [X]'i dönem boyunca genel 
kurulda hiç söz almamıştır. En sessiz vekil [AD] yalnızca [X] kez 
söz almış ve toplam [X] kelime konuşmuştur.

### 3.2 Parti Bazlı Analiz
[Buraya box plot / bar chart gelir]

[PARTI_ADI] vekilleri ortalama [X] konuşma ile en düşük katılımı 
gösterirken, [PARTI_ADI] vekilleri ortalama [X] konuşma ile en 
yüksek katılımı göstermektedir.

### 3.3 Coğrafi Dağılım
[Buraya harira / grafik gelir]

Seçim bölgesi ile konuşma sıklığı arasında [zayıf/güçlü/anlamlı] 
bir ilişki gözlemlenmiştir. [BULGU].

### 3.4 Maliyet Analizi
En sessiz vekillerin kelime başı maliyeti [X] TL'ye kadar 
çıkmaktadır. En sessiz 50 vekilin yıllık toplam maaşı yaklaşık 
[X] milyon TL'dir. Bu vekiller toplam konuşmaların yalnızca 
%[X]'ini üretmiştir.

## 4. Tartışma ve Sonuç (≈0.5 sayfa)

Bu çalışma, parlamento içindeki sessizliğin yapısal bir olgu 
olduğuna işaret etmektedir. İktidar partisi backbencher'larının 
genel kurulda neredeyse hiç konuşmaması, partilerin iç disiplini 
ve iş bölümü ile açıklanabilir.

Sınırlılıklar: Analiz yalnızca genel kurul konuşmalarını 
kapsamaktadır. Komisyon çalışmaları, yazılı soru önergeleri ve 
meclis dışı faaliyetler dahil edilmemiştir. Gelecek çalışmalar 
bu boyutları da içermelidir.

## Kaynakça
- TBMM Genel Kurul Tutanakları, 28. Dönem, tbmm.gov.tr
- Wikipedia, "TBMM 28. dönem milletvekilleri listesi"
```

### Raporu PDF'e Çevir

```bash
# pandoc kurulumu (eğer yoksa)
pip install pandoc

# Markdown → PDF
pandoc report/rapor.md -o outputs/rapor.pdf --pdf-engine=xelatex -V lang=tr
```

Eğer pandoc çalışmazsa: Google Docs'a markdown'ı kopyala-yapıştır, oradan PDF olarak indir.

---

## HAFTA 5-6: FİNAL RÖTUŞLARI

### Dashboard Son Kontroller
- [ ] Tüm sayfalar açılıyor mu?
- [ ] CSV/JSON dosyaları doğru yoldan okunuyor mu?
- [ ] Filtreler çalışıyor mu?
- [ ] Streamlit cloud'a deploy edilebilir mi? (opsiyonel — `streamlit run app.py` yeterli)

### Rapor Son Kontroller
- [ ] 3-4 sayfa sınırına uygun mu?
- [ ] Tüm grafikler eklenmiş mi?
- [ ] Yazım hatası var mı?
- [ ] Çağatay'a gönder, "şu sayı yanlış" derse düzelt

---

## SENİN İÇİN KONTROL LİSTESİ

- [ ] H1: Streamlit kuruldu, `streamlit run app.py` çalışıyor
- [ ] H1: Mock veriyle ana tablo + metrik kartları gösteriliyor
- [ ] H1: 5 sayfa iskeleti oluşturuldu (içleri boş bile olsa)
- [ ] H2: Tüm sayfalar mock veriyle fonksiyonel
- [ ] H2: Rapor taslağı yazıldı (giriş, metodoloji — bulgular kısmı boş)
- [ ] H3: **Çağatay'dan gerçek veri alındı, CSV+JSON yolları güncellendi**
- [ ] H3: Dashboard gerçek veriyle çalışıyor
- [ ] H4: Raporun bulgular kısmı yazıldı (gerçek verilere dayanarak)
- [ ] H5: Görsel tasarım tamamlandı, renkler, emojiler, başlıklar
- [ ] H5: Rapor PDF'e çevrildi
- [ ] H6: **FİNAL TESLİMAT: Dashboard çalışıyor + rapor.pdf hazır**

---

## KRİTİK HATIRLATMALAR

1. **Streamlit çok basittir.** `st.write()`, `st.dataframe()`, `st.metric()`, `st.plotly_chart()` — bu 4 fonksiyonla dashboard'un %80'i biter. Korkma.
2. **Plotly ile grafik yapmak da basittir.** `px.bar(df, x="...", y="...", color="...")` — tek satır. Renkleri, başlıkları ekleyerek güzelleştir.
3. **Mock veriyle başla, gerçek veriyle bitir.** Haftalarca boş boş bekleme. Çağatay veriyi getirene kadar dashboard'un tamamı mock veriyle çalışır halde olsun. Veri gelince sadece dosya yolunu değiştir.
4. **Raporun tonu "iğneleyici ama akademik" olsun.** "Bu vekiller resmen maaş alıp yatıyor" deme. "Bu vekillerin parlamento faaliyetlerine katılımı istatistiksel olarak anlamlı derecede düşüktür" de. Aynı şey, akademik ambalajda.
5. **Çağatay'a sürekli sor:** "Bu sayı doğru mu?", "Bu sonuç tutarlı mı?" Rapor akademik doğruluk taşımalı. Yanlış veri yazarsanız hoca anlar.
6. **Görselleri rapora PNG olarak koy.** Dashboard'dan ekran görüntüsü al, rapora ekle. Ya da Plotly'den `fig.write_image("grafik.png")` ile kaydet.
