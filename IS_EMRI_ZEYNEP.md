# İŞ EMRİ — ZEYNEP (Veri Mühendisi)

> **Rolün:** Tüm veriyi topla, temizle, parse et. Projenin hammaddesi sende.
> **Sen kime ne veriyorsun:** Çağatay → `parsed_speeches.csv` + `vekiller.csv`
> **Sana kim ne veriyor:** Çağatay → Mock data formatı (örnek CSV), GitHub repo, requirements.txt
> **Kritik:** Senin işin zincirin ilk halkası. Format hataları tüm projeyi patlatır. Sözleşmeye uy.

---

## SENİN ÜRETECEĞİN İKİ DOSYA

### Dosya 1: `parsed_speeches.csv`

Her satır = bir milletvekilinin genel kurulda yaptığı BİR konuşma.

| Sütun | Tip | Örnek | Açıklama |
|-------|-----|-------|----------|
| `vekil_adi` | string | `Ahmet YILMAZ` | Ad SOYAD formatında, baş harfler büyük |
| `parti` | string | `AK Parti` | Parti kısa adı (AK Parti, CHP, MHP, DEM Parti, İYİ Parti) |
| `sehir` | string | `İstanbul` | Seçim bölgesi, ilk harf büyük |
| `tarih` | date | `2024-01-15` | YYYY-MM-DD formatı |
| `birlesim_no` | integer | `42` | Kaçıncı birleşim |
| `konusma_metni` | string | `Sayın Başkan, değerli...` | Konuşmanın tam metni |
| `kelime_sayisi` | integer | `342` | Boşluğa göre kelime sayısı (split say) |

**Format:** CSV, UTF-8 encoding, virgül separator, çift tırnak quote, header var.
**Dosya adı:** `parsed_speeches.csv`
**Nereye:** `data/processed/parsed_speeches.csv` (GitHub repoda)

### Dosya 2: `vekiller.csv`

Her satır = bir milletvekili.

| Sütun | Tip | Örnek | Açıklama |
|-------|-----|-------|----------|
| `vekil_adi` | string | `Ahmet YILMAZ` | Ad SOYAD, parsed_speeches.csv ile BİREBİR aynı olmalı |
| `parti` | string | `AK Parti` | Parti kısa adı |
| `sehir` | string | `İstanbul` | Seçim bölgesi |
| `cinsiyet` | string | `Erkek` | `Erkek` veya `Kadın` |
| `dogum_yili` | integer | `1975` | Dört haneli yıl |
| `egitim` | string | `Hukuk` | En yüksek eğitim alanı (Hukuk, Tıp, Mühendislik, İşletme...) |
| `meslek` | string | `Avukat` | Mesleği |

**Format:** CSV, UTF-8, virgül separator, header var.
**Dosya adı:** `vekiller.csv`
**Nereye:** `data/processed/vekiller.csv`

Eksik veri varsa hücreye `NA` yaz. Boş bırakma.

---

## ADIM ADIM NE YAPACAKSIN

### HAFTA 1: SCRAPING SCRIPT'LERİNİ YAZ VE TEST ET

#### Adım 1.1: Kurulum

```bash
pip install pymupdf beautifulsoup4 requests pandas
```

Çağatay'ın GitHub reposunu clone'la:
```bash
git clone <repo-url>
cd meclis-hayaletleri
```

#### Adım 1.2: Tutanak PDF'lerini İndir

`src/scrape/download_pdfs.py` yaz.

TBMM tutanak PDF'leri şu URL pattern'inde:
```
http://www5.tbmm.gov.tr/tutanaklar/TUTANAK/TBMM/d28/c005/tbmm28005001.pdf
                                           ^^^  ^^^  ^^^^^^^^^^^^^^
                                           dönem cilt  dönem+cilt+birleşim
```

Dönem 28 için:
- Cilt 1'den 6'ya kadar (c001, c002, ... c006)
- Her cilte ~25-30 birleşim
- Her birleşim için hem tutanak hem gündem PDF'i var

