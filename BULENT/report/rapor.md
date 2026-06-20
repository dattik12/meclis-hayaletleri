# Meclis Hayaletleri: TBMM'de En Az Konuşan Milletvekillerinin Analizi

**BIG DATA 401 — Final Project**  
**Ekip:** Çağatay (Data Engineering & Spark Pipeline), Zeynep (Web Scraping & Data Collection), Bülent (Dashboard & Report)  
**Dönem:** TBMM 28. Dönem · Veri Kapsamı: Haziran 2023 – Mart 2026

---

## 1. Giriş ve Motivasyon

Parlamenter demokrasinin temel işleyişi, seçilmiş temsilcilerin halk adına söz söylemesi, tartışması ve karar üretmesi üzerine kuruludur. Ancak her milletvekili bu sürece eşit katılım göstermez. TBMM Genel Kurulu'nda bazı vekiller yüzlerce kez söz alırken, bazıları dönem boyunca neredeyse hiç konuşmamaktadır.

Bu proje, **TBMM 28. Dönem'deki genel kurul sessizliğini** merkeze alır. Amacımız en az konuşan, genel kurulda en az görünen milletvekillerini tespit etmek ve bu sessizliğin ardındaki yapısal faktörleri (parti, coğrafi dağılım, demografik özellikler) ortaya çıkarmaktır.

**Araştırma soruları** (ders sorumlusuna sunulmuş ve onaylanmıştır):

1. TBMM 28. Dönem'de genel kurulda en az konuşan milletvekilleri kimlerdir?
2. Parti, coğrafya ve cinsiyet gibi faktörler parlamento içi sessizliği nasıl etkilemektedir?
3. Yazılı soru önergeleri verileriyle sessizlik profili nasıl tamamlanır?

---

## 2. Veri Toplama

### 2.1 Veri Kaynakları

| Kaynak | URL | Veri |
|--------|-----|------|
| TBMM Genel Kurul Tutanakları | `cdn.tbmm.gov.tr` | 342 birleşim, 26.308 konuşma kaydı |
| TBMM Yazılı Soru Önergeleri | `tbmm.gov.tr/denetim/yazili-soru-onergeleri` | 43.376 önerge |
| Milletvekili Listesi | Wikipedia TBMM 28. Dönem sayfası ¹ | 600 vekil bilgisi |

¹ *Milletvekili listesi Wikipedia'dan derlenerek TBMM resmi vekil arama sayfasıyla (`tbmm.gov.tr/milletvekili-arama`) karşılaştırmalı doğrulaması yapılmıştır. Wikipedia'nın yapılandırılmış tablo formatı veri derlemesini kolaylaştırmış olmakla birlikte, bu kaynağın editoryal doğasından kaynaklanan olası hata payı Bölüm 7'de sınırlılık olarak ele alınmaktadır.*

### 2.2 Scraping Süreci

**Tutanak toplaması (Zeynep):** TBMM'nin dönem listesi sayfalarından (`/Tutanaklar/DoneminTutanakMetinleri?Donem=28&YasamaYili={n}`) 4 yasama yılına ait birleşim UUID'leri toplanmıştır. Her UUID için CDN HTML bağlantısı elde edilmiş, tam metin HTML `windows-1254` kodlamayla yerel önbelleğe kaydedilmiştir. Yazılı soru önergeleri ise `requests` + `BeautifulSoup` ile TBMM arama API'sinden sayfalama yapılarak çekilmiştir.

**Milletvekili listesi (Zeynep):** Wikipedia'daki `rowspan`-aware HTML tablo ayrıştırıcısıyla 600 milletvekili için isim, parti, seçim bölgesi ve cinsiyet bilgileri derlenmiştir.

**Veri boyutu:**
- Ham HTML önbelleği: ~192 MB (321 dosya)
- Ham PDF tutanakları: ~882 MB (17 dosya)
- `parsed_speeches.csv`: 26.308 satır, ~9.5 MB
- `vekiller.csv`: 600 satır
- `yazili_soru_onergeleri.csv`: 43.376 satır, ~9.5 MB

---

## 3. Veri Ön İşleme

### 3.1 Konuşma Ayrıştırma

