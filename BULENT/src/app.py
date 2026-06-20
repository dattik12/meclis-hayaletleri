"""
👻 MECLİS HAYALETLERİ — Sayfa 1: Büyük Resim
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from config import load_data, apply_style, render_nav, PARTI_RENK, YILLIK_MALIYET

st.set_page_config(
    page_title="Meclis Hayaletleri",
    page_icon="👻",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_style()
render_nav()

df, bulgular, speeches = load_data()
ist = bulgular["istatistikler"]

# ═══════════════════════════════════════════════════════════
#  HERO
# ═══════════════════════════════════════════════════════════
st.markdown("""
<div style="padding:8px 0 32px 0;">
  <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:4px;color:#555;margin-bottom:8px;">
    TBMM 28. DÖNEM · HAZİRAN 2023 – MART 2026 · 342 BİRLEŞİM
  </div>
  <h1 style="font-size:2.8rem;font-weight:900;margin:0;letter-spacing:-1.5px;color:#fff;">
    Meclisin Sesi <span style="color:#ff3860;">Kime Ait?</span>
  </h1>
  <p style="font-size:1.05rem;color:#888;margin:10px 0 0 0;max-width:700px;">
    600 milletvekilinin 3 yıllık <b style="color:#aaa;">Genel Kurul</b> konuşma verisi analiz edildi.
    Ortaya çıkan tablo, parlamento temsili hakkında önemli sorular doğuruyor.
  </p>
  <div style="margin-top:12px;padding:8px 14px;background:#1a1400;border:1px solid #fbbf2444;
              border-left:3px solid #fbbf24;border-radius:8px;display:inline-block;max-width:680px;">
    <span style="font-size:.75rem;color:#fbbf24;font-weight:600;">⚠ Kapsam notu:</span>
    <span style="font-size:.75rem;color:#888;"> Bu analiz yalnızca TBMM Genel Kurul tutanaklarını kapsar.
    Komisyon çalışmaları, yazılı/sözlü soru önergeleri ve seçim bölgesi faaliyetleri dahil değildir.
    Bir vekilin burada "sessiz" görünmesi, komisyonlarda da sessiz olduğu anlamına gelmez.</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  4 HERO KPI
# ═══════════════════════════════════════════════════════════
c1, c2, c3, c4 = st.columns(4)

pct_sessiz = ist["sifir_konusmaci"] / ist["toplam_vekil"] * 100

with c1:
    st.markdown(f"""
    <div style="background:#0f0f1a;border:1px solid #2d0a14;border-radius:16px;padding:22px 24px;">
      <div class="story-label">Hiç Konuşmayan</div>
      <div class="story-number" style="color:#ff3860;">{ist['sifir_konusmaci']}</div>
      <div class="story-sub">600 vekilin <b style="color:#ff3860;">%{pct_sessiz:.0f}'i</b> — 342 birleşimde tek kelime etmedi</div>
    </div>""", unsafe_allow_html=True)

# Gini
k = np.sort(df["konusma_sayisi"].values)
n = len(k)
gini = float((n + 1 - 2 * np.cumsum(k).sum() / max(np.cumsum(k)[-1], 1)) / n)

with c2:
    st.markdown(f"""
    <div style="background:#0f0f1a;border:1px solid #1a1a2e;border-radius:16px;padding:22px 24px;">
      <div class="story-label">Eşitsizlik (Gini)</div>
      <div class="story-number" style="color:#fbbf24;">{gini:.3f}</div>
      <div class="story-sub">Küresel gelir eşitsizliğinden (<i>~0.40</i>) çok daha yüksek</div>
    </div>""", unsafe_allow_html=True)

# Top 33 share — kelime bazlı
total_k = df["toplam_kelime"].sum()
top33_share = df.nlargest(33, "toplam_kelime")["toplam_kelime"].sum() / total_k * 100
with c3:
    st.markdown(f"""
    <div style="background:#0f0f1a;border:1px solid #1a1a2e;border-radius:16px;padding:22px 24px;">
      <div class="story-label">Söz Tekeli</div>
      <div class="story-number" style="color:#a78bfa;">%{top33_share:.0f}</div>
      <div class="story-sub">33 vekil (%5.5) tüm <i>kelimelerin</i> <b style="color:#a78bfa;">%{top33_share:.0f}'ini</b> üretti</div>
    </div>""", unsafe_allow_html=True)

