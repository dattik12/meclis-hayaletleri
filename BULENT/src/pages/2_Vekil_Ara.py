"""
👻 Sayfa 3: Vekil Ara — Bireysel MP Profili
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import load_data, apply_style, render_nav, PARTI_RENK, YILLIK_MALIYET

def hex_rgba(hex_color, alpha=0.33):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

st.set_page_config(page_title="Vekil Ara", page_icon="🔍", layout="wide")
apply_style()
render_nav()

df, bulgular, speeches = load_data()

# ── HEADER ──
st.markdown("""
<div style="padding:8px 0 24px 0;">
  <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:4px;color:#555;margin-bottom:8px;">
    VEKİL PROFİLİ
  </div>
  <h1 style="font-size:2.4rem;font-weight:900;margin:0;letter-spacing:-1px;color:#fff;">
    Vekil <span style="color:#34d399;">Ara</span>
  </h1>
  <p style="font-size:1rem;color:#888;margin:8px 0 0 0;">
    İstediğin milletvekilini bul, konuşma profilini ve meclisteki yerini gör.
  </p>
</div>
""", unsafe_allow_html=True)

# ── SEARCH ──
col_search, col_parti = st.columns([3, 1])
with col_parti:
    parti_secim = st.selectbox(
        "Parti filtresi",
        ["Tümü"] + sorted(df["parti"].unique().tolist()),
        label_visibility="collapsed",
    )
with col_search:
    filtered_names = df if parti_secim == "Tümü" else df[df["parti"] == parti_secim]
    secili = st.selectbox(
        "Milletvekili seç",
        options=filtered_names["vekil_adi"].sort_values().tolist(),
        label_visibility="collapsed",
        placeholder="Milletvekili adı yazın veya seçin…",
    )

if not secili:
    st.info("Yukarıdan bir milletvekili seçin.")
    st.stop()

row = df[df["vekil_adi"] == secili].iloc[0]
parti_color = PARTI_RENK.get(row["parti"], "#888")

# ═══════════════════════════════════════════════════════════
#  PROFİL KARTI
# ═══════════════════════════════════════════════════════════
genel_rank = (df["konusma_sayisi"] > row["konusma_sayisi"]).sum() + 1
parti_df = df[df["parti"] == row["parti"]]
parti_rank = (parti_df["konusma_sayisi"] > row["konusma_sayisi"]).sum() + 1

is_sessiz = row["konusma_sayisi"] == 0
emoji = "💀" if is_sessiz else ("🎤" if row["konusma_sayisi"] >= 100 else "👻")
bg_border = "#2d0a14" if is_sessiz else ("#0f2d1f" if row["konusma_sayisi"] >= 100 else "#1a1a2e")

st.markdown(f"""
<div style="background:#0f0f1a;border:1px solid {bg_border};border-left:4px solid {parti_color};
            border-radius:16px;padding:24px 28px;margin:8px 0 24px;">
  <div style="display:flex;align-items:center;gap:20px;">
    <div style="font-size:3.5rem;">{emoji}</div>
    <div>
      <div style="font-size:1.6rem;font-weight:800;color:#fff;letter-spacing:-0.5px;">{row['vekil_adi']}</div>
      <div style="margin-top:4px;">
        <span style="background:{parti_color}22;border:1px solid {parti_color}55;color:{parti_color};
              font-size:.7rem;font-weight:700;letter-spacing:1px;padding:3px 10px;border-radius:20px;">
          {row['parti']}
        </span>
        <span style="color:#666;font-size:.85rem;margin-left:10px;">{row['sehir']}</span>
        <span style="color:#666;font-size:.85rem;margin-left:10px;">{row['cinsiyet']}</span>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── KPI CARDS ──
c1, c2, c3, c4, c5 = st.columns(5)

kpi_style = lambda val, label, sub, color="#fff": f"""
<div style="background:#0f0f1a;border:1px solid #1a1a2e;border-radius:14px;padding:18px 20px;height:100%;">
  <div style="font-size:.6rem;text-transform:uppercase;letter-spacing:2px;color:#555;">{label}</div>
  <div style="font-size:1.9rem;font-weight:800;color:{color};line-height:1.1;margin-top:4px;">{val}</div>
  <div style="font-size:.75rem;color:#666;margin-top:3px;">{sub}</div>
</div>"""

