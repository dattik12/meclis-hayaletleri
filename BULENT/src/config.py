"""
Ortak konfigürasyon — veri yükleme ve ortak sabitler.
"""
from pathlib import Path
import streamlit as st
import pandas as pd
import json

ROOT = Path(__file__).parent.parent

YILLIK_MALIYET = 2_740_000  # TL / vekil / yıl

PARTI_RENK = {
    "AK Parti":      "#F59E0B",
    "CHP":           "#EF4444",
    "DEM Parti":     "#A855F7",
    "MHP":           "#F97316",
    "İYİ Parti":     "#3B82F6",
    "Yeniden Refah": "#22C55E",
    "TİP":           "#DC2626",
}

DARK = {
    "bg":      "#08080f",
    "surface": "#0f0f1a",
    "border":  "#1a1a2e",
    "text":    "#e5e5e5",
    "muted":   "#666",
    "accent":  "#ff3860",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
* { font-family:'Inter',sans-serif !important; }
.stApp { background:#08080f; }
h1,h2,h3,h4 { color:#e5e5e5 !important; }
[data-testid="stSidebar"] { background:#08080f !important; border-right:1px solid #1a1a2e; }
[data-testid="stMetric"] {
    background:#0f0f1a; border:1px solid #1a1a2e;
    border-radius:16px; padding:20px 24px !important;
}
[data-testid="stMetric"] label { font-size:.68rem !important; text-transform:uppercase;
    letter-spacing:2px; color:#555 !important; }
[data-testid="stMetricValue"] { font-size:2rem !important; font-weight:800 !important; color:#fff !important; }
[data-testid="stMetricDelta"] { font-size:.8rem !important; }
.block-container { padding-top:2rem !important; }
.story-label { font-size:.65rem; text-transform:uppercase; letter-spacing:3px; color:#555; margin-bottom:6px; }
.story-number { font-size:3.5rem; font-weight:900; line-height:1; color:#fff; }
.story-sub { font-size:.85rem; color:#888; margin-top:4px; }
hr { border-color:#1a1a2e !important; }
[data-testid="stSidebarNav"] { display:none !important; }
</style>
"""


@st.cache_data
def load_data():
    df = pd.read_csv(ROOT / "vekil_skorlari.csv")
    with open(ROOT / "tum_bulgular.json", encoding="utf-8") as f:
        bulgular = json.load(f)
    speeches = pd.read_csv(ROOT / "parsed_speeches.csv")
    speeches["tarih"] = pd.to_datetime(speeches["tarih"], errors="coerce")
    return df, bulgular, speeches


@st.cache_data
def load_data_v2():
    """Yazılı soru entegre edilmiş zenginleştirilmiş veri."""
    v2_path = ROOT / "vekil_skorlari_v2.csv"
    bak_path = ROOT / "bakanlik_ozeti.json"

    df = pd.read_csv(v2_path if v2_path.exists() else ROOT / "vekil_skorlari.csv")
    for col in ["soru_sayisi", "cevapsiz_soru", "cevapsiz_oran", "toplam_aktivite"]:
        if col not in df.columns:
            df[col] = 0
    df["soru_sayisi"]    = pd.to_numeric(df["soru_sayisi"],    errors="coerce").fillna(0).astype(int)
    df["cevapsiz_soru"]  = pd.to_numeric(df["cevapsiz_soru"],  errors="coerce").fillna(0).astype(int)
    df["cevapsiz_oran"]  = pd.to_numeric(df["cevapsiz_oran"],  errors="coerce").fillna(0.0)
    df["toplam_aktivite"]= pd.to_numeric(df["toplam_aktivite"],errors="coerce").fillna(0)
    df["konusma_sayisi"] = pd.to_numeric(df.get("konusma_sayisi", 0), errors="coerce").fillna(0).astype(int)

    bakanlik = []
    if bak_path.exists():
        with open(bak_path, encoding="utf-8") as f:
            bakanlik = json.load(f)

    return df, bakanlik


@st.cache_data
def load_nlp():
    """NLP bulgularını yükle (TF-IDF, TTR, kelime çeşitliliği)."""
    nlp_path = ROOT / "nlp_bulgular.json"
    if not nlp_path.exists():
        return {}
    with open(nlp_path, encoding="utf-8") as f:
        return json.load(f)


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def render_nav():
    with st.sidebar:
        st.markdown("""
<div style="text-align:center;padding:16px 0 8px;">
  <div style="font-size:2.5rem;">👻</div>
  <div style="font-size:1rem;font-weight:800;color:#e5e5e5;letter-spacing:-0.5px;">MECLİS HAYALETLERİ</div>
  <div style="font-size:.7rem;color:#555;margin-top:2px;">TBMM 28. Dönem · 2023–2026</div>
</div>
<hr style="border-color:#1a1a2e;margin:12px 0;"/>
""", unsafe_allow_html=True)
        pages = {
            "app.py":                      "🏠 Büyük Resim",
            "pages/1_Seslerin_Sahibi.py":  "🎙️ Seslerin Sahibi",
            "pages/2_Vekil_Ara.py":        "🔍 Vekil Ara",
            "pages/3_Yazili_Soru.py":      "📋 Yazılı Soru",
            "pages/4_NLP_Analizi.py":      "🔤 NLP Analizi",
        }
        for path, label in pages.items():
            nav_key = path.replace("/", "_").replace(".", "_")
            if st.button(label, use_container_width=True, key=f"nav_{nav_key}"):
                st.switch_page(path)
        st.caption("STAT 401 · Çağatay · Zeynep · Bülent")