Script:
```python
import requests
import os
from pathlib import Path

DONEM = 28
OUTPUT_DIR = Path("data/raw/pdf")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for cilt in range(1, 7):
    for birlesim in range(1, 140):  # 140'a kadar dene, 404 gelen yerde dur
        cilt_str = f"c{cilt:03d}"
        donem_str = f"d{DONEM}"
        birlesim_str = f"{birlesim:03d}"
        
        # Tutanak PDF
        filename = f"tbmm{DONEM:02d}{cilt_str[1:]}{birlesim_str}.pdf"
        url = f"http://www5.tbmm.gov.tr/tutanaklar/TUTANAK/TBMM/{donem_str}/{cilt_str}/{filename}"
        
        try:
            r = requests.get(url, timeout=30, headers={'User-Agent': 'Mozilla/5.0'})
            if r.status_code == 404:
                print(f"Bulunamadı (cilt bitti): cilt={cilt}, birlesim={birlesim}")
                break  # Bu cilt için birleşim kalmadı, sonraki cilte geç
            if r.status_code == 200:
                filepath = OUTPUT_DIR / filename
                with open(filepath, 'wb') as f:
                    f.write(r.content)
                print(f"İndirildi: {filepath} ({len(r.content)} bytes)")
            else:
                print(f"HTTP {r.status_code}: {url}")
        except Exception as e:
            print(f"Hata: {url} → {e}")
        
        time.sleep(0.5)  # Sunucuyu yorma

print("Tüm PDF'ler indirildi!")
```

**ÖNEMLİ:** Önce test için `for birlesim in range(1, 3)` yap, 2-3 PDF indir, çalıştığını gör, sonra tümünü indir.

#### Adım 1.3: PDF'den Metin Çıkar

`src/scrape/extract_text.py`:

```python
import pymupdf  # pip install pymupdf
import os
from pathlib import Path

PDF_DIR = Path("data/raw/pdf")
TEXT_DIR = Path("data/raw/text")
TEXT_DIR.mkdir(parents=True, exist_ok=True)

for pdf_file in PDF_DIR.glob("*.pdf"):
    txt_file = TEXT_DIR / f"{pdf_file.stem}.txt"
    
    if txt_file.exists():
        print(f"Zaten var, atlanıyor: {txt_file}")
        continue
    
    doc = pymupdf.open(str(pdf_file))
    full_text = ""
    for page in doc:
        full_text += page.get_text() + "\n"
    doc.close()
    
    with open(txt_file, 'w', encoding='utf-8') as f:
        f.write(full_text)
    
    print(f"Çıkarıldı: {txt_file} ({len(full_text)} karakter)")
```

**Test et:** 2-3 PDF indirip text çıkarabildiğinden emin ol. Çağatay'a "bir örnek text gönderiyorum, format uygun mu" diye sor.

#### Adım 1.4: Konuşmaları Parse Et (En Kritik Adım)

`src/scrape/parse_speeches.py`:

TBMM tutanaklarında her konuşma şu formatta başlar:

```
[MİLLETVEKİLİ ADI SOYADI] (Seçim Bölgesi) –
```

Örnek:
```
AHMET YILMAZ (İstanbul) – Sayın Başkan...
AYŞE DEMİR (Ankara) – Değerli milletvekilleri...
```

Script yapısı:

