"""Tampilan StudyBuddy (sesuai rancangan UI di proposal bagian 3): sidebar navy, kartu gradasi ungu, tombol gradasi."""
import streamlit as st

CSS = """
.stApp { background: #F5F5FA; }

/* Sidebar */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1E1B4B 0%, #312E81 100%); }
[data-testid="stSidebar"] * { color: #FFFFFF; }
.brand { font-size: 1.45rem; font-weight: 800; letter-spacing: .2px; }
.brand-sub { font-size: .75rem; opacity: .8; margin: 2px 0 14px 0; }

/* Kartu judul halaman */
.hero { background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #A855F7 100%); border-radius: 18px;
        padding: 26px 30px; box-shadow: 0 10px 25px rgba(79, 70, 229, .25); margin-bottom: 18px; }
.hero h1 { color: #FFFFFF; font-size: 1.9rem; margin: 0 0 4px 0; padding: 0; }
.hero p { color: rgba(255, 255, 255, .88); margin: 0; font-size: .95rem; }

/* Kartu angka di dashboard: tiap kartu punya warna aksen sendiri */
.metric-card { --accent: #6366F1; --tint: #EEF2FF; background: #FFFFFF; border-radius: 16px; padding: 16px 18px 14px 18px;
               border: 1px solid #EEF0F6; border-top: 5px solid var(--accent); box-shadow: 0 6px 18px rgba(30, 27, 75, .08); }
.metric-card.c-indigo { --accent: #6366F1; --tint: #EEF2FF; }
.metric-card.c-green  { --accent: #22C55E; --tint: #DCFCE7; }
.metric-card.c-amber  { --accent: #F59E0B; --tint: #FEF3C7; }
.metric-card.c-red    { --accent: #EF4444; --tint: #FEE2E2; }
.metric-top { display: flex; align-items: center; gap: 10px; }
.metric-icon { background: var(--tint); border-radius: 10px; width: 34px; height: 34px; display: inline-flex;
               align-items: center; justify-content: center; font-size: 1.05rem; }
.metric-label { color: #475569; font-size: .88rem; font-weight: 700; }
.metric-value { color: var(--accent); font-size: 2.2rem; font-weight: 800; line-height: 1.3; margin-top: 4px; }
.metric-note { color: #94A3B8; font-size: .75rem; }
.section-title { color: #1E1B4B; font-size: 1.15rem; font-weight: 700; margin: 18px 0 8px 0;
                 border-left: 5px solid #7C3AED; padding-left: 10px; }

/* Tombol dan formulir */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    background: linear-gradient(90deg, #4F46E5, #7C3AED); color: #FFFFFF; border: 0; border-radius: 10px; font-weight: 600; }
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
    filter: brightness(1.08); color: #FFFFFF; border: 0; }
.stButton > button:disabled { background: #CBD5E1; color: #FFFFFF; }
[data-testid="stForm"] { background: #FFFFFF; border-radius: 16px; border: 1px solid #EEF0F6;
                         box-shadow: 0 4px 14px rgba(30, 27, 75, .06); }
"""


def inject_styles():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)