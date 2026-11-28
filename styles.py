"""Premium dark automotive AI theme, CSS glassmorphism, and SVG UI helpers."""

from __future__ import annotations

import html
import streamlit as st

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --bg-void: #030712;
    --bg-navy: #070d1f;
    --bg-card: rgba(12, 20, 42, 0.68);
    --bg-card-hover: rgba(16, 28, 58, 0.84);
    --accent-blue: #00A8FF;
    --accent-cyan: #00F0FF;
    --accent-purple: #7C3AED;
    --text-primary: #F0F6FF;
    --text-secondary: #94A3B8;
    --border-glass: rgba(0, 212, 255, 0.18);
    --border-glow: rgba(0, 240, 255, 0.45);
}

/* Global canvas with dark navy/black/blue gradient + subtle tech grid & glowing orbs */
.stApp {
    background:
        radial-gradient(circle at 12% 14%, rgba(0, 168, 255, 0.16) 0%, transparent 42%),
        radial-gradient(circle at 88% 18%, rgba(124, 58, 237, 0.15) 0%, transparent 40%),
        radial-gradient(circle at 50% 92%, rgba(0, 240, 255, 0.10) 0%, transparent 45%),
        linear-gradient(145deg, #02050d 0%, #071026 48%, #030712 100%) !important;
    color: var(--text-primary);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image:
        linear-gradient(rgba(0, 212, 255, 0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 212, 255, 0.04) 1px, transparent 1px);
    background-size: 46px 46px;
    mask-image: radial-gradient(ellipse at center, rgba(0, 0, 0, 0.85) 30%, transparent 85%);
}

/* Hide default Streamlit header/footer clutter while keeping sidebar toggle */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: rgba(4, 8, 20, 0.55) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(0, 212, 255, 0.08);
}

.main .block-container {
    position: relative;
    z-index: 1;
    padding-top: 1.8rem;
    padding-bottom: 3rem;
    max-width: 1360px;
}

/* Typography */
h1, h2, h3, h4 {
    font-family: 'Space Grotesk', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
    color: #F8FAFC !important;
}

/* Sidebar Styling */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(5, 10, 24, 0.96) 0%, rgba(8, 15, 36, 0.96) 100%) !important;
    border-right: 1px solid rgba(0, 212, 255, 0.16);
    box-shadow: 8px 0 30px rgba(0, 0, 0, 0.45);
}

section[data-testid="stSidebar"] .stRadio > div {
    gap: 0.4rem;
}

section[data-testid="stSidebar"] .stRadio label {
    background: rgba(15, 25, 52, 0.55);
    border: 1px solid rgba(0, 212, 255, 0.12);
    border-radius: 12px;
    padding: 0.62rem 0.9rem !important;
    margin-bottom: 0.15rem;
    transition: all 0.22s ease;
    cursor: pointer;
}

section[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(0, 168, 255, 0.16);
    border-color: rgba(0, 240, 255, 0.45);
    transform: translateX(3px);
}

section[data-testid="stSidebar"] .stRadio label[data-checked="true"],
section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg, rgba(0, 168, 255, 0.26) 0%, rgba(124, 58, 237, 0.22) 100%);
    border-color: #00F0FF;
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.18);
}

/* Buttons with Neon Gradient */
.stButton > button,
.stDownloadButton > button,
div[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #0077FF 0%, #00C6FF 55%, #7C3AED 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(0, 240, 255, 0.45) !important;
    border-radius: 11px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.25rem !important;
    letter-spacing: 0.01em;
    box-shadow: 0 4px 18px rgba(0, 168, 255, 0.25);
    transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1) !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 28px rgba(0, 240, 255, 0.42);
    border-color: #00F0FF !important;
}

.stButton > button[kind="secondary"] {
    background: rgba(15, 25, 52, 0.78) !important;
    border: 1px solid rgba(0, 212, 255, 0.32) !important;
    box-shadow: none !important;
}

/* Glassmorphism Containers & Inputs */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-card);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--border-glass) !important;
    border-radius: 16px !important;
    padding: 0.5rem;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
}

.stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div,
.stDateInput input, .stNumberInput input {
    background-color: rgba(10, 18, 38, 0.85) !important;
    border: 1px solid rgba(0, 212, 255, 0.22) !important;
    border-radius: 10px !important;
    color: #F0F6FF !important;
}