```python
import re
import pandas as pd
from pathlib import Path

TEXT_DIR = Path("data/raw/text")
OUTPUT_PATH = Path("data/processed/parsed_speeches.csv")

# TBMM tutanaklarında konuşma başlangıcı regex'i:
# BAŞKAN konuşmalarını ELE (onlar vekil değil)
SPEECH_START = re.compile(
    r'^([A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ\s]+?)\s*\(([^)]+)\)\s*[–-]\s*(.+)',
    re.MULTILINE
)

# Tarih ve birleşim no parse (tutanak başlığından)
HEADER_DATE = re.compile(r'(\d{1,2})\s+(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|'
                          r'Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)\s+(\d{4})')
BIRLESIM_NO = re.compile(r'Birleşim\s*:?\s*(\d+)')

AYLAR = {
    'Ocak': 1, 'Şubat': 2, 'Mart': 3, 'Nisan': 4, 'Mayıs': 5, 'Haziran': 6,
    'Temmuz': 7, 'Ağustos': 8, 'Eylül': 9, 'Ekim': 10, 'Kasım': 11, 'Aralık': 12
}

# BAŞKAN kalıpları (bunları atla)
BASKAN_PATTERNS = ['BAŞKAN', 'BAŞKAN VEKİLİ', 'KATİP', 'KÂTİP']

all_speeches = []

for txt_file in sorted(TEXT_DIR.glob("*.txt")):
    text = txt_file.read_text(encoding='utf-8')
    
    # Tarih bul
    date_match = HEADER_DATE.search(text[:2000])
    if date_match:
        gun, ay, yil = date_match.groups()
        tarih = f"{yil}-{AYLAR.get(ay, 1):02d}-{int(gun):02d}"
    else:
        tarih = "NA"
    
    # Birleşim no bul
    birlesim_match = BIRLESIM_NO.search(text[:2000])
    birlesim_no = int(birlesim_match.group(1)) if birlesim_match else 0
    
    # Konuşmaları parse et
    for match in SPEECH_START.finditer(text):
        vekil_adi = match.group(1).strip()
        sehir = match.group(2).strip()
        konusma = match.group(3).strip()
        
        # BAŞKAN konuşmalarını atla
        if any(baskan in vekil_adi.upper() for baskan in BASKAN_PATTERNS):
            continue
        
        # Çok kısa konuşmaları atla (usul tartışması vs.)
        if len(konusma.split()) < 5:
            continue
        
        kelime_sayisi = len(konusma.split())
        
        all_speeches.append({
            "vekil_adi": vekil_adi,
            "parti": "NA",  # Parti bilgisi tutanakta yok, sonradan eşleştireceğiz
            "sehir": sehir,
            "tarih": tarih,
            "birlesim_no": birlesim_no,
            "konusma_metni": konusma,
            "kelime_sayisi": kelime_sayisi
        })

# DataFrame'e çevir
df = pd.DataFrame(all_speeches)
print(f"Toplam {len(df)} konuşma parse edildi.")
print(f"Benzersiz vekil: {df['vekil_adi'].nunique()}")

df.to_csv(OUTPUT_PATH, index=False, encoding='utf-8')
print(f"Kaydedildi: {OUTPUT_PATH}")
```

**TEST ET!** Script'i 2-3 PDF'lik text ile çalıştır. Elle birkaç konuşmayı açıp doğru parse edilmiş mi kontrol et.

---

### HAFTA 2: TÜM VERİYİ TOPLA + MİLLETVEKİLİ LİSTESİ + PARTİ EŞLEŞTİRME

#### Adım 2.1: Tüm PDF'leri İndir ve Parse Et

Adım 1.2-1.3-1.4'ü tüm PDF'ler için çalıştır. ~130 birleşim = ~2-3 saat sürebilir. Arka planda bırak.

#### Adım 2.2: Milletvekili Listesini Topla

**BİRİNCİL YÖNTEM: Wikipedia**

Wikipedia'da "TBMM 28. dönem milletvekilleri listesi" sayfasında her şehir için tablo var:

