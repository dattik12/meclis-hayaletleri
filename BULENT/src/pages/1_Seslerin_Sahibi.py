"""
👻 Sayfa 2: Seslerin Sahibi — Parti Analizi + Zaman
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import load_data, apply_style, render_nav, PARTI_RENK

st.set_page_config(page_title="Seslerin Sahibi", page_icon="🎙️", layout="wide")
apply_style()
render_nav()

df, bulgular, speeches = load_data()

# ── HEADER ──
st.markdown("""
<div style="padding:8px 0 28px 0;">
  <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:4px;color:#555;margin-bottom:8px;">
    PARTİ ANALİZİ
  </div>
  <h1 style="font-size:2.4rem;font-weight:900;margin:0;letter-spacing:-1px;color:#fff;">
    Seslerin <span style="color:#a78bfa;">Sahibi</span>
  </h1>
  <p style="font-size:1rem;color:#888;margin:8px 0 0 0;max-width:680px;">
    Koltuk sayısı ile genel kuruldaki söz payı arasında ne kadar büyük bir uçurum var?
  </p>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  KOLTUK vs SES — Ana Grafik
# ═══════════════════════════════════════════════════════════
total_kelime = df["toplam_kelime"].sum()
total_vekil = len(df)

parti_stats = df.groupby("parti").agg(
    n=("vekil_adi", "count"),
    kelime=("toplam_kelime", "sum"),
    sifir=("konusma_sayisi", lambda x: (x == 0).sum()),
    ort_hs=("hayalet_skoru", "mean"),
).reset_index()
parti_stats["seat_pct"] = parti_stats["n"] / total_vekil * 100
parti_stats["word_pct"] = parti_stats["kelime"] / total_kelime * 100
parti_stats["delta"] = parti_stats["word_pct"] - parti_stats["seat_pct"]
parti_stats = parti_stats.sort_values("word_pct", ascending=False)

st.markdown("""
<div style="margin-bottom:10px;">
  <span style="font-size:1.1rem;font-weight:700;color:#e5e5e5;">Koltuk Payı vs Söz Payı</span>
  <span style="font-size:.8rem;color:#666;margin-left:12px;">Her parti için meclisteki koltuk oranı ve genel kurulda sarf edilen kelime oranı</span>
</div>
""", unsafe_allow_html=True)

partiler = parti_stats["parti"].tolist()
seat_vals = parti_stats["seat_pct"].tolist()
word_vals = parti_stats["word_pct"].tolist()
colors = [PARTI_RENK.get(p, "#888") for p in partiler]

def hex_rgba(hex_color, alpha=0.33):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

fig = go.Figure()
fig.add_trace(go.Bar(
    name="Koltuk Payı (%)",
    x=partiler,
    y=seat_vals,
    marker_color=[hex_rgba(c) for c in colors],
    marker_line_color=colors,
    marker_line_width=1.5,
    text=[f"%{v:.0f}" for v in seat_vals],
    textposition="outside",
    textfont=dict(size=11, color="#888"),
))
fig.add_trace(go.Bar(
    name="Söz Payı (%)",
    x=partiler,
    y=word_vals,
    marker_color=colors,
    text=[f"%{v:.0f}" for v in word_vals],
    textposition="outside",
    textfont=dict(size=13, color="#fff", family="Inter"),
    textfont_weight=700,
))

fig.update_layout(
    barmode="group",
    height=380,
    plot_bgcolor="#08080f",
    paper_bgcolor="#08080f",
    margin=dict(l=0, r=0, t=10, b=10),
    xaxis=dict(color="#666", showgrid=False, tickfont=dict(size=12, color="#bbb")),
    yaxis=dict(
        color="#555", showgrid=True, gridcolor="#111",
        title="Yüzde (%)", title_font=dict(size=11),
    ),
    legend=dict(
        orientation="h", y=1.08, x=0,
        font=dict(size=11, color="#888"),
        bgcolor="rgba(0,0,0,0)",
    ),
    font=dict(family="Inter"),
)
st.plotly_chart(fig, use_container_width=True)

# ── DELTA CALLOUT CARDS ──
cols = st.columns(len(partiler))
for col, (_, row) in zip(cols, parti_stats.iterrows()):
    delta = row["delta"]
    color = PARTI_RENK.get(row["parti"], "#888")
    sign = "+" if delta > 0 else ""
    arrow = "▲" if delta > 1 else ("▼" if delta < -1 else "≈")
    bg_color = "#0f2d1f" if delta > 2 else ("#2d0a14" if delta < -2 else "#0f0f1a")
    text_color = "#34d399" if delta > 2 else ("#ff3860" if delta < -2 else "#888")
    with col:
        st.markdown(f"""
        <div style="background:{bg_color};border:1px solid {color}33;border-top:2px solid {color};
                    border-radius:10px;padding:12px;text-align:center;">
          <div style="font-size:.65rem;font-weight:700;color:{color};letter-spacing:1px;margin-bottom:4px;">{row['parti']}</div>
          <div style="font-size:1.4rem;font-weight:800;color:{text_color};">{arrow}{sign}{delta:.0f}pp</div>
          <div style="font-size:.6rem;color:#666;margin-top:2px;">Koltuk {row['seat_pct']:.0f}% → Söz {row['word_pct']:.0f}%</div>
        </div>""", unsafe_allow_html=True)