TBMM tutanaklarında konuşmalar `[VEKİL ADI] (Seçim Bölgesi) –` formatında başlamaktadır. HTML metinlerinden regex ile her konuşma bloğu çıkarılmış; Başkan, Kâtip ve prosedürel notlar filtrelenmiş; 5 kelimeden kısa girdiler elenmiştir. Ardışık "Devamla" blokları bir önceki konuşmacıya birleştirilmiştir.

### 3.2 Vekil Eşleştirme

Ham konuşma verileri, Türkçe karakter normalizasyonu (`İ→I`, `Ğ→G` vb.) uygulanarak milletvekili listesiyle eşleştirilmiştir:

- `"XYZ GRUBU ADINA VEKİL ADI"` formatındaki 682 grup konuşmasından gerçek vekil adı regex ile çıkarılmıştır.
- Tutanaklarda tespit edilen 8 bilinen isim yazım farkı manuel alias sözlüğü ile düzeltilmiştir.
- Bu iki adım sayesinde **1.607 ek konuşma kurtarılmış**; eşleşme oranı %93,7'den **%99,8'e** yükselmiştir.

### 3.3 Metrik Tanımları

| Metrik | Formül | Açıklama |
|--------|--------|----------|
| **Katılım Skoru** | 100 / (konuşma_sayısı + 1) | 0–100 arası; 100 = hiç konuşmamış |
| **Söz Alınan Birleşim Oranı** | (aktif_birleşim_sayısı / 342) × 100 | Vekilin en az bir konuşma yaptığı birleşim oranı; gerçek fiziksel katılımı değil, söz alınan oturum payını ölçer |
| **Toplam Kelime** | sum(kelime_sayısı) | Vekilin tüm konuşmalarındaki toplam kelime; konuşma niteliğinin göstergesi olarak kullanılır |
| **Toplam Aktivite** | konuşma_sayısı + yazılı_soru_sayısı | Genel kurul konuşması ve yazılı soru önergesini birleştiren bileşik aktivite göstergesi; dashboard konuşma-soru scatter grafiğinde kullanılmaktadır |

**Katılım Skoru hakkında:** `100 / (x + 1)` formülü üç özelliği nedeniyle seçilmiştir: (1) `x = 0` için skor 100, yani en yüksek değere ulaşır; (2) `x → ∞` için skor 0'a yaklaşır; (3) skoru 0–100 aralığında sınırlı tutar, yorumlanması kolaydır. Formülün bilinen bir sınırlılığı vardır: dönüşüm konvekstir ve düşük konuşma sayılarında aşırı ayrışmaya yol açar (1 konuşma ile 2 konuşma arasındaki skor farkı 50→33 = 17 puan iken, 50 ile 51 konuşma arasındaki fark 1,96→1,92 = 0,04 puan). Bu nedenle metrik öncelikle uç vakaları (sıfır veya çok az konuşan vekilleri) tanımlamak için güvenilirdir; orta segment sıralamalarında kullanımı dikkatli değerlendirme gerektirir.

**Depolama formatları:** İşlenmiş veriler `vekil_skorlari.csv`, `vekil_skorlari_v2.csv` (yazılı soru entegreli), `tum_bulgular.json` ve `bakanlik_ozeti.json` olarak CSV/JSON formatında kaydedilmiştir.

---

## 4. Metodoloji ve Büyük Veri Araçları

### 4.1 Apache Spark Pipeline

Tüm metrik hesaplamaları **Apache Spark (PySpark)** ile gerçekleştirilmiştir (`CAGATAY/src/pipeline.py`). Spark tercihinin gerekçeleri:

- **Çok kaynaklı join:** 26.308 konuşma kaydı, 43.376 yazılı soru önergesi ve 600 vekil kaydının birleştirilmesi; `vekiller LEFT JOIN konuşmalar` yapısıyla sıfır-konuşmacıların da korunması Spark DataFrame API'siyle doğal biçimde ifade edilmiştir.
- **Pipeline mimarisi:** Adım adım DataFrame dönüşümleri (aggregation → metric hesaplama → multi-source join → null doldurma) Spark'ın lazy evaluation modeliyle tek bir optimizasyon planı olarak çalışır; bu yapı 26.–27. Dönem verilerinin eklenmesine izin verir.