.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #00F0FF !important;
    box-shadow: 0 0 0 1px rgba(0, 240, 255, 0.35) !important;
}

div[data-testid="stFileUploader"] section {
    background: rgba(10, 18, 40, 0.72) !important;
    border: 1.5px dashed rgba(0, 212, 255, 0.42) !important;
    border-radius: 16px !important;
    transition: border-color 0.2s ease, background 0.2s ease;
}

div[data-testid="stFileUploader"] section:hover {
    border-color: #00F0FF !important;
    background: rgba(0, 168, 255, 0.08) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.6rem;
    background: rgba(10, 18, 38, 0.65);
    padding: 0.35rem;
    border-radius: 14px;
    border: 1px solid rgba(0, 212, 255, 0.14);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 10px;
    color: #94A3B8;
    font-weight: 600;
    padding: 0.5rem 1.1rem;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(0, 168, 255, 0.28), rgba(124, 58, 237, 0.25)) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(0, 240, 255, 0.4) !important;
}

/* Custom Glass Card Classes */
.av-glass-card {
    background: linear-gradient(155deg, rgba(13, 22, 46, 0.78) 0%, rgba(8, 14, 30, 0.74) 100%);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid rgba(0, 212, 255, 0.18);
    border-radius: 18px;
    padding: 1.35rem 1.45rem;
    box-shadow: 0 10px 35px rgba(0, 0, 0, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.06);
    transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
    height: 100%;
}

.av-glass-card:hover {
    transform: translateY(-4px);
    border-color: rgba(0, 240, 255, 0.48);
    box-shadow: 0 14px 40px rgba(0, 168, 255, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.10);
}

.av-kpi-card {
    background: linear-gradient(145deg, rgba(12, 22, 46, 0.85) 0%, rgba(8, 14, 32, 0.80) 100%);
    backdrop-filter: blur(18px);
    border: 1px solid rgba(0, 212, 255, 0.22);
    border-radius: 16px;
    padding: 1.15rem 1.25rem;
    position: relative;
    overflow: hidden;
    transition: transform 0.25s ease, border-color 0.25s ease;
}

.av-kpi-card::after {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, #00A8FF, #00F0FF, #7C3AED);
}

.av-kpi-card:hover {
    transform: translateY(-3px);
    border-color: rgba(0, 240, 255, 0.55);
}

.av-kpi-label {
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #94A3B8;
    font-weight: 600;
    margin-bottom: 0.35rem;
}

.av-kpi-value {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2.05rem;
    font-weight: 700;
    background: linear-gradient(90deg, #FFFFFF 20%, #00F0FF 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    line-height: 1.15;
}

.av-kpi-sub {
    font-size: 0.78rem;
    color: #64748B;
    margin-top: 0.35rem;
}

/* Plate Render Badge */
.av-plate-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.65rem;
    background: linear-gradient(180deg, #F8FAFC 0%, #E2E8F0 100%);
    color: #091024;
    border: 2.5px solid #0B1938;
    border-radius: 8px;
    padding: 0.4rem 1.05rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 800;
    font-size: 1.35rem;
    letter-spacing: 0.1em;
    box-shadow: 0 0 22px rgba(0, 240, 255, 0.28);
}

.av-plate-ind {
    background: #1D4ED8;
    color: #FFFFFF;
    font-size: 0.62rem;
    font-weight: 700;
    padding: 0.22rem 0.32rem;
    border-radius: 4px;
    letter-spacing: 0.05em;
}

/* Status Chips */
.av-chip {
    display: inline-block;
    padding: 0.22rem 0.68rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.04em;
}

.av-chip-cyan {
    background: rgba(0, 240, 255, 0.14);
    color: #00F0FF;
    border: 1px solid rgba(0, 240, 255, 0.35);
}

.av-chip-purple {
    background: rgba(124, 58, 237, 0.18);
    color: #C4B5FD;
    border: 1px solid rgba(124, 58, 237, 0.42);
}

.av-chip-green {
    background: rgba(16, 185, 129, 0.15);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.38);
}