# Insight kutusunu veriden dinamik üret
chp_row  = parti_stats[parti_stats["parti"] == "CHP"].iloc[0]  if "CHP"  in parti_stats["parti"].values else None
akp_row  = parti_stats[parti_stats["parti"] == "AK Parti"].iloc[0] if "AK Parti" in parti_stats["parti"].values else None
iyip_row = parti_stats[parti_stats["parti"] == "İYİ Parti"].iloc[0] if "İYİ Parti" in parti_stats["parti"].values else None

insight_parts = []
if chp_row is not None:
    chp_ratio = chp_row["word_pct"] / chp_row["seat_pct"] if chp_row["seat_pct"] > 0 else 0
    insight_parts.append(
        f"<b style='color:#EF4444;'>CHP</b>, koltuk payının (<b>%{chp_row['seat_pct']:.0f}</b>) "
        f"<b>{chp_ratio:.1f}×</b> fazla söz alıyor (%{chp_row['word_pct']:.0f})."
    )
if iyip_row is not None:
    iyip_ratio = iyip_row["word_pct"] / iyip_row["seat_pct"] if iyip_row["seat_pct"] > 0 else 0
    insight_parts.append(
        f"<b style='color:#3B82F6;'>İYİ Parti</b> koltuk payının "
        f"({iyip_ratio:.1f}×) üzerinde kelime üretiyor "
        f"(%{iyip_row['seat_pct']:.0f} koltuk → %{iyip_row['word_pct']:.0f} söz)."
    )
if akp_row is not None:
    insight_parts.append(
        f"Buna karşın <b style='color:#F59E0B;'>AK Parti</b>, %{akp_row['seat_pct']:.0f} koltukla "
        f"yalnızca %{akp_row['word_pct']:.0f} kelime üretiyor — "
        f"iktidar partisi backbencher sessizliğini açıkça ortaya koyuyor."
    )