```python
spark = SparkSession.builder.appName("MeclisHayaletleri").getOrCreate()

# Sol taraf vekiller_df — hiç konuşmayan vekillerin de korunması için
ozet_df = speeches_df.groupBy("vekil_adi", "parti", "sehir").agg(
    F.count("*").alias("konusma_sayisi"),
    F.sum("kelime_sayisi").alias("toplam_kelime"),
    F.countDistinct("session_id").alias("aktif_birlesim_sayisi"),
)
final_df = vekiller_df.join(ozet_df, on=["vekil_adi", "parti", "sehir"], how="left")
final_df = final_df.fillna({"konusma_sayisi": 0, "toplam_kelime": 0, "aktif_birlesim_sayisi": 0})
final_df = final_df.withColumn("hayalet_skoru",
    F.when(F.col("konusma_sayisi") == 0, F.lit(100.0))
     .otherwise(F.round(100.0 / (F.col("konusma_sayisi") + 1), 2)))
```

### 4.2 NLP ve Metin Analizi

Metin analizleri `CAGATAY/src/nlp_analysis.py` ile gerçekleştirilmiş; 24.802 geçerli konuşma kaydı üzerinde üç aşamalı NLP pipeline uygulanmıştır.

**Ön işleme:** Konuşma metinleri küçük harfe çevrilmiş, noktalama işaretleri kaldırılmış ve proje kapsamında derlenen Türkçe stop words listesi (`sayın`, `başkan`, `milletvekilleri` vb. 80+ terim) uygulanmıştır. 4 karakterden kısa ve 5 sözcükten az içeren kayıtlar elenmiştir.

**TF-IDF (Term Frequency – Inverse Document Frequency):** Her partinin tüm konuşmaları tek bir corpus belgesi olarak birleştirilmiş; `sklearn.feature_extraction.text.TfidfVectorizer` (`max_features=5000`, `min_df=2`) ile her partiye özgü ayırt edici terimler belirlenmiştir. TF-IDF yöntemi, belirli bir belgede sık geçen ama tüm koleksiyonda nadir olan kelimelere yüksek ağırlık vererek partilerin gündem önceliklerini ortaya çıkarır.

**Type-Token Ratio (TTR):** Her vekilin tüm konuşmaları birleştirilerek benzersiz kelime / toplam kelime oranı hesaplanmıştır. TTR, kelime dağarcığı zenginliğinin basit ama yorumlanabilir göstergesidir; düşük TTR yüksek tekrar, yüksek TTR daha çeşitli söylem anlamına gelir. Analiz, yalnızca en az 100 temizlenmiş sözcük içeren vekillere uygulanmıştır (n=418).

**Gruplar arası karşılaştırma:** `vekil_skorlari.csv` ile birleştirilerek düşük aktiviteli vekiller (1–10 konuşma, n=95) ile yüksek aktiviteli vekiller (>50 konuşma, n=89) karşılaştırılmış; her grup için TF-IDF ve TTR metrikleri ayrı ayrı hesaplanmıştır.

### 4.3 Teknoloji Yığını

| Bileşen | Araç |
|---------|------|
| Web scraping | Python `requests`, `BeautifulSoup4` |
| Büyük veri işleme | **Apache Spark (PySpark)** |
| NLP | **`scikit-learn` TfidfVectorizer**, Type-Token Ratio |
| Veri manipülasyonu | `pandas`, `numpy` |
| Görselleştirme | `plotly` |
| Dashboard | `Streamlit` |
| Veri formatları | CSV, JSON |

---

## 5. Bulgular

### 5.1 Genel İstatistikler

| Metrik | Değer |
|--------|-------|
| Toplam milletvekili | 600 |
| Analiz edilen birleşim (oturum) | 324 / 342 (%94,7) ³ |
| Toplam konuşma kaydı | 26.308 |
| Toplam kelime | 925.283 |
| Ortalama katılım skoru | 58,57 |
| Genel kurulda hiç konuşmayan vekil (tahmini) | **301–324** ² ⁴ |
| Yazılı soru önergesi | 43.376 |

² *"Hiç konuşmayan" sayısı, veri kapsamındaki 324 oturumda konuşması bulunmayan vekilleri ifade etmektedir. Erişilemeyen 18 oturumda söz almış olabilecek vekiller göz önünde bulundurulduğunda bu sayının 301–324 aralığında olabileceği tahmin edilmektedir.*