```python
# scrape_vekiller.py
import requests
from bs4 import BeautifulSoup
import pandas as pd

# Wikipedia sayfası
url = "https://tr.wikipedia.org/wiki/TBMM_28._d%C3%B6nem_milletvekilleri_listesi"
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
soup = BeautifulSoup(r.text, 'html.parser')

# Wikipedia tablolarını bul
# Her şehrin başlığı <h3> veya <h2> içinde, tablo onun altında
vekiller = []

# Tüm wikitable sınıflı tabloları bul
for table in soup.find_all('table', class_='wikitable'):
    # Tablodan önceki başlığı bul (şehir adı)
    prev = table.find_previous(['h2', 'h3'])
    sehir = prev.get_text().strip() if prev else "Bilinmiyor"
    # "İstanbul (98 milletvekili)" → "İstanbul"
    sehir = sehir.split('(')[0].strip()
    
    rows = table.find_all('tr')[1:]  # Header row'u atla
    for row in rows:
        cells = row.find_all('td')
        if len(cells) >= 3:
            vekil_adi = cells[0].get_text().strip()
            parti = cells[1].get_text().strip()
            vekiller.append({
                "vekil_adi": vekil_adi.upper(),  # BÜYÜK HARFE ÇEVİR (konuşmalarla eşleşecek)
                "parti": parti,
                "sehir": sehir
            })

df_vekiller = pd.DataFrame(vekiller)
print(f"Toplam vekil: {len(df_vekiller)}")
df_vekiller.to_csv("data/processed/vekiller_wiki.csv", index=False, encoding='utf-8')
```

**Not:** Wikipedia tablosunda "Ömer Faruk GERGERLİOĞLU" gibi Latin alfabesi dışı karakterler olabilir. UTF-8 ile yazdığından emin ol.

#### Adım 2.3: Parti Eşleştirmesi Yap

`parsed_speeches.csv`'de parti sütunu "NA" idi. Wikipedia verisiyle doldur:

```python
# match_parties.py
import pandas as pd
from fuzzywuzzy import process

speeches = pd.read_csv("data/processed/parsed_speeches.csv")
vekiller = pd.read_csv("data/processed/vekiller_wiki.csv")

# Vekil isimlerini match'le
vekil_list = vekiller['vekil_adi'].unique()

def match_party(name):
    if pd.isna(name):
        return "NA", "NA"
    match, score = process.extractOne(name, vekil_list)
    if score > 85:
        row = vekiller[vekiller['vekil_adi'] == match].iloc[0]
        return row['parti'], row['sehir']
    return "NA", "NA"

# Parti ve şehir sütunlarını güncelle
speeches[['parti', 'sehir']] = speeches['vekil_adi'].apply(
    lambda x: pd.Series(match_party(x))
)

# Eşleşmeyenleri listele
unmatched = speeches[speeches['parti'] == 'NA']['vekil_adi'].unique()
print(f"Eşleşmeyen vekil sayısı: {len(unmatched)}")
for name in unmatched:
    print(f"  → {name}")

speeches.to_csv("data/processed/parsed_speeches.csv", index=False, encoding='utf-8')
print("Parti bilgileri eklendi!")
```

Eşleşmeyen isimleri MANUEL olarak düzelt (muhtemelen 5-10 tane çıkar). WhatsApp grubuna sor: "Bu isim hangi vekile denk geliyor?"

#### Adım 2.4: Vekil Profil Verilerini Topla

Wikipedia'dan aldığın vekil listesine ek olarak:
- **Cinsiyet:** İsmin ilk kısmından tahmin et (erkek/kadın isim listesiyle) ya da Wikipedia'dan çek
- **Doğum yılı, eğitim, meslek:** Wikipedia vekil sayfalarından scrape et

```python
# scrape_vekil_detay.py (basitleştirilmiş)
# Her vekilin Wikipedia sayfasını ziyaret et
# Ama 600 vekil var! Önce 20 taneyle test et, sonra batch yap.

# ALTERNATİF: TBMM'nin kendi sitesi
url = f"https://www5.tbmm.gov.tr/develop/owa/milletvekili_arama.arama"
# POST isteği ile ara, sonuçları parse et
```