.av-chip-amber {
    background: rgba(245, 158, 11, 0.15);
    color: #FBBF24;
    border: 1px solid rgba(245, 158, 11, 0.38);
}

/* Hero Banner */
.av-hero {
    position: relative;
    background:
        radial-gradient(circle at 80% 30%, rgba(0, 240, 255, 0.18) 0%, transparent 50%),
        radial-gradient(circle at 18% 80%, rgba(124, 58, 237, 0.20) 0%, transparent 45%),
        linear-gradient(135deg, rgba(10, 18, 40, 0.90) 0%, rgba(6, 11, 28, 0.92) 100%);
    border: 1px solid rgba(0, 240, 255, 0.28);
    border-radius: 24px;
    padding: 2.4rem 2.2rem;
    overflow: hidden;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.55), 0 0 40px rgba(0, 168, 255, 0.12);
    margin-bottom: 1.5rem;
}

.av-hero-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: clamp(2.1rem, 4vw, 3.25rem);
    font-weight: 700;
    line-height: 1.08;
    margin: 0.45rem 0 0.6rem 0;
    background: linear-gradient(95deg, #FFFFFF 0%, #7DD3FC 45%, #00F0FF 75%, #A78BFA 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.av-hero-tagline {
    font-size: 1.15rem;
    font-weight: 600;
    color: #00F0FF;
    letter-spacing: 0.02em;
    margin-bottom: 0.9rem;
}

.av-page-header {
    background: linear-gradient(90deg, rgba(0, 168, 255, 0.14) 0%, rgba(124, 58, 237, 0.10) 60%, transparent 100%);
    border-left: 4px solid #00F0FF;
    border-radius: 0 14px 14px 0;
    padding: 0.9rem 1.3rem;
    margin-bottom: 1.35rem;
}

.av-page-header h2 {
    margin: 0 !important;
    font-size: 1.55rem !important;
}

.av-page-header p {
    margin: 0.2rem 0 0 0;
    color: #94A3B8;
    font-size: 0.92rem;
}

@keyframes avPulseGlow {
    0%, 100% { opacity: 0.65; }
    50% { opacity: 1; }
}

.av-pulse {
    animation: avPulseGlow 2.8s ease-in-out infinite;
}