³ *28. Dönem'de toplam 342 birleşim gerçekleşmiştir. Scraping pipeline'ı 324 oturuma başarıyla erişmiştir (%94,7). Kalan 18 oturum için TBMM sitesi JavaScript-rendered sayfa dönmekte olup `requests` kütüphanesiyle erişim mümkün olamamıştır. Ek olarak bu 18'in ~8'i quorum sağlanamadan kapanan kısa oturumlardır.*

⁴ *Sayısal bir tesadüf notu: bu tablodaki "analiz edilen birleşim" (324) ve "hiç konuşmayan vekil" üst sınırı (324) aynı sayıyı göstermektedir. Birincisi pipeline'ın başarıyla indirdiği oturum sayısıdır; ikincisi o oturumlarda konuşması tespit edilemeyen vekil sayısıdır. İki büyüklüğün eşit çıkması rastlantısaldır ve herhangi bir veri bağımlılığına işaret etmemektedir.*

Bu veri, TBMM 28. Dönem'de 600 milletvekilinin büyük çoğunluğunun genel kurul söz hakkını —en azından birleşimlerde dinlenebilen kayıtlar içinde— kullanmadığını göstermektedir. Bulgu, parlamento içi söz dağılımının son derece eşitsiz olduğuna işaret etmektedir.

### 5.2 Sessiz Vekil Sayısı

Analiz kapsamındaki 324 birleşimde kayıtlı konuşması bulunmayan vekil sayısı **301–324** olarak tahmin edilmektedir. Bu vekillerden herhangi birinin kapsam dışı kalan 18 birleşimde söz almış olma ihtimali göz önünde bulundurulduğunda bireysel sıralama yapmak metodolojik açıdan uygun değildir: kapsam dışı oturumda tek bir konuşma, bir vekili "sessiz" kategorisinden çıkarmaya yeter. Bu nedenle sıfır-konuşmacılar bireysel isim listesi yerine aşağıda parti düzeyinde ele alınmaktadır (bkz. Bölüm 5.3).

**En yüksek aktiviteli vekil:** GÖKHAN GÜNAYDIN (CHP, İstanbul I) — 2.692 konuşma, 80.061 kelime, hayalet skoru 0,04. *Not: Bu 2.692 konuşmanın %86'sı 50 kelimeden kısadır; önemli bir kısmı oturum arası müdahale ve sataşmalardan oluşmaktadır (medyan: 12,5 kelime). Ham tutanakla karşılaştırmalı doğrulama yapılmış olup attribution hatasına rastlanmamıştır. Tek bir vekilin toplam konuşmaların %10,2'sini oluşturması, 5 kelime eşiğinin kısa müdahaleleri konuşma olarak saymasından kaynaklanan metodolojik sınırlılığı yansıtmaktadır.*

### 5.3 Parti Bazlı Analiz

| Parti | Vekil | Sıfır Konuşmacı | Sıfır Oran | Ort. Katılım Skoru |
|-------|-------|-----------------|------------|-------------------|
| AK Parti | 268 | 155 | %57,8 | 63,6 |
| CHP | 169 | 85 | %50,3 | 53,6 |
| DEM Parti | 61 | 35 | %57,4 | 60,7 |
| MHP | 50 | 29 | %58,0 | 62,3 |
| İYİ Parti | 43 | 15 | %34,9 | 38,3 |
| Yeniden Refah | 5 | 3 | %60,0 | 63,7 |
| TİP | 4 | 2 | %50,0 | 63,0 |

**Yorumlama:** Büyük partiler arasında AK Parti, DEM Parti ve MHP benzer sıfır-konuşmacı oranlarına sahipken (%57–58), İYİ Parti belirgin biçimde ayrışmaktadır (%34,9). Bu farkın yorumlanmasında dikkatli olmak gerekmektedir: İYİ Parti'nin görece küçük grup yapısı (43 vekil), istatistiksel kırılganlığı artırmaktadır. Ayrıca daha küçük muhalefet gruplarında parlamento söz hakkının daha az sayıda vekile odaklanamayacağı, her vekilin daha sık konuşmak durumunda kalabileceği öne sürülebilir. Bu yapısal hipotez, mevcut tek dönem verisiyle test edilememektedir.

