"""
Sayfa 5 — NLP Analizi (TF-IDF & Kelime Çeşitliliği)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from config import load_nlp, apply_style, render_nav, PARTI_RENK

st.set_page_config(page_title="Meclis Hayaletleri · NLP", page_icon="🔤", layout="wide")
apply_style()
render_nav()

nlp = load_nlp()

if not nlp:
    st.error("NLP bulguları (`nlp_bulgular.json`) bulunamadı.")
    st.stop()

meta      = nlp.get("meta", {})
tfidf     = nlp.get("parti_tfidf", {})
hva       = nlp.get("hayalet_vs_aktif", {})
cesit     = nlp.get("kelime_cesitliligi", {})

ttr_sessiz = cesit.get("ort_ttr_hayalet_grup", 0)
ttr_aktif  = cesit.get("ort_ttr_aktif_grup", 0)

# ── BAŞLIK ──────────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="padding:8px 0 28px 0;">
  <div style="font-size:.7rem;text-transform:uppercase;letter-spacing:4px;color:#555;margin-bottom:8px;">
    TBMM 28. DÖNEM · {meta.get('toplam_konusma_analiz_edilen', 0):,} KONUŞMA ANALİZ EDİLDİ
  </div>
  <h1 style="font-size:2.6rem;font-weight:900;margin:0;color:#fff;">
    Kelimelerin <span style="color:#a78bfa;">Parmak İzi</span>
  </h1>
  <p style="font-size:1rem;color:#888;margin:10px 0 0 0;max-width:720px;">
    TF-IDF her partinin ayırt edici gündem terimlerini, Type-Token Ratio ise konuşmaların
    kelime çeşitliliğini ölçer. Sonuç: <b style="color:#aaa;">seyrek konuşan vekiller daha zengin
    bir dil</b> kullanırken, çok konuşanlar tekrarlı tartışma kalıplarına yöneliyor.
  </p>
</div>
""", unsafe_allow_html=True)

# ── 3 KPI ────────────────────────────────────────────────────────────────────
c1, c2, c3 = st.columns(3)
kpi_style = "background:#0f0f1a;border:1px solid #1a1a2e;border-radius:16px;padding:22px 24px;"

with c1:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Analiz Edilen Konuşma</div>
      <div class="story-number" style="font-size:2.8rem;color:#a78bfa;">{meta.get('toplam_konusma_analiz_edilen', 0)/1000:.1f}K</div>
      <div class="story-sub">Temizlenmiş, 5+ sözcüklü kayıt</div></div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Sessiz Grup TTR</div>
      <div class="story-number" style="font-size:2.8rem;color:#34d399;">{ttr_sessiz:.3f}</div>
      <div class="story-sub">1–10 konuşma · daha çeşitli dil</div></div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div style="{kpi_style}">
      <div class="story-label">Aktif Grup TTR</div>
      <div class="story-number" style="font-size:2.8rem;color:#fbbf24;">{ttr_aktif:.3f}</div>
      <div class="story-sub">50+ konuşma · daha tekrarlı dil</div></div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── PARTİ BAZLI TF-IDF ──────────────────────────────────────────────────────
st.markdown("#### Parti Bazlı Ayırt Edici Terimler (TF-IDF)")
st.caption("Her partinin sık kullandığı ama diğer partilerde nadir geçen terimler — gündem önceliklerinin göstergesi.")

partiler = list(tfidf.keys())
secili = st.selectbox("Parti seç", partiler, index=0)