/* Styled DataFrames */
div[data-testid="stDataFrame"] {
    border: 1px solid rgba(0, 212, 255, 0.22);
    border-radius: 14px;
    overflow: hidden;
}
</style>
"""


def inject_theme() -> None:
    """Inject global dark automotive AI CSS into the active Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str, badge: str = "") -> None:
    """Render a consistent glowing section header on every page."""
    badge_html = (
        f'<span class="av-chip av-chip-cyan" style="margin-bottom:0.45rem;">{html.escape(badge)}</span><br/>'
        if badge
        else ""
    )
    st.markdown(
        f"""
        <div class="av-page-header">
            {badge_html}
            <h2>{html.escape(title)}</h2>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str = "", icon: str = "") -> None:
    """Render a glassmorphism KPI card with gradient top bar."""
    prefix = f"{html.escape(icon)} " if icon else ""
    st.markdown(
        f"""
        <div class="av-kpi-card">
            <div class="av-kpi-label">{prefix}{html.escape(label)}</div>
            <div class="av-kpi-value">{html.escape(str(value))}</div>
            <div class="av-kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_plate_pill(reg_number: str) -> str:
    """Return HTML for a stylized Indian HSRP license plate preview."""
    safe = html.escape(reg_number.strip().upper() or "—")
    return (
        f'<div class="av-plate-pill">'
        f'<span class="av-plate-ind">IND</span>'
        f'<span>{safe}</span>'
        f"</div>"
    )


def hero_hud_svg() -> str:
    """Inline SVG depicting an AI automotive vision HUD scanning an Indian plate."""
    return """
    <svg viewBox="0 0 520 320" width="100%" xmlns="http://www.w3.org/2000/svg"
         style="border-radius:18px; border:1px solid rgba(0,240,255,0.28);
                background: radial-gradient(circle at 55% 45%, rgba(0,168,255,0.18), rgba(4,9,24,0.95));">
      <defs>
        <linearGradient id="carGrad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#00A8FF" stop-opacity="0.9"/>
          <stop offset="50%" stop-color="#00F0FF" stop-opacity="1"/>
          <stop offset="100%" stop-color="#7C3AED" stop-opacity="0.9"/>
        </linearGradient>
        <linearGradient id="scanLine" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#00F0FF" stop-opacity="0"/>
          <stop offset="50%" stop-color="#00F0FF" stop-opacity="0.85"/>
          <stop offset="100%" stop-color="#00F0FF" stop-opacity="0"/>
        </linearGradient>
      </defs>

      <!-- Subtle Radar Rings -->
      <circle cx="260" cy="165" r="125" fill="none" stroke="rgba(0,240,255,0.10)" stroke-dasharray="6 6"/>
      <circle cx="260" cy="165" r="85" fill="none" stroke="rgba(124,58,237,0.15)" stroke-dasharray="3 5"/>

      <!-- Futuristic Vehicle Front/3-4 Silhouette -->
      <path d="M95 198 L125 142 Q145 112 195 108 L325 108 Q375 112 395 142 L425 198
               Q432 214 420 226 L100 226 Q88 214 95 198 Z"
            fill="rgba(10, 22, 52, 0.72)" stroke="url(#carGrad)" stroke-width="2.4"/>
      <!-- Windshield -->
      <path d="M148 140 L185 116 L335 116 L372 140 Z"
            fill="rgba(0, 168, 255, 0.14)" stroke="rgba(0,240,255,0.45)" stroke-width="1.5"/>
      <!-- Headlights -->
      <path d="M112 180 L158 176 L150 192 L106 192 Z" fill="#00F0FF" opacity="0.9"/>
      <path d="M408 180 L362 176 L370 192 L414 192 Z" fill="#00F0FF" opacity="0.9"/>
      <!-- Grille -->
      <rect x="195" y="168" width="130" height="24" rx="6" fill="rgba(4,9,22,0.9)" stroke="rgba(0,168,255,0.4)"/>

      <!-- Target Plate with Bounding Box -->
      <rect x="200" y="198" width="120" height="26" rx="4" fill="#F1F5F9" stroke="#0B1938" stroke-width="1.5"/>
      <rect x="202" y="200" width="12" height="22" rx="2" fill="#1D4ED8"/>
      <text x="266" y="216" text-anchor="middle" font-family="monospace" font-size="12.5" font-weight="800" fill="#091024">AP 05 AB 1234</text>

      <!-- YOLO Detection Brackets -->
      <path d="M188 205 L188 190 L205 190" fill="none" stroke="#00F0FF" stroke-width="3"/>
      <path d="M332 205 L332 190 L315 190" fill="none" stroke="#00F0FF" stroke-width="3"/>
      <path d="M188 218 L188 232 L205 232" fill="none" stroke="#00F0FF" stroke-width="3"/>
      <path d="M332 218 L332 232 L315 232" fill="none" stroke="#00F0FF" stroke-width="3"/>

      <!-- Laser Scan Line -->
      <rect x="130" y="210" width="260" height="2" fill="url(#scanLine)"/>

      <!-- HUD Telemetry Labels -->
      <rect x="18" y="16" width="168" height="44" rx="8" fill="rgba(8,15,36,0.85)" stroke="rgba(0,240,255,0.35)"/>
      <text x="30" y="34" font-family="sans-serif" font-size="9.5" fill="#94A3B8" font-weight="600">YOLO DETECTOR</text>
      <text x="30" y="50" font-family="monospace" font-size="11.5" fill="#00F0FF" font-weight="700">STATUS: ACTIVE</text>

      <rect x="334" y="16" width="168" height="44" rx="8" fill="rgba(8,15,36,0.85)" stroke="rgba(124,58,237,0.45)"/>
      <text x="346" y="34" font-family="sans-serif" font-size="9.5" fill="#94A3B8" font-weight="600">EASYOCR + RTO</text>
      <text x="346" y="50" font-family="monospace" font-size="11.5" fill="#C4B5FD" font-weight="700">INDIA | 36 STATES/UT</text>

      <text x="260" y="290" text-anchor="middle" font-family="monospace" font-size="11" fill="#7DD3FC">
        [ SINGLE-LINE &amp; DOUBLE-LINE PLATE VISION ENGINE ]
      </text>
    </svg>
    """