AK Parti'deki yüksek sıfır-konuşmacı oranı ise iktidar partilerinde sıklıkla gözlemlenen backbencher disipliniyle tutarlıdır: Genel kurul söz hakkı parti yönetimince yönetilmekte, önemli konuşmalar bakan ve grup başkanları üzerinden gerçekleştirilmektedir.

### 5.4 Cinsiyet Bazlı Analiz

| Cinsiyet | Vekil Sayısı | Ort. Katılım Skoru | Ort. Konuşma ⁵ |
|----------|-------------|-------------------|--------------|
| Kadın | 126 (%21,0) | 51,52 | 42,6 |
| Erkek | 474 (%79,0) | 60,45 | 42,0 |

Ham ortalamalar, katılım skoru açısından kadın vekillerin (51,52) erkek vekillerden (60,45) görece daha aktif bir profil sergilediğini, konuşma sıklığı açısından ise iki grubun neredeyse eşit olduğunu göstermektedir (42,6 vs. 42,0). Ağırlıklı ortalama kontrolü: (474 × 60,45 + 126 × 51,52) / 600 = **58,57** ✓. Bu bulgunun yorumlanmasında dikkatli olmak gerekmektedir: cinsiyet ile konuşma sıklığı arasındaki ilişkide parti üyeliği başlıca karıştırıcı değişkendir; bu etki kontrol edilmeden nedensellik iddiası kurulamaz. Bulgu keşifsel nitelikte sunulmakta; parti-cinsiyet etkileşiminin ayrıştırılması gelecek çalışmaların kapsamına bırakılmaktadır.

⁵ *Ort. Konuşma sütunu, 26.308 konuşmadan 600 vekilden birine eşleştirilmiş olan 25.257'si üzerinden hesaplanmıştır. Kalan 1.051 konuşma tutanakta görünen ancak vekil listesine eşleşemeyen kişilere (Meclis Başkanı, Kâtip Üye, görüşmelere katılan bakanlar vb.) aittir. Bu nedenle ağırlıklı grup ortalaması (42,1) ile genel tablodaki 26.308/600 = 43,85 değeri aynı payda üzerinden hesaplanmamıştır; bu bir tutarsızlık değil, iki büyüklüğün farklı veri tabanı kullanmasının doğal sonucudur.*

### 5.5 Maliyet Perspektifi

Milletvekili maaşı ve ödeneklerinden oluşan toplam yıllık sabit maliyet (2.740.000 TL/vekil) değişmez; söz alınıp alınmaması bu maliyeti etkilemez. Bununla birlikte, genel kurul söz üretiminin eşitsiz dağılımını göstermek amacıyla aşağıdaki çerçeve sunulmaktadır:

| Kalem | Değer |
|-------|-------|
| 600 vekilin toplam yıllık sabit maliyeti | ~1,644 milyar TL |
| Genel kurulda söz alan vekil sayısı (tahmini) | ~276–299 |
| Bu vekillerden üretilen toplam kelime | 925.283 |
| Aktif vekil grubu için ortalama kelime verimi | ~3.100–3.350 kelime/vekil |
| En yüksek verimli vekil (GÜNAYDIN) | 80.061 kelime |

Bu çerçeve, genel kurul söz üretiminin küçük bir vekil azınlığında yoğunlaştığını göstermektedir. Maaşı doğrudan genel kurul konuşmasına atfeden birim maliyet (TL/kelime) hesabı metodolojik olarak yanıltıcı olduğundan bu analizde kullanılmamıştır: Vekil maliyetinin büyük bölümü komisyon çalışmaları, yazılı soru önergeleri ve seçim bölgesi faaliyetlerini kapsar; bunlar bu analizin dışındadır.

### 5.6 NLP Bulguları

#### 5.6.1 Parti Bazlı TF-IDF

24.802 konuşma kaydına uygulanan TF-IDF analizi, partilerin gündem önceliklerini ayırt edici terimler üzerinden ortaya koymaktadır:

| Parti | Ayırt Edici Terimler (TF-IDF top-5) | Yorum |
|-------|--------------------------------------|-------|
| AK Parti | *niye, genel, hükümet, milletvekili, sıralarından* | Muhalefet söylemlerine verilen tepki kalıpları |
| CHP | *niye, sıralarından, selamlıyorum, genel, milletvekilleri* | Eleştiri ve selamlama kalıpları |
| DEM Parti | *sizin, bakan, sıralarından, konu, tablo* | Bakanlara yönelik doğrudan sorgulama |
| MHP | *selamlıyorum, saygıyla, milliyetçi, hareket, partisi* | Kimlik vurgusu ve kurumsal terminoloji |
| TİP | *anayasa, vergi, para, doğru, eğitim* | Hak ve ekonomi temelli gündem |
| Yeniden Refah | *iklim, büyük, yıl, yaklaşık, milyar* | İklim ve ekonomi odaklı söylem |
| İYİ Parti | *türk, saygıyla, selamlıyorum, parti, burada* | Milliyetçi vurgu ve protokol kalıpları |

#### 5.6.2 Sessiz vs. Aktif Vekil Söylem Karşılaştırması

1–10 konuşmaya sahip vekiller (sessiz grup, n=95) ile 50+ konuşmaya sahip vekiller (aktif grup, n=89) karşılaştırılmıştır:

| Grup | TF-IDF Top Terimler | Ort. TTR |
|------|---------------------|----------|
| Sessiz vekiller (1–10 konuşma) | *selamlıyorum, saygıyla, almış, kanun, kurulu* | **0,696** |
| Aktif vekiller (>50 konuşma) | *parti, burada, niye, sıralarından, sizin* | **0,495** |

**Yorum:** Sessiz vekiller söz aldıklarında daha resmi ve törensel bir dil kullanmaktadır (selamlama, kanun referansları). Aktif vekiller ise tartışmaya dayalı, tekrarlı kalıplarla (sıralarından, burada, niye) konuşmaktadır. TTR farkı (0,696 vs. 0,495) bu ayrımı sayısal olarak doğrulamaktadır: seyrek konuşan vekillerin metinleri kelime çeşitliliği bakımından daha zengindir. Bu bulgu, konuşma sıklığı ile söylem zenginliği arasındaki ters ilişkiyi düşündürücü biçimde ortaya koymaktadır.

#### 5.6.3 Kelime Çeşitliliği (TTR) Sıralaması

En yüksek TTR'a sahip vekiller (min. 100 sözcük, temizlenmiş): OĞUZ ÜÇÜNCÜ (AK Parti, TTR=0,925), ORHAN KIRCALI (AK Parti, 0,897), SEVAN SIVACIOĞLu (AK Parti, 0,888). Bu vekillerin çoğunluğunun düşük konuşma sayısına sahip olduğu gözlemlenmektedir; TTR'ın seyrek gözlemde yukarı sapma gösterdiği metodolojik bir sınırlılıktır.

### 5.7 Yazılı Soru Analizi

43.376 yazılı soru önergesinin analizi, genel kurul sessizliği tablosunu tamamlamaktadır. Genel kurulda hiç konuşmayan 152 vekilin yazılı soru kanalında aktif olduğu gözlemlenmiştir — bu bulgu, "parlamento içi sessizlik" kavramının tek boyutlu ölçütle tam yakalanamayacağını göstermektedir.

**En fazla soru yöneltilen bakanlıklar (dönem bütünü, bakanlık bazında konsolide):**

| Sıra | Bakanlık | Toplam Soru |
|------|----------|-------------|
| 1 | Adalet | 6.151 ⁶ |
| 2 | İçişleri | 5.589 ⁶ |
| 3 | Çevre, Şehircilik ve İklim Değişikliği | 4.615 ⁶ |
| 4 | Tarım ve Orman | 4.592 |
| 5 | Sağlık | 3.536 ⁶ |
| 6 | Milli Eğitim | 3.517 |
| 7 | Ulaştırma ve Altyapı | 2.690 |
| 8 | Çalışma ve Sosyal Güvenlik | 2.164 |
| 9 | Hazine ve Maliye | 1.726 |
| 10 | Aile ve Sosyal Hizmetler | 1.723 |

⁶ *Bu bakanlıklarda dönem içi bakan değişikliği yaşanmıştır; tablodaki toplam, aynı bakanlığa yöneltilen tüm önergelerin toplamıdır.*

