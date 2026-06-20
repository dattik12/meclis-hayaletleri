"""
Sayfa 4 — Yazılı Soru Önergeleri
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from config import load_data_v2, apply_style, render_nav, PARTI_RENK, YILLIK_MALIYET

st.set_page_config(page_title="Meclis Hayaletleri · Yazılı Soru", page_icon="📋", layout="wide")
apply_style()
render_nav()

df, bakanlik = load_data_v2()

# ── 4 KPI (önce hesapla, başlıkta kullan) ──────────────────────────────────
toplam_soru     = int(df["soru_sayisi"].sum())
soru_veren      = int((df["soru_sayisi"] > 0).sum())
sadece_soru     = int(((df["soru_sayisi"] > 0) & (df["konusma_sayisi"] == 0)).sum())
gercek_hayalet  = int(((df["soru_sayisi"] == 0) & (df["konusma_sayisi"] == 0)).sum())

# ── BAŞLIK ──────────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="padding:8px 0 28px 0;">
  <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:4px;color:#555;margin-bottom:8px;">
    TBMM 28. DÖNEM · {toplam_soru:,} YAZILI SORU ÖNERGESİ
  </div>
  <h1 style="font-size:2.6rem;font-weight:900;margin:0;color:#fff;">
    Sessizliğin <span style="color:#f59e0b;">Öteki Yüzü</span>
  </h1>
  <p style="font-size:1rem;color:#888;margin:10px 0 0 0;max-width:720px;">
    Genel kurulda hiç konuşmayan <b style="color:#aaa;">{sadece_soru}</b> milletvekili, yazılı soru önergeleriyle
    bakanlıkları denetledi. Gerçek hayalet sayısı düşüyor: <b style="color:#aaa;">{gercek_hayalet}'e</b>.
  </p>
</div>
""", unsafe_allow_html=True)
cevapsiz_oran   = 0.0
if bakanlik:
    total_t = sum(b["toplam_soru"] for b in bakanlik)
    total_c = sum(b["cevapsiz"] for b in bakanlik)
    cevapsiz_oran = round(total_c / total_t * 100, 1) if total_t else 0

c1, c2, c3, c4 = st.columns(4)
kpi_style = "background:#0f0f1a;border:1px solid #1a1a2e;border-radius:16px;padding:22px 24px;"