terms = tfidf.get(secili, [])
if terms:
    kelimeler = [t["kelime"] for t in terms][::-1]
    skorlar   = [t["skor"]   for t in terms][::-1]
    renk = PARTI_RENK.get(secili, "#a78bfa")

    fig = go.Figure(go.Bar(
        x=skorlar, y=kelimeler, orientation="h",
        marker_color=renk,
        hovertemplate="<b>%{y}</b><br>TF-IDF: %{x:.4f}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor="#08080f", plot_bgcolor="#08080f",
        font=dict(color="#aaa", size=12),
        margin=dict(l=0, r=10, t=10, b=10),
        xaxis=dict(gridcolor="#1a1a2e", title="TF-IDF skoru"),
        yaxis=dict(gridcolor="#1a1a2e"),
        height=440,
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ── SESSİZ vs AKTİF SÖYLEM ──────────────────────────────────────────────────
st.markdown("#### Sessiz vs. Aktif Vekil Söylemi")
st.caption(
    f"Sessiz grup: {hva.get('hayalet_vekil_sayisi', 0)} vekil (1–10 konuşma) · "
    f"Aktif grup: {hva.get('aktif_vekil_sayisi', 0)} vekil (50+ konuşma)"
)

col_l, col_r = st.columns(2, gap="large")

def term_bar(terms, color, n=12):
    sub = terms[:n][::-1]
    return go.Figure(go.Bar(
        x=[t["skor"] for t in sub], y=[t["kelime"] for t in sub],
        orientation="h", marker_color=color,
        hovertemplate="<b>%{y}</b><br>%{x:.4f}<extra></extra>",
    )).update_layout(
        paper_bgcolor="#08080f", plot_bgcolor="#08080f",
        font=dict(color="#aaa", size=11),
        margin=dict(l=0, r=10, t=10, b=10),
        xaxis=dict(gridcolor="#1a1a2e", showticklabels=False),
        yaxis=dict(gridcolor="#1a1a2e"),
        height=380,
    )

with col_l:
    st.markdown(f"**🤫 Sessiz vekiller** · ort. TTR `{ttr_sessiz:.3f}`")
    st.plotly_chart(term_bar(hva.get("hayalet_top_kelimeler", []), "#34d399"), use_container_width=True)
with col_r:
    st.markdown(f"**🔊 Aktif vekiller** · ort. TTR `{ttr_aktif:.3f}`")
    st.plotly_chart(term_bar(hva.get("aktif_top_kelimeler", []), "#fbbf24"), use_container_width=True)

st.markdown(f"""
<div style="margin-top:4px;padding:10px 16px;background:#0f0f1a;border:1px solid #1a1a2e;
            border-left:3px solid #a78bfa;border-radius:8px;font-size:.85rem;color:#999;">
<b style="color:#a78bfa;">Bulgu:</b> Sessiz vekiller söz aldıklarında daha resmi/törensel bir dil
(<i>selamlıyorum, saygıyla, kanun</i>) ve daha yüksek kelime çeşitliliği (TTR {ttr_sessiz:.3f})
kullanıyor. Aktif vekiller ise tartışmaya dayalı tekrarlı kalıplara (<i>niye, sıralarından, burada</i>)
ve daha düşük çeşitliliğe (TTR {ttr_aktif:.3f}) yöneliyor.
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ── KELİME ÇEŞİTLİLİĞİ SIRALAMASI ───────────────────────────────────────────
st.markdown("#### Kelime Çeşitliliği (TTR) Sıralaması")
st.caption("Min. 100 temizlenmiş sözcük içeren vekiller. Yüksek TTR = zengin söz dağarcığı, düşük = tekrarlı.")

col_a, col_b = st.columns(2, gap="large")

def ttr_table(rows, title):
    if not rows:
        return
    t = pd.DataFrame(rows)[["vekil_adi", "parti", "ttr", "konusma_sayisi"]].copy()
    t["ttr"] = t["ttr"].round(3)
    t["konusma_sayisi"] = t["konusma_sayisi"].astype(int)
    st.markdown(title)
    st.dataframe(
        t.rename(columns={"vekil_adi": "Vekil", "parti": "Parti",
                          "ttr": "TTR", "konusma_sayisi": "Konuşma"}),
        use_container_width=True, hide_index=True,
    )

with col_a:
    ttr_table(cesit.get("en_zengin_dil_10", []), "**En zengin dil (yüksek TTR)**")
with col_b:
    ttr_table(cesit.get("en_tekrarci_dil_10", []), "**En tekrarcı dil (düşük TTR)**")

st.markdown(f"""
<div style="margin-top:16px;padding:10px 16px;background:#0f0f1a;border:1px solid #1a1a2e;
            border-left:3px solid #f59e0b;border-radius:8px;font-size:.8rem;color:#888;">
<b style="color:#f59e0b;">Metodoloji notu:</b> {meta.get('yontem', 'TF-IDF + Type-Token Ratio')}.
TTR seyrek gözlemde yukarı sapma gösterir; en yüksek TTR'a sahip vekillerin çoğu düşük konuşma
sayısına sahiptir. Bu nedenle TTR sıralaması mutlak bir dil kalitesi ölçütü değil, keşifsel bir
göstergedir.
</div>
""", unsafe_allow_html=True)