with c1:
    color = "#ff3860" if is_sessiz else ("#34d399" if row["konusma_sayisi"] >= 100 else "#fbbf24")
    st.markdown(kpi_style(int(row["konusma_sayisi"]), "Konuşma", "genel kurulda söz alış", color), unsafe_allow_html=True)
with c2:
    st.markdown(kpi_style(f"{int(row['toplam_kelime']):,}", "Kelime", "toplam üretilen kelime"), unsafe_allow_html=True)
with c3:
    hs_color = "#ff3860" if row["hayalet_skoru"] > 50 else "#34d399"
    st.markdown(kpi_style(f"{row['hayalet_skoru']:.1f}", "Hayalet Skoru", "0=aktif · 100=sessiz", hs_color), unsafe_allow_html=True)
with c4:
    kbm = row["kelime_basi_maliyet"]
    kbm_str = "∞" if is_sessiz else f"₺{kbm:,.0f}"
    kbm_color = "#ff3860" if is_sessiz else "#888"
    st.markdown(kpi_style(kbm_str, "Kelime Başı Maliyet", "yıllık maaş / toplam kelime", kbm_color), unsafe_allow_html=True)
with c5:
    genel_pct = genel_rank / len(df) * 100
    rank_color = "#34d399" if genel_pct <= 10 else ("#ff3860" if genel_pct >= 80 else "#888")
    st.markdown(kpi_style(f"{genel_rank}.", "Genel Sıralama", f"600 vekil arasında", rank_color), unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  VEKİLİN PARTİ İÇİ YERİ
# ═══════════════════════════════════════════════════════════
st.markdown("<br/>", unsafe_allow_html=True)
left, right = st.columns([1.5, 1])

with left:
    st.markdown(f"""
    <div style="font-size:1rem;font-weight:700;color:#e5e5e5;margin-bottom:10px;">
      {row['parti']} içindeki konum
    </div>""", unsafe_allow_html=True)

    parti_sorted = parti_df.sort_values("toplam_kelime", ascending=True).copy()
    parti_sorted["rank"] = range(1, len(parti_sorted) + 1)
    parti_sorted["highlight"] = parti_sorted["vekil_adi"] == secili

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=parti_sorted["rank"],
        y=parti_sorted["toplam_kelime"],
        marker_color=[
            parti_color if h else hex_rgba(parti_color, 0.2)
            for h in parti_sorted["highlight"]
        ],
        marker_line_width=0,
        hovertemplate="%{customdata}: %{y:,} kelime<extra></extra>",
        customdata=parti_sorted["vekil_adi"].values,
    ))

    # Mark selected
    sel_rank = parti_sorted[parti_sorted["highlight"]]["rank"].values[0]
    sel_y = parti_sorted[parti_sorted["highlight"]]["toplam_kelime"].values[0]
    if sel_y > 0:
        fig.add_annotation(
            x=sel_rank, y=sel_y,
            text=row["vekil_adi"].split()[-1],
            showarrow=True, arrowhead=2, arrowcolor=parti_color,
            font=dict(size=10, color=parti_color),
            ax=0, ay=-30,
        )

    fig.update_layout(
        height=240,
        plot_bgcolor="#08080f", paper_bgcolor="#08080f",
        margin=dict(l=0, r=0, t=10, b=30),
        xaxis=dict(title=f"{row['parti']} vekilleri (sıraya göre)", color="#555",
                   showgrid=False, tickfont=dict(size=10)),
        yaxis=dict(color="#555", showgrid=True, gridcolor="#111", title="Kelime"),
        showlegend=False,
        font=dict(family="Inter"),
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    sifir_count = (parti_df["konusma_sayisi"] == 0).sum()
    aktif_count = (parti_df["konusma_sayisi"] > 0).sum()
    parti_kelime_max = parti_df["toplam_kelime"].max()
    word_share = row["toplam_kelime"] / parti_df["toplam_kelime"].sum() * 100 if parti_df["toplam_kelime"].sum() > 0 else 0

    st.markdown(f"""
    <div style="background:#0f0f1a;border:1px solid #1a1a2e;border-radius:14px;padding:20px 22px;margin-top:0px;">
      <div style="font-size:.85rem;font-weight:600;color:#aaa;margin-bottom:14px;">Parti içi durum</div>
      <div style="display:flex;justify-content:space-between;margin-bottom:10px;">
        <span style="color:#666;font-size:.8rem;">Parti sırası</span>
        <span style="color:#fff;font-weight:700;">{parti_rank} / {len(parti_df)}</span>
      </div>
      <div style="display:flex;justify-content:space-between;margin-bottom:10px;">
        <span style="color:#666;font-size:.8rem;">Parti kelime payı</span>
        <span style="color:#fff;font-weight:700;">%{word_share:.1f}</span>
      </div>
      <div style="display:flex;justify-content:space-between;margin-bottom:10px;">
        <span style="color:#666;font-size:.8rem;">En aktif partili</span>
        <span style="color:#fff;font-weight:700;">{int(parti_kelime_max):,} kelime</span>
      </div>
      <div style="display:flex;justify-content:space-between;margin-bottom:10px;">
        <span style="color:#666;font-size:.8rem;">Sessiz partili</span>
        <span style="color:#ff3860;font-weight:700;">{sifir_count} / {len(parti_df)}</span>
      </div>
      <hr style="border-color:#1a1a2e;margin:12px 0;"/>
      <div style="font-size:.75rem;color:#555;">
        Yıllık maliyet: <b style="color:#888;">₺{YILLIK_MALIYET:,}</b>
      </div>
    </div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  VEKİLİN KONUŞMA ÖRNEKLERİ
# ═══════════════════════════════════════════════════════════
vekil_speeches = speeches[
    speeches["vekil_adi"].str.upper().str.strip() == secili.upper().strip()
].copy()

# Sadece gerçek konuşmaları göster (≥30 kelime) — usul araya girmelerini filtrele
MIN_KELIME = 30
substantive = vekil_speeches[vekil_speeches["kelime_sayisi"] >= MIN_KELIME]

if len(vekil_speeches) > 0:
    st.markdown("<br/>", unsafe_allow_html=True)
    sub_count = len(substantive)
    st.markdown(f"""
    <div style="font-size:1rem;font-weight:700;color:#e5e5e5;margin-bottom:10px;">
      Son Konuşmalar
      <span style="font-size:.8rem;font-weight:400;color:#666;">
        ({len(vekil_speeches)} kayıt · {sub_count} gerçek konuşma ≥{MIN_KELIME} kelime)
      </span>
    </div>""", unsafe_allow_html=True)

    # Önce substantive, yoksa tüm kayıtlardan göster
    show_pool = substantive if sub_count > 0 else vekil_speeches
    show = show_pool.sort_values("tarih", ascending=False).head(5)
    for _, sp_row in show.iterrows():
        tarih_str = str(sp_row["tarih"])[:10] if pd.notna(sp_row["tarih"]) else "?"
        metin = str(sp_row.get("konusma_metni", ""))
        if len(metin) > 400:
            metin = metin[:400] + "…"
        st.markdown(f"""
        <div style="background:#0f0f1a;border:1px solid #1a1a2e;border-left:3px solid {parti_color};
                    border-radius:10px;padding:14px 18px;margin-bottom:8px;">
          <div style="font-size:.65rem;color:#555;margin-bottom:6px;">{tarih_str} · {int(sp_row['kelime_sayisi'])} kelime</div>
          <div style="font-size:.85rem;color:#bbb;line-height:1.6;">{metin}</div>
        </div>""", unsafe_allow_html=True)
else:
    if is_sessiz:
        st.markdown(f"""
        <div style="background:#2d0a14;border:1px solid #ff386044;border-radius:12px;
                    padding:24px;text-align:center;margin-top:16px;">
          <div style="font-size:3rem;margin-bottom:8px;">🔇</div>
          <div style="color:#ff3860;font-weight:700;font-size:1.1rem;">Kayıtlı konuşma bulunamadı</div>
          <div style="color:#888;font-size:.85rem;margin-top:6px;">
            {secili}, 342 birleşimde genel kurulda hiç söz almamış.
          </div>
        </div>""", unsafe_allow_html=True)

st.markdown("<br/><hr/>", unsafe_allow_html=True)
st.caption("Veri: TBMM CDN Genel Kurul Tutanakları 28. Dönem · STAT 401 Final Project")
