"""
NLP ANALİZİ — Meclis Hayaletleri
==================================
Mevcut pipeline'a dokunmadan çalışır.
Girdi:  data/processed/parsed_speeches.csv  (parti bilgisi var)
        data/processed/vekil_skorlari.csv   (hayalet_skoru var)
Çıktı:  data/processed/nlp_bulgular.json

Çalıştır: python src/nlp_analysis.py

Yapılanlar:
  1. Parti bazlı TF-IDF — her partinin ayırt edici kelimeleri
  2. Hayalet vs Aktif karşılaştırması — sessiz vekiller ne söylüyor?
  3. Kelime çeşitliliği (Type-Token Ratio) — kimin dili daha zengin?
  4. En sık kullanılan genel kelimeler
"""

import json
import re
import collections
from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer

ROOT = Path(__file__).parent.parent

SPEECHES_PATH = ROOT / "data" / "processed" / "parsed_speeches.csv"
SKORLAR_PATH  = ROOT / "data" / "processed" / "vekil_skorlari.csv"
OUTPUT_JSON   = ROOT / "data" / "processed" / "nlp_bulgular.json"

# ── Türkçe stop words ─────────────────────────────────────────────────────────
TR_STOP = set("""
sayın başkan başkanım değerli milletvekilleri milletvekili meclis türkiye
bir bu ve de da ile için ki ama veya ne hem ya da olan olarak daha çok her
sonra gibi kadar ancak ise bile yani çünkü eğer hem hem de şu bu o ben biz
siz onlar var yok ise mi bu şey artık zaten hep hiç biri diğer bazı tüm
ayrıca ancak fakat lakin üzere ile birlikte değil nasıl neden hangi
buyurun evet hayır tamam lütfen teşekkür ederim teşekkürler sayın sayın
efendim efendimiz izin verdikten söz aldım grubum adına konuşmak istiyorum
iç tüzük gereği madde fıkra bent alinea
""".split())


def temizle(metin: str) -> str:
    """Küçük harfe çevir, Türkçe karakterleri koru, noktalama sil."""
    if not isinstance(metin, str):
        return ""
    metin = metin.lower()
    metin = re.sub(r"[^\w\sğüşıöçĞÜŞİÖÇ]", " ", metin)
    metin = re.sub(r"\s+", " ", metin).strip()
    kelimeler = [k for k in metin.split() if k not in TR_STOP and len(k) > 3]
    return " ".join(kelimeler)


def top_tfidf_kelimeler(corpus: list[str], n: int = 15) -> list[dict]:
    """Verilen corpus için TF-IDF en yüksek n kelimeyi döndür."""
    corpus = [t for t in corpus if len(t.split()) >= 5]
    if not corpus:
        return []
    vec = TfidfVectorizer(max_features=5000, min_df=2, ngram_range=(1, 1))
    try:
        X = vec.fit_transform(corpus)
    except ValueError:
        return []
    ortalama_tfidf = np.asarray(X.mean(axis=0)).flatten()
    kelimeler = vec.get_feature_names_out()
    siralama = ortalama_tfidf.argsort()[::-1][:n]
    return [{"kelime": kelimeler[i], "skor": round(float(ortalama_tfidf[i]), 4)}
            for i in siralama]


def ttr(metin: str) -> float:
    """Type-Token Ratio — kelime çeşitliliği (0-1 arası, yüksek = zengin)."""
    kelimeler = metin.split()
    if len(kelimeler) < 20:
        return 0.0
    return round(len(set(kelimeler)) / len(kelimeler), 4)


# ══════════════════════════════════════════════════════════════════════════════
print("=" * 60)
print("NLP ANALİZİ — Meclis Hayaletleri")
print("=" * 60)

# ── Veri yükle ────────────────────────────────────────────────────────────────
print("\n[1/5] Veri yükleniyor...")
df      = pd.read_csv(SPEECHES_PATH)
skorlar = pd.read_csv(SKORLAR_PATH)

df["temiz"] = df["konusma_metni"].apply(temizle)
df_filtre   = df[df["temiz"].str.len() > 20].copy()

print(f"  Toplam konuşma: {len(df):,}")
print(f"  Analiz için geçerli: {len(df_filtre):,}")
print(f"  Partiler: {sorted(df['parti'].dropna().unique())}")

# ── 1. Parti bazlı TF-IDF ─────────────────────────────────────────────────────
print("\n[2/5] Parti bazlı TF-IDF...")

parti_tfidf = {}
for parti, grup in df_filtre.groupby("parti"):
    corpus = grup["temiz"].tolist()
    parti_tfidf[parti] = top_tfidf_kelimeler(corpus, n=15)
    print(f"  {parti:15s}: {len(corpus):5,} konuşma → top kelime: "
          f"{[k['kelime'] for k in parti_tfidf[parti][:5]]}")

# ── 2. Hayalet vs Aktif karşılaştırması ───────────────────────────────────────
print("\n[3/5] Hayalet vs Aktif karşılaştırması...")

# konusma_sayisi eşikler: 1-10 konuşma = sessiz (ama metni olan), >50 = aktif
# Not: hayalet_skoru >50 olanların metni yok (hiç konuşmamışlar); konuşma sayısına göre böl
hayalet_vekiller = set(
    skorlar[(skorlar["konusma_sayisi"] >= 1) & (skorlar["konusma_sayisi"] <= 10)]["vekil_adi"].tolist()
)
aktif_vekiller = set(
    skorlar[skorlar["konusma_sayisi"] > 50]["vekil_adi"].tolist()
)

df_hayalet = df_filtre[df_filtre["vekil_adi"].isin(hayalet_vekiller)]
df_aktif   = df_filtre[df_filtre["vekil_adi"].isin(aktif_vekiller)]