insight_text = " ".join(insight_parts)
st.markdown(f"""
<div style="margin:16px 0 8px;background:#0f0f1a;border:1px solid #1a1a2e;border-radius:12px;padding:16px 20px;">
  <span style="color:#a78bfa;font-weight:700;">Insight:</span>
  <span style="color:#999;font-size:.9rem;"> {insight_text}</span>
</div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  ZAMAN ÇİZELGESİ — Meclisin Ritmi
# ═══════════════════════════════════════════════════════════
st.markdown("<br/>", unsafe_allow_html=True)
st.markdown("""
<div style="margin-bottom:10px;">
  <span style="font-size:1.1rem;font-weight:700;color:#e5e5e5;">Meclisin Ritmi</span>
  <span style="font-size:.8rem;color:#666;margin-left:12px;">Aylık kelime üretimi — hangi dönemler daha hareketli?</span>
</div>
""", unsafe_allow_html=True)

sp = speeches.copy()
sp["ay"] = sp["tarih"].dt.to_period("M")
monthly = sp.dropna(subset=["tarih"]).groupby(["parti", "ay"]).agg(
    kelime=("kelime_sayisi", "sum")
).reset_index()
monthly["ay_str"] = monthly["ay"].astype(str)

# Only main parties
ana_partiler = ["CHP", "AK Parti", "DEM Parti", "İYİ Parti", "MHP"]
monthly_main = monthly[monthly["parti"].isin(ana_partiler)]

pivot = monthly_main.pivot(index="ay_str", columns="parti", values="kelime").fillna(0).reset_index()

fig2 = go.Figure()
for p in ana_partiler:
    if p not in pivot.columns:
        continue
    fig2.add_trace(go.Scatter(
        x=pivot["ay_str"],
        y=pivot[p],
        name=p,
        mode="lines",
        line=dict(color=PARTI_RENK.get(p, "#888"), width=2),
        fill="tozeroy",
        fillcolor=hex_rgba(PARTI_RENK.get(p, "#888"), 0.08),
        hovertemplate=f"<b>{p}</b><br>%{{x}}: %{{y:,.0f}} kelime<extra></extra>",
    ))

# Mark December peaks
dec_months = [m for m in pivot["ay_str"] if m.endswith("-12")]
for dm in dec_months:
    fig2.add_vline(x=dm, line_dash="dot", line_color="#fbbf24", line_width=1, opacity=0.5)

fig2.add_annotation(
    x=dec_months[-1] if dec_months else "2025-12",
    y=pivot[ana_partiler].max().max() * 0.9,
    text="Bütçe<br>sezonu",
    showarrow=True, arrowhead=2, arrowcolor="#fbbf24",
    font=dict(size=10, color="#fbbf24"),
    ax=40, ay=-20,
)

fig2.update_layout(
    height=360,
    plot_bgcolor="#08080f",
    paper_bgcolor="#08080f",
    margin=dict(l=0, r=0, t=10, b=10),
    xaxis=dict(color="#555", showgrid=False, tickangle=-45, tickfont=dict(size=10)),
    yaxis=dict(color="#555", showgrid=True, gridcolor="#111", title="Kelime", title_font=dict(size=11)),
    legend=dict(
        orientation="h", y=1.08, x=0,
        font=dict(size=11, color="#888"),
        bgcolor="rgba(0,0,0,0)",
    ),
    font=dict(family="Inter"),
    hovermode="x unified",
)
st.plotly_chart(fig2, use_container_width=True)

# Dinamik zirve ayı ve en yoğun ay
sp["ay_str"] = sp["ay"].astype(str)
monthly_all = sp.dropna(subset=["tarih"]).groupby("ay_str")["kelime_sayisi"].sum()
if len(monthly_all) > 0:
    peak_ay    = monthly_all.idxmax()
    peak_kelime = int(monthly_all.max())
    aug_months  = [m for m in monthly_all.index if "-08" in m]
    aug_note    = "Ağustos neredeyse sessiz: tatil dönemi." if aug_months else ""
    peak_note   = f"{peak_ay}: <b style='color:#fff;'>{peak_kelime:,} kelime</b> — tüm dönemin rekoru."
else:
    peak_note = ""
    aug_note  = ""

st.markdown(f"""
<div style="background:#0f0f1a;border:1px solid #1a1a2e;border-radius:12px;padding:14px 20px;font-size:.85rem;color:#888;">
  <b style="color:#fbbf24;">Aralık zirvesi:</b> Her yıl Aralık ayı, meclisin en yoğun dönemi — bütçe görüşmeleri.
  {aug_note} {peak_note}
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  EN AKTİF VEKİLLER — Top 15
# ═══════════════════════════════════════════════════════════
st.markdown("<br/>", unsafe_allow_html=True)
st.markdown("""
<div style="margin-bottom:10px;">
  <span style="font-size:1.1rem;font-weight:700;color:#e5e5e5;">Meclisin Sesi Olan 15 Vekil</span>
  <span style="font-size:.8rem;color:#666;margin-left:12px;">Toplam kelime bazında sıralama</span>
</div>
""", unsafe_allow_html=True)

top15 = df.nlargest(15, "toplam_kelime")[["vekil_adi", "parti", "sehir", "konusma_sayisi", "toplam_kelime"]].copy()
top15["renk"] = top15["parti"].map(PARTI_RENK).fillna("#888")

fig3 = go.Figure(go.Bar(
    x=top15["toplam_kelime"],
    y=top15["vekil_adi"],
    orientation="h",
    marker_color=top15["renk"].tolist(),
    text=top15["toplam_kelime"].apply(lambda x: f"{x:,}"),
    textposition="outside",
    textfont=dict(size=11, color="#999"),
    hovertemplate=(
        "<b>%{y}</b><br>"
        "%{customdata[0]} · %{customdata[1]}<br>"
        "%{x:,} kelime · %{customdata[2]} konuşma<extra></extra>"
    ),
    customdata=top15[["parti", "sehir", "konusma_sayisi"]].values,
))

fig3.update_layout(
    height=420,
    plot_bgcolor="#08080f",
    paper_bgcolor="#08080f",
    margin=dict(l=0, r=80, t=10, b=10),
    xaxis=dict(color="#555", showgrid=True, gridcolor="#111", title="Toplam kelime"),
    yaxis=dict(color="#ccc", autorange="reversed", tickfont=dict(size=11)),
    font=dict(family="Inter"),
)
st.plotly_chart(fig3, use_container_width=True)

# ═══════════════════════════════════════════════════════════
#  PARTİ DETAY TABLOSU
# ═══════════════════════════════════════════════════════════
st.markdown("<br/>", unsafe_allow_html=True)
st.markdown('<span style="font-size:1rem;font-weight:700;color:#e5e5e5;">Parti Özet Tablosu</span>', unsafe_allow_html=True)

display = parti_stats[["parti", "n", "sifir", "word_pct", "seat_pct", "delta", "ort_hs"]].copy()
display.columns = ["Parti", "Vekil", "Sessiz", "Söz Payı %", "Koltuk Payı %", "Fark (pp)", "Ort. Hayalet Skoru"]
display = display.sort_values("Söz Payı %", ascending=False)

st.dataframe(
    display,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Söz Payı %":  st.column_config.NumberColumn(format="%.1f%%"),
        "Koltuk Payı %": st.column_config.NumberColumn(format="%.1f%%"),
        "Fark (pp)":   st.column_config.NumberColumn(format="%+.1f"),
        "Ort. Hayalet Skoru": st.column_config.NumberColumn(format="%.1f"),
    }
)

st.markdown("<br/><hr/>", unsafe_allow_html=True)
st.caption("Veri: TBMM CDN Genel Kurul Tutanakları 28. Dönem · STAT 401 Final Project")