**Eğer bunlar çok zaman alırsa (Hafta 2 bitti, hala vekil detayları yok):**
- Cinsiyet sütununu isimden tahmin et (Python'da basit bir erkek/kadın isim listesiyle)
- `dogum_yili`, `egitim`, `meslek` sütunlarını `NA` bırak
- **Çağatay'a haber ver:** "Vekil detayları gelmedi, NA'lı teslim ediyorum"
- Çağatay bu sütunları analizde opsiyonel kullanır, proje çökmez

---

### HAFTA 3: TEMİZLİK + ÇAĞATAY'A TESLİM

#### Adım 3.1: Çağatay'ın Validation Hatalarını Düzelt

Çağatay `parsed_speeches.csv`'yi alıp validate edecek. Sana şunları söyleyecek:
- "X ismi eşleşmedi"
- "Y tarihi formatı bozuk"
- "Z vekilinin kelime sayısı 0"

Bu hataları düzelt ve CSV'yi güncelle. **Aynı gün içinde yap.**

#### Adım 3.2: Final Teslimat

İki dosyayı `data/processed/` altına koy, GitHub'a push'la:

```bash
git add data/processed/parsed_speeches.csv data/processed/vekiller.csv
git commit -m "Veri teslimi: parsed_speeches + vekiller"
git push
```

Çağatay'a WhatsApp'tan yaz: "Veri hazır, repoda. Kontrol et."

---

## SENİN İÇİN ÖZEL KONTROL LİSTESİ

- [ ] H1: GitHub repo clone'landı, requirements kuruldu
- [ ] H1: `download_pdfs.py` test edildi (3 PDF indirildi, çalışıyor)
- [ ] H1: `extract_text.py` test edildi (1 PDF'ten text çıkarıldı)
- [ ] H1: `parse_speeches.py` test edildi (3 metinden konuşmalar parse edildi)
- [ ] H1: Parse sonucunu Çağatay'a gönder — "Format uygun mu?" diye sor
- [ ] H2: **TÜM PDF'ler indirildi** (~130 dosya, data/raw/pdf/)
- [ ] H2: **TÜM metinler çıkarıldı** (data/raw/text/)
- [ ] H2: Wikipedia'dan vekil listesi çekildi (vekiller_wiki.csv)
- [ ] H2: Parti eşleştirmesi yapıldı (parsed_speeches.csv'de parti dolu)
- [ ] H2: Vekil detayları toplandı (veya eksikse NA'lı teslim edildi)
- [ ] H2: **FINAL: parsed_speeches.csv VE vekiller.csv GitHub'a push'landı**
- [ ] H3: Çağatay'ın validation hataları düzeltildi

---

## KRİTİK HATIRLATMALAR

1. **Paralel başla ama önce 3 PDF ile test et.** Tüm sistemi 3 PDF üzerinde kur, çalıştığını gör, sonra tüm PDF'leri indir.
2. **BAŞKAN konuşmalarını mutlaka filtrele.** Başkanın konuşmaları vekil konuşması değil. Regex'te `BAŞKAN` geçen satırları atla.
3. **İsim formatına dikkat:** `vekil_adi` sütununda TÜM isimler `AD SOYAD` formatında BÜYÜK HARF olsun. "ahmet yılmaz" değil, "AHMET YILMAZ". Çağatay'ın fuzzy matching'i buna göre çalışacak.
4. **Karakter kodlaması:** Türkçe karakterler (İ, Ş, Ğ, Ü, Ö, Ç) UTF-8 ile düzgün yazılmalı. CSV'yi Excel'de açıp bakma — Excel Türkçe karakterleri bozar. VS Code veya Notepad++ kullan.
5. **Tutanak formatı değişebilir:** 28. dönem tutanaklarında format farklı olabilir. İlk PDF'te regex'i test et, patlarsa deseni güncelle. Eski dönemler farklı formatta olabilir, sadece 28. döneme odaklan.
6. **Vekil ismi varyasyonları:** Aynı vekil tutanakta "AHMET YILMAZ" diye geçerken Wikipedia'da "Ahmet Yılmaz" olabilir. fuzzywuzzy %85 threshold ile bunların çoğunu yakalar. Kalanını manuel düzelt.