print(f"  Hayalet grubu: {len(hayalet_vekiller)} vekil, {len(df_hayalet):,} konuşma")
print(f"  Aktif grubu:   {len(aktif_vekiller)} vekil, {len(df_aktif):,} konuşma")

hayalet_kelimeler = top_tfidf_kelimeler(df_hayalet["temiz"].tolist(), n=20)
aktif_kelimeler   = top_tfidf_kelimeler(df_aktif["temiz"].tolist(), n=20)

print(f"  Hayalet top 5: {[k['kelime'] for k in hayalet_kelimeler[:5]]}")
print(f"  Aktif top 5:   {[k['kelime'] for k in aktif_kelimeler[:5]]}")

# ── 3. Kelime çeşitliliği (TTR) ───────────────────────────────────────────────
print("\n[4/5] Kelime çeşitliliği (Type-Token Ratio)...")

vekil_metin = (
    df_filtre.groupby("vekil_adi")["temiz"]
    .apply(lambda x: " ".join(x))
    .reset_index()
    .rename(columns={"temiz": "birlesik_metin"})
)
vekil_metin["ttr"] = vekil_metin["birlesik_metin"].apply(ttr)
vekil_metin["kelime_sayisi"] = vekil_metin["birlesik_metin"].apply(
    lambda x: len(x.split())
)

# Sadece yeterli metni olanlar (en az 100 kelime)
ttr_filtre = vekil_metin[vekil_metin["kelime_sayisi"] >= 100].copy()
ttr_filtre = ttr_filtre.merge(
    skorlar[["vekil_adi", "parti", "hayalet_skoru", "konusma_sayisi"]],
    on="vekil_adi", how="left"
)

# Top 10 zengin dil + top 10 tekrarcı
en_zengin = (
    ttr_filtre.nlargest(10, "ttr")
    [["vekil_adi", "parti", "ttr", "konusma_sayisi", "hayalet_skoru"]]
    .round(4)
    .to_dict("records")
)
en_tekrarci = (
    ttr_filtre.nsmallest(10, "ttr")
    [["vekil_adi", "parti", "ttr", "konusma_sayisi", "hayalet_skoru"]]
    .round(4)
    .to_dict("records")
)

# Hayalet vs Aktif ortalama TTR
ort_ttr_hayalet = ttr_filtre[ttr_filtre["vekil_adi"].isin(hayalet_vekiller)]["ttr"].mean()
ort_ttr_aktif   = ttr_filtre[ttr_filtre["vekil_adi"].isin(aktif_vekiller)]["ttr"].mean()

print(f"  Ort. TTR (hayalet): {ort_ttr_hayalet:.4f}")
print(f"  Ort. TTR (aktif):   {ort_ttr_aktif:.4f}")

# ── 4. Genel en sık kelimeler ──────────────────────────────────────────────────
print("\n[5/5] Genel kelime frekansı...")

tum_metin = " ".join(df_filtre["temiz"].tolist())
sayac = collections.Counter(tum_metin.split())
genel_top30 = [{"kelime": k, "frekans": v}
               for k, v in sayac.most_common(30)]

print(f"  Top 5: {[k['kelime'] for k in genel_top30[:5]]}")

# ── JSON çıktısı ───────────────────────────────────────────────────────────────
bulgular = {
    "parti_tfidf": {
        parti: kelimeler
        for parti, kelimeler in sorted(parti_tfidf.items())
    },
    "hayalet_vs_aktif": {
        "hayalet_vekil_sayisi": len(hayalet_vekiller),
        "aktif_vekil_sayisi": len(aktif_vekiller),
        "hayalet_top_kelimeler": hayalet_kelimeler,
        "aktif_top_kelimeler": aktif_kelimeler,
    },
    "kelime_cesitliligi": {
        "aciklama": "Type-Token Ratio: benzersiz_kelime / toplam_kelime (0-1, yüksek = zengin dil)",
        "ort_ttr_hayalet_grup": round(float(ort_ttr_hayalet), 4) if not np.isnan(ort_ttr_hayalet) else None,
        "ort_ttr_aktif_grup": round(float(ort_ttr_aktif), 4) if not np.isnan(ort_ttr_aktif) else None,
        "en_zengin_dil_10": en_zengin,
        "en_tekrarci_dil_10": en_tekrarci,
    },
    "genel_top30_kelime": genel_top30,
    "meta": {
        "toplam_konusma_analiz_edilen": int(len(df_filtre)),
        "hayalet_esik": "1-10 konuşma (sessiz ama metni olan vekiller)",
        "aktif_esik": "> 50 konuşma (çok konuşan vekiller)",
        "yontem": "TF-IDF (sklearn), Type-Token Ratio",
    }
}

OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(bulgular, f, ensure_ascii=False, indent=2)

print(f"\n✓ Kaydedildi: {OUTPUT_JSON}")

# ── Özet rapor ────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("NLP ANALİZİ TAMAMLANDI")
print("=" * 60)
print(f"  Çıktı: data/processed/nlp_bulgular.json")
print(f"  Parti sayısı: {len(parti_tfidf)}")
print(f"  Hayalet grubu ({len(hayalet_vekiller)} vekil) top kelimeleri: "
      f"{[k['kelime'] for k in hayalet_kelimeler[:5]]}")
print(f"  Aktif grubu ({len(aktif_vekiller)} vekil) top kelimeleri: "
      f"{[k['kelime'] for k in aktif_kelimeler[:5]]}")
print(f"  TTR farkı: hayalet={ort_ttr_hayalet:.4f} | aktif={ort_ttr_aktif:.4f}")
print("\n→ Bülent'e nlp_bulgular.json'ı ilet, dashboard'a 'NLP Analizi' sayfası eklesin.")