En fazla yazılı soru veren vekil ÖMER FARUK GERGERLİOĞLU (DEM Parti, 4.841 soru) olup genel kurulda kayıtlı konuşması bulunmamaktadır; bu profil, "sessiz" vekilin yazılı kanalda aktif olabileceğini somutlaştıran en çarpıcı örnektir.

---

## 6. Dashboard

Dashboard, **Streamlit** çerçevesi ile geliştirilmiş **5 sayfalı** interaktif bir web uygulamasıdır.

| Sayfa | İçerik | Kullanıcı Etkileşimi |
|-------|--------|---------------------|
| **Büyük Resim** | KPI kartları, 600 vekilin kelime sıralama grafiği, segment tablosu | Genel bakış |
| **Seslerin Sahibi** | Koltuk payı vs. söz payı karşılaştırması, parti delta kartları, aylık aktivite trendi | Parti bazlı inceleme |
| **Vekil Ara** | İsme göre arama, bireysel profil, parti içi konum grafiği, son konuşmalar | İsim arama, kişisel profil |
| **Yazılı Soru** | 43.376 önergenin bakanlık ve parti dağılımı, cevapsız soru oranları | Bakanlık filtresi, aktivite sıralaması |
| **NLP Analizi** | Parti bazlı TF-IDF anahtar kelimeler (bar chart), sessiz/aktif vekil söylem karşılaştırması, TTR dağılımı | Parti seçimi, grup filtresi |

**Çalıştırma:**
```bash
cd BULENT
streamlit run src/app.py
```

---

## 7. Sınırlılıklar

Bu çalışmanın bulguları yorumlanırken aşağıdaki metodolojik sınırlılıkların göz önünde bulundurulması gerekmektedir:

**Oturum kapsamı (%94,7):** Scraping pipeline'ı 28. Dönem'deki 342 birleşimin 324'üne başarıyla erişmiştir. Kalan 18 birleşim iki nedenle dışarıda kalmıştır: (a) TBMM sitesi bu oturumlar için JavaScript-rendered sayfa sunmakta olup `requests` kütüphanesiyle içeriğe ulaşılamamıştır; (b) bir kısmı quorum sağlanamadan kapanan sembolik oturumlardır. Bu nedenle "genel kurulda hiç konuşmamış" sayısının 301–324 arasında olduğu tahmin edilmektedir.

**Konuşma ayrıştırma güvenirliliği:** Regex tabanlı ayrıştırma işlemi, formatı standart dışı olan ya da özel karakterler içeren tutanak sayfalarında hata üretebilmektedir. Eşleşme oranı %99,8'e yükseltilmiş olmakla birlikte, kalan %0,2'lik kayıp, belirli vekillerde sistematik hata oluşturup oluşturmadığı açısından değerlendirilmemiştir.

**5 kelime eşiği:** 5 kelimeden kısa konuşma girişleri (örneğin sadece "Teşekkür ederim" veya oy beyanları) filtrelenmiştir. Bu eşiğin sonuçlara etkisi analiz edilmemiştir; eşiğin kaldırılması durumunda "hiç konuşmamış" sayısının azalacağı öngörülmektedir.

**Milletvekili listesi kaynağı:** Vekil bilgileri Wikipedia'dan derlenerek TBMM resmi sitesiyle karşılaştırmalı doğrulaması yapılmıştır. Wikipedia'nın güncellik ve doğruluk güvencesi akademik standartların altında kalmaktadır; özellikle dönem içi parti değişiklikleri veya istifa/atama gibi durumlar yanlış sınıflandırmalara yol açmış olabilir.

**Vekil sirkülasyonu:** Analiz, 28. Dönem'in tamamı için sabit 600 kişilik liste üzerinden yürütülmüştür. TBMM 28. Dönem'de istifa, vefat ve ara seçim gibi nedenlerle vekil girişleri ve çıkışları yaşanmıştır. Dönem ortasında ayrılan bir vekil, görev süresince gerçekleştirdiği konuşmalara rağmen analiz penceresinde "sessiz" görünebilir ya da tam tersi. Bu confounding etkisi Bölüm 5.2 ve 5.3 bulgularının yorumlanmasında göz önünde bulundurulmalıdır.