total_kelime = df["toplam_kelime"].sum()
with c4:
    st.markdown(f"""
    <div style="background:#0f0f1a;border:1px solid #1a1a2e;border-radius:16px;padding:22px 24px;">
      <div class="story-label">Toplam Kelime</div>
      <div class="story-number" style="color:#34d399;">{total_kelime/1000:.0f}K</div>
      <div class="story-sub">{ist['toplam_konusma']:,} konuşma kaydı · ort. {total_kelime//ist['toplam_konusma']} kelime/konuşma</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br/>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  THE CLIFF — 600 MP ranked by words
# ═══════════════════════════════════════════════════════════
st.markdown("""
<div style="margin-bottom:8px;">
  <span style="font-size:1.15rem;font-weight:700;color:#e5e5e5;">Meclisin Uçurumu</span>
  <span style="font-size:.8rem;color:#666;margin-left:12px;">600 vekilin tamamı, sarf ettikleri kelime sayısına göre sıralanmış</span>
</div>
""", unsafe_allow_html=True)

cliff_df = df.sort_values("toplam_kelime", ascending=False).reset_index(drop=True)
cliff_df["rank"] = cliff_df.index + 1

def segment(row):
    if row["konusma_sayisi"] == 0:
        return "Sessiz (0 konuşma)"
    elif row["konusma_sayisi"] <= 9:
        return "Düşük (1–9)"
    elif row["konusma_sayisi"] <= 99:
        return "Orta (10–99)"
    else:
        return "Aktif (100+)"

cliff_df["segment"] = cliff_df.apply(segment, axis=1)
seg_color = {
    "Aktif (100+)":    "#34d399",
    "Orta (10–99)":    "#fbbf24",
    "Düşük (1–9)":     "#f97316",
    "Sessiz (0 konuşma)": "#ff3860",
}

fig = go.Figure()
for seg, color in seg_color.items():
    mask = cliff_df["segment"] == seg
    sub = cliff_df[mask]
    fig.add_trace(go.Bar(
        x=sub["rank"],
        y=sub["toplam_kelime"],
        name=seg,
        marker_color=color,
        marker_line_width=0,
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            "%{customdata[1]} · %{customdata[2]}<br>"
            "%{customdata[3]:,} kelime · %{customdata[4]} konuşma<br>"
            "Sıra: %{x} / 600<extra></extra>"
        ),
        customdata=sub[["vekil_adi", "parti", "sehir", "toplam_kelime", "konusma_sayisi"]].values,
    ))

# Annotation: label the cliff
# Dinamik eşikler: aktif vekil sayısı ve kelime payları hesapla
n_aktif = int((cliff_df["toplam_kelime"] > 0).sum())
n_sessiz = len(cliff_df) - n_aktif
top33_kelime_pct = cliff_df.nlargest(33, "toplam_kelime")["toplam_kelime"].sum() / cliff_df["toplam_kelime"].sum() * 100

fig.add_vline(x=33.5, line_dash="dot", line_color="#888", line_width=1)
fig.add_annotation(
    x=33.5, y=cliff_df["toplam_kelime"].max() * 0.95,
    text=f"← 33 vekil (%5.5), tüm kelimelerin<br>%{top33_kelime_pct:.0f}'ini söyledi",
    showarrow=False, font=dict(size=11, color="#888"),
    align="left", xanchor="left"
)
# İkinci vline: aktif→sessiz sınırı (dinamik)
cliff_boundary = n_aktif + 0.5
fig.add_vline(x=cliff_boundary, line_dash="dot", line_color="#555", line_width=1)
fig.add_annotation(
    x=cliff_boundary, y=cliff_df["toplam_kelime"].max() * 0.55,
    text=f"← {n_aktif} aktif vekil<br>{n_sessiz} sessiz →",
    showarrow=False, font=dict(size=11, color="#555"),
    align="left", xanchor="left"
)

fig.update_layout(
    height=340,
    barmode="stack",
    plot_bgcolor="#08080f",
    paper_bgcolor="#08080f",
    margin=dict(l=0, r=0, t=10, b=40),
    xaxis=dict(
        title="Milletvekili (kelime sayısına göre sıralı)",
        color="#555", showgrid=False, zeroline=False,
        title_font=dict(size=11),
    ),
    yaxis=dict(
        title="Toplam kelime",
        color="#555", showgrid=True,
        gridcolor="#111", zeroline=False,
        title_font=dict(size=11),
    ),
    legend=dict(
        orientation="h", y=1.08, x=0,
        font=dict(size=11, color="#888"),
        bgcolor="rgba(0,0,0,0)",
    ),
    font=dict(family="Inter"),
)
st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════
#  SEGMENT BREAKDOWN CARDS
# ═══════════════════════════════════════════════════════════
# Dinamik segment hesapla (hardcoded değil)
segs = [
    ("Sessiz", "0 konuşma",    df[df.konusma_sayisi==0],                              "#ff3860"),
    ("Düşük",  "1–9 konuşma",  df[(df.konusma_sayisi>=1)&(df.konusma_sayisi<=9)],     "#f97316"),
    ("Orta",   "10–99 konuşma",df[(df.konusma_sayisi>=10)&(df.konusma_sayisi<=99)],   "#fbbf24"),
    ("Aktif",  "100+ konuşma", df[df.konusma_sayisi>=100],                             "#34d399"),
]
cols = st.columns(4)
for col, (label, sub, grp, color) in zip(cols, segs):
    count = len(grp)
    words = int(grp.toplam_kelime.sum())
    pct   = f"%{count/len(df)*100:.1f}"
    word_pct = words / total_kelime * 100 if total_kelime else 0
    with col:
        st.markdown(f"""
        <div style="background:#0f0f1a;border:1px solid {color}33;border-left:3px solid {color};
                    border-radius:12px;padding:16px 18px;margin-top:4px;">
          <div style="font-size:.65rem;text-transform:uppercase;letter-spacing:2px;color:#555;">{sub}</div>
          <div style="font-size:1.8rem;font-weight:800;color:{color};line-height:1.1;">{count} vekil</div>
          <div style="font-size:.8rem;color:#888;margin-top:2px;">{pct} · {words:,} kelime ({word_pct:.0f}%)</div>
        </div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  EN SESSİZ VEKİLLER — Spotlight
# ═══════════════════════════════════════════════════════════
st.markdown("<br/>", unsafe_allow_html=True)
st.markdown("""
<div style="margin-bottom:12px;">
  <span style="font-size:1.15rem;font-weight:700;color:#e5e5e5;">Sessizlik Kadrosu</span>
  <span style="font-size:.8rem;color:#666;margin-left:12px;">342 birleşimde hiç konuşmayan vekiller · her biri yıllık ₺2.74M</span>
</div>
""", unsafe_allow_html=True)

hayalet = df[df["konusma_sayisi"] == 0].sort_values("parti")
# Show 16, group by party color
cols = st.columns(8)
for i, (_, row) in enumerate(hayalet.head(16).iterrows()):
    color = PARTI_RENK.get(row["parti"], "#666")
    with cols[i % 8]:
        st.markdown(f"""
        <div style="background:#0f0f1a;border:1px solid {color}44;border-top:2px solid {color};
                    border-radius:10px;padding:10px;text-align:center;margin-bottom:6px;">
          <div style="font-size:.65rem;font-weight:700;color:{color};letter-spacing:1px;">{row['parti'][:8]}</div>
          <div style="font-size:.72rem;font-weight:600;color:#ccc;margin:4px 0;line-height:1.3;">{row['vekil_adi']}</div>
          <div style="font-size:.6rem;color:#555;">{row['sehir']}</div>
        </div>""", unsafe_allow_html=True)

st.markdown(f"""
<div style="text-align:center;margin:8px 0 4px;font-size:.8rem;color:#555;">
  … ve <b style="color:#ff3860;">{len(hayalet) - 16} kişi daha</b>. Toplamda {len(hayalet)} sessiz vekil.
</div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  FOOTER
# ═══════════════════════════════════════════════════════════
st.markdown("<br/><hr/>", unsafe_allow_html=True)
st.caption("Veri: TBMM CDN Genel Kurul Tutanakları 28. Dönem · Milletvekili bilgileri: Wikipedia · STAT 401 Final Project")