with c1:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Toplam Önerge</div>
      <div class="story-number" style="font-size:2.8rem;color:#f59e0b;">{toplam_soru:,}</div>
      <div class="story-sub">28. Dönem tümü</div></div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Soru Veren Vekil</div>
      <div class="story-number" style="font-size:2.8rem;color:#22c55e;">{soru_veren}</div>
      <div class="story-sub">600 vekilin %{soru_veren/6:.0f}'i</div></div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Gerçek Hayalet</div>
      <div class="story-number" style="font-size:2.8rem;color:#ff3860;">{gercek_hayalet}</div>
      <div class="story-sub">Konuşmayan <b>ve</b> soru vermeyen</div></div>""", unsafe_allow_html=True)
with c4:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Cevapsız Kalan</div>
      <div class="story-number" style="font-size:2.8rem;color:#a855f7;">{cevapsiz_oran}%</div>
      <div class="story-sub">Sorular yanıtsız bırakıldı</div></div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── 2 KOLON ─────────────────────────────────────────────────────────────────
col_left, col_right = st.columns([1, 1], gap="large")

with col_left:
    st.markdown("#### Yazılı Soru Rekortmenleri")
    top20 = df[df["soru_sayisi"] > 0].nlargest(20, "soru_sayisi")[
        ["vekil_adi", "parti", "sehir", "soru_sayisi", "konusma_sayisi"]
    ].copy()
    top20["renk"] = top20["parti"].map(PARTI_RENK).fillna("#666")

    fig = go.Figure(go.Bar(
        x=top20["soru_sayisi"][::-1],
        y=top20["vekil_adi"][::-1],
        orientation="h",
        marker_color=top20["renk"][::-1].tolist(),
        hovertemplate="<b>%{y}</b><br>%{x:,} soru<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor="#08080f", plot_bgcolor="#08080f",
        font=dict(color="#aaa", size=11),
        margin=dict(l=0, r=10, t=10, b=10),
        xaxis=dict(gridcolor="#1a1a2e", title="Soru Sayısı"),
        yaxis=dict(gridcolor="#1a1a2e"),
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.markdown("#### Bakanlık Bazlı Sorgu Yükü")
    if bakanlik:
        bak_df = pd.DataFrame(bakanlik[:15])
        bak_df["bakanlik_kisa"] = bak_df["bakanlik"].str.replace(r"Bakanı.*", "", regex=True).str.strip()
        bak_df["bakanlik_kisa"] = bak_df["bakanlik_kisa"].str.replace(r"Bakanlığı.*", "", regex=True).str.strip()

        fig2 = go.Figure(go.Bar(
            x=bak_df["toplam_soru"][::-1],
            y=bak_df["bakanlik_kisa"][::-1],
            orientation="h",
            marker_color="#f59e0b",
            customdata=bak_df[["cevapsiz_oran"]][::-1],
            hovertemplate="<b>%{y}</b><br>%{x:,} soru<br>Cevapsız: %{customdata[0]:.1f}%<extra></extra>",
        ))
        fig2.update_layout(
            paper_bgcolor="#08080f", plot_bgcolor="#08080f",
            font=dict(color="#aaa", size=11),
            margin=dict(l=0, r=10, t=10, b=10),
            xaxis=dict(gridcolor="#1a1a2e", title="Soru Sayısı"),
            yaxis=dict(gridcolor="#1a1a2e"),
            height=420,
        )
        st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ── SESSİZ-KONUŞAN KARŞILAŞTIRMASI ──────────────────────────────────────────
st.markdown("#### Aktivite Profili: Genel Kurul vs. Yazılı Soru")

df_plot = df.copy()
df_plot["konusma_sayisi"] = df_plot["konusma_sayisi"].fillna(0).astype(int)
df_plot["soru_sayisi"]    = df_plot["soru_sayisi"].fillna(0).astype(int)
df_plot["profil"] = "Her ikisinde de sessiz"
df_plot.loc[(df_plot["konusma_sayisi"] > 0) & (df_plot["soru_sayisi"] > 0),  "profil"] = "Her ikisinde de aktif"
df_plot.loc[(df_plot["konusma_sayisi"] > 0) & (df_plot["soru_sayisi"] == 0), "profil"] = "Sadece konuşma"
df_plot.loc[(df_plot["konusma_sayisi"] == 0) & (df_plot["soru_sayisi"] > 0), "profil"] = "Sadece yazılı soru"

renk_profil = {
    "Her ikisinde de aktif": "#22c55e",
    "Sadece konuşma":        "#3b82f6",
    "Sadece yazılı soru":    "#f59e0b",
    "Her ikisinde de sessiz": "#ff3860",
}

col_a, col_b = st.columns([1, 1], gap="large")

with col_a:
    profil_sayim = df_plot["profil"].value_counts().reset_index()
    profil_sayim.columns = ["profil", "sayi"]
    profil_sayim["renk"] = profil_sayim["profil"].map(renk_profil)

    fig3 = go.Figure(go.Pie(
        labels=profil_sayim["profil"],
        values=profil_sayim["sayi"],
        hole=0.55,
        marker_colors=profil_sayim["renk"].tolist(),
        hovertemplate="<b>%{label}</b><br>%{value} vekil (%{percent})<extra></extra>",
    ))
    fig3.update_layout(
        paper_bgcolor="#08080f",
        font=dict(color="#aaa"),
        margin=dict(l=0, r=0, t=30, b=0),
        legend=dict(bgcolor="#0f0f1a", bordercolor="#1a1a2e"),
        height=320,
        title=dict(text="600 Vekilin Aktivite Dağılımı", font=dict(color="#e5e5e5", size=13)),
    )
    st.plotly_chart(fig3, use_container_width=True)

with col_b:
    # Scatter: konuşma vs soru
    df_scatter = df_plot[df_plot["toplam_aktivite"] > 0].copy()
    df_scatter["renk"] = df_scatter["parti"].map(PARTI_RENK).fillna("#666")
    df_scatter["konusma_log"] = df_scatter["konusma_sayisi"].clip(lower=0)
    df_scatter["soru_log"]    = df_scatter["soru_sayisi"].clip(lower=0)

    fig4 = px.scatter(
        df_scatter, x="konusma_sayisi", y="soru_sayisi",
        color="parti",
        color_discrete_map=PARTI_RENK,
        hover_name="vekil_adi",
        hover_data={"konusma_sayisi": True, "soru_sayisi": True, "parti": True},
        labels={"konusma_sayisi": "Genel Kurul Konuşması", "soru_sayisi": "Yazılı Soru"},
        title="Konuşma vs. Yazılı Soru",
        log_x=True, log_y=True,
    )
    fig4.update_traces(marker=dict(size=6, opacity=0.75))
    fig4.update_layout(
        paper_bgcolor="#08080f", plot_bgcolor="#08080f",
        font=dict(color="#aaa", size=11),
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis=dict(gridcolor="#1a1a2e"),
        yaxis=dict(gridcolor="#1a1a2e"),
        legend=dict(bgcolor="#0f0f1a", bordercolor="#1a1a2e"),
        height=320,
    )
    st.plotly_chart(fig4, use_container_width=True)

# ── ÖZET TABLO ──────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("#### Parti Bazlı Yazılı Soru Özeti")

parti_ozet = df_plot.groupby("parti").agg(
    vekil_sayisi=("vekil_adi", "count"),
    toplam_soru=("soru_sayisi", "sum"),
    ort_soru=("soru_sayisi", "mean"),
    soru_veren=("soru_sayisi", lambda x: (x > 0).sum()),
).reset_index()
parti_ozet["soru_veren_pct"] = (parti_ozet["soru_veren"] / parti_ozet["vekil_sayisi"] * 100).round(1)
parti_ozet["ort_soru"] = parti_ozet["ort_soru"].round(1)
parti_ozet = parti_ozet.sort_values("toplam_soru", ascending=False)

st.dataframe(
    parti_ozet.rename(columns={
        "parti": "Parti", "vekil_sayisi": "Vekil", "toplam_soru": "Toplam Soru",
        "ort_soru": "Ort. Soru/Vekil", "soru_veren": "Soru Veren",
        "soru_veren_pct": "Aktiflik %"
    }),
    use_container_width=True, hide_index=True,
)

st.markdown("""
<div style="margin-top:16px;padding:10px 16px;background:#0f0f1a;border:1px solid #1a1a2e;
            border-left:3px solid #f59e0b;border-radius:8px;font-size:.8rem;color:#888;">
<b style="color:#f59e0b;">Metodoloji notu:</b> Bu analiz TBMM Yazılı Soru Önergeleri veritabanından
44.612 kayıt içermektedir (28. Dönem, 2023–2026). Vekil eşleştirmesi Türkçe karakter
normalizasyonu ile yapılmış olup %95.8 oranında başarılıdır. Eşleşemeyen 13 vekil
ayrıca dahil edilmiştir.
</div>
""", unsafe_allow_html=True)