**Kapsam dışı faaliyetler:** Analiz yalnızca genel kurul konuşmalarını ve yazılı soru önergelerini kapsamaktadır. Komisyon tutanakları, sözlü sorular, kanun teklifi imzaları ve seçim bölgesi faaliyetleri bu çalışmanın dışındadır. Dolayısıyla genel kurulda sessiz görünen bir vekilin diğer kanallar üzerinden aktif olması mümkündür.

---

## 8. Sonuç ve Gelecek Çalışmalar

Bu çalışma, TBMM 28. Dönem'de genel kurul konuşmalarına katılımın vekiller arasında son derece dengesiz dağıldığını ortaya koymaktadır. Mevcut scraping kapsamında 324 milletvekilinin 342 birleşimin hiçbirinde kayıtlı konuşması bulunmamaktadır; kapsam sınırlılığı göz önünde bulundurulduğunda gerçek sayının 301–324 aralığında olduğu tahmin edilmektedir.

Bulgular sessizliğin yapısal bir olgu olduğuna işaret etmektedir. İktidar partisi backbencher'larının genel kurulda neredeyse hiç konuşmaması, parti içi iş bölümü ve stratejik söz hakkı dağılımıyla açıklanabilir. Yazılı soru verileri, bazı "sessiz" vekillerin bu kanalda aktif olduğunu göstererek tek boyutlu katılım ölçümünün sınırlarını ortaya koymaktadır.

**Önerilen iyileştirmeler:**
1. **Oturum kapsamının tamamlanması** — Eksik %8'lik birleşimlerin yeniden çekilmesiyle daha kesin sıfır-konuşmacı sayısına ulaşılabilir.
2. **Komisyon tutanaklarının entegrasyonu** — TBMM komisyon çalışmaları eklenerek vekil aktivitesi daha bütünlüklü ölçülebilir.
3. **Önceki dönemlerle karşılaştırma** — 26. ve 27. Dönem verileriyle karşılaştırmalı analiz, bulunan örüntünün dönemsel mi yoksa kalıcı mı olduğunu test eder.
4. **Cinsiyet-parti etkileşimi kontrolü** — Çok değişkenli regresyon ile cinsiyet etkisinin parti bileşiminden arındırılması.
5. **Gerçek zamanlı güncelleme** — TBMM yeni birleşim yayınladığında Spark pipeline otomatik tetiklenebilir.

---

## 9. Ekip Katkıları

| Üye | Katkı Alanı | Teslim Edilen |
|-----|-------------|---------------|
| **Zeynep** | Web scraping, veri toplama, HTML/PDF tutanak indirme, konuşma ayrıştırma, yazılı soru kazıma | `parsed_speeches.csv`, `vekiller.csv`, `yazili_soru_onergeleri.csv`, `ZEYNEP/src/` |
| **Çağatay** | Spark pipeline, metrik hesaplama, TF-IDF & TTR NLP analizi, yazılı soru entegrasyonu | `vekil_skorlari.csv`, `vekil_skorlari_v2.csv`, `tum_bulgular.json`, `nlp_bulgular.json`, `CAGATAY/src/` |
| **Bülent** | Streamlit dashboard, 4 sayfa tasarımı ve implementasyonu, proje raporu | `BULENT/src/app.py`, 4 dashboard sayfası, `rapor.md` |

---

## Kaynakça

- TBMM Genel Kurul Tutanakları, 28. Dönem. https://www.tbmm.gov.tr/Tutanaklar/DoneminTutanakMetinleri?Donem=28
- TBMM Yazılı Soru Önergeleri. https://tbmm.gov.tr/denetim/yazili-soru-onergeleri
- TBMM CDN Tutanak Arşivi. https://cdn.tbmm.gov.tr/TbmmWeb/Tutanak/
- TBMM Milletvekili Arama. https://www.tbmm.gov.tr/milletvekili-arama/form
- Wikipedia. "TBMM 28. dönem milletvekilleri listesi." https://tr.wikipedia.org/wiki/TBMM_28._dönem_milletvekilleri_listesi
- Apache Spark Documentation. https://spark.apache.org/docs/latest/
- Streamlit Documentation. https://docs.streamlit.io
- Plotly Python Graphing Library. https://plotly.com/python/
