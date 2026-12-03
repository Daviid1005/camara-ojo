import json
import math
import os
import tempfile
import time
import unicodedata
import zlib
from datetime import datetime, timedelta
from html import escape as esc

import cv2
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# =========================================================
# CONFIGURACIÓN
# =========================================================
st.set_page_config(page_title="Ojo de Tulcán · C3", page_icon="👁️", layout="wide", initial_sidebar_state="expanded")

# Hoja de estilos (rediseño + modos de accesibilidad). Se pasa como <style> igual que en el original.
CSS = "<style>" + r"""
/* ===== OJO DE TULCAN · estilos ===== */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
:root{
  --bg0:#07090d; --bg1:#0b0f16; --bg2:#14202e; --panel:#101a26; --panel2:#0b121b; --line:#243246;
  --txt:#e8f1ff; --txt2:#b8c9de; --mut:#9db0c8; --acc:#4dc3ff; --focus:#ffd60a;
  --ok:#1de9a6; --warn:#ffd60a; --alta:#ff9f1c; --crit:#ff5252;
  --r:14px; --sombra:0 6px 24px rgba(0,0,0,.35); --t:.22s;
}
html, body, [class*="css"]{ font-family:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif; }
.stApp{ background:radial-gradient(1200px 600px at 10% -10%, var(--bg2) 0%, var(--bg1) 55%, var(--bg0) 100%); color:var(--txt); }
#MainMenu, footer{ visibility:hidden; }
section[data-testid="stSidebar"]{ background:#0c121b; border-right:1px solid #1c2736; }
.block-container{ padding-top:1.4rem; max-width:1500px; }
/* ----- texto ----- */
.stApp p, .stApp li, .stApp label, .stApp span, .stApp h1,.stApp h2,.stApp h3,.stApp h4{ color:inherit; }
.stApp [data-testid="stCaptionContainer"], .stApp small{ color:var(--mut)!important; }
/* ----- cabecera ----- */
.hero{ display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; margin-bottom:8px; }
.hero h1{ font-size:1.9rem; font-weight:800; margin:0; color:var(--txt); letter-spacing:.3px; }
.hero small{ color:var(--mut); display:block; margin-top:4px; }
.pill{ display:inline-flex; align-items:center; gap:8px; padding:7px 14px; border-radius:999px; background:#0d2a22; border:1px solid #14523f; color:#4dffc4; font-size:.85rem; font-weight:700; }
.pill .dot{ width:10px; height:10px; border-radius:50%; background:#2dffb3; box-shadow:0 0 10px #2dffb3; animation:pulse 1.6s infinite; }
@keyframes pulse{ 0%{opacity:1;transform:scale(1)} 50%{opacity:.35;transform:scale(1.5)} 100%{opacity:1;transform:scale(1)} }
@keyframes entra{ from{opacity:0;transform:translateY(6px)} to{opacity:1;transform:none} }
.brand{ display:flex; align-items:center; gap:10px; font-weight:800; font-size:1.25rem; }
.brand .ojo{ display:inline-grid; place-items:center; width:38px; height:38px; border-radius:12px; background:linear-gradient(135deg,#0f3b5c,#0a1f33); border:1px solid #2a6a9a; box-shadow:0 0 14px rgba(77,195,255,.25); }
.crumb{ color:var(--mut); font-size:.85rem; margin:0 0 6px 0; }
.crumb b{ color:var(--acc); }
/* ----- tarjetas métricas ----- */
div[data-testid="stMetric"]{ background:linear-gradient(145deg,#121b27,#0d141d); border:1px solid #2a3b50; padding:14px 18px; border-radius:var(--r); box-shadow:var(--sombra); transition:transform var(--t), border-color var(--t), box-shadow var(--t); }
div[data-testid="stMetric"]:hover{ transform:translateY(-2px); border-color:var(--acc); }
div[data-testid="stMetricLabel"] p{ color:#a9bdd6!important; font-weight:600; }
div[data-testid="stMetricValue"]{ color:var(--txt); }
/* ----- tarjetas de alerta / estado (icono + texto + forma, nunca solo color) ----- */
.card{ border-radius:12px; padding:12px 16px; margin:10px 0 6px 0; border:1px solid #2a2f3a; transition:transform var(--t), box-shadow var(--t); animation:entra .35s ease both; }
.card:hover{ transform:translateY(-2px); box-shadow:0 10px 26px rgba(0,0,0,.45); }
.card .tag{ display:inline-flex; align-items:center; gap:6px; font-weight:800; font-size:.78rem; letter-spacing:.6px; padding:2px 9px; border-radius:6px; background:rgba(0,0,0,.35); border:1px solid currentColor; margin-bottom:6px; }
.card .t{ font-weight:800; font-size:1.02rem; color:#fff; }
.card .d{ font-size:.86rem; opacity:.92; margin-top:2px; }
.card .m{ font-size:.78rem; opacity:.8; margin-top:6px; }
.sev-critica{ background:linear-gradient(135deg,#34100f,#190808); border-left:8px solid #ff5252; box-shadow:0 0 22px rgba(255,82,82,.18); color:#ffd9d9; }
.sev-alta{ background:linear-gradient(135deg,#33230c,#1a1206); border-left:8px dashed #ff9f1c; box-shadow:0 0 18px rgba(255,159,28,.14); color:#ffe9c9; }
.sev-media{ background:linear-gradient(135deg,#2e2c0b,#171606); border-left:8px dotted #ffd60a; color:#fff6c2; }
.sev-ok{ background:linear-gradient(135deg,#0c2119,#07130e); border-left:8px double #1de9a6; color:#d3fff2; }
.badge{ display:inline-block; padding:2px 9px; border-radius:999px; font-size:.72rem; font-weight:700; margin-left:8px; border:1px solid currentColor; }
.b-nuevo{ background:#4a1414; color:#ffb3b3; } .b-desp{ background:#10304a; color:#a9d8ff; } .b-res{ background:#0f3a2a; color:#8dffd2; }
hr{ border-color:#1d2633; }
/* ----- semáforos ----- */
.sem{ border-radius:12px; padding:10px 14px; margin:8px 0; border:1px solid var(--line); background:linear-gradient(145deg,var(--panel),var(--panel2)); }
.sem .h{ font-weight:800; color:#dbe9ff; font-size:.92rem; display:flex; justify-content:space-between; gap:10px; flex-wrap:wrap; }
.sem .r{ font-size:.84rem; color:var(--txt2); font-family:'Courier New',monospace; }
.lamp{ display:inline-flex; align-items:center; justify-content:center; min-width:22px; height:22px; margin-right:6px; vertical-align:middle; font-weight:900; font-size:.8rem; color:#000; }
.l-verde{ background:#1de9a6; border-radius:50%; box-shadow:0 0 8px #1de9a6; }                                 /* círculo */
.l-ambar{ background:#ffd60a; border-radius:4px; transform:rotate(45deg) scale(.85); box-shadow:0 0 8px #ffd60a; } /* rombo */
.l-ambar > i{ transform:rotate(-45deg); font-style:normal; }
.l-rojo{ background:#ff5252; border-radius:2px; box-shadow:0 0 8px #ff5252; }                                  /* cuadrado */
.bar{ height:10px; border-radius:6px; background:#18222f; overflow:hidden; margin:3px 0 8px 0; }
.bar > div{ height:100%; border-radius:6px; transition:width .4s ease; }
/* ----- cámaras / mapa alternativo ----- */
.cam{ display:grid; grid-template-columns:auto 1fr; gap:4px 12px; align-items:center; }
.cam .ic{ font-size:1.5rem; grid-row:span 2; }
.leyenda{ display:flex; gap:10px; flex-wrap:wrap; margin:4px 0 10px; font-size:.85rem; }
.leyenda span{ padding:3px 10px; border-radius:999px; border:1px solid #2a3b50; background:#0f1722; }
/* ----- avisos de la app y ayudas ----- */
.aviso{ border-radius:12px; padding:10px 14px; margin:8px 0 12px; border:1px solid #2a3b50; background:#0f1c2b; display:flex; gap:10px; align-items:flex-start; animation:entra .3s ease both; }
.aviso b{ white-space:nowrap; }
.ayuda{ display:none; border-radius:12px; padding:10px 14px; margin:8px 0 12px; background:#0e2233; border:1px solid #2f6f9f; color:#d3ecff; }
.a11y-help .ayuda, .a11y-simple .ayuda{ display:block; }
.ayuda b{ color:#8fd4ff; }
.paso{ font-weight:700; color:var(--acc); }
.alt-grafico{ font-size:.86rem; color:var(--mut); border-left:3px solid #2f6f9f; padding:4px 10px; margin:-4px 0 14px; }
.estado-video{ display:inline-flex; gap:8px; align-items:center; font-weight:800; padding:4px 12px; border-radius:999px; border:1px solid currentColor; font-size:.85rem; }
.ev-vivo{ color:#ff9a9a; background:#2a0f0f; } .ev-pausa{ color:#a9d8ff; background:#0f2233; }
.desc-escena{ border:1px dashed #3b5877; border-radius:12px; padding:10px 14px; margin-top:8px; font-size:.9rem; }
.progreso-txt{ font-weight:700; }
.campo-req{ color:#ff9a9a; font-weight:800; }
/* ----- botones: hover / pulsado / foco / deshabilitado ----- */
.stButton>button, .stDownloadButton>button, button[data-testid^="stBaseButton"]{ transition:transform .15s, box-shadow .2s, background-color .2s, border-color .2s; border-radius:10px; min-height:44px; font-weight:700; }
.stButton>button:hover:not(:disabled), button[data-testid^="stBaseButton"]:hover:not(:disabled){ transform:translateY(-1px); box-shadow:0 6px 16px rgba(77,195,255,.22); }
.stButton>button:active:not(:disabled), button[data-testid^="stBaseButton"]:active:not(:disabled){ transform:translateY(1px) scale(.98); box-shadow:none; }
.stButton>button:disabled, button[data-testid^="stBaseButton"]:disabled{ opacity:.5; cursor:not-allowed; }
button[role="tab"]{ min-height:44px; }
button[role="tab"][aria-selected="true"]{ border-bottom:3px solid var(--acc)!important; font-weight:800; }
section[data-testid="stSidebar"] label[data-baseweb="radio"], section[data-testid="stSidebar"] [data-testid="stRadioOption"]{ padding:8px 10px; margin:2px 0; border-radius:10px; transition:background .2s; min-height:44px; display:flex; align-items:center; }
section[data-testid="stSidebar"] label[data-baseweb="radio"]:hover, section[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{ background:#14263a; }
section[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked), section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"], section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked){ background:#10324d; border-left:4px solid var(--acc); font-weight:800; }
/* ----- foco visible SIEMPRE (WCAG 2.4.7 / 2.4.11) ----- */
:focus-visible{ outline:3px solid var(--focus)!important; outline-offset:2px!important; border-radius:6px; }
[data-a11y]:focus-visible{ box-shadow:0 0 0 6px rgba(255,214,10,.25); }
.stApp, section[data-testid="stMain"]{ scroll-padding-top:90px; }   /* el foco no queda tapado por la cabecera fija (2.4.11) */
.ojo-sr{ position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; }
/* ===== PANEL DE ACCESIBILIDAD ===== */
#ojo-skip{ position:fixed; left:8px; top:-60px; z-index:100001; background:#ffd60a; color:#000; padding:10px 16px; border-radius:8px; font-weight:800; text-decoration:none; transition:top .15s; }
#ojo-skip:focus{ top:8px; }
#ojo-a11y-btn{ position:fixed; right:16px; bottom:16px; z-index:100000; display:inline-flex; align-items:center; gap:6px; padding:12px 18px; min-height:48px; min-width:48px; border-radius:999px; border:2px solid #7fd4ff; background:linear-gradient(135deg,#0f4c75,#0a2c47); color:#fff; font:800 .95rem 'Inter',system-ui,sans-serif; letter-spacing:.4px; cursor:pointer; box-shadow:0 8px 24px rgba(0,0,0,.5); transition:transform .15s, box-shadow .2s; }
#ojo-a11y-btn span{ font-size:1.35rem; line-height:1; }
#ojo-a11y-btn:hover{ transform:translateY(-2px); box-shadow:0 12px 28px rgba(77,195,255,.35); }
#ojo-a11y-btn:active{ transform:scale(.97); }
#ojo-a11y-panel{ position:fixed; right:16px; bottom:76px; z-index:100000; width:min(440px, calc(100vw - 24px)); max-height:min(82vh, 760px); display:flex; flex-direction:column; border-radius:18px; background:#0d1520; color:#e8f1ff; border:1px solid #2f6f9f; box-shadow:0 24px 60px rgba(0,0,0,.65); font:400 .95rem 'Inter',system-ui,sans-serif; animation:entra .25s ease both; }
#ojo-a11y-panel[hidden]{ display:none!important; }
#ojo-a11y-panel *{ box-sizing:border-box; }
.ojo-cab{ position:relative; padding:16px 52px 10px 18px; border-bottom:1px solid #1f3248; }
.ojo-cab h2{ margin:0; font-size:1.25rem; color:#fff; }
.ojo-cab p{ margin:4px 0 0; color:#9db0c8; font-size:.85rem; }
.ojo-x2{ position:absolute; right:10px; top:10px; width:44px; height:44px; border-radius:10px; border:1px solid #2f4660; background:#13263a; color:#fff; font-size:1.1rem; cursor:pointer; }
.ojo-body{ overflow:auto; padding:8px 14px 12px; flex:1; }
.ojo-grupo{ margin:10px 0 14px; }
.ojo-grupo h3, .ojo-body > h3{ font-size:.95rem; margin:6px 0 8px; color:#8fd4ff; }
.ojo-sw{ display:flex; width:100%; justify-content:space-between; align-items:center; gap:10px; text-align:left; padding:10px 12px; margin:6px 0; min-height:52px; border-radius:12px; border:1px solid #2a3f57; background:#111d2b; color:#e8f1ff; cursor:pointer; font:inherit; transition:background .15s, border-color .15s; }
.ojo-sw:hover{ background:#162a40; }
.ojo-sw.on{ border-color:#4dffc4; background:#0f2a26; }
.ojo-sw-t{ display:flex; flex-direction:column; gap:2px; }
.ojo-sw-t small{ color:#9db0c8; font-size:.78rem; }
.ojo-est{ flex:none; font-weight:800; font-size:.74rem; padding:4px 8px; border-radius:6px; border:1px solid #556; color:#c5d3e6; white-space:nowrap; }
.ojo-sw.on .ojo-est{ color:#4dffc4; border-color:#4dffc4; background:#0a1d1a; }
.ojo-rng{ margin:8px 0; padding:8px 12px; border:1px solid #2a3f57; border-radius:12px; background:#111d2b; }
.ojo-rng label, .ojo-lbl{ display:block; font-weight:700; margin-bottom:6px; }
.ojo-rng-c{ display:flex; align-items:center; gap:8px; }
.ojo-rng input[type=range]{ flex:1; min-width:0; height:44px; accent-color:#4dc3ff; }
.ojo-rng select{ width:100%; min-height:44px; border-radius:10px; background:#0a121c; color:#fff; border:1px solid #3a536f; padding:6px 8px; font:inherit; }
.ojo-val{ min-width:54px; text-align:right; font-weight:800; color:#8fd4ff; }
.ojo-mini{ width:44px; height:44px; border-radius:10px; border:1px solid #3a536f; background:#16293d; color:#fff; font-size:1.2rem; font-weight:800; cursor:pointer; flex:none; }
.ojo-segs{ display:flex; gap:8px; }
.ojo-seg{ flex:1; min-height:44px; border-radius:10px; border:1px solid #3a536f; background:#16293d; color:#fff; font:inherit; font-weight:700; cursor:pointer; }
.ojo-seg[aria-pressed="true"]{ background:#0f4c75; border-color:#7fd4ff; box-shadow:inset 0 0 0 2px #7fd4ff; }
.ojo-seg[aria-pressed="true"]::after{ content:" ✔"; }
.ojo-ctl{ display:flex; flex-wrap:wrap; gap:8px; margin:10px 0; }
.ojo-btn{ min-height:46px; padding:8px 14px; border-radius:10px; border:1px solid #3a536f; background:#16293d; color:#fff; font:inherit; font-weight:700; cursor:pointer; transition:transform .12s, background .15s; }
.ojo-btn:hover{ background:#1d3752; } .ojo-btn:active{ transform:scale(.97); }
.ojo-primary{ background:#0f6d4a; border-color:#4dffc4; } .ojo-primary:hover{ background:#12835a; }
.ojo-danger{ background:#5b1a1a; border-color:#ff8a8a; } .ojo-danger:hover{ background:#742121; }
.ojo-hist{ max-height:150px; overflow:auto; border:1px solid #2a3f57; border-radius:10px; padding:6px 10px; background:#0a121c; font-size:.82rem; }
.ojo-hist p{ margin:4px 0; }
.ojo-atajos, .ojo-warn{ font-size:.8rem; color:#9db0c8; } .ojo-warn{ color:#ffd9a0; }
.ojo-msg{ min-height:1.4em; padding:4px 18px; font-weight:700; color:#4dffc4; }
.ojo-pie{ display:flex; flex-wrap:wrap; gap:8px; padding:10px 14px 14px; border-top:1px solid #1f3248; }
/* ----- avisos visuales flotantes y subtítulos ----- */
#ojo-avisos{ position:fixed; top:64px; left:50%; transform:translateX(-50%); z-index:100002; width:min(560px, calc(100vw - 24px)); display:flex; flex-direction:column; gap:8px; pointer-events:none; }
.ojo-aviso{ pointer-events:auto; position:relative; padding:12px 16px; border-radius:14px; background:#0d1520; color:#fff; border:2px solid #4dc3ff; box-shadow:0 14px 34px rgba(0,0,0,.6); animation:entra .3s ease both; }
.ojo-aviso-t{ font-weight:800; letter-spacing:.5px; font-size:.82rem; margin-bottom:4px; }
.ojo-aviso-d{ font-size:1rem; padding-right:4px; }
.ojo-aviso-s{ margin-top:6px; font-size:.82rem; color:#cfe6ff; }
.ojo-aviso .ojo-x{ margin-top:8px; min-height:40px; padding:6px 12px; border-radius:8px; border:1px solid #6b86a3; background:#16293d; color:#fff; font-weight:700; cursor:pointer; }
.n-critica{ border:3px solid #ff5252; background:#2a0d0d; } .n-alta{ border:3px dashed #ff9f1c; background:#2a1a08; }
.n-media{ border:3px dotted #ffd60a; } .n-ok{ border:3px double #1de9a6; background:#0b231c; } .n-error{ border:3px solid #ff5252; }
#ojo-sub{ display:none; position:fixed; left:50%; bottom:22px; transform:translateX(-50%); z-index:99999; max-width:min(780px, calc(100vw - 150px)); padding:10px 18px; border-radius:10px; background:rgba(0,0,0,.88); color:#fff; font-size:1.15rem; line-height:1.4; text-align:center; border:1px solid #fff3; }
/* ===== MODOS DE ACCESIBILIDAD (clases en <html>) ===== */
.a11y-contrast{ --txt:#ffffff; --txt2:#f0f6ff; --mut:#d6e3f5; --line:#6f8fb3; }
.a11y-contrast .card, .a11y-contrast .sem, .a11y-contrast div[data-testid="stMetric"]{ border-color:#9fbbdb; }
.a11y-hc{ --txt:#fff; --txt2:#fff; --mut:#ffee66; --acc:#ffee00; --focus:#00ffff; --line:#fff; }
.a11y-hc .stApp{ background:#000!important; color:#fff; }
.a11y-hc section[data-testid="stSidebar"]{ background:#000; border-right:3px solid #fff; }
.a11y-hc .card, .a11y-hc .sem, .a11y-hc .aviso, .a11y-hc .ayuda, .a11y-hc div[data-testid="stMetric"], .a11y-hc .desc-escena{ background:#000!important; color:#fff!important; border:3px solid #fff!important; box-shadow:none!important; }
.a11y-hc .card .tag{ border-color:#ffee00; color:#ffee00; }
.a11y-hc .stButton>button, .a11y-hc button[data-testid^="stBaseButton"]{ background:#000!important; color:#ffee00!important; border:3px solid #ffee00!important; }
.a11y-hc .stButton>button[kind="primary"], .a11y-hc button[data-testid="stBaseButton-primary"]{ background:#ffee00!important; color:#000!important; }
.a11y-hc a{ color:#00ffff!important; }
.a11y-light{ --bg0:#e9eef5; --bg1:#f4f7fb; --bg2:#ffffff; --panel:#ffffff; --panel2:#f3f7fc; --line:#9fb3c9; --txt:#0b1b2e; --txt2:#1b2f46; --mut:#3d5873; --acc:#005a9c; --focus:#b35c00; }
.a11y-light .stApp{ background:linear-gradient(180deg,#f4f7fb,#e9eef5)!important; color:#0b1b2e!important; }
.a11y-light .stApp p, .a11y-light .stApp li, .a11y-light .stApp label, .a11y-light .stApp span, .a11y-light .stApp h1, .a11y-light .stApp h2, .a11y-light .stApp h3, .a11y-light .stApp h4, .a11y-light .stApp div[data-testid="stMetricValue"], .a11y-light .stApp [data-testid="stWidgetLabel"]{ color:#0b1b2e!important; }
.a11y-light section[data-testid="stSidebar"]{ background:#e3eaf3; border-right:1px solid #9fb3c9; }
.a11y-light div[data-testid="stMetric"], .a11y-light .sem{ background:#fff; border-color:#9fb3c9; box-shadow:0 4px 14px rgba(20,40,70,.1); }
.a11y-light div[data-testid="stMetricLabel"] p{ color:#27405a!important; }
.a11y-light .hero h1{ color:#0b1b2e; } .a11y-light .pill{ background:#d9f7ec; color:#04583c; border-color:#04583c; }
.a11y-light .sev-critica{ background:#ffe3e3; color:#5a0a0a; } .a11y-light .sev-alta{ background:#fff0d9; color:#5a3300; }
.a11y-light .sev-media{ background:#fff9cc; color:#4d4500; } .a11y-light .sev-ok{ background:#dcf7ec; color:#06402b; }
.a11y-light .card .t{ color:inherit; } .a11y-light .card .tag{ background:rgba(255,255,255,.7); }
.a11y-light .sem .h{ color:#0b1b2e; } .a11y-light .sem .r{ color:#1b2f46; } .a11y-light .bar{ background:#cfd9e6; }
.a11y-light .aviso{ background:#eaf3fc; border-color:#7fa3c7; } .a11y-light .ayuda{ background:#e3f1fb; color:#0b3350; border-color:#4c8bb8; }
.a11y-light .alt-grafico, .a11y-light .crumb, .a11y-light small{ color:#3d5873!important; } .a11y-light .leyenda span{ background:#fff; border-color:#9fb3c9; color:#0b1b2e; }
.a11y-light .ev-vivo{ background:#ffe3e3; color:#7a0a0a; } .a11y-light .ev-pausa{ background:#e0eefb; color:#0a3a63; }
.a11y-light .stButton>button, .a11y-light .stDownloadButton>button{ border:1px solid #5b7794; }
.a11y-big .stButton>button, .a11y-big .stDownloadButton>button, .a11y-big button[data-testid^="stBaseButton"], .a11y-big button[role="tab"]{ min-height:56px; padding:10px 20px; font-size:1.05rem; }
.a11y-big [data-testid="stHorizontalBlock"]{ gap:1.1rem!important; }
.a11y-big [data-testid="stVerticalBlock"]{ gap:1.1rem; }
.a11y-big input[type="checkbox"], .a11y-big input[type="radio"]{ width:26px; height:26px; }
.a11y-big label[data-baseweb="radio"], .a11y-big [data-testid="stRadioOption"], .a11y-big [data-testid="stCheckbox"] label{ min-height:52px; padding:6px 8px; }
.a11y-focus :focus-visible, .a11y-focus :focus{ outline:5px solid var(--focus)!important; outline-offset:3px!important; box-shadow:0 0 0 9px rgba(0,0,0,.65)!important; }
.a11y-spacing .stApp, .a11y-spacing .stApp *{ letter-spacing:.12em!important; word-spacing:.16em!important; line-height:1.8!important; }
.a11y-spacing .stApp p{ margin-bottom:2em!important; }
/* simplificado: menos ruido visual */
.a11y-simple .extra, .a11y-simple [data-testid="stCaptionContainer"].extra{ display:none!important; }
.a11y-simple .card, .a11y-simple .sem, .a11y-simple div[data-testid="stMetric"], .a11y-simple .hero, .a11y-simple .aviso{ box-shadow:none!important; background-image:none!important; }
.a11y-simple .pill .dot{ animation:none; } .a11y-simple .block-container{ max-width:1100px; }
.a11y-simple .card .m{ display:none; }
/* daltonismo: paleta Okabe-Ito + patrones (la forma/texto siguen siendo la señal principal) */
.a11y-cb{ --ok:#009e73; --warn:#f0e442; --alta:#e69f00; --crit:#d55e00; --acc:#56b4e9; }
.a11y-cb .sev-critica{ background:repeating-linear-gradient(45deg,#3a1c08 0 10px,#2a1305 10px 20px); border-left-color:#d55e00; color:#ffe2cf; }
.a11y-cb .sev-alta{ background:repeating-linear-gradient(90deg,#33270a 0 9px,#241b07 9px 18px); border-left-color:#e69f00; }
.a11y-cb .sev-media{ background:radial-gradient(#4a470f 1.5px,#2a2909 1.6px) 0 0/10px 10px; border-left-color:#f0e442; }
.a11y-cb .sev-ok{ background:#06261d; border-left-color:#009e73; }
.a11y-cb .l-verde{ background:#009e73; box-shadow:none; } .a11y-cb .l-ambar{ background:#f0e442; box-shadow:none; } .a11y-cb .l-rojo{ background:#d55e00; box-shadow:none; }
.a11y-cb .pill{ color:#56e0b6; }
/* animaciones / movimiento / efectos */
.a11y-reduce *, .a11y-reduce *::before, .a11y-reduce *::after, .a11y-noanim *, .a11y-noanim *::before, .a11y-noanim *::after{ animation:none!important; transition:none!important; scroll-behavior:auto!important; }
.a11y-reduce .card:hover, .a11y-noanim .card:hover, .a11y-reduce div[data-testid="stMetric"]:hover, .a11y-noanim div[data-testid="stMetric"]:hover{ transform:none!important; }
.a11y-noeffects *{ box-shadow:none!important; text-shadow:none!important; }
.a11y-noeffects .card, .a11y-noeffects .sem, .a11y-noeffects div[data-testid="stMetric"]{ background-image:none!important; }
@media (prefers-reduced-motion: reduce){ *{ animation-duration:.01ms!important; transition-duration:.01ms!important; } }
/* ===== ADAPTABLE ===== */
@media (max-width: 900px){
  .block-container{ padding:1rem .8rem 5.5rem; }
  .hero h1{ font-size:1.4rem; }
  div[data-testid="stHorizontalBlock"]{ flex-wrap:wrap; gap:.6rem; }
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]{ min-width:calc(50% - .6rem)!important; flex:1 1 calc(50% - .6rem)!important; }
  #ojo-a11y-btn b{ display:none; } #ojo-a11y-btn{ padding:12px 14px; }
}
@media (max-width: 560px){
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]{ min-width:100%!important; flex:1 1 100%!important; }
  #ojo-a11y-panel{ right:8px; left:8px; width:auto; bottom:72px; }
  #ojo-sub{ max-width:calc(100vw - 100px); font-size:1rem; }
}
/* confeti de st.balloons: se oculta si el usuario reduce movimiento o simplifica */
.a11y-reduce [data-testid="stBalloons"], .a11y-noanim [data-testid="stBalloons"], .a11y-simple [data-testid="stBalloons"]{ display:none!important; }""" + "</style>"
st.markdown(CSS, unsafe_allow_html=True)

# Módulo de accesibilidad (JavaScript). Se inyecta una sola vez en el documento principal: ver inyectar_accesibilidad().
A11Y_VERSION = "1.0.0"
A11Y_JS = r'''
/* OJO DE TULCAN - Modulo de accesibilidad universal v1.0
   Se inyecta UNA sola vez en el documento principal de Streamlit (guardia por version).
   No depende de los reruns de Python: el estado vive en este script y en localStorage. */
(function () {
  var VERSION = "1.0.0";
  var W = window, D = document;
  if (W.OjoA11y && W.OjoA11y.version === VERSION) return;
  if (W.OjoA11y && W.OjoA11y.destroy) { try { W.OjoA11y.destroy(); } catch (e) {} }

  var KEY = "ojo_tulcan_a11y_v1";
  var DEFAULTS = {
    voz: false, vozHover: true, vozTeclado: true, vozAuto: true,
    velocidad: 1, volumen: 1, vozNombre: "",
    texto: 100, espaciado: false, altoContraste: false, contrasteMejorado: false,
    tema: "oscuro", simple: false, ayudas: false, daltonico: false,
    subtitulos: false, avisos: true, indicadoresSonido: true,
    focoMejorado: false, controlesGrandes: false, comandosVoz: false,
    animaciones: true, reducirMovimiento: false, sonidos: true, efectos: true
  };
  var prefs = {}, saved = null, listeners = [], timers = {};
  var tieneVoz = "speechSynthesis" in W;
  var SR = W.SpeechRecognition || W.webkitSpeechRecognition;

  function load() {
    var p = {}, k;
    for (k in DEFAULTS) p[k] = DEFAULTS[k];
    try {
      var raw = W.localStorage.getItem(KEY);
      if (raw) { var o = JSON.parse(raw); for (k in o) if (k in DEFAULTS) p[k] = o[k]; saved = o; }
      else if (W.matchMedia && W.matchMedia("(prefers-reduced-motion: reduce)").matches) p.reducirMovimiento = true;
    } catch (e) {}
    return p;
  }
  prefs = load();

  /* ---------- utilidades ---------- */
  function el(tag, attrs, kids) {
    var n = D.createElement(tag), k;
    for (k in (attrs || {})) {
      if (k === "text") n.textContent = attrs[k];
      else if (k === "class") n.className = attrs[k];
      else n.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function root() { return D.documentElement; }

  /* ---------- aplicar preferencias ---------- */
  var CLASES = {
    altoContraste: "a11y-hc", contrasteMejorado: "a11y-contrast", simple: "a11y-simple", ayudas: "a11y-help",
    daltonico: "a11y-cb", focoMejorado: "a11y-focus", controlesGrandes: "a11y-big", espaciado: "a11y-spacing",
    reducirMovimiento: "a11y-reduce", subtitulos: "a11y-subs"
  };
  function aplicar() {
    var r = root(), k;
    for (k in CLASES) r.classList.toggle(CLASES[k], !!prefs[k]);
    r.classList.toggle("a11y-noanim", !prefs.animaciones);
    r.classList.toggle("a11y-noeffects", !prefs.efectos);
    r.classList.toggle("a11y-light", prefs.tema === "claro");
    r.style.fontSize = prefs.texto + "%";
    r.setAttribute("data-a11y-tema", prefs.tema);
    if (panel) refrescarPanel();
    if (!prefs.subtitulos) ocultarSub();
    gestionarComandos();
  }
  function set(k, v, noPanel) {
    prefs[k] = v;
    if (k === "voz" && !v) detener();
    dirty = true;
    aplicar();
  }
  var dirty = false;

  /* ---------- sintesis de voz ---------- */
  var voces = [], ultimo = { txt: "", t: 0 }, historial = [], pausado = false;
  function cargarVoces() {
    if (!tieneVoz) return;
    voces = W.speechSynthesis.getVoices() || [];
    if (panel) llenarVoces();
  }
  if (tieneVoz) { cargarVoces(); W.speechSynthesis.onvoiceschanged = cargarVoces; }
  function elegirVoz() {
    var v = null;
    if (prefs.vozNombre) v = voces.filter(function (x) { return x.name === prefs.vozNombre; })[0];
    if (!v) v = voces.filter(function (x) { return /^es/i.test(x.lang); })[0];
    return v || null;
  }
  function hablar(txt, opts) {
    opts = opts || {};
    txt = clean(String(txt || "").replace(/[\u{1F000}-\u{1FFFF}\u{2190}-\u{2BFF}\u{FE0F}\u{200D}]/gu, " "));   /* sin emojis: el lector no debe decir "cohete" */
    if (!txt) return false;
    if (!opts.forzar && !prefs.voz) return false;
    var ahora = Date.now();
    if (!opts.forzar && txt === ultimo.txt && ahora - ultimo.t < 2500) return false;   /* evita repeticiones */
    ultimo = { txt: txt, t: ahora };
    historial.unshift({ h: new Date().toLocaleTimeString("es-EC"), t: txt });
    historial = historial.slice(0, 30);
    mostrarSub(txt);
    if (panel) pintarHistorial();
    if (!tieneVoz) return false;
    var s = W.speechSynthesis;
    s.cancel();                                   /* la nueva lectura sustituye a la anterior: no se acumulan */
    pausado = false;
    var u = new W.SpeechSynthesisUtterance(txt);
    u.lang = "es-EC"; u.rate = prefs.velocidad; u.volume = prefs.volumen;
    var v = elegirVoz(); if (v) { u.voice = v; u.lang = v.lang; }
    u.onend = u.onerror = function () { setTimeout(ocultarSubSiLibre, 1800); };
    setTimeout(function () { s.speak(u); }, 30);  /* Chrome ignora speak() inmediatamente despues de cancel() */
    return true;
  }
  function detener() {
    if (tieneVoz) W.speechSynthesis.cancel();
    pausado = false; ultimo = { txt: "", t: 0 };
    ocultarSub();
  }
  function pausar() { if (tieneVoz) { W.speechSynthesis.pause(); pausado = true; } }
  function reanudar() { if (tieneVoz) { W.speechSynthesis.resume(); pausado = false; } }

  /* ---------- subtitulos ---------- */
  var sub = null, subT = null;
  function mostrarSub(t) {
    if (!prefs.subtitulos) return;
    if (!sub) { sub = el("div", { id: "ojo-sub", "aria-hidden": "true" }); D.body.appendChild(sub); }
    sub.textContent = t; sub.style.display = "block";
    clearTimeout(subT); subT = setTimeout(ocultarSubSiLibre, 9000);
  }
  function ocultarSub() { if (sub) sub.style.display = "none"; }
  function ocultarSubSiLibre() { if (!tieneVoz || !W.speechSynthesis.speaking) ocultarSub(); }

  /* ---------- descripcion de elementos ---------- */
  var SEL = [
    "[data-a11y]", "button", "a[href]", "summary", "[role='tab']", "[role='switch']",
    "[data-testid='stMetric']", "[data-testid='stAlert']", "[data-testid='stRadioOption']", "label[data-baseweb='radio']",
    "[data-testid='stCheckbox']", "[data-testid='stToggle']", "[data-testid='stSelectbox']", "[data-testid='stSlider']",
    "[data-testid='stTextInput']", "[data-testid='stNumberInput']", "[data-testid='stFileUploader']",
    "[data-testid='stDataFrame']", "[data-testid='stImage'] img", "img[alt]", "h1", "h2", "h3", "h4",
    "[data-testid='stCaptionContainer']", "[data-testid='stMarkdownContainer'] p", "[data-testid='stMarkdownContainer'] li"
  ].join(",");

  function etiquetaDe(n) {
    var l = n.getAttribute("aria-label");
    if (l) return clean(l);
    var id = n.getAttribute("aria-labelledby");
    if (id) { var e = D.getElementById(id); if (e) return clean(e.textContent); }
    var w = n.closest("[data-testid='stWidgetLabel']") || n.querySelector("[data-testid='stWidgetLabel']");
    return w ? clean(w.textContent) : "";
  }
  function describir(n) {
    if (!n || n.closest("#ojo-a11y-panel, #ojo-a11y-btn, #ojo-avisos, #ojo-sub")) return "";
    var d = n.getAttribute("data-a11y");
    if (d) return clean(d);
    var t = (n.getAttribute("data-testid") || ""), tag = n.tagName.toLowerCase(), r = n.getAttribute("role") || "", x;
    if (t === "stMetric") {
      var lab = n.querySelector("[data-testid='stMetricLabel']"), val = n.querySelector("[data-testid='stMetricValue']"),
          del = n.querySelector("[data-testid='stMetricDelta']");
      return "Indicador. " + clean(lab && lab.textContent) + ": " + clean(val && val.textContent) +
             (del ? ". Variacion: " + clean(del.textContent) : "");
    }
    if (t === "stAlert") return "Mensaje. " + clean(n.textContent);
    if (r === "tab") return "Pestaña " + clean(n.textContent) + (n.getAttribute("aria-selected") === "true" ? ", seleccionada" : "");
    if (t === "stRadioOption" || n.matches("label[data-baseweb='radio']")) {
      var inp = n.querySelector("input"), sel = inp ? inp.checked : (n.getAttribute("aria-checked") === "true" || n.hasAttribute("data-selected"));
      return "Opción " + clean(n.textContent) + (sel ? ", seleccionada" : ", no seleccionada");
    }
    if (t === "stCheckbox" || t === "stToggle" || r === "switch") {
      var i2 = n.querySelector("input"), on = i2 ? i2.checked : n.getAttribute("aria-checked") === "true";
      return "Interruptor " + clean(n.textContent) + (on ? ", activado" : ", desactivado");
    }
    if (t === "stSelectbox") { var b = n.querySelector("[role='combobox']"); return "Lista desplegable " + etiquetaDe(n) + ". Valor actual: " + clean(b ? b.textContent : n.textContent); }
    if (t === "stSlider") { var sl = n.querySelector("[role='slider']"); return "Control deslizante " + etiquetaDe(n) + ". Valor: " + (sl ? sl.getAttribute("aria-valuenow") : ""); }
    if (t === "stTextInput" || t === "stNumberInput") { var ti = n.querySelector("input"); return "Campo de texto " + etiquetaDe(n) + (ti && ti.value ? ". Contiene: " + ti.value : ". Vacío"); }
    if (t === "stFileUploader") return "Selector de archivo. " + clean(n.textContent).slice(0, 160);
    if (t === "stDataFrame") return "Tabla de datos. Use las listas de texto de esta página para leer su contenido.";
    if (tag === "img") return "Imagen. " + (n.getAttribute("alt") || "");
    if (tag === "summary") return "Sección desplegable. " + clean(n.textContent);
    if (tag === "button") {
      var tx = clean(n.textContent) || etiquetaDe(n);
      return "Botón " + tx + (n.disabled || n.getAttribute("aria-disabled") === "true" ? ", no disponible" : "");
    }
    if (tag === "a") return "Enlace " + clean(n.textContent);
    if (/^h[1-4]$/.test(tag)) return "Título. " + clean(n.textContent);
    if (n.tagName === "INPUT") return etiquetaDe(n);
    return clean(n.textContent).slice(0, 320);
  }
  function legible(target) {
    if (!target || !target.closest) return null;
    return target.closest(SEL);
  }

  /* ---------- eventos de lectura ---------- */
  var hoverT = null, hoverEl = null;
  function onOver(e) {
    if (!prefs.voz || !prefs.vozHover) return;
    var n = legible(e.target);
    if (!n || n === hoverEl) return;
    hoverEl = n; clearTimeout(hoverT);
    hoverT = setTimeout(function () { hablar(describir(n)); }, 380);   /* pausa para no leer al "pasar de largo" */
  }
  function onOut(e) { if (!e.relatedTarget || !hoverEl || !hoverEl.contains(e.relatedTarget)) { clearTimeout(hoverT); hoverEl = null; } }
  function onFocus(e) {
    if (!prefs.voz || !prefs.vozTeclado) return;
    var n = legible(e.target) || e.target;
    hablar(describir(n));
  }
  function onKey(e) {
    if (e.altKey && !e.ctrlKey && !e.metaKey) {
      var k = (e.key || "").toLowerCase();
      if (k === "a") { e.preventDefault(); alternarPanel(); }
      else if (k === "s") { e.preventDefault(); detener(); anunciar("Lectura detenida", "info", { soloLive: true }); }
      else if (k === "v") { e.preventDefault(); set("voz", !prefs.voz); if (prefs.voz) hablar("Lectura por voz activada", { forzar: true }); }
    }
    if (e.key === "Escape") {
      if (tieneVoz && W.speechSynthesis.speaking) detener();
      if (panelAbierto) cerrarPanel();
    }
  }
  /* clic en elementos de lectura automatica (cambios de pagina, resultados) */
  function onClick(e) {
    if (!prefs.voz || !prefs.vozAuto) return;
    var n = e.target.closest && e.target.closest("button, [data-testid='stRadioOption'], label[data-baseweb='radio'], [role='tab']");
    if (!n || n.closest("#ojo-a11y-panel")) return;
    setTimeout(function () { hablar("Hecho. " + clean(n.textContent), { forzar: false }); }, 150);
  }

  /* ---------- avisos visuales (equivalente de todo sonido) ---------- */
  var cont = null, histAvisos = [];
  var ICONOS = { critica: "🔴 ALERTA CRÍTICA", alta: "🟠 ALERTA ALTA", media: "🟡 ALERTA MEDIA", ok: "✅ CONFIRMACIÓN", info: "ℹ️ AVISO", error: "⛔ ERROR" };
  var live = null;
  function asegurarCont() {
    if (cont && cont.isConnected) return;
    cont = el("div", { id: "ojo-avisos", "aria-live": "off" });
    D.body.appendChild(cont);
    live = el("div", { id: "ojo-live", "aria-live": "polite", role: "status", "class": "ojo-sr" });
    D.body.appendChild(live);
  }
  function anunciar(texto, nivel, opts) {
    opts = opts || {};
    asegurarCont();
    nivel = ICONOS[nivel] ? nivel : "info";
    histAvisos.unshift({ h: new Date().toLocaleTimeString("es-EC"), n: nivel, t: texto });
    histAvisos = histAvisos.slice(0, 30);
    if (panel) pintarHistorial();
    live.textContent = ""; setTimeout(function () { live.textContent = texto; }, 40);
    if (prefs.avisos && !opts.soloLive) {
      var cerrar = el("button", { type: "button", "class": "ojo-x", "aria-label": "Cerrar aviso", text: "✕ Cerrar" });
      var caja = el("div", { "class": "ojo-aviso n-" + nivel, role: (nivel === "critica" || nivel === "error") ? "alert" : "status" }, [
        el("div", { "class": "ojo-aviso-t", text: ICONOS[nivel] }),
        el("div", { "class": "ojo-aviso-d", text: texto }),
        prefs.indicadoresSonido && opts.sonido ? el("div", { "class": "ojo-aviso-s", text: "🔊 Se emitió una señal sonora" + (prefs.sonidos ? "" : " (sonido desactivado)") }) : null,
        cerrar
      ]);
      cerrar.addEventListener("click", function () { caja.remove(); });
      cont.insertBefore(caja, cont.firstChild);
      while (cont.children.length > 3) cont.lastChild.remove();     /* se quedan hasta que el usuario los cierra */
    }
    if (prefs.voz && prefs.vozAuto && opts.leer !== false) hablar(ICONOS[nivel].replace(/^\S+\s/, "") + ". " + texto);
  }
  function beep() {
    if (!prefs.sonidos) return;
    try {
      var C = W.AudioContext || W.webkitAudioContext, ctx = new C();
      [0, 0.22].forEach(function (dt) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.type = "square"; o.frequency.value = 760; g.gain.value = 0.05 * (prefs.volumen || 1);
        o.connect(g); g.connect(ctx.destination); o.start(ctx.currentTime + dt); o.stop(ctx.currentTime + dt + 0.15);
      });
    } catch (e) {}
  }
  function notificar(texto, nivel, sonido) {      /* llamada desde Python */
    if (sonido) beep();
    anunciar(texto, nivel || "info", { sonido: !!sonido });
  }

  /* ---------- comandos de voz (reconocimiento) ---------- */
  var rec = null, recActivo = false;
  var CMD = [
    [/centro|comando|inicio/, function () { navegar("Centro de Comando"); }],
    [/mapa/, function () { navegar("Mapa"); }],
    [/sem[aá]foro/, function () { navegar("Semáforos"); }],
    [/video real|an[aá]lisis/, function () { navegar("Análisis de Video"); }],
    [/pruebas|ihm/, function () { navegar("Pruebas IHM"); }],
    [/certificaci[oó]n|uat/, function () { navegar("Certificación"); }],
    [/accesibilidad|ayuda/, function () { abrirPanel(); }],
    [/detener lectura|silencio|calla/, function () { detener(); }],
    [/reproducir|iniciar video/, function () { pulsar("Reproducir"); }],
    [/detener video|parar video|pausar video/, function () { pulsar("Detener"); }],
    [/generar alerta|nueva alerta/, function () { pulsar("Generar alerta"); }]
  ];
  function navegar(txt) {
    var op = Array.prototype.slice.call(D.querySelectorAll("section[data-testid='stSidebar'] label, section[data-testid='stSidebar'] [data-testid='stRadioOption']"))
      .filter(function (x) { return clean(x.textContent).indexOf(txt) >= 0; })[0];
    if (op) { op.click(); anunciar("Abriendo " + txt, "info", { leer: true }); } else anunciar("No encontré la sección " + txt, "error");
  }
  function pulsar(txt) {
    var b = Array.prototype.slice.call(D.querySelectorAll("button")).filter(function (x) { return clean(x.textContent).indexOf(txt) >= 0 && !x.disabled; })[0];
    if (b) { b.click(); anunciar("Acción realizada: " + txt, "ok"); } else anunciar("No encontré el botón " + txt, "error");
  }
  function gestionarComandos() {
    if (!SR) return;
    if (prefs.comandosVoz && !recActivo) {
      try {
        rec = new SR(); rec.lang = "es-EC"; rec.continuous = true; rec.interimResults = false;
        rec.onresult = function (ev) {
          var f = ev.results[ev.results.length - 1][0].transcript.toLowerCase();
          anunciar("Comando escuchado: «" + clean(f) + "»", "info", { leer: false });
          for (var i = 0; i < CMD.length; i++) if (CMD[i][0].test(f)) { CMD[i][1](); return; }
          anunciar("No entendí el comando. Pruebe: «mapa», «semáforos», «detener lectura».", "info");
        };
        rec.onerror = function (ev) { if (ev.error === "not-allowed") { recActivo = false; prefs.comandosVoz = false; anunciar("El navegador bloqueó el micrófono.", "error"); refrescarPanel(); } };
        rec.onend = function () { if (prefs.comandosVoz && recActivo) { try { rec.start(); } catch (e) {} } };
        rec.start(); recActivo = true;
      } catch (e) { recActivo = false; }
    } else if (!prefs.comandosVoz && recActivo) {
      recActivo = false; try { rec.stop(); } catch (e) {}
    }
  }

  /* ---------- persistencia ---------- */
  function guardar() {
    try { W.localStorage.setItem(KEY, JSON.stringify(prefs)); saved = JSON.parse(JSON.stringify(prefs)); dirty = false;
      msgPanel("✅ Preferencias guardadas en este navegador."); anunciar("Preferencias de accesibilidad guardadas", "ok", { leer: prefs.voz });
    } catch (e) { msgPanel("⛔ No se pudo guardar: el navegador bloquea el almacenamiento."); }
  }
  function restaurar() {
    var k; detener();
    for (k in DEFAULTS) prefs[k] = DEFAULTS[k];
    try { W.localStorage.removeItem(KEY); } catch (e) {}
    saved = null; dirty = false; aplicar(); msgPanel("↺ Valores predeterminados restaurados.");
  }

  /* ---------- panel ---------- */
  var panel = null, btn = null, panelAbierto = false, msgBox = null, lastFocus = null;
  var GRUPOS = [
    ["👁️ Asistencia visual", [
      ["sw", "voz", "Lector de pantalla (voz)", "Lee en voz alta lo que usted señala o selecciona."],
      ["sw", "vozHover", "Leer al pasar el cursor", "Lee el elemento bajo el ratón."],
      ["sw", "vozTeclado", "Leer al navegar con teclado", "Lee el elemento al usar la tecla TAB."],
      ["sw", "vozAuto", "Lectura automática de avisos", "Lee las alertas nuevas y confirmaciones."],
      ["sw", "altoContraste", "Alto contraste", "Negro y amarillo, bordes marcados."],
      ["sw", "contrasteMejorado", "Contraste mejorado", "Texto más claro y bordes más visibles."],
      ["tema", "tema", "Tema de color", ""],
      ["texto", "texto", "Tamaño del texto", ""],
      ["sw", "espaciado", "Espaciado de texto amplio", "Más espacio entre letras, palabras y líneas."],
      ["sw", "simple", "Modo simplificado", "Oculta información secundaria y quita adornos."]
    ]],
    ["🔊 Asistencia auditiva", [
      ["sw", "subtitulos", "Subtítulos de la voz", "Muestra en pantalla lo que se lee en voz alta."],
      ["sw", "avisos", "Notificaciones visuales", "Muestra un aviso en pantalla por cada alerta o sonido."],
      ["sw", "indicadoresSonido", "Indicador visual de sonidos", "Indica cuando se emitió una señal sonora."]
    ]],
    ["🖐️ Asistencia motriz", [
      ["sw", "focoMejorado", "Foco mejorado", "Contorno grueso en el elemento activo con teclado."],
      ["sw", "controlesGrandes", "Controles grandes", "Botones y casillas de al menos 48 px, más separados."],
      ["sw", "comandosVoz", "Comandos de voz (experimental)", SR ? "Diga: mapa, semáforos, detener lectura… Requiere micrófono." : "Su navegador no ofrece reconocimiento de voz."]
    ]],
    ["🧠 Cognitiva y color", [
      ["sw", "ayudas", "Ayudas contextuales", "Muestra una explicación breve en cada sección."],
      ["sw", "daltonico", "Paleta para daltonismo + patrones", "Colores seguros y patrones además del color."]
    ]],
    ["⚙️ Preferencias de interacción", [
      ["sw", "animaciones", "Animaciones", "Desactivar quita todo movimiento decorativo."],
      ["sw", "reducirMovimiento", "Reducir movimiento", "Quita parpadeos, pulsos y desplazamientos."],
      ["sw", "sonidos", "Sonidos", "Desactivar silencia los pitidos (siempre habrá aviso visual)."],
      ["sw", "efectos", "Efectos visuales", "Sombras, brillos y degradados."],
      ["vel", "velocidad", "Velocidad de lectura", ""],
      ["vol", "volumen", "Volumen de la voz", ""],
      ["voice", "vozNombre", "Voz", ""]
    ]]
  ];
  var ctrl = {};   /* referencias para refrescar */
  function sw(k, titulo, ayuda) {
    var estado = el("span", { "class": "ojo-est", "aria-hidden": "true" });
    var b = el("button", { type: "button", role: "switch", "class": "ojo-sw", "aria-checked": "false", "data-a11y": titulo + ". " + ayuda }, [
      el("span", { "class": "ojo-sw-t" }, [el("strong", { text: titulo }), el("small", { text: ayuda })]), estado
    ]);
    b.addEventListener("click", function () { set(k, !prefs[k]); if (prefs.voz || k === "voz") hablar(titulo + (prefs[k] ? " activado" : " desactivado"), { forzar: true }); });
    ctrl[k] = function () { var on = !!prefs[k]; b.setAttribute("aria-checked", on); estado.textContent = on ? "✔ ACTIVADO" : "✖ DESACTIVADO"; b.classList.toggle("on", on); };
    return b;
  }
  function rango(k, titulo, min, max, step, fmt, extra) {
    var out = el("output", { "class": "ojo-val" }), id = "ojo-r-" + k;
    var inp = el("input", { type: "range", id: id, min: min, max: max, step: step, "aria-label": titulo });
    var menos = el("button", { type: "button", "class": "ojo-mini", "aria-label": titulo + ": disminuir", text: "−" });
    var mas = el("button", { type: "button", "class": "ojo-mini", "aria-label": titulo + ": aumentar", text: "+" });
    function aplicarV(v) { v = Math.max(min, Math.min(max, Math.round(v / step) * step)); set(k, +v.toFixed(2)); if (extra) extra(); }
    inp.addEventListener("input", function () { aplicarV(parseFloat(inp.value)); });
    menos.addEventListener("click", function () { aplicarV(prefs[k] - step); });
    mas.addEventListener("click", function () { aplicarV(prefs[k] + step); });
    ctrl[k] = function () { inp.value = prefs[k]; out.textContent = fmt(prefs[k]); };
    return el("div", { "class": "ojo-rng" }, [el("label", { "for": id, text: titulo }), el("div", { "class": "ojo-rng-c" }, [menos, inp, mas, out])]);
  }
  var selVoz = null;
  function llenarVoces() {
    if (!selVoz) return;
    selVoz.innerHTML = "";
    selVoz.appendChild(el("option", { value: "", text: "Automática (español)" }));
    voces.forEach(function (v) { selVoz.appendChild(el("option", { value: v.name, text: v.name + " (" + v.lang + ")" })); });
    selVoz.value = prefs.vozNombre || "";
  }
  function construirPanel() {
    var cuerpo = el("div", { "class": "ojo-body" });
    GRUPOS.forEach(function (g) {
      var sec = el("section", { "class": "ojo-grupo", "aria-labelledby": "ojo-g-" + g[0].length + g[0].charCodeAt(2) }, []);
      sec.appendChild(el("h3", { id: "ojo-g-" + g[0].length + g[0].charCodeAt(2), text: g[0] }));
      g[1].forEach(function (it) {
        var t = it[0], k = it[1];
        if (t === "sw") sec.appendChild(sw(k, it[2], it[3]));
        else if (t === "texto") {
          sec.appendChild(rango(k, it[2], 80, 200, 10, function (v) { return v + " %"; }));
        } else if (t === "vel") sec.appendChild(rango(k, it[2], 0.5, 2, 0.1, function (v) { return v.toFixed(1) + "×"; }));
        else if (t === "vol") sec.appendChild(rango(k, it[2], 0, 1, 0.1, function (v) { return Math.round(v * 100) + " %"; }));
        else if (t === "tema") {
          var o = el("button", { type: "button", "class": "ojo-seg", "data-v": "oscuro", text: "🌙 Oscuro" }),
              c = el("button", { type: "button", "class": "ojo-seg", "data-v": "claro", text: "☀️ Claro" });
          [o, c].forEach(function (b) { b.addEventListener("click", function () { set("tema", b.getAttribute("data-v")); }); });
          ctrl.tema = function () { [o, c].forEach(function (b) { b.setAttribute("aria-pressed", prefs.tema === b.getAttribute("data-v")); }); };
          sec.appendChild(el("div", { "class": "ojo-rng" }, [el("span", { "class": "ojo-lbl", text: it[2] }), el("div", { "class": "ojo-segs", role: "group", "aria-label": it[2] }, [o, c])]));
        } else if (t === "voice") {
          selVoz = el("select", { id: "ojo-voz", "aria-label": "Voz de lectura" });
          selVoz.addEventListener("change", function () { set("vozNombre", selVoz.value); });
          ctrl.vozNombre = function () { selVoz.value = prefs.vozNombre || ""; };
          sec.appendChild(el("div", { "class": "ojo-rng" }, [el("label", { "for": "ojo-voz", text: it[2] }), selVoz]));
          if (!tieneVoz) sec.appendChild(el("p", { "class": "ojo-warn", text: "Este navegador no incluye síntesis de voz (SpeechSynthesis). Use Chrome, Edge o Safari." }));
        }
      });
      cuerpo.appendChild(sec);
    });
    var ctl = el("div", { "class": "ojo-ctl" });
    [["⏹ Detener todas las lecturas", detener, "ojo-danger"], ["⏸ Pausar", pausar], ["▶ Reanudar", reanudar],
     ["🔈 Probar voz", function () { hablar("Hola. Esta es la voz del sistema Ojo de Tulcán.", { forzar: true }); }]]
      .forEach(function (a) { var b = el("button", { type: "button", "class": "ojo-btn " + (a[2] || ""), text: a[0] }); b.addEventListener("click", a[1]); ctl.appendChild(b); });
    cuerpo.appendChild(ctl);
    cuerpo.appendChild(el("h3", { text: "📜 Transcripción y avisos recientes" }));
    cuerpo.appendChild(el("div", { id: "ojo-hist", "class": "ojo-hist", tabindex: "0", "aria-label": "Historial de lecturas y avisos" }));
    cuerpo.appendChild(el("p", { "class": "ojo-atajos", text: "Atajos: Alt+A abre este panel · Alt+V activa/desactiva la voz · Alt+S o Esc detiene la lectura." }));

    msgBox = el("div", { "class": "ojo-msg", role: "status", "aria-live": "polite" });
    var pie = el("div", { "class": "ojo-pie" });
    var g = el("button", { type: "button", "class": "ojo-btn ojo-primary", text: "💾 Guardar preferencias" });
    var r = el("button", { type: "button", "class": "ojo-btn", text: "↺ Restaurar valores" });
    var x = el("button", { type: "button", "class": "ojo-btn", text: "Cerrar" });
    g.addEventListener("click", guardar);
    r.addEventListener("click", function () { if (W.confirm("¿Restaurar todas las preferencias de accesibilidad a su valor original?")) restaurar(); });
    x.addEventListener("click", cerrarPanel);
    [g, r, x].forEach(function (b) { pie.appendChild(b); });

    var cab = el("div", { "class": "ojo-cab" }, [el("h2", { id: "ojo-a11y-titulo", text: "♿ Accesibilidad" }),
      el("p", { text: "Active solo lo que necesite. Los cambios se aplican al instante." })]);
    var xcab = el("button", { type: "button", "class": "ojo-x2", "aria-label": "Cerrar panel de accesibilidad", text: "✕" });
    xcab.addEventListener("click", cerrarPanel); cab.appendChild(xcab);

    panel = el("div", { id: "ojo-a11y-panel", role: "dialog", "aria-labelledby": "ojo-a11y-titulo", "aria-modal": "false", hidden: "hidden" }, [cab, cuerpo, msgBox, pie]);
    D.body.appendChild(panel);
    llenarVoces(); refrescarPanel(); pintarHistorial();
    panel.addEventListener("keydown", function (e) {          /* trampa de foco ligera */
      if (e.key !== "Tab") return;
      var f = panel.querySelectorAll("button, input, select, [tabindex='0']"); if (!f.length) return;
      var a = f[0], z = f[f.length - 1];
      if (e.shiftKey && D.activeElement === a) { e.preventDefault(); z.focus(); }
      else if (!e.shiftKey && D.activeElement === z) { e.preventDefault(); a.focus(); }
    });
  }
  function refrescarPanel() { for (var k in ctrl) ctrl[k](); }
  function msgPanel(t) { if (msgBox) { msgBox.textContent = t; clearTimeout(timers.msg); timers.msg = setTimeout(function () { msgBox.textContent = ""; }, 7000); } }
  function pintarHistorial() {
    var h = D.getElementById("ojo-hist"); if (!h) return;
    var items = [].concat(historial.map(function (x) { return { h: x.h, t: "🗣️ " + x.t }; }),
                          histAvisos.map(function (x) { return { h: x.h, t: ICONOS[x.n] + ": " + x.t }; }))
                .sort(function (a, b) { return a.h < b.h ? 1 : -1; }).slice(0, 12);
    h.innerHTML = "";
    if (!items.length) h.appendChild(el("p", { text: "Aún no hay lecturas ni avisos." }));
    items.forEach(function (i) { h.appendChild(el("p", { text: i.h + " · " + i.t })); });
  }
  function abrirPanel() {
    if (!panel) construirPanel();
    lastFocus = D.activeElement; panel.hidden = false; panelAbierto = true;
    btn.setAttribute("aria-expanded", "true"); refrescarPanel(); pintarHistorial();
    var f = panel.querySelector("button"); if (f) f.focus();
    if (prefs.voz) hablar("Panel de accesibilidad abierto", { forzar: true });
  }
  function cerrarPanel() {
    if (!panel) return; panel.hidden = true; panelAbierto = false; btn.setAttribute("aria-expanded", "false");
    var ok = lastFocus && lastFocus.focus && lastFocus !== D.body && lastFocus !== D.documentElement && lastFocus.isConnected;
    (ok ? lastFocus : btn).focus();
  }
  function alternarPanel() { panelAbierto ? cerrarPanel() : abrirPanel(); }

  /* ---------- boton permanente + enlace de salto ---------- */
  function construirBoton() {
    btn = el("button", { id: "ojo-a11y-btn", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false",
      "aria-label": "Abrir panel de accesibilidad. Atajo: Alt más A", title: "Accesibilidad (Alt+A)" }, [el("span", { "aria-hidden": "true", text: "♿" }), el("b", { text: " ACCESIBILIDAD" })]);
    btn.addEventListener("click", alternarPanel);
    D.body.appendChild(btn);
    var skip = el("a", { id: "ojo-skip", href: "#", text: "Saltar al contenido principal" });
    skip.addEventListener("click", function (e) { e.preventDefault(); var m = D.querySelector("section[data-testid='stMain'], .stMain, main"); if (m) { m.setAttribute("tabindex", "-1"); m.focus(); } });
    D.body.insertBefore(skip, D.body.firstChild);
  }

  /* ---------- hacer enfocables las tarjetas informativas ---------- */
  function preparar(rootN) {
    (rootN || D).querySelectorAll("[data-a11y]:not([data-a11y-ok])").forEach(function (n) {
      n.setAttribute("data-a11y-ok", "1");
      if (!n.matches("button, a, input, select")) { if (!n.hasAttribute("tabindex")) n.setAttribute("tabindex", "0"); if (!n.hasAttribute("role")) n.setAttribute("role", "group"); }
      if (!n.hasAttribute("aria-label")) n.setAttribute("aria-label", n.getAttribute("data-a11y"));
    });
    D.querySelectorAll("iframe[height='0']").forEach(function (f) { f.setAttribute("aria-hidden", "true"); f.setAttribute("tabindex", "-1"); f.setAttribute("title", "Componente auxiliar sin contenido visible"); });
  }
  var mo = null, moT = null;
  function observar() {
    mo = new MutationObserver(function () { clearTimeout(moT); moT = setTimeout(function () { preparar(); }, 150); });
    mo.observe(D.body, { childList: true, subtree: true });
  }

  /* ---------- arranque ---------- */
  function init() {
    root().setAttribute("lang", "es");
    construirBoton(); aplicar(); preparar(); observar();
    D.addEventListener("mouseover", onOver, true); D.addEventListener("mouseout", onOut, true);
    D.addEventListener("focusin", onFocus, true); D.addEventListener("keydown", onKey, true);
    D.addEventListener("click", onClick, true);
  }
  function destroy() {
    ["ojo-a11y-btn", "ojo-a11y-panel", "ojo-avisos", "ojo-live", "ojo-sub", "ojo-skip"].forEach(function (i) { var n = D.getElementById(i); if (n) n.remove(); });
    D.removeEventListener("mouseover", onOver, true); D.removeEventListener("mouseout", onOut, true);
    D.removeEventListener("focusin", onFocus, true); D.removeEventListener("keydown", onKey, true); D.removeEventListener("click", onClick, true);
    if (mo) mo.disconnect(); detener();
  }
  W.OjoA11y = { version: VERSION, notify: notificar, speak: function (t) { return hablar(t); }, stop: detener, open: abrirPanel,
                prefs: function () { return JSON.parse(JSON.stringify(prefs)); }, set: set, save: guardar, reset: restaurar, destroy: destroy, describe: describir };
  if (D.body) init(); else D.addEventListener("DOMContentLoaded", init);
})();

'''

# =========================================================
# DATOS BASE
# =========================================================
TOTAL_CAMARAS_RED = 48  # valor de demostración

# Coordenadas REFERENCIALES (aproximadas) para el mapa
CAMARAS = {
    "Terminal Terrestre (Av. Julio Robles)": (0.8056, -77.7198),
    "Mercado San Miguel": (0.8135, -77.7178),
    "Avenida Coral y Sucre": (0.8112, -77.7160),
    "Parque Ayora": (0.8120, -77.7172),
    "Frontera Rumichaca": (0.8083, -77.6600),
    "Hospital Luis G. Dávila": (0.8160, -77.7160),
    "Parque de la Independencia": (0.8105, -77.7185),
    "Universidad UPEC": (0.8030, -77.7270),
    "ECU 911 (Base)": (0.8145, -77.7140),
}

TIPOS = {
    "Accidente de Tránsito": ("accidente", "Crítica"),
    "Altercado / Posible Robo": ("robo", "Alta"),
    "Congestión Vehicular Severa": ("congestion", "Media"),
    "Vehículo de Emergencia en Ruta": ("emergencia", "Alta"),
}
ALERT_TXT = {
    "accidente": "ALERTA IA: ACCIDENTE DE TRANSITO",
    "robo": "ALERTA IA: ALTERCADO / COMPORTAMIENTO ANOMALO",
    "congestion": "ALERTA IA: CONGESTION VEHICULAR SEVERA",
    "emergencia": "ALERTA IA: EMERGENCIA - PRIORIDAD VERDE",
}
POSTER_T = {"accidente": 70, "robo": 45, "congestion": 25, "emergencia": 30, "normal": 20}

# ---------------------------------------------------------
# PERFILES: cada cámara tiene su propia escena, calles y tráfico
# ---------------------------------------------------------
PAL = {
    "calido": [(170, 190, 210), (150, 175, 200), (200, 200, 190), (130, 150, 190), (180, 170, 150), (140, 160, 170)],
    "colonial": [(200, 215, 235), (185, 205, 225), (170, 190, 215), (210, 225, 240), (160, 185, 200)],
    "moderno": [(190, 190, 195), (170, 175, 185), (150, 155, 165), (205, 205, 210)],
    "mercado": [(110, 140, 200), (90, 170, 200), (130, 120, 170), (160, 150, 110), (100, 110, 190)],
    "institucional": [(225, 225, 230), (205, 210, 220), (190, 195, 205)],
    "industrial": [(150, 150, 150), (130, 135, 140), (170, 165, 160)],
}
CIELOS = {
    "claro": ((235, 200, 150), (252, 238, 222)),
    "nublado": ((190, 186, 180), (228, 226, 222)),
    "atardecer": ((150, 110, 150), (130, 190, 250)),
}
DEFAULT = dict(tipo="avenida", seed=1, pal="calido", hm=(8, 15), cielo="claro", cruces=[(3.4, 4.8)], dens=1.0,
               sesgo=1.0, fase=0.0, mix={"car": 0.7, "taxi": 0.15, "moto": 0.1, "truck": 0.05}, peatones=6,
               vmax=1.0, cerro=1.0, cerro_col=((176, 158, 135), (110, 130, 105)), nubes=9)


def _p(**kw):
    d = dict(DEFAULT)
    d.update(kw)
    return d


PERFILES = {
    "Terminal Terrestre (Av. Julio Robles)": _p(tipo="terminal", seed=21, pal="calido", hm=(8, 14), cruces=[(3.4, 4.8)],
                                                dens=1.1, sesgo=0.7, mix={"car": .30, "taxi": .25, "bus": .30, "truck": .05, "moto": .10},
                                                peatones=8),
    "Mercado San Miguel": _p(tipo="mercado", seed=8, pal="mercado", hm=(6, 11), cielo="nublado", cruces=[(3.0, 4.2), (8.2, 9.4)],
                             dens=0.9, sesgo=1.2, mix={"car": .25, "taxi": .20, "moto": .35, "truck": .10, "bus": .10},
                             peatones=12, vmax=0.85),
    "Avenida Coral y Sucre": _p(tipo="avenida", seed=33, pal="moderno", hm=(10, 20), cielo="atardecer", cruces=[(3.6, 5.0)],
                                dens=1.3, sesgo=0.6, mix={"car": .55, "taxi": .15, "bus": .10, "truck": .10, "moto": .10},
                                peatones=5, vmax=1.1),
    "Parque Ayora": _p(tipo="parque", seed=14, pal="colonial", hm=(5, 9), cruces=[(4.0, 5.2)], dens=0.6, sesgo=0.8,
                       mix={"car": .55, "taxi": .20, "moto": .20, "bus": .05}, peatones=9, vmax=0.9),
    "Frontera Rumichaca": _p(tipo="frontera", seed=52, pal="industrial", hm=(5, 9), cielo="nublado", cruces=[(5.6, 6.9)],
                             dens=0.8, sesgo=0.5, mix={"truck": .45, "car": .30, "bus": .10, "taxi": .05, "moto": .10},
                             peatones=5, vmax=0.9, cerro=2.2, cerro_col=((150, 150, 140), (95, 120, 100))),
    "Hospital Luis G. Dávila": _p(tipo="hospital", seed=61, pal="institucional", hm=(8, 14), cruces=[(3.6, 4.9)], dens=0.8,
                                  mix={"car": .50, "taxi": .20, "amb": .10, "moto": .10, "bus": .05, "truck": .05}, peatones=7),
    "Parque de la Independencia": _p(tipo="parque", seed=77, pal="colonial", hm=(5, 9), cielo="atardecer",
                                     cruces=[(3.2, 4.4), (8.0, 9.2)], dens=0.7,
                                     mix={"car": .60, "taxi": .20, "moto": .15, "bus": .05}, peatones=10),
    "Universidad UPEC": _p(tipo="universidad", seed=90, pal="moderno", hm=(6, 12), cruces=[(4.2, 5.4)], dens=0.8,
                           mix={"car": .35, "moto": .30, "bus": .15, "taxi": .10, "truck": .10}, peatones=12),
    "ECU 911 (Base)": _p(tipo="institucional", seed=99, pal="institucional", hm=(8, 13), cielo="nublado", cruces=[(3.8, 5.0)],
                         dens=0.6, mix={"car": .45, "patrol": .30, "taxi": .10, "moto": .10, "amb": .05}, peatones=4, fase=1.5),
}

# =========================================================
# MOTOR DE VIDEO SINTÉTICO CCTV (escena en perspectiva)
# =========================================================
W, H = 800, 450
SC = W / 640.0
M = 41.0 * SC            # píxeles por metro a escala s=1
LANE = 3.5 * M           # ancho de carril en px a s=1
HZ = int(H * 0.34)       # horizonte
SPAN = H - HZ
CX = W // 2
FPS = 12
FONT = cv2.FONT_HERSHEY_SIMPLEX
PALETTE = [(228, 228, 230), (170, 170, 176), (36, 36, 40), (40, 40, 150), (125, 70, 30),
           (110, 112, 118), (40, 200, 235), (60, 120, 60), (190, 190, 195), (30, 60, 110)]
BUS_COL = [(40, 40, 150), (125, 70, 30), (60, 120, 60), (30, 60, 110), (150, 110, 40)]


def sx(u, s):
    return CX + u * LANE * s


def sy(s):
    return HZ + s * SPAN


def ud(u, d):
    s = 1.0 / d
    return sx(u, s), sy(s)


def quad_ud(u0, u1, d0, d1):
    s0, s1 = 1.0 / d0, 1.0 / d1
    return [(sx(u0, s0), sy(s0)), (sx(u1, s0), sy(s0)), (sx(u1, s1), sy(s1)), (sx(u0, s1), sy(s1))]


def ascii_(txt):
    return unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()


def put(img, text, org, scale=0.45, color=(255, 255, 255), thick=1):
    cv2.putText(img, text, org, FONT, scale, (0, 0, 0), thick + 2, cv2.LINE_AA)
    cv2.putText(img, text, org, FONT, scale, color, thick, cv2.LINE_AA)


def _poly(img, pts, color):
    cv2.fillConvexPoly(img, np.array(pts, np.int32), tuple(int(v) for v in np.clip(color, 0, 255)))


def _strip(img, u0, u1, d0, d1, color):
    s0, s1 = 1.0 / d0, 1.0 / d1
    _poly(img, [(sx(u0, s0), sy(s0)), (sx(u1, s0), sy(s0)), (sx(u1, s1), sy(s1)), (sx(u0, s1), sy(s1))], color)


def _spr(img, u, d, wm, hm, y0, color):
    """Sprite rectangular (cartel) con base en (u, d), ancho/alto en metros y altura y0 sobre el suelo."""
    s = 1.0 / d
    x, y = sx(u, s), sy(s)
    p = M * s
    x1, x2 = int(x - wm / 2 * p), int(x + wm / 2 * p)
    y2 = int(y - y0 * p)
    y1 = int(y - (y0 + hm) * p)
    y2 = max(y2, y1 + 1)
    cv2.rectangle(img, (x1, y1), (max(x2, x1 + 1), y2), tuple(int(c) for c in color), -1)
    return x1, y1, x2, y2


def _texto_caja(img, txt, box, color=(255, 255, 255)):
    x1, y1, x2, y2 = box
    (tw, th), _ = cv2.getTextSize(txt, FONT, 1.0, 1)
    sc = min(0.85 * (x2 - x1) / max(tw, 1), 0.7 * (y2 - y1) / max(th, 1))
    if sc < 0.2:
        return
    (tw, th), _ = cv2.getTextSize(txt, FONT, sc, 1)
    cv2.putText(img, txt, (int((x1 + x2 - tw) / 2), int((y1 + y2 + th) / 2)), FONT, sc, color, 1, cv2.LINE_AA)


@st.cache_resource(show_spinner=False)
def assets():
    rng = np.random.default_rng(5)
    luma = rng.normal(0, 1, (4, H, W, 1))
    chroma = rng.normal(0, 0.35, (4, H, W, 3))
    noise = (luma + chroma).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    vig = (1.0 - 0.38 * r2 / 2.0).clip(0.55, 1.0)[..., None].astype(np.float32)
    return noise, vig


def _facade(img, side, rng, lit, prof, walls):
    u = side * 3.6
    pal = PAL[prof["pal"]]
    shops = [(60, 90, 200), (50, 150, 90), (180, 120, 40), (80, 80, 170), (60, 170, 200)]
    sky = np.array(CIELOS[prof["cielo"]][1], np.float32)
    h0, h1 = prof["hm"]
    cruces = prof["cruces"]
    d = 0.7
    wall = False
    while d < 40:
        gap = next((b for a, b in cruces if a - 1e-6 <= d < b - 1e-6), None)
        if gap is not None:
            d = gap
            wall = True
            continue
        L = rng.uniform(0.9, 1.8)
        for a, b in cruces:
            if d < a < d + L:
                L = max(0.3, a - d)
        d2 = d + L
        hm = rng.uniform(h0, h1)
        s1, s2 = 1.0 / d, 1.0 / d2
        x1, x2 = sx(u, s1), sx(u, s2)
        y1, y2 = sy(s1), sy(s2)
        haze = min(0.65, d / 45.0)
        col = np.array(pal[int(rng.integers(len(pal)))], np.float32)
        col = col * (1 - haze) + sky * haze
        if wall:  # muro frontal del edificio que queda al otro lado de la calle transversal
            xo = sx(side * 16, s1)
            top = y1 - hm * M * s1
            _poly(img, [(x1, y1), (xo, y1), (xo, top), (x1, top)], col * 0.9)
            for f in range(1, int(hm // 3.2) + 1):
                for k in range(14):
                    wu = 4.0 + k * 0.8
                    xa, xb = sx(side * wu, s1), sx(side * (wu + 0.35), s1)
                    ylo, yhi = y1 - (f * 3.2 + 0.2) * M * s1, y1 - (f * 3.2 + 1.9) * M * s1
                    q = [(xa, ylo), (xb, ylo), (xb, yhi), (xa, yhi)]
                    wc = np.array((128, 112, 92), np.float32) * (1 - haze) + sky * haze
                    _poly(img, q, wc)
                    if rng.random() < 0.4:
                        lit.append((q, (95, 195, 250)))
            walls.append((side, d, hm))
            wall = False
        _poly(img, [(x1, y1), (x2, y2), (x2, y2 - hm * M * s2), (x1, y1 - hm * M * s1)], col)
        cv2.line(img, (int(x1), int(y1)), (int(x1), int(y1 - hm * M * s1)), tuple(int(v * 0.6) for v in col), 1)
        _poly(img, [(x1, y1 - hm * M * s1), (x2, y2 - hm * M * s2), (x2, y2 - (hm + 0.5) * M * s2), (x1, y1 - (hm + 0.5) * M * s1)], col * 0.75)
        shop_col = np.array(shops[int(rng.integers(len(shops)))], np.float32) * (1 - haze) + sky * haze
        da, db = d + L * 0.1, d + L * 0.9
        sa, sb = 1.0 / da, 1.0 / db
        pts = [(sx(u, sa), sy(sa) - 0.3 * M * sa), (sx(u, sb), sy(sb) - 0.3 * M * sb),
               (sx(u, sb), sy(sb) - 3.0 * M * sb), (sx(u, sa), sy(sa) - 3.0 * M * sa)]
        _poly(img, pts, shop_col)
        lit.append((pts, (130, 205, 255)))
        floors = int(hm // 3.2)
        cols = max(2, int(L / 0.22))
        for f in range(1, floors):
            for c in range(cols):
                la, lb = d + L * (c + 0.2) / cols, d + L * (c + 0.75) / cols
                sa, sb = 1.0 / la, 1.0 / lb
                y_lo, y_hi = f * 3.2 + 0.8, f * 3.2 + 2.5
                q = [(sx(u, sa), sy(sa) - y_lo * M * sa), (sx(u, sb), sy(sb) - y_lo * M * sb),
                     (sx(u, sb), sy(sb) - y_hi * M * sb), (sx(u, sa), sy(sa) - y_hi * M * sa)]
                wc = np.array((128, 112, 92), np.float32) * (1 - haze) + sky * haze
                _poly(img, q, wc)
                if rng.random() < 0.45:
                    lit.append((q, (95, 195, 250)))
        d = d2 + rng.uniform(0.0, 0.05)


def _arbol(img, x, y, s):
    cv2.line(img, (x, y), (x, int(y - 3.0 * M * s)), (30, 50, 70), max(1, int(0.3 * M * s)))
    for ox, oy, r in ((0, -4.2, 1.8), (-0.9, -3.6, 1.3), (0.9, -3.6, 1.3)):
        cv2.circle(img, (int(x + ox * M * s), int(y + oy * M * s)), max(2, int(r * M * s)), (52, 110, 58), -1, cv2.LINE_AA)
    cv2.circle(img, (int(x + 0.4 * M * s), int(y - 4.6 * M * s)), max(2, int(1.1 * M * s)), (70, 140, 76), -1, cv2.LINE_AA)


def _props(img, prof, walls):
    """Elementos propios de cada lugar (paraderos, puestos, barreras, carteles...)."""
    tipo = prof["tipo"]
    cr = prof["cruces"]
    a0, b0 = cr[0]
    rng = np.random.default_rng(prof["seed"] + 5)

    def inb(d, m=0.25):
        return any(a - m <= d <= b + m for a, b in cr)

    if tipo == "terminal":
        for u, d in ((2.95, a0 - 1.3), (-2.95, cr[-1][1] + 2.2)):
            _spr(img, u, d, 0.12, 2.5, 0, (60, 60, 60))
            _spr(img, u, d, 3.2, 1.7, 0.6, (175, 195, 170))
            _spr(img, u, d, 3.4, 0.25, 2.5, (110, 70, 35))
        _spr(img, -3.0, a0 - 0.9, 0.12, 3.6, 0, (70, 70, 75))
        box = _spr(img, -3.0, a0 - 0.9, 3.2, 1.1, 3.6, (150, 80, 20))
        _texto_caja(img, "TERMINAL", box)
    elif tipo == "mercado":
        cols = [(60, 60, 220), (40, 170, 230), (60, 180, 70), (200, 120, 40), (150, 60, 160)]
        k = 0
        for d in np.arange(1.1, 15, 1.15):
            if inb(d, 0.35):
                continue
            side = 1 if k % 2 else -1
            u = side * 3.0
            x, y = ud(u, d)
            p = M / d
            _spr(img, u, d, 0.08, 2.0, 0, (60, 60, 60))
            cv2.ellipse(img, (int(x), int(y - 2.1 * p)), (max(2, int(1.0 * p)), max(1, int(0.4 * p))), 0, 180, 360, cols[k % 5], -1)
            _spr(img, u, d, 0.9, 0.5, 0, (70, 110, 160))
            _spr(img, u, d, 0.7, 0.3, 0.5, (60, 160, 90))
            k += 1
    elif tipo == "frontera":
        d = b0 + 1.4
        _spr(img, 2.9, d, 2.4, 2.6, 0, (235, 235, 235))
        _spr(img, 2.9, d, 1.4, 0.8, 1.3, (90, 70, 50))
        _spr(img, 2.9, d, 2.9, 0.3, 2.6, (150, 90, 40))
        x, y = ud(2.0, d)
        p = M / d
        for k in range(6):  # barrera levantada
            c = (40, 40, 220) if k % 2 == 0 else (240, 240, 240)
            pa = (int(x - k * 0.30 * p), int(y - (0.6 + k * 0.62) * p))
            pb = (int(x - (k + 1) * 0.30 * p), int(y - (0.6 + (k + 1) * 0.62) * p))
            cv2.line(img, pa, pb, c, max(2, int(0.18 * p)))
        _spr(img, 0.0, 10.5, 15.0, 1.3, 5.4, (150, 90, 30))
        _spr(img, -2.4, 10.5, 0.2, 5.4, 0, (80, 80, 80))
        _spr(img, 2.4, 10.5, 0.2, 5.4, 0, (80, 80, 80))
        for u in (-2.9, 2.9):  # banderas
            _spr(img, u, 12.5, 0.08, 5.0, 0, (200, 200, 200))
            for k, c in enumerate(((40, 220, 240), (160, 60, 30), (40, 40, 200))):
                _spr(img, u + 0.25, 12.5, 0.9, 0.35, 4.2 + k * 0.35, c)
    elif tipo == "hospital":
        w = next((w for w in walls if w[0] == -1), None)
        if w is not None:
            box = _spr(img, -8.0, w[1], 5.0, 4.0, 2.5, (245, 245, 245))
            xc, yc = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
            ww = max(2, (box[2] - box[0]) // 8)
            hh = max(2, (box[3] - box[1]) // 3)
            cv2.rectangle(img, (xc - ww, yc - hh), (xc + ww, yc + hh), (40, 40, 210), -1)
            cv2.rectangle(img, (xc - hh, yc - ww), (xc + hh, yc + ww), (40, 40, 210), -1)
        _spr(img, 3.0, a0 - 1.2, 0.1, 3.0, 0, (80, 80, 80))
        box = _spr(img, 3.0, a0 - 1.2, 1.2, 1.2, 3.0, (200, 120, 30))
        _texto_caja(img, "H", box)
    elif tipo == "universidad":
        ds = [d for d in np.arange(0.8, 18, 0.3) if not inb(d, 0.1)]
        for d in ds:
            x, y = ud(3.3, d)
            p = M / d
            cv2.line(img, (int(x), int(y)), (int(x), int(y - 1.7 * p)), (70, 70, 80), 1)
        for d0, d1 in zip(ds[:-1], ds[1:]):
            if d1 - d0 > 0.35:
                continue
            (xa, ya), (xb, yb) = ud(3.3, d0), ud(3.3, d1)
            for hgt in (1.7, 0.9):
                cv2.line(img, (int(xa), int(ya - hgt * M / d0)), (int(xb), int(yb - hgt * M / d1)), (70, 70, 80), 1)
        w = next((w for w in walls if w[0] == -1), None)
        if w is not None:
            box = _spr(img, -8.0, w[1], 6.0, 1.6, 3.0, (120, 60, 20))
            _texto_caja(img, "UPEC", box, (60, 220, 240))
    elif tipo == "institucional":
        d = 15.0
        x, y = ud(-4.6, d)
        p = M / d
        for dx in (-0.8, 0.8):
            cv2.line(img, (int(x + dx * p), int(y)), (int(x), int(y - 16 * p)), (90, 90, 100), 1)
        for k in range(1, 8):
            hh = k * 2.0
            wd = 0.8 * (1 - hh / 16)
            cv2.line(img, (int(x - wd * p), int(y - hh * p)), (int(x + wd * p), int(y - (hh + 1.0) * p)), (90, 90, 100), 1)
        cv2.circle(img, (int(x), int(y - 16 * p)), 2, (40, 40, 255), -1)
        w = next((w for w in walls if w[0] == 1), None)
        if w is not None:
            box = _spr(img, 8.0, w[1], 6.0, 1.7, 3.0, (245, 245, 245))
            _texto_caja(img, "ECU 911", box, (40, 40, 210))
    elif tipo == "avenida":
        for u, d in ((3.15, b0 + 1.6), (-3.15, b0 + 4.6)):
            _spr(img, u, d, 0.15, 4.6, 0, (70, 70, 75))
            box = _spr(img, u, d, 3.4, 1.9, 4.6, (60, 170, 220))
            _texto_caja(img, "AV. CORAL", box)
    elif tipo == "parque":
        k = 0
        for d in np.arange(1.0, 16, 1.7):
            if inb(d, 0.3):
                continue
            u = (1 if k % 2 else -1) * 2.95
            _spr(img, u, d, 1.4, 0.12, 0.45, (60, 90, 120))
            _spr(img, u, d, 1.4, 0.4, 0.6, (60, 90, 120))
            _spr(img, u, d, 1.3, 0.4, 0.0, (40, 40, 40))
            k += 1
        for d in np.arange(1.6, 16, 2.2):
            if inb(d, 0.3):
                continue
            for side in (-1, 1):
                x, y = ud(side * 3.3, d)
                _arbol(img, int(x), int(y), 1.0 / d)


@st.cache_resource(show_spinner=False)
def build_background(night, cam):
    prof = PERFILES[cam]
    cr = prof["cruces"]
    rng = np.random.default_rng(prof["seed"])
    img = np.zeros((H, W, 3), np.uint8)

    # cielo
    top, bot = [np.array(c, np.float32) for c in CIELOS[prof["cielo"]]]
    t = np.linspace(0, 1, HZ)[:, None, None]
    img[:HZ] = (top * (1 - t) + bot * t).astype(np.uint8)
    clouds = np.zeros((HZ, W), np.float32)
    for _ in range(prof["nubes"]):
        cv2.ellipse(clouds, (int(rng.integers(0, W)), int(rng.integers(5, HZ - 30))),
                    (int(rng.integers(40, 110)), int(rng.integers(8, 20))), 0, 0, 360, 1.0, -1)
    clouds = cv2.GaussianBlur(clouds, (0, 0), 12)[..., None] * 0.55
    img[:HZ] = (img[:HZ] * (1 - clouds) + 255 * clouds).astype(np.uint8)

    # cerros
    k = prof["cerro"]
    xs = np.arange(0, W + 1, 8)
    ph = prof["seed"] * 0.37
    far = HZ - 26 * SC * k - 16 * SC * k * np.sin(xs * 0.011 + 1.0 + ph) - 9 * SC * k * np.sin(xs * 0.037 + 2.0)
    near = HZ - 10 * SC * k - 9 * SC * k * np.sin(xs * 0.017 + 0.3 + ph) - 4 * SC * np.sin(xs * 0.09)
    for ridge, colr in ((far, prof["cerro_col"][0]), (near, prof["cerro_col"][1])):
        pts = np.vstack([np.c_[xs, ridge], [[W, HZ + 2], [0, HZ + 2]]]).astype(np.int32)
        cv2.fillPoly(img, [pts], colr)

    # suelo / asfalto
    ground = 88 + cv2.GaussianBlur(rng.normal(0, 7, (H - HZ, W)).astype(np.float32), (0, 0), 1.2)
    img[HZ:] = np.clip(ground, 0, 255)[..., None].astype(np.uint8)

    # aceras, bordillo y calzada
    _strip(img, -3.7, -2.0, 0.5, 80, (158, 160, 158))
    _strip(img, 2.0, 3.7, 0.5, 80, (158, 160, 158))
    if prof["tipo"] == "parque":
        _strip(img, -3.7, -2.7, 0.5, 80, (62, 125, 66))
        _strip(img, 2.7, 3.7, 0.5, 80, (62, 125, 66))
    _strip(img, -2.0, 2.0, 0.5, 80, (76, 76, 80))
    _strip(img, -2.13, -2.0, 0.5, 80, (196, 196, 196))
    _strip(img, 2.0, 2.13, 0.5, 80, (196, 196, 196))
    for dj in np.arange(0.7, 20, 0.34):
        _strip(img, -3.7, -2.13, dj, dj + 0.012 * dj, (122, 124, 122))
        _strip(img, 2.13, 3.7, dj, dj + 0.012 * dj, (122, 124, 122))

    # manchas / parches de asfalto
    for _ in range(14):
        u, d = rng.uniform(-1.9, 1.9), rng.uniform(1.0, 9.0)
        s = 1.0 / d
        cv2.ellipse(img, (int(sx(u, s)), int(sy(s))), (int(rng.uniform(0.3, 0.9) * M * s) + 1, int(rng.uniform(0.08, 0.2) * M * s) + 1),
                    0, 0, 360, (66, 66, 70), -1)

    # marcas viales de la vía principal
    _strip(img, -0.05, -0.02, 0.5, 80, (40, 200, 235))
    _strip(img, 0.02, 0.05, 0.5, 80, (40, 200, 235))
    for u in (-1.0, 1.0):
        dd = 0.6
        while dd < 40:
            _strip(img, u - 0.025, u + 0.025, dd, dd + 0.2 * dd * 0.35 + 0.1, (215, 215, 215))
            dd += 0.8
    _strip(img, -1.94, -1.9, 0.5, 80, (215, 215, 215))
    _strip(img, 1.9, 1.94, 0.5, 80, (215, 215, 215))

    # calles transversales (cruces)
    for a, b in cr:
        w = b - a
        _strip(img, -40, 40, a, b, (76, 76, 80))
        dm = a + 0.5 * w
        u = -30.0
        while u < 30:
            _strip(img, u, u + 0.45, dm - 0.045, dm + 0.045, (40, 200, 235))
            u += 0.9
        _strip(img, -40, 40, a + 0.01, a + 0.03, (215, 215, 215))
        _strip(img, -40, 40, b - 0.03, b - 0.01, (215, 215, 215))
        for kk in range(-8, 8):  # pasos cebra a ambos lados del cruce
            u0 = kk * 0.25 + 0.02
            _strip(img, u0, u0 + 0.13, a - 0.30, a - 0.05, (205, 205, 205))
            _strip(img, u0, u0 + 0.13, b + 0.05, b + 0.30, (205, 205, 205))
        _strip(img, 0.0, 2.0, a - 0.38, a - 0.34, (225, 225, 225))        # pare carriles que se alejan
        _strip(img, -2.0, 0.0, b + 0.34, b + 0.38, (225, 225, 225))       # pare carriles que se acercan
        _strip(img, -2.58, -2.5, a + 0.02, dm - 0.02, (225, 225, 225))    # pare transversal (izq)
        _strip(img, 2.5, 2.58, dm + 0.02, b - 0.02, (225, 225, 225))      # pare transversal (der)

    lit = []
    walls = []
    _facade(img, -1, np.random.default_rng(prof["seed"] + 3), lit, prof, walls)
    _facade(img, 1, np.random.default_rng(prof["seed"] + 4), lit, prof, walls)

    def inb(d, m=0.2):
        return any(a - m <= d <= b + m for a, b in cr)

    # árboles y postes de alumbrado
    props = []
    for i, d in enumerate([1.5, 2.3, 3.4, 5.0, 7.5, 11.0, 16.0]):
        if not inb(d):
            props.append((d, "lamp", -1 if i % 2 else 1))
    tree_d = [1.9, 2.9, 4.2, 6.2, 9.0, 13.0] if prof["tipo"] != "parque" else [1.9, 3.6, 5.6, 7.9, 10.5, 14.0]
    for i, d in enumerate(tree_d):
        if not inb(d, 0.3):
            props.append((d, "tree", 1 if i % 2 else -1))
    props.sort(key=lambda p: -p[0])
    lamps = []
    for d, kind, side in props:
        s = 1.0 / d
        u = side * 2.55 if kind == "lamp" else side * 2.95
        x, y = int(sx(u, s)), int(sy(s))
        if kind == "tree":
            _arbol(img, x, y, s)
        else:
            tp = int(y - 7.0 * M * s)
            cv2.line(img, (x, y), (x, tp), (70, 72, 76), max(1, int(0.2 * M * s)))
            hx = int(x - side * 1.4 * M * s)
            cv2.line(img, (x, tp), (hx, tp), (70, 72, 76), max(1, int(0.12 * M * s)))
            cv2.ellipse(img, (hx, tp), (max(2, int(0.35 * M * s)), max(1, int(0.12 * M * s))), 0, 0, 360, (215, 225, 230), -1)
            lamps.append((hx, tp, int(sx(side * 1.2, s)), int(y), s))

    _props(img, prof, walls)

    if night:
        img = (img.astype(np.float32) * np.array([0.55, 0.42, 0.32], np.float32)).astype(np.uint8)
        for pts, colr in lit:
            cv2.fillConvexPoly(img, np.array(pts, np.int32), colr if colr != (130, 205, 255) else (110, 185, 235))
        glow = np.zeros_like(img)
        for hx, tp, gx, gy, s in lamps:
            cv2.circle(glow, (hx, tp), max(3, int(0.9 * M * s)), (150, 215, 255), -1)
            cv2.ellipse(glow, (gx, gy), (max(4, int(5.0 * M * s)), max(2, int(1.1 * M * s))), 0, 0, 360, (55, 110, 150), -1)
        img = cv2.add(img, cv2.GaussianBlur(glow, (0, 0), 8 * SC))
    return img


# =========================================================
# SIMULADOR DE TRÁFICO + SEMÁFOROS CON SENSORES
# =========================================================
# Vía principal: 4 carriles (Ecuador conduce por la derecha).
#   u = -1.5, -0.5 -> vehículos que SE ACERCAN a la cámara (izquierda de la imagen)
#   u = +0.5, +1.5 -> vehículos que SE ALEJAN (derecha de la imagen)
# Cada cruce tiene una calle transversal con 2 carriles (este / oeste).
D_MIN, D_MAX = 0.6, 16.0
STOP_U = 2.5
GAP = {"main": 0.3, "cross": 0.4}
ACEL = {"main": (0.7, 1.8), "cross": (0.5, 1.2)}   # (aceleración, frenado)
V_TIPOS = {
    "car":    dict(len=0.8, lenc=1.3, Lm=4.4, w=1.9, h=1.5, vf=1.00, peso=1.0),
    "taxi":   dict(len=0.8, lenc=1.3, Lm=4.4, w=1.9, h=1.5, vf=1.05, peso=1.0),
    "patrol": dict(len=0.8, lenc=1.3, Lm=4.6, w=1.9, h=1.5, vf=1.10, peso=1.0),
    "amb":    dict(len=1.0, lenc=1.6, Lm=5.6, w=2.0, h=2.2, vf=1.20, peso=1.0),
    "bus":    dict(len=1.7, lenc=3.0, Lm=10.5, w=2.5, h=3.1, vf=0.85, peso=1.8),
    "truck":  dict(len=1.5, lenc=2.4, Lm=8.0, w=2.4, h=3.2, vf=0.80, peso=1.4),
    "moto":   dict(len=0.5, lenc=0.7, Lm=2.0, w=0.8, h=1.5, vf=1.15, peso=0.6),
}
NOMBRES = {"car": "VEH", "taxi": "TAXI", "patrol": "PATRULLA", "amb": "AMBULANCIA", "bus": "BUS", "truck": "CAMION", "moto": "MOTO"}
SEM_COL = {"verde": (120, 255, 120), "ambar": (0, 215, 255), "rojo": (80, 80, 255)}


class Semaforo:
    """Controlador de un cruce. Fase 'P' = vía principal, 'C' = calle transversal.
    Modo adaptativo: usa la demanda medida por los sensores para dar el verde a la vía con más tráfico."""
    MIN_V, MAX_V, AMBAR, TODO_ROJO, FIJO = 6.0, 20.0, 2.0, 1.0, 12.0

    def __init__(self, modo, nombre, fase0="P"):
        self.modo, self.nombre, self.fase = modo, nombre, fase0
        self.estado, self.t, self.sig = "verde", 0.0, None
        self.dem = {"P": 0.0, "C": 0.0}
        self.motivo = ""

    def estado_de(self, g):
        if self.fase == g and self.estado == "verde":
            return "verde"
        if self.fase == g and self.estado == "ambar":
            return "ambar"
        return "rojo"

    def update(self, dt, dem, urg=None):
        self.t += dt
        self.dem = dem
        otra = "C" if self.fase == "P" else "P"
        if self.estado == "verde":
            cambiar, mot = False, ""
            if self.modo == "fijo":
                cambiar, mot = self.t >= self.FIJO, "ciclo fijo"
            elif urg:
                if urg != self.fase and self.t >= 1.0:
                    cambiar, mot = True, "preempcion: vehiculo de emergencia"
            elif self.t >= self.MIN_V:
                if dem[otra] > 0 and dem[self.fase] <= 0.01:
                    cambiar, mot = True, "no hay vehiculos en la via con verde"
                elif dem[otra] > dem[self.fase] * 1.3 + 1.0:
                    cambiar, mot = True, f"mayor demanda ({dem[otra]:.1f} vs {dem[self.fase]:.1f})"
                elif self.t >= self.MAX_V and dem[otra] > 0:
                    cambiar, mot = True, "verde maximo alcanzado"
            if cambiar:
                self.estado, self.t, self.sig, self.motivo = "ambar", 0.0, otra, mot
        elif self.estado == "ambar":
            if self.t >= self.AMBAR:
                self.estado, self.t = "rojo", 0.0
        else:
            if self.t >= self.TODO_ROJO:
                self.fase, self.estado, self.t = self.sig, "verde", 0.0
                return f"{self.nombre}: verde para {'via principal' if self.fase == 'P' else 'calle transversal'} ({self.motivo})"
        return None


class Carril:
    def __init__(self, kind, grupo, largo, u=0.0, d=0.0, away=True, dr=1, inter=0, hw=0.0, cu0=0.0, vs=1.0):
        self.kind, self.grupo, self.largo = kind, grupo, largo
        self.u, self.d, self.away, self.dr, self.inter, self.hw, self.cu0, self.vs = u, d, away, dr, inter, hw, cu0, vs
        self.stops = []     # (p_pare, p_salida_caja, id_cruce)
        self.veh = []       # veh[0] = líder
        self.rng = None


class Veh:
    __slots__ = ("pos", "v", "tipo", "color", "len", "vmax", "brake", "wait", "id")


class Sim:
    def __init__(self, prof, esc, modo, seed=0):
        self.prof, self.esc, self.modo, self.t = prof, esc, modo, 0.0
        self.cruces = prof["cruces"]
        self.sem = [Semaforo(modo, f"S{i + 1}", "P" if (i + int(prof["fase"])) % 2 == 0 else "C") for i in range(len(self.cruces))]
        self.lanes, self.eventos, self.hist = [], [], []
        self.salidos, self.espera_acum, self.cola_max, self.n_id = 0, 0.0, 0, 0
        self.next_amb = 0.0
        self.k_main = self.k_cross = 1.0
        mix = prof["mix"]
        tot = sum(mix.values())
        self.mix_t = list(mix)
        self.mix_c = np.cumsum([mix[k] / tot for k in self.mix_t])
        idx = 0
        for u, away in ((0.5, True), (1.5, True), (-0.5, False), (-1.5, False)):
            if esc == "accidente" and u == 0.5:
                continue   # ese carril lo ocupa el choque
            ln = Carril("main", "P", D_MAX - D_MIN, u=u, away=away)
            for i, (a, b) in enumerate(self.cruces):
                if away:
                    ln.stops.append((a - 0.38 - D_MIN, b - D_MIN, i))
                else:
                    ln.stops.append((D_MAX - (b + 0.38), D_MAX - a, i))
            ln.stops.sort()
            ln.rng = np.random.default_rng(seed * 31 + idx)
            idx += 1
            self.lanes.append(ln)
        for i, (a, b) in enumerate(self.cruces):
            w = b - a
            for dr, frac in ((1, 0.27), (-1, 0.73)):
                dm = a + frac * w
                cu0 = 2.35 * dm + 1.0
                ln = Carril("cross", "C", 2 * cu0, d=dm, dr=dr, inter=i, hw=0.16 * w, cu0=cu0, vs=max(1.0, dm / 3.8))
                ln.stops.append((cu0 - STOP_U, cu0 + 2.15, i))
                ln.rng = np.random.default_rng(seed * 31 + idx)
                idx += 1
                self.lanes.append(ln)

    # ---------------- sensores ----------------
    def demanda(self, i):
        dem, urg = {"P": 0.0, "C": 0.0}, None
        for ln in self.lanes:
            for ps, pe, ii in ln.stops:
                if ii != i:
                    continue
                zona = 5.0 if ln.kind == "main" else 4.0
                for v in ln.veh:
                    dist = ps - v.pos
                    if -0.05 <= dist <= zona:
                        peso = V_TIPOS[v.tipo]["peso"] * (1.0 if v.v > 0.25 else 1.8)
                        if ln.grupo == "C":
                            peso *= 1.6   # la calle transversal tiene la mitad de carriles: se pondera
                        dem[ln.grupo] += peso
                    if v.tipo == "amb" and -0.05 <= dist <= 7.0:
                        urg = ln.grupo
        return dem, urg

    def loops(self):
        out = []
        for ln in self.lanes:
            for ps, pe, ii in ln.stops:
                z0, z1 = ps - 1.35, ps - 0.4
                lit = any(v.pos > z0 and v.pos - v.len < z1 for v in ln.veh)
                out.append((ln, z0, z1, lit))
        return out

    # ---------------- dinámica ----------------
    def _tipo(self, r):
        k = int(np.searchsorted(self.mix_c, r))
        return self.mix_t[min(k, len(self.mix_t) - 1)]

    def _nuevo(self, ln, tipo, r3, r4):
        info = V_TIPOS[tipo]
        v = Veh()
        v.tipo = tipo
        v.len = info["len"] if ln.kind == "main" else info["lenc"]
        if tipo == "taxi":
            v.color = (40, 200, 235)
        elif tipo == "patrol":
            v.color = (232, 232, 236)
        elif tipo == "amb":
            v.color = (236, 236, 240)
        elif tipo == "bus":
            v.color = BUS_COL[int(r3 * len(BUS_COL))]
        else:
            v.color = PALETTE[int(r3 * len(PALETTE))]
        base = 1.5 if ln.kind == "main" else 0.9 * ln.vs
        slow = 0.7 if (self.esc == "congestion" and ln.kind == "main") else 1.0
        v.vmax = base * info["vf"] * (0.9 + 0.2 * r4) * self.prof["vmax"] * slow
        v.v, v.brake, v.wait = v.vmax * 0.8, False, 0.0
        self.n_id += 1
        v.id = f"V{self.n_id}"
        return v

    def _spawn(self, ln, dt):
        if ln.kind == "main":
            rate = 0.26 * self.prof["dens"] * self.k_main * (2.4 if self.esc == "congestion" else 1.0)
        else:
            rate = 0.26 * self.prof["dens"] * self.k_cross * self.prof["sesgo"] * ln.vs
        r1, r2, r3, r4 = ln.rng.random(4)
        if r1 >= rate * dt:
            return
        tipo = self._tipo(r2)
        self._colocar(ln, tipo, r3, r4)

    def _colocar(self, ln, tipo, r3, r4):
        L = V_TIPOS[tipo]["len" if ln.kind == "main" else "lenc"]
        if ln.veh and ln.veh[-1].pos - ln.veh[-1].len < L + 0.4:
            return False
        v = self._nuevo(ln, tipo, r3, r4)
        v.pos = L
        if ln.veh:
            v.v = min(v.v, ln.veh[-1].v)
        ln.veh.append(v)
        return True

    def _mover(self, ln, dt):
        a_max, b_max = ACEL[ln.kind]
        if ln.kind == "cross":
            a_max, b_max = a_max * ln.vs, b_max * ln.vs
        prev = None
        for v in ln.veh:
            vt = v.vmax
            if prev is not None:
                gap = prev.pos - prev.len - v.pos - GAP[ln.kind]
                vt = min(vt, max(0.0, gap) / 0.8)
            for ps, pe, ii in ln.stops:
                if v.pos > ps + 0.25:
                    continue
                sm = self.sem[ii]
                est = sm.estado_de(ln.grupo)
                dist = ps - v.pos
                if est == "verde":
                    parar = bool(prev is not None and prev.pos > ps and prev.v < 0.3 and (prev.pos - prev.len) < pe + v.len + 0.2)
                elif est == "ambar":
                    parar = dist > v.v * v.v / (2 * b_max * 0.8) + 0.12
                else:
                    parar = True
                if parar:
                    vt = min(vt, math.sqrt(max(0.0, 2 * 0.8 * b_max * max(0.0, dist - 0.03))))
                break
            if vt > v.v:
                v.v = min(vt, v.v + a_max * dt)
            else:
                v.v = max(vt, v.v - b_max * dt)
            v.brake = vt < v.v - 0.03 or v.v < 0.12
            newpos = v.pos + v.v * dt
            if prev is not None:
                newpos = min(newpos, prev.pos - prev.len - 0.05)
            v.pos = max(v.pos, newpos)
            if v.v < 0.1:
                v.wait += dt
            prev = v
        while ln.veh and ln.veh[0].pos - ln.veh[0].len > ln.largo:
            v = ln.veh.pop(0)
            self.salidos += 1
            self.espera_acum += v.wait

    def step(self, dt):
        self.t += dt
        ang = 2 * math.pi * self.t / 70.0 + self.prof["fase"]
        self.k_main, self.k_cross = 1.0 + 0.7 * math.sin(ang), 1.0 + 0.7 * math.cos(ang)
        for i, sm in enumerate(self.sem):
            dem, urg = self.demanda(i)
            ev = sm.update(dt, dem, urg if self.modo == "adaptativo" else None)
            if ev:
                self.eventos.append((self.t, ev))
        if self.esc == "emergencia" and self.t >= self.next_amb:
            ln = next((l for l in self.lanes if l.kind == "main" and not l.away and l.u == -0.5), None)
            if ln is not None and self._colocar(ln, "amb", 0.5, 0.9):
                self.next_amb = self.t + 18.0
        for ln in self.lanes:
            self._spawn(ln, dt)
        for ln in self.lanes:
            self._mover(ln, dt)
        parados = sum(1 for ln in self.lanes for v in ln.veh if v.v < 0.15)
        self.cola_max = max(self.cola_max, parados)
        if int(self.t) != int(self.t - dt) and self.sem:
            sm = self.sem[0]
            self.hist.append(dict(t=int(self.t), P=sm.dem["P"], C=sm.dem["C"], verde_P=1 if sm.estado_de("P") == "verde" else 0))

    def precalentar(self, seg):
        for _ in range(int(seg * FPS)):
            self.step(1.0 / FPS)
        self.eventos.clear()
        self.hist.clear()
        self.salidos, self.espera_acum, self.cola_max, self.t = 0, 0.0, 0, 0.0
        for ln in self.lanes:
            for v in ln.veh:
                v.wait = 0.0

    def resumen(self):
        pres = [v for ln in self.lanes for v in ln.veh]
        n = self.salidos + len(pres)
        esp = (self.espera_acum + sum(v.wait for v in pres)) / max(1, n)
        return dict(espera=esp, cola_max=self.cola_max, atendidos=self.salidos, caudal=self.salidos / max(self.t / 60.0, 1e-6))

    def actores(self):
        out = []
        for ln in self.lanes:
            for v in ln.veh:
                info = V_TIPOS[v.tipo]
                if ln.kind == "main":
                    d = D_MIN + v.pos - v.len if ln.away else D_MAX - v.pos
                    if d < 0.55:
                        continue
                    out.append(dict(kind="moto" if v.tipo == "moto" else "car", id=v.id, u=ln.u, d=d, color=v.color, rear=ln.away,
                                    brake=v.brake, skew=0.0, hazard=False, anomaly=None, w=info["w"], h=info["h"], estilo=v.tipo))
                else:
                    uf = -ln.cu0 + v.pos if ln.dr > 0 else ln.cu0 - v.pos
                    uc = uf - ln.dr * v.len / 2
                    out.append(dict(kind="side", id=v.id, u=uc, d=ln.d, color=v.color, dir=ln.dr, brake=v.brake, Lm=info["Lm"],
                                    w=info["w"], h=info["h"], estilo=v.tipo, anomaly=None))
        return out


@st.cache_resource(show_spinner=False)
def poster_sim(cam, esc, modo):
    sim = Sim(PERFILES[cam], esc, modo, seed=zlib.crc32(cam.encode()) % 10000)
    sim.precalentar(40)
    return sim


def correr_headless(cam, esc, modo, seg, seed=7):
    sim = Sim(PERFILES[cam], esc, modo, seed)
    dt = 0.2
    for _ in range(int(seg / dt)):
        sim.step(dt)
    return sim


# ---------------------------------------------------------
# Actores
# ---------------------------------------------------------
def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ambient_people(t, n=6, seed=0):
    out = []
    shirts = [(60, 60, 200), (200, 140, 40), (60, 160, 60), (180, 180, 180), (40, 40, 40), (50, 170, 220), (160, 70, 140)]
    pants = [(90, 60, 40), (50, 40, 35), (120, 90, 60), (70, 50, 40)]
    for i in range(n):
        side = 1 if i % 2 else -1
        u = side * (2.35 + 0.22 * ((i * 37) % 5) / 5.0 + 0.15)
        direction = 1 if i % 3 else -1
        d0 = 1.2 + (i * 2.3) % 10
        d = (d0 - 0.8 + direction * 0.008 * t) % 14.2 + 0.8
        out.append(dict(kind="person", id=f"P{i}", u=u, d=d, shirt=shirts[(i + seed) % len(shirts)], pants=pants[i % len(pants)],
                        gait=0.5, amp=0.17, ph=i, lean=0.0, arms="walk", anomaly=None))
    return out


def scene_actors(t, esc, prof, sim):
    fx = {}
    actors = sim.actores() if sim is not None else []
    a0 = prof["cruces"][0][0]
    n = prof["peatones"]
    sd = prof["seed"]
    if esc == "accidente":
        actors += ambient_people(t, max(3, n - 2), sd)
        IMP = 34
        d2 = min(3.0, a0 - 0.5)
        dc = d2 - 0.35
        d1 = 0.75 + (dc - 0.75) * min(1.0, t / IMP) ** 1.4 if t < IMP else dc + 0.05 * ease((t - IMP) / 6)
        d2v = d2 if t < IMP else d2 + 0.28 * ease((t - IMP) / 8)
        post = t >= IMP
        a1 = dict(kind="car", id="ACC1", u=0.5 + (0.13 * ease((t - IMP) / 8) if post else 0), d=d1, color=PALETTE[4], rear=True,
                  brake=True, skew=-0.16 * ease((t - IMP) / 8) if post else 0.0, hazard=t > IMP + 10,
                  anomaly="COLISION" if post else None, estilo="car")
        a2 = dict(kind="car", id="ACC2", u=0.5 - (0.05 * ease((t - IMP) / 8) if post else 0), d=d2v, color=PALETTE[0], rear=True,
                  brake=True, skew=0.10 * ease((t - IMP) / 8) if post else 0.0, hazard=t > IMP + 10,
                  anomaly="COLISION" if post else None, estilo="car")
        actors += [a1, a2]
        starts = [(2.8, d2 - 0.7, 1.05, d2 - 0.35), (2.8, d2 - 0.2, 0.95, d2 - 0.05), (2.9, d2 + 0.3, 1.3, d2 + 0.1)]
        for i, (u0, dd0, u1, dd1) in enumerate(starts):
            k = ease((t - (IMP + 10 + i * 4)) / 40)
            moving = 0 < k < 1
            actors.append(dict(kind="person", id=f"W{i}", u=u0 + (u1 - u0) * k, d=dd0 + (dd1 - dd0) * k,
                               shirt=[(60, 60, 200), (190, 150, 50), (50, 150, 60)][i], pants=(60, 50, 40),
                               gait=0.5, amp=0.17 if moving else 0.03, ph=i * 2, lean=0.0, arms="walk", anomaly=None))
        if post:
            fx["smoke"] = (0.5, d2v, t - IMP)
    elif esc == "robo":
        actors += ambient_people(t, n, sd)
        dr = a0 - 0.9
        if t < 70:
            ja = 0.012 * np.sin(t * 1.3)
            da, db = dr + ja, dr - ja
            gait, amp, lean, arms = 1.1, 0.06, 0.0, "fight"
            ua, ub = 2.85, 2.55
        else:
            k = t - 70
            da, db = dr + 0.040 * k, dr + 0.042 * k - 0.22
            ua, ub = 2.85, 2.85 - 0.3 * max(0.0, 1 - k / 20.0)
            gait, amp, lean, arms = 0.95, 0.30, 0.18, "walk"
        actors.append(dict(kind="person", id="A", u=ua, d=da, shirt=(40, 40, 200), pants=(40, 40, 40), gait=gait, amp=amp,
                           ph=0.0, lean=lean, arms=arms, anomaly="ANOMALIA"))
        actors.append(dict(kind="person", id="B", u=ub, d=db, shirt=(190, 180, 60), pants=(100, 70, 50), gait=gait, amp=amp,
                           ph=1.5, lean=lean, arms=arms, anomaly="ANOMALIA"))
        for i, (u, d) in enumerate([(2.6, dr - 0.7), (3.1, dr - 1.3)]):
            actors.append(dict(kind="person", id=f"T{i}", u=u, d=d, shirt=(150, 150, 150), pants=(60, 50, 40),
                               gait=0.4, amp=0.02, ph=i, lean=0.0, arms="walk", anomaly=None))
    elif esc == "congestion":
        actors += ambient_people(t, max(3, n - 2), sd)
    else:
        actors += ambient_people(t, n + 2, sd)
    return actors, fx


# ---------------------------------------------------------
# Dibujo de actores
# ---------------------------------------------------------
def draw_car(img, glow, a, t, night):
    s = 1.0 / a["d"]
    xc, yb = sx(a["u"], s), sy(s)
    w, h = a.get("w", 1.9) * M * s, a.get("h", 1.5) * M * s
    sk = a.get("skew", 0.0)
    est = a.get("estilo", "car")
    lum = 0.55 if night else 1.0
    col = np.array(a["color"], np.float32) * lum
    dark = (48, 40, 34)

    def P(dx, dy):
        y = yb - dy * h
        return (int(xc + dx * w + sk * (yb - y)), int(y))

    caja = est in ("bus", "truck", "amb")
    rh = 0.13 if caja else 0.24
    for sg in (-1, 1):
        _poly(img, [P(sg * 0.50, 0.0), P(sg * 0.34, 0.0), P(sg * 0.34, rh), P(sg * 0.50, rh)], (16, 16, 18))
    if est == "bus":
        _poly(img, [P(-0.5, 0.10), P(0.5, 0.10), P(0.5, 1.0), P(-0.5, 1.0)], col * 0.95)
        _poly(img, [P(-0.5, 0.40), P(0.5, 0.40), P(0.5, 0.47), P(-0.5, 0.47)], col * 0.6)
        if a["rear"]:
            _poly(img, [P(-0.38, 0.60), P(0.38, 0.60), P(0.38, 0.88), P(-0.38, 0.88)], dark)
        else:
            _poly(img, [P(-0.45, 0.52), P(0.45, 0.52), P(0.45, 0.92), P(-0.45, 0.92)], dark)
            _poly(img, [P(-0.3, 0.94), P(0.3, 0.94), P(0.3, 0.99), P(-0.3, 0.99)], (60, 200, 230))
    elif est == "truck":
        boxc = np.array((222, 222, 226), np.float32) * lum
        if a["rear"]:
            _poly(img, [P(-0.5, 0.14), P(0.5, 0.14), P(0.5, 1.0), P(-0.5, 1.0)], boxc)
            cv2.line(img, P(0, 0.14), P(0, 1.0), (150, 150, 155), 1)
        else:
            _poly(img, [P(-0.5, 0.30), P(0.5, 0.30), P(0.5, 1.0), P(-0.5, 1.0)], boxc * 0.92)
            _poly(img, [P(-0.46, 0.10), P(0.46, 0.10), P(0.46, 0.70), P(-0.46, 0.70)], col)
            _poly(img, [P(-0.36, 0.38), P(0.36, 0.38), P(0.32, 0.64), P(-0.32, 0.64)], dark)
    elif est == "amb":
        _poly(img, [P(-0.5, 0.12), P(0.5, 0.12), P(0.5, 1.0), P(-0.5, 1.0)], np.array((236, 236, 240), np.float32) * lum)
        _poly(img, [P(-0.5, 0.42), P(0.5, 0.42), P(0.5, 0.52), P(-0.5, 0.52)], (40, 40, 210))
        if a["rear"]:
            _poly(img, [P(-0.06, 0.62), P(0.06, 0.62), P(0.06, 0.9), P(-0.06, 0.9)], (40, 40, 210))
            _poly(img, [P(-0.14, 0.70), P(0.14, 0.70), P(0.14, 0.82), P(-0.14, 0.82)], (40, 40, 210))
        else:
            _poly(img, [P(-0.38, 0.58), P(0.38, 0.58), P(0.3, 0.9), P(-0.3, 0.9)], dark)
        on = (t // 3) % 2 == 0
        _poly(img, [P(-0.3, 1.0), P(-0.02, 1.0), P(-0.02, 1.07), P(-0.3, 1.07)], (40, 40, 255) if on else (70, 40, 40))
        _poly(img, [P(0.02, 1.0), P(0.3, 1.0), P(0.3, 1.07), P(0.02, 1.07)], (255, 80, 30) if not on else (70, 50, 40))
        cv2.circle(glow, P(-0.15 if on else 0.15, 1.04), max(2, int(0.25 * w)), (40, 40, 255) if on else (255, 80, 30), -1)
    else:
        _poly(img, [P(-0.5, 0.14), P(0.5, 0.14), P(0.5, 0.52), P(-0.5, 0.52)], col * 0.82)
        _poly(img, [P(-0.5, 0.40), P(0.5, 0.40), P(0.5, 0.52), P(-0.5, 0.52)], col * 1.08)
        _poly(img, [P(-0.42, 0.52), P(0.42, 0.52), P(0.33, 1.0), P(-0.33, 1.0)], col * 0.92)
        _poly(img, [P(-0.36, 0.56), P(0.36, 0.56), P(0.28, 0.93), P(-0.28, 0.93)], dark)
        _poly(img, [P(-0.30, 0.60), P(-0.12, 0.60), P(-0.04, 0.90), P(-0.22, 0.90)], (50, 45, 40) if night else (92, 82, 72))
        _poly(img, [P(-0.5, 0.14), P(0.5, 0.14), P(0.5, 0.26), P(-0.5, 0.26)], (38, 38, 40))
        if est == "taxi":
            _poly(img, [P(-0.12, 1.0), P(0.12, 1.0), P(0.12, 1.08), P(-0.12, 1.08)], (235, 235, 235))
        if est == "patrol":
            on = (t // 3) % 2 == 0
            _poly(img, [P(-0.28, 1.0), P(-0.02, 1.0), P(-0.02, 1.08), P(-0.28, 1.08)], (40, 40, 255) if on else (60, 40, 40))
            _poly(img, [P(0.02, 1.0), P(0.28, 1.0), P(0.28, 1.08), P(0.02, 1.08)], (255, 90, 30) if not on else (60, 50, 40))
            cv2.circle(glow, P(-0.15 if on else 0.15, 1.04), max(2, int(0.22 * w)), (40, 40, 255) if on else (255, 90, 30), -1)

    gr = max(2, int(0.16 * w))
    if a["rear"]:
        on = a.get("brake")
        c_on = (50, 50, 255) if on else (25, 25, 130)
        for sg in (-1, 1):
            _poly(img, [P(sg * 0.47, 0.34), P(sg * 0.30, 0.34), P(sg * 0.30, 0.46), P(sg * 0.47, 0.46)], c_on)
            if on:
                cv2.circle(glow, P(sg * 0.40, 0.40), gr, (30, 30, 255), -1)
    else:
        for sg in (-1, 1):
            _poly(img, [P(sg * 0.47, 0.32), P(sg * 0.28, 0.32), P(sg * 0.28, 0.42), P(sg * 0.47, 0.42)], (215, 240, 250))
            cv2.circle(glow, P(sg * 0.38, 0.37), gr * (2 if night else 1), (200, 235, 255), -1)
        if night:
            cv2.ellipse(glow, (int(xc), int(yb + 0.15 * h)), (max(2, int(0.9 * w)), max(1, int(0.28 * h))), 0, 0, 360, (70, 95, 105), -1)
    _poly(img, [P(-0.12, 0.22), P(0.12, 0.22), P(0.12, 0.30), P(-0.12, 0.30)], (210, 210, 215))
    if a.get("hazard") and (t // 3) % 2 == 0:
        for sg in (-1, 1):
            c = P(sg * 0.48, 0.38)
            cv2.circle(img, c, max(1, gr // 2), (0, 150, 255), -1)
            cv2.circle(glow, c, gr, (0, 140, 255), -1)
    xs = [P(sg, dy)[0] for sg in (-0.5, 0.5) for dy in (0.0, 1.0)]
    return (min(xs), yb - h, max(xs), yb)


def draw_moto(img, glow, a, t, night):
    s = 1.0 / a["d"]
    xc, yb = sx(a["u"], s), sy(s)
    w, h = a.get("w", 0.8) * M * s, a.get("h", 1.5) * M * s
    lum = 0.55 if night else 1.0
    col = tuple(int(c * lum) for c in a["color"])
    cv2.ellipse(img, (int(xc), int(yb - 0.17 * h)), (max(1, int(0.05 * h)), max(2, int(0.17 * h))), 0, 0, 360, (20, 20, 22), -1)
    _poly(img, [(xc - 0.25 * w, yb - 0.2 * h), (xc + 0.25 * w, yb - 0.2 * h), (xc + 0.3 * w, yb - 0.5 * h), (xc - 0.3 * w, yb - 0.5 * h)], (60, 60, 66))
    _poly(img, [(xc - 0.45 * w, yb - 0.5 * h), (xc + 0.45 * w, yb - 0.5 * h), (xc + 0.35 * w, yb - 0.82 * h), (xc - 0.35 * w, yb - 0.82 * h)], col)
    cv2.circle(img, (int(xc), int(yb - 0.92 * h)), max(2, int(0.11 * h)), (40, 40, 200) if int(a["id"][1:]) % 2 else (200, 200, 200), -1)
    if a["rear"]:
        cv2.circle(img, (int(xc), int(yb - 0.3 * h)), max(1, int(0.03 * h)), (50, 50, 255) if a.get("brake") else (25, 25, 130), -1)
        if a.get("brake"):
            cv2.circle(glow, (int(xc), int(yb - 0.3 * h)), max(2, int(0.1 * h)), (30, 30, 255), -1)
    else:
        cv2.circle(glow, (int(xc), int(yb - 0.45 * h)), max(2, int(0.1 * h)) * (2 if night else 1), (200, 235, 255), -1)
    return (xc - 0.5 * w, yb - h, xc + 0.5 * w, yb)


def draw_side(img, glow, a, t, night):
    s = 1.0 / a["d"]
    xc, yb = sx(a["u"], s), sy(s)
    L, hh = a["Lm"] * M * s, a["h"] * M * s
    di, est = a["dir"], a["estilo"]
    lum = 0.55 if night else 1.0
    col = np.array(a["color"], np.float32) * lum
    x0 = xc - L / 2
    dark = (48, 40, 34)

    def X(f):
        return x0 + (f if di > 0 else 1 - f) * L

    def Y(g):
        return yb - g * hh

    def Q(f0, f1, g0, g1, c):
        _poly(img, [(X(f0), Y(g0)), (X(f1), Y(g0)), (X(f1), Y(g1)), (X(f0), Y(g1))], c)

    wm = {"car": .32, "taxi": .32, "patrol": .32, "moto": .32, "amb": .36, "bus": .5, "truck": .5}[est]
    wr = max(1, int(wm * M * s))
    wheels = {"bus": (.16, .82), "truck": (.12, .26, .82), "moto": (.15, .85)}.get(est, (.2, .8))
    if est in ("car", "taxi", "patrol"):
        Q(0, 1, .18, .55, col * 0.9)
        _poly(img, [(X(.22), Y(.55)), (X(.78), Y(.55)), (X(.68), Y(1.0)), (X(.32), Y(1.0))], col)
        _poly(img, [(X(.26), Y(.58)), (X(.74), Y(.58)), (X(.66), Y(.95)), (X(.34), Y(.95))], dark)
        cv2.line(img, (int(X(.5)), int(Y(.58))), (int(X(.5)), int(Y(.95))), tuple(int(c) for c in col), 1)
        if est == "taxi":
            Q(.42, .58, 1.0, 1.1, (235, 235, 235))
        if est == "patrol":
            on = (t // 3) % 2 == 0
            Q(.42, .5, 1.0, 1.1, (40, 40, 255) if on else (60, 40, 40))
            Q(.5, .58, 1.0, 1.1, (255, 90, 30) if not on else (60, 50, 40))
            cv2.circle(glow, (int(X(.5)), int(Y(1.05))), max(2, int(0.2 * hh)), (40, 40, 255) if on else (255, 90, 30), -1)
    elif est == "bus":
        Q(0, 1, .12, 1.0, col * 0.95)
        Q(0, 1, .38, .44, col * 0.6)
        Q(.04, .96, .52, .88, dark)
        for k in range(1, 8):
            cv2.line(img, (int(X(.04 + k * .115)), int(Y(.52))), (int(X(.04 + k * .115)), int(Y(.88))), tuple(int(c) for c in col), 1)
    elif est == "truck":
        Q(0, 1, .10, .20, (40, 40, 44))
        Q(0, .70, .2, 1.0, np.array((222, 222, 226), np.float32) * lum)
        Q(.72, 1, .12, .68, col)
        Q(.78, .96, .42, .64, dark)
    elif est == "amb":
        Q(0, 1, .14, .85, np.array((236, 236, 240), np.float32) * lum)
        Q(.8, .97, .5, .8, dark)
        Q(0, .78, .42, .5, (40, 40, 210))
        Q(.38, .42, .52, .80, (40, 40, 210))
        Q(.32, .48, .62, .70, (40, 40, 210))
        on = (t // 3) % 2 == 0
        Q(.45, .6, .85, .93, (40, 40, 255) if on else (255, 80, 30))
        cv2.circle(glow, (int(X(.52)), int(Y(.9))), max(2, int(0.2 * hh)), (40, 40, 255) if on else (255, 80, 30), -1)
    elif est == "moto":
        Q(.2, .8, .3, .5, (60, 60, 66))
        Q(.4, .6, .5, .85, tuple(int(c) for c in col))
        cv2.circle(img, (int(X(.5)), int(Y(.97))), max(2, int(0.1 * hh)), (40, 40, 200), -1)
    for f in wheels:
        c = (int(X(f)), int(yb - wr))
        cv2.circle(img, c, wr, (18, 18, 20), -1)
        if wr >= 3:
            cv2.circle(img, c, max(1, wr // 2), (120, 120, 125), -1)
    gr = max(2, int(0.1 * hh))
    Q(.95, 1.0, .30, .40, (215, 240, 250))
    cv2.circle(glow, (int(X(.99)), int(Y(.35))), gr * (2 if night else 1), (200, 235, 255), -1)
    on = a.get("brake")
    Q(0, .04, .30, .42, (50, 50, 255) if on else (25, 25, 130))
    if on:
        cv2.circle(glow, (int(X(.01)), int(Y(.36))), gr, (30, 30, 255), -1)
    return (x0, yb - hh, x0 + L, yb)


def draw_person(img, a, t, night):
    s = 1.0 / a["d"]
    xc, yb = sx(a["u"], s), sy(s)
    hp = 1.72 * M * s
    lum = 0.6 if night else 1.0

    def C(c):
        return tuple(int(v * lum) for v in c)

    ph = t * a.get("gait", 0.5) + a.get("ph", 0.0)
    amp = a.get("amp", 0.18)
    lean = a.get("lean", 0.0)
    th = max(1, int(round(hp * 0.07)))

    def X(dy):
        return xc + lean * hp * dy

    hip = (int(X(0.5)), int(yb - 0.5 * hp))
    neck = (int(X(0.82)), int(yb - 0.82 * hp))
    for i in (0, 1):
        sw = np.sin(ph + i * np.pi) * amp * hp
        cv2.line(img, hip, (int(xc + sw), int(yb)), C(a["pants"]), th + 1, cv2.LINE_AA)
    cv2.line(img, hip, neck, C(a["shirt"]), max(1, int(hp * 0.17)), cv2.LINE_AA)
    shoulder = (int(X(0.8)), int(yb - 0.8 * hp))
    for i in (0, 1):
        if a.get("arms") == "fight":
            hand = (int(X(0.9) + (i * 2 - 1) * hp * 0.22 * np.cos(ph * 1.7 + i)),
                    int(yb - hp * (0.95 + 0.15 * np.sin(ph * 2.3 + i * 2))))
        else:
            sw = np.sin(ph + (1 - i) * np.pi) * amp * 0.9 * hp
            hand = (int(xc + sw), int(yb - 0.52 * hp))
        cv2.line(img, shoulder, hand, C(a["shirt"]), max(1, int(hp * 0.06)), cv2.LINE_AA)
    cv2.circle(img, (int(X(0.92)), int(yb - 0.92 * hp)), max(1, int(hp * 0.075)), C((120, 160, 205)), -1, cv2.LINE_AA)
    return (xc - 0.2 * hp, yb - hp, xc + 0.2 * hp, yb)


def draw_smoke(img, xc, yb, s, age):
    layer = np.zeros((H, W), np.uint8)
    for i in range(16):
        a = age - i * 2.5
        if a <= 0:
            continue
        a = a % 45
        r = int(0.25 * M * s * (1 + a * 0.05)) + 2
        x = int(xc + 0.4 * M * s * np.sin(i * 1.7 + a * 0.08) + a * 0.12 * M * s * 0.1)
        y = int(yb - 1.4 * M * s - a * 0.07 * M * s)
        cv2.circle(layer, (x, y), r, int(210 * (1 - a / 45.0)), -1)
    layer = cv2.GaussianBlur(layer, (0, 0), 3 * SC + 1)
    alpha = (layer.astype(np.float32) / 255.0 * 0.55)[..., None]
    return (img * (1 - alpha) + 175 * alpha).astype(np.uint8)


def draw_box(img, bb, color, label=None):
    x1, y1, x2, y2 = [int(v) for v in bb]
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 1, cv2.LINE_AA)
    L = max(4, min(14, (x2 - x1) // 4))
    for px, py, dx, dy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
        cv2.line(img, (px, py), (px + dx * L, py), color, 2)
        cv2.line(img, (px, py), (px, py + dy * L), color, 2)
    if label:
        (tw, th), _ = cv2.getTextSize(label, FONT, 0.38, 1)
        ty = max(th + 5, y1)
        cv2.rectangle(img, (x1, ty - th - 5), (x1 + tw + 6, ty), color, -1)
        cv2.putText(img, label, (x1 + 3, ty - 3), FONT, 0.38, (0, 0, 0), 1, cv2.LINE_AA)


# ---------------------------------------------------------
# Sensores y semáforos en la imagen
# ---------------------------------------------------------
def dibujar_sensores(img, sim):
    for ln, z0, z1, lit in sim.loops():
        if ln.kind == "main":
            d0, d1 = (D_MIN + z0, D_MIN + z1) if ln.away else (D_MAX - z0, D_MAX - z1)
            pts = quad_ud(ln.u - 0.3, ln.u + 0.3, d0, d1)
        else:
            ua, ub = (-ln.cu0 + z0, -ln.cu0 + z1) if ln.dr > 0 else (ln.cu0 - z0, ln.cu0 - z1)
            pts = quad_ud(min(ua, ub), max(ua, ub), ln.d - ln.hw, ln.d + ln.hw)
        arr = np.array(pts, np.int32)
        cv2.fillConvexPoly(img, arr, (255, 215, 70) if lit else (112, 112, 118))
        cv2.polylines(img, [arr], True, (205, 205, 210), 1)


def draw_semaforos(img, glow, sim):
    for i, (a, b) in enumerate(sim.cruces):
        sm = sim.sem[i]
        d = b + 0.22
        s = 1.0 / d
        p = M * s
        for g, u in (("P", -2.6), ("C", 2.6)):
            x, y = int(sx(u, s)), int(sy(s))
            cv2.line(img, (x, y), (x, int(y - 5.4 * p)), (55, 57, 60), max(1, int(0.18 * p)))
            top, bot = int(y - 5.6 * p), int(y - 3.9 * p)
            hw = max(2, int(0.42 * p))
            cv2.rectangle(img, (x - hw, top), (x + hw, bot), (25, 25, 28), -1)
            est = sm.estado_de(g)
            r = max(1, int(0.2 * p))
            for k, (nom, c_on, c_off) in enumerate((("rojo", (40, 40, 255), (30, 30, 70)),
                                                    ("ambar", (0, 200, 255), (20, 60, 70)),
                                                    ("verde", (90, 255, 90), (30, 70, 30)))):
                cy = int(top + (k + 0.5) * (bot - top) / 3.0)
                on = est == nom
                cv2.circle(img, (x, cy), r, c_on if on else c_off, -1)
                if on:
                    cv2.circle(glow, (x, cy), max(2, int(r * 2.4)), c_on, -1)


def hud_semaforos(img, sim):
    lines = []
    for i, sm in enumerate(sim.sem):
        for g, nom in (("P", "PRINC"), ("C", "CRUCE")):
            est = sm.estado_de(g)
            seg = f" {int(sm.t):02d}s" if est == "verde" else ""
            lines.append((f"S{i + 1} {nom} {est.upper()}{seg}  DEM {sm.dem[g]:.1f}", SEM_COL[est]))
    title = "SEMAFOROS IA - " + ("ADAPTATIVO" if sim.modo == "adaptativo" else "TIEMPO FIJO")
    x0 = W - 236
    y0 = H - 14 - 15 * len(lines)
    sub = img[y0 - 16:H - 4, x0 - 6:W - 4]
    sub[:] = (sub * 0.35).astype(np.uint8)
    put(img, title, (x0, y0), 0.4, (255, 255, 255))
    for k, (txt, c) in enumerate(lines):
        put(img, txt, (x0, y0 + 15 * (k + 1) - 2), 0.38, c)


def render_frame(t, esc, cam_name, night=False, rain=False, detect=True, cctv=True, sim=None):
    prof = PERFILES[cam_name]
    noise, vig = assets()
    img = build_background(night, cam_name).copy()
    if sim is not None:
        dibujar_sensores(img, sim)
    actors, fx = scene_actors(t, esc, prof, sim)
    actors.sort(key=lambda a: -a["d"])

    # sombras proyectadas
    shadow = np.zeros((H, W), np.float32)
    for a in actors:
        s = 1.0 / a["d"]
        xc, yb = sx(a["u"], s), sy(s)
        if a["kind"] == "car":
            k = a.get("w", 1.9) / 1.9
            cv2.ellipse(shadow, (int(xc + 0.23 * M * s), int(yb)), (max(2, int(1.18 * k * M * s)), max(1, int(0.2 * M * s))), 0, 0, 360, 1.0, -1)
        elif a["kind"] == "side":
            cv2.ellipse(shadow, (int(xc + 0.2 * M * s), int(yb)), (max(2, int(a["Lm"] * 0.5 * M * s)), max(1, int(0.2 * M * s))), 0, 0, 360, 1.0, -1)
        elif a["kind"] == "moto":
            cv2.ellipse(shadow, (int(xc + 0.2 * M * s), int(yb)), (max(1, int(0.5 * M * s)), max(1, int(0.12 * M * s))), 0, 0, 360, 1.0, -1)
        else:
            cv2.ellipse(shadow, (int(xc + 0.25 * M * s), int(yb)), (max(1, int(0.5 * M * s)), max(1, int(0.1 * M * s))), 0, 0, 360, 1.0, -1)
    shadow = cv2.GaussianBlur(shadow, (0, 0), 2 * SC)
    img = (img * (1 - (0.45 if night else 0.55) * shadow[..., None])).astype(np.uint8)

    glow = np.zeros_like(img)
    boxes = []
    for a in actors:
        k = a["kind"]
        if k == "car":
            bb = draw_car(img, glow, a, t, night)
        elif k == "moto":
            bb = draw_moto(img, glow, a, t, night)
        elif k == "side":
            bb = draw_side(img, glow, a, t, night)
        else:
            bb = draw_person(img, a, t, night)
        boxes.append((a, bb))
    if sim is not None:
        draw_semaforos(img, glow, sim)

    if "smoke" in fx:
        u, d, age = fx["smoke"]
        s = 1.0 / d
        img = draw_smoke(img, sx(u, s), sy(s), s, age)

    gl = cv2.GaussianBlur(glow, (0, 0), 4 * SC)
    img = cv2.add(img, gl if night else cv2.convertScaleAbs(gl, alpha=0.6))
    img = cv2.GaussianBlur(img, (3, 3), 0.6)

    if rain:
        rng = np.random.default_rng(t)
        layer = np.zeros_like(img)
        for x, y, l in zip(rng.integers(0, W, 240), rng.integers(0, H, 240), rng.integers(8, 18, 240)):
            cv2.line(layer, (int(x), int(y)), (int(x) - int(l * 0.25), int(y) + int(l)), (190, 190, 190), 1)
        img = cv2.convertScaleAbs(img, alpha=0.86)
        img = cv2.add(img, cv2.convertScaleAbs(layer, alpha=0.35))

    if cctv:
        f = img.astype(np.float32) * vig
        f += np.roll(noise[t % 4], (t * 7) % H, axis=0) * (5.5 if night else 3.2)
        f *= 1.0 + 0.012 * np.sin(t * 0.35)
        img = np.clip(f, 0, 255).astype(np.uint8)
        ok, enc = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 50])
        if ok:
            img = cv2.imdecode(enc, cv2.IMREAD_COLOR)

    if detect:
        for a, (x1, y1, x2, y2) in boxes:
            if x2 < 0 or x1 > W or y2 < 0 or y1 > H or (x2 - x1) < 6:
                continue
            anom = a.get("anomaly")
            est = a.get("estilo", "car")
            if anom:
                col = (60, 60, 255)
            elif a["kind"] == "person":
                col = (255, 200, 0)
            elif est in ("amb", "patrol"):
                col = (255, 120, 255)
            else:
                col = (90, 230, 90)
            label = None
            if (x2 - x1) >= 26:
                conf = 0.80 + (zlib.crc32(a["id"].encode()) % 19) / 100.0
                nm = anom if anom else ("PERSONA" if a["kind"] == "person" else NOMBRES.get(est, "VEH"))
                label = f"{nm} {conf:.2f}"
            draw_box(img, (x1, y1, x2, y2), col, label)

    # HUD
    put(img, ascii_(cam_name)[:44], (12, 22), 0.5)
    put(img, datetime.now().strftime("%d/%m/%Y %H:%M:%S"), (W - 175, 22), 0.5)
    if (t // 6) % 2 == 0:
        cv2.circle(img, (W - 244, 17), 5, (0, 0, 255), -1)
    put(img, "REC", (W - 232, 22), 0.5, (255, 255, 255))
    put(img, f"IA {len(boxes)} objetos | {FPS} FPS", (12, H - 12), 0.42, (200, 255, 200))
    if sim is not None:
        hud_semaforos(img, sim)
    if esc in ALERT_TXT:
        if (t // 6) % 2 == 0:
            cv2.rectangle(img, (2, 2), (W - 3, H - 3), (40, 40, 255), 3)
        txt = ALERT_TXT[esc]
        (tw, th), _ = cv2.getTextSize(txt, FONT, 0.6, 2)
        if (t // 5) % 3 != 2:
            cv2.rectangle(img, (W // 2 - tw // 2 - 10, 38), (W // 2 + tw // 2 + 10, 38 + th + 14), (20, 20, 160), -1)
            cv2.putText(img, txt, (W // 2 - tw // 2, 38 + th + 5), FONT, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    return img


# =========================================================
# ANÁLISIS DE VIDEO REAL (OpenCV: MOG2 + HOG)
# =========================================================
def analizar_video(path, max_frames, sens, usar_hog, ph, prog):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return None
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or max_frames
    total = max(1, min(total, max_frames))
    mog = cv2.createBackgroundSubtractorMOG2(history=250, varThreshold=sens, detectShadows=True)
    hog = None
    if usar_hog:
        hog = cv2.HOGDescriptor()
        hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    rows, personas, n = [], [], 0
    while n < max_frames:
        ok, fr = cap.read()
        if not ok:
            break
        n += 1
        h0, w0 = fr.shape[:2]
        if w0 > 800:
            fr = cv2.resize(fr, (800, int(h0 * 800 / w0)))
        mask = mog.apply(fr)
        _, mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)
        mask = cv2.dilate(cv2.morphologyEx(mask, cv2.MORPH_OPEN, kern), kern, iterations=2)
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        area_min = 0.0008 * fr.shape[0] * fr.shape[1]
        movs = [cv2.boundingRect(c) for c in cnts if cv2.contourArea(c) > area_min] if n > 30 else []
        if hog is not None and n % 4 == 0:
            small = cv2.resize(fr, (0, 0), fx=0.6, fy=0.6)
            rects, _w = hog.detectMultiScale(small, winStride=(8, 8), padding=(8, 8), scale=1.06)
            personas = [(int(x / 0.6), int(y / 0.6), int(w / 0.6), int(h / 0.6)) for x, y, w, h in rects]
        for x, y, w, h in movs:
            draw_box(fr, (x, y, x + w, y + h), (90, 230, 90))
        for x, y, w, h in personas:
            draw_box(fr, (x, y, x + w, y + h), (255, 200, 0), "PERSONA")
        ocup = float((mask > 0).mean()) * 100
        if n > 30 and ocup > 20 and (n // 6) % 2 == 0:
            put(fr, "ALERTA: MOVIMIENTO MASIVO", (12, 30), 0.7, (60, 60, 255), 2)
        rows.append(dict(Frame=n, Tiempo_s=round(n / fps, 2), Objetos_en_movimiento=len(movs),
                         Personas=len(personas), Ocupacion_escena_pct=round(ocup, 2)))
        if n % 2 == 0:
            mostrar_img(ph, fr, "Fotograma del video analizado: recuadros verdes marcan movimiento y amarillos marcan personas.")
        prog.progress(min(1.0, n / total), text=f"Procesando fotograma {n} de {total}")
    cap.release()
    return pd.DataFrame(rows)



# =========================================================
# ACCESIBILIDAD: integración Python <-> navegador
# =========================================================
def inyectar_accesibilidad():
    """Carga ojo_a11y.js UNA sola vez en el documento principal.
    El iframe de components.html es de mismo origen, así que puede insertar el <script> en window.parent.
    La guardia por versión evita duplicados aunque Streamlit vuelva a ejecutar el script."""
    codigo = json.dumps(A11Y_JS).replace("</", "<\\/")
    components.html(f"""<script>
    (function () {{ try {{
      var P = window.parent, D = P.document;
      if (P.OjoA11y && P.OjoA11y.version === {json.dumps(A11Y_VERSION)}) return;
      var old = D.getElementById('ojo-a11y-script'); if (old) old.remove();
      var s = D.createElement('script'); s.id = 'ojo-a11y-script'; s.textContent = {codigo};
      D.head.appendChild(s);
    }} catch (e) {{ console.warn('Ojo de Tulcán: no se pudo cargar el módulo de accesibilidad', e); }} }})();
    </script>""", height=0)


def notificar(texto, nivel="info", sonido=False):
    """Aviso visual (siempre) + sonido opcional + lectura por voz si el usuario la activó.
    Si el módulo JS aún no cargó, reintenta; en último caso usa el pitido original."""
    cuerpo = json.dumps(texto).replace("</", "<\\/")
    components.html(f"""<script>/*{time.time()}*/
    (function () {{
      var n = 0, t = setInterval(function () {{
        try {{
          var A = window.parent.OjoA11y;
          if (A) {{ clearInterval(t); A.notify({cuerpo}, {json.dumps(nivel)}, {str(bool(sonido)).lower()}); return; }}
        }} catch (e) {{}}
        if (++n > 25) {{
          clearInterval(t);
          if ({str(bool(sonido)).lower()}) {{ try {{
            var ctx = new (window.AudioContext || window.webkitAudioContext)();
            [0, 0.22].forEach(function (dt) {{ var o = ctx.createOscillator(), g = ctx.createGain();
              o.type = 'square'; o.frequency.value = 760; g.gain.value = 0.05; o.connect(g); g.connect(ctx.destination);
              o.start(ctx.currentTime + dt); o.stop(ctx.currentTime + dt + 0.15); }});
          }} catch (e) {{}} }}
        }}
      }}, 150);
    }})();
    </script>""", height=0)


def reproducir_sonido(texto="Alerta del sistema Ojo de Tulcán", nivel="ok"):
    """Conserva el nombre original; ahora toda señal sonora tiene aviso visual equivalente."""
    notificar(texto, nivel, sonido=True)


def avisar(texto, nivel="info", sonido=False):
    st.session_state.aviso = dict(texto=texto, nivel=nivel, sonido=sonido)


def mostrar_aviso():
    ss = st.session_state
    av = ss.get("aviso")
    if av:
        notificar(av["texto"], av["nivel"], av["sonido"])
        ss.aviso_vis = dict(av, hora=hora())
        ss.aviso = None
    vis = ss.get("aviso_vis")
    if vis:
        ico = {"critica": "🔴", "alta": "🟠", "media": "🟡", "ok": "✅", "info": "ℹ️", "error": "⛔"}.get(vis["nivel"], "ℹ️")
        c1, c2 = st.columns([6, 1.4])
        c1.markdown(f"<div class='aviso' data-a11y='Último aviso de las {esc(vis['hora'])}. {esc(vis['texto'], True)}'>"
                    f"<b>{ico} Aviso · {esc(vis['hora'])}</b><span>{esc(vis['texto'])}"
                    f"{' · 🔊 se emitió una señal sonora' if vis['sonido'] else ''}</span></div>", unsafe_allow_html=True)
        c2.button("✕ Cerrar aviso", key="cerrar_aviso", on_click=lambda: ss.__setitem__("aviso_vis", None), use_container_width=True)


# =========================================================
# UTILIDADES DE PRESENTACIÓN ACCESIBLE
# =========================================================
SEV = {  # clase CSS, icono, etiqueta de texto, lectura por voz
    "Crítica": ("sev-critica", "🔴", "ALERTA CRÍTICA", "Alerta crítica"),
    "Alta": ("sev-alta", "🟠", "ALERTA ALTA", "Alerta alta"),
    "Media": ("sev-media", "🟡", "ALERTA MEDIA", "Alerta media"),
}
NIVEL_JS = {"Crítica": "critica", "Alta": "alta", "Media": "media"}
ESC_NOMBRE = {"accidente": "Accidente de tránsito", "robo": "Altercado o posible robo",
              "congestion": "Congestión vehicular severa", "emergencia": "Vehículo de emergencia en ruta",
              "normal": "Sin anomalías"}
ESTADO_INC = {"Nuevo": ("b-nuevo", "🆕 Nuevo", "pendiente de atención"), "Despachado": ("b-desp", "🚓 Despachado", "unidad en camino"),
              "Resuelto": ("b-res", "✅ Resuelto", "resuelto")}
OKABE_ITO = ["#56b4e9", "#e69f00", "#009e73", "#f0e442", "#0072b2", "#d55e00", "#cc79a7", "#999999"]


def atr(txt):
    return esc(str(txt), True)


def ayuda(txt):
    """Ayuda contextual breve (se muestra con 'Ayudas contextuales' o 'Modo simplificado')."""
    st.markdown(f"<div class='ayuda' data-a11y='Ayuda. {atr(txt)}'><b>💡 Ayuda:</b> {esc(txt)}</div>", unsafe_allow_html=True)


def migas(seccion):
    st.markdown(f"<div class='crumb'>Ubicación: Ojo de Tulcán › <b>{esc(seccion)}</b></div>", unsafe_allow_html=True)


def lectura_alerta(inc):
    _, _, _, voz = SEV[inc["severidad"]]
    est = ESTADO_INC[inc["estado"]][2]
    if inc["estado"] == "Despachado" and inc["unidad"]:
        est = f"unidad {inc['unidad']} en camino"
    return f"{voz}. {inc['tipo']}. Ubicación: {inc['camara']}. Estado: {est}. Registrada a las {inc['hora']}."


def html_alerta(inc):
    cls, ico, etiqueta, _ = SEV[inc["severidad"]]
    bcls, btxt, _ = ESTADO_INC[inc["estado"]]
    und = f" · {inc['unidad']}" if inc["unidad"] else ""
    return (f"<div class='card {cls}' data-a11y='{atr(lectura_alerta(inc))}'>"
            f"<div class='tag'>{ico} {etiqueta}</div>"
            f"<div class='t'>{esc(inc['camara'])}<span class='badge {bcls}'>{btxt}</span></div>"
            f"<div class='d'>▶ {esc(inc['tipo'])}</div>"
            f"<div class='m'>{inc['id']} · Gravedad {inc['severidad']} · {inc['hora']}{esc(und)}</div></div>")


def estilo_fig(fig):
    fig.update_layout(colorway=OKABE_ITO, font=dict(size=14), hoverlabel=dict(font_size=15), margin=dict(t=60, l=10, r=10, b=10),
                      legend=dict(font=dict(size=13)))
    return fig


def mostrar_grafico(fig, descripcion, key=None):
    """Gráfico + alternativa textual (visible y legible por voz / lector de pantalla)."""
    st.plotly_chart(estilo_fig(fig), use_container_width=True, key=key)
    st.markdown(f"<div class='alt-grafico' data-a11y='Descripción del gráfico. {atr(descripcion)}'>"
                f"♿ <b>Descripción del gráfico:</b> {esc(descripcion)}</div>", unsafe_allow_html=True)


def mostrar_img(ph, frame, alt):
    try:
        ph.image(frame, channels="BGR", output_format="JPEG", use_container_width=True, alt=alt)
    except TypeError:   # versiones de Streamlit sin parámetro alt
        ph.image(frame, channels="BGR", output_format="JPEG", use_container_width=True)


def descripcion_escena(cam, esc_, sim, night, rain):
    n_veh = sum(len(ln.veh) for ln in sim.lanes)
    det = sum(1 for ln in sim.lanes for v in ln.veh if v.v < 0.15)
    sems = "; ".join(f"cruce {i + 1}: vía principal en {sm.estado_de('P')}, calle transversal en {sm.estado_de('C')}" for i, sm in enumerate(sim.sem))
    cond = ("de noche" if night else "de día") + (" y con lluvia" if rain else "")
    txt = (f"Cámara {cam}, {cond}. Evento: {ESC_NOMBRE.get(esc_, esc_)}. Vehículos en la escena: {n_veh}, de los cuales {det} están detenidos. "
           f"Semáforos: {sems}.")
    return txt


def texto_semaforo(sim, cam):
    modo = "adaptativo con sensores" if sim.modo == "adaptativo" else "de tiempo fijo"
    partes = [f"Semáforos de {cam}, modo {modo}."]
    for i, sm in enumerate(sim.sem):
        prio = "vía principal" if sm.fase == "P" else "calle transversal"
        partes.append(f"Cruce {i + 1}, prioridad {prio}. Vía principal en {sm.estado_de('P')}, demanda {sm.dem['P']:.1f}. "
                      f"Calle transversal en {sm.estado_de('C')}, demanda {sm.dem['C']:.1f}.")
    return " ".join(partes)


def html_sem(sim, cam):
    modo_txt = "ADAPTATIVO · sensores" if sim.modo == "adaptativo" else "TIEMPO FIJO"
    col = {"verde": "#1de9a6", "ambar": "#ffd60a", "rojo": "#ff5252"}
    glifo = {"verde": ("l-verde", "V", "🟢 VERDE · circulen"), "ambar": ("l-ambar", "A", "🟡 ÁMBAR · precaución"),
             "rojo": ("l-rojo", "R", "🔴 ROJO · deténgase")}
    partes = [f"<div class='sem' data-a11y='{atr(texto_semaforo(sim, cam))}'>"
              f"<div class='h'><span>🚦 Semáforos · {esc(cam)}</span><span>{modo_txt}</span></div>"]
    for i, sm in enumerate(sim.sem):
        prio = "vía principal" if sm.fase == "P" else "calle transversal"
        partes.append(f"<div class='r' style='margin-top:6px;color:#9db0c8'>Cruce {i + 1} · prioridad: "
                      f"<b style='color:#e8f1ff'>{prio}</b> · {esc(sm.motivo or 'arranque')}</div>")
        for g, nom in (("P", "Vía principal"), ("C", "Calle transversal")):
            est = sm.estado_de(g)
            clase, letra, txt = glifo[est]
            pct = min(100.0, sm.dem[g] / 14.0 * 100)
            seg = f" · {sm.t:.0f}s" if est == "verde" else ""
            partes.append(f"<div class='r'><span class='lamp {clase}'><i>{letra}</i></span>{nom}: <b>{txt}</b>{seg} · demanda {sm.dem[g]:.1f}</div>"
                          f"<div class='bar' role='progressbar' aria-label='Demanda de {nom}' aria-valuemin='0' aria-valuemax='100' "
                          f"aria-valuenow='{pct:.0f}'><div style='width:{pct:.0f}%;background:{col[est]}'></div></div>")
    partes.append("</div>")
    return "".join(partes)


# =========================================================
# ESTADO DE LA APLICACIÓN
# =========================================================
def hora():
    return datetime.now().strftime("%H:%M:%S")


MAPA_CENTRO0 = (float(np.mean([v[0] for v in list(CAMARAS.values())[:5]])), float(np.mean([v[1] for v in list(CAMARAS.values())[:5]])))


def init_state():
    ss = st.session_state
    if "init" in ss:
        return
    ss.init = True
    ss.camara_activa = "Terminal Terrestre (Av. Julio Robles)"
    ss.reproduciendo = False
    ss.sonar = False
    ss.aviso = None
    ss.aviso_vis = None
    ss.confirmar = None
    ss.undo = None
    ss.map_lat, ss.map_lon, ss.map_zoom = MAPA_CENTRO0[0], MAPA_CENTRO0[1], 12
    ss.ihm_msg = None
    ss.uat_msg = None
    ss.uat_confirm = False
    ss.uat_acta = None
    ss.unidades = {f"PAT-{i:02d}": "Disponible" for i in range(1, 15)}
    ss.bitacora = []
    ss.inc_seq = 0
    ss.incidentes = []
    ahora = datetime.now()
    for i, (cam, tipo) in enumerate([("Terminal Terrestre (Av. Julio Robles)", "Accidente de Tránsito"),
                                     ("Mercado San Miguel", "Altercado / Posible Robo"),
                                     ("Avenida Coral y Sucre", "Congestión Vehicular Severa")]):
        crear_incidente(cam, tipo, (ahora - timedelta(minutes=9 - i * 3)).strftime("%H:%M:%S"))
    rng = np.random.default_rng(42)
    n = 20
    ss.df_pruebas = pd.DataFrame({
        "ID_Prueba": [f"USR-{i:03d}" for i in range(1, n + 1)],
        "Rol": rng.choice(["Operador ECU", "Policía Nacional", "Agente Tránsito"], n),
        "Eficiencia (seg)": np.round(rng.uniform(2.0, 5.5, n), 1),
        "Eficacia (%)": rng.choice([80, 90, 100, 100, 100], n),
        "Satisfacción (SUS 0-100)": rng.integers(70, 98, n).astype(float),
        "Carga Cognitiva (NASA 0-100)": rng.integers(15, 40, n).astype(float),
        "Origen": "Demo",
    })


def log(msg):
    st.session_state.bitacora.insert(0, {"Hora": hora(), "Evento": msg})


def crear_incidente(cam, tipo, h=None):
    ss = st.session_state
    ss.inc_seq += 1
    esc_, sev = TIPOS[tipo]
    inc = dict(id=f"INC-{ss.inc_seq:03d}", camara=cam, tipo=tipo, esc=esc_, severidad=sev,
               estado="Nuevo", hora=h or hora(), unidad=None)
    ss.incidentes.append(inc)
    log(f"Nueva alerta {tipo} en {cam}")
    return inc


def buscar(iid):
    return next(i for i in st.session_state.incidentes if i["id"] == iid)


def cb_ver(cam):
    st.session_state.camara_activa = cam
    st.session_state.reproduciendo = True
    st.session_state.menu = NAV[0]          # desde el mapa también lleva al visor en vivo


def cb_play(v):
    st.session_state.reproduciendo = v


def cb_despachar(iid):
    ss = st.session_state
    inc = buscar(iid)
    libre = next((u for u, e in ss.unidades.items() if e == "Disponible"), None)
    if libre is None:
        st.toast("No hay unidades disponibles", icon="⚠️")
        avisar("No hay unidades disponibles para despachar. Espere a que alguna quede libre.", "error")
        return
    ss.unidades[libre] = "En servicio"
    inc["estado"], inc["unidad"] = "Despachado", libre
    log(f"{libre} despachada a {inc['camara']} ({inc['id']})")
    st.toast(f"{libre} en camino a {inc['camara']}", icon="🚓")
    avisar(f"{libre} despachada a {inc['camara']} ({inc['id']}). La alerta ahora está en estado despachado.", "ok", sonido=True)


def cb_pedir_resolver(iid):
    st.session_state.confirmar = iid


def cb_cancelar_resolver():
    st.session_state.confirmar = None


def cb_resolver(iid):
    ss = st.session_state
    inc = buscar(iid)
    ss.undo = dict(id=iid, estado=inc["estado"], unidad=inc["unidad"])     # permite deshacer
    if inc["unidad"]:
        ss.unidades[inc["unidad"]] = "Disponible"
    inc["estado"] = "Resuelto"
    ss.confirmar = None
    log(f"{inc['id']} resuelto en {inc['camara']}")
    st.toast(f"{inc['id']} marcado como resuelto", icon="✅")
    avisar(f"{inc['id']} resuelto en {inc['camara']}. Si fue un error, use «Deshacer».", "ok")


def cb_deshacer():
    ss = st.session_state
    u = ss.undo
    if not u:
        return
    inc = buscar(u["id"])
    inc["estado"], inc["unidad"] = u["estado"], u["unidad"]
    if u["unidad"]:
        if ss.unidades.get(u["unidad"]) == "Disponible":
            ss.unidades[u["unidad"]] = "En servicio"
        else:                                  # la unidad se reasignó mientras tanto
            inc["estado"], inc["unidad"] = "Nuevo", None
    log(f"{inc['id']} reabierto (deshacer)")
    ss.undo = None
    avisar(f"{inc['id']} volvió a estado «{inc['estado']}».", "info")


def cb_nueva_alerta():
    ss = st.session_state
    libres = [c for c in CAMARAS if not any(i["camara"] == c and i["estado"] != "Resuelto" for i in ss.incidentes)]
    if not libres:
        st.toast("Todas las cámaras ya tienen una alerta activa", icon="ℹ️")
        avisar("Todas las cámaras ya tienen una alerta activa. No se creó una nueva.", "info")
        return
    rng = np.random.default_rng()
    inc = crear_incidente(str(rng.choice(libres)), str(rng.choice(list(TIPOS))))
    ss.sonar = True
    avisar(lectura_alerta(inc), NIVEL_JS[inc["severidad"]], sonido=True)


def escenario_de(cam):
    for i in st.session_state.incidentes:
        if i["camara"] == cam and i["estado"] != "Resuelto":
            return i["esc"]
    return "normal"


# =========================================================
# PÁGINAS
# =========================================================
def pagina_dashboard():
    ss = st.session_state
    migas("Centro de Comando")
    st.markdown(f"""
        <div class='hero'>
          <div class='brand'><span class='ojo' aria-hidden='true'>👁️</span>
          <div><h1>Centro de Comando y Control (C3)</h1>
          <small>Sistema Inteligente de Monitoreo Urbano · Tulcán · actualizado {hora()}</small></div></div>
          <div class='pill' data-a11y='Estado del sistema: en línea.'><span class='dot'></span> ✔ SISTEMA EN LÍNEA</div>
        </div>""", unsafe_allow_html=True)
    ayuda("Aquí ve las alertas, las cámaras y el video en vivo. Pulse «Ver» en una alerta para mirar su cámara. "
          "Pulse «Despachar» para enviar una patrulla y «Resolver» cuando el caso termine.")

    activos = [i for i in ss.incidentes if i["estado"] != "Resuelto"]
    libres = sum(1 for e in ss.unidades.values() if e == "Disponible")
    n_cruces = sum(len(p["cruces"]) for p in PERFILES.values())
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Cámaras en red", TOTAL_CAMARAS_RED, f"{len(CAMARAS)} en este panel")
    m2.metric("Alertas activas", len(activos), f"{sum(1 for i in activos if i['severidad'] == 'Crítica')} críticas", delta_color="inverse")
    m3.metric("Latencia IA (demo)", "0.45 s", "-0.1 s", delta_color="inverse")
    m4.metric("Unidades disponibles", f"{libres} / {len(ss.unidades)}", f"{len(ss.unidades) - libres} en servicio", delta_color="off")
    m5.metric("Cruces con semáforo IA", n_cruces, "con sensores de tráfico", delta_color="off")
    st.write("")

    col_v, col_a = st.columns([2.2, 1.2], gap="large")

    with col_v:
        st.subheader("📹 Visor en vivo")
        c1, c2, c3 = st.columns([3, 1.2, 1.2])
        c1.selectbox("Cámara", list(CAMARAS), key="camara_activa", help="Elija qué cámara quiere ver.")
        c2.button("▶ Reproducir", on_click=cb_play, args=(True,), type="primary", use_container_width=True)
        c3.button("⏹ Detener", on_click=cb_play, args=(False,), use_container_width=True)
        o1, o2, o3, o4, o5 = st.columns([1.3, 1, 1.2, 1.1, 1.5])
        o1.radio("Iluminación", ["Día", "Noche"], horizontal=True, key="opt_modo")
        o2.toggle("Lluvia", key="opt_lluvia")
        o3.toggle("Detección IA", value=True, key="opt_det")
        o4.toggle("Efecto CCTV", value=True, key="opt_cctv")
        o5.selectbox("Modo del semáforo", ["Adaptativo", "Tiempo fijo"], key="opt_sem")
        video_box = st.container()
        sem_box = st.container()

    with col_a:
        st.subheader("🚨 Alertas")
        if ss.undo:
            st.button(f"↩ Deshacer: reabrir {ss.undo['id']}", key="undo_btn", on_click=cb_deshacer, use_container_width=True)
        if not activos:
            st.markdown("<div class='card sev-ok' data-a11y='Sin alertas activas. Todas las zonas operan con normalidad.'>"
                        "<div class='tag'>✅ NORMAL</div><div class='t'>Sin alertas activas</div>"
                        "<div class='d'>Todas las zonas operan con normalidad.</div></div>", unsafe_allow_html=True)
        for inc in activos:
            st.markdown(html_alerta(inc), unsafe_allow_html=True)
            if ss.confirmar == inc["id"]:
                st.warning(f"¿Marcar {inc['id']} como resuelto? Se libera la unidad asignada. Podrá deshacerlo después.")
                b1, b2 = st.columns(2)
                b1.button("✅ Sí, resolver", key=f"ok_{inc['id']}", on_click=cb_resolver, args=(inc["id"],), type="primary", use_container_width=True)
                b2.button("↩ No, cancelar", key=f"no_{inc['id']}", on_click=cb_cancelar_resolver, use_container_width=True)
            else:
                b1, b2, b3 = st.columns(3)
                b1.button("👁️ Ver", key=f"v_{inc['id']}", on_click=cb_ver, args=(inc["camara"],), use_container_width=True)
                b2.button("🚓 Despachar", key=f"d_{inc['id']}", on_click=cb_despachar, args=(inc["id"],),
                          type="primary", disabled=inc["estado"] != "Nuevo", use_container_width=True)
                b3.button("✔ Resolver", key=f"r_{inc['id']}", on_click=cb_pedir_resolver, args=(inc["id"],), use_container_width=True)

    st.write("---")
    t1, t2, t3 = st.tabs(["✅ Estado de cámaras", "🚓 Unidades", "📜 Bitácora"])
    with t1:
        cols = st.columns(3)
        for n, cam in enumerate(CAMARAS):
            esc_ = escenario_de(cam)
            ok = esc_ == "normal"
            lectura = (f"Cámara {cam}. Estado: normal. Flujo regular, sin anomalías." if ok else
                       f"Cámara {cam}. Estado: anomalía detectada por inteligencia artificial: {ESC_NOMBRE[esc_]}.")
            with cols[n % 3]:
                st.markdown(f"<div class='card {'sev-ok' if ok else 'sev-critica'}' data-a11y='{atr(lectura)}'>"
                            f"<div class='tag'>{'✔️ NORMAL' if ok else '⚠️ ANOMALÍA'}</div><div class='t'>{esc(cam)}</div>"
                            f"<div class='d'>{'Flujo regular. Sin anomalías.' if ok else 'Anomalía detectada por IA: ' + esc(ESC_NOMBRE[esc_])}</div></div>",
                            unsafe_allow_html=True)
                st.button("Ver en vivo", key=f"cam_{n}", on_click=cb_ver, args=(cam,), use_container_width=True)
    with t2:
        st.dataframe(pd.DataFrame({"Unidad": list(ss.unidades), "Estado": list(ss.unidades.values())}),
                     use_container_width=True, hide_index=True)
    with t3:
        if ss.bitacora:
            st.dataframe(pd.DataFrame(ss.bitacora), use_container_width=True, hide_index=True)
        else:
            st.caption("Aún no hay eventos registrados.")
        if ss.incidentes:
            df_inc = pd.DataFrame(ss.incidentes).drop(columns=["esc"])
            st.download_button("⬇️ Exportar incidentes (CSV)", df_inc.to_csv(index=False).encode("utf-8"),
                               "incidentes_tulcan.csv", "text/csv")

    # --- El video se dibuja al final: el bucle bloquea el resto del script ---
    cam = ss.camara_activa
    esc_ = escenario_de(cam)
    night = ss.get("opt_modo", "Día") == "Noche"
    rain = ss.get("opt_lluvia", False)
    det = ss.get("opt_det", True)
    cctv = ss.get("opt_cctv", True)
    modo = "adaptativo" if ss.get("opt_sem", "Adaptativo") == "Adaptativo" else "fijo"
    alt_video = f"Cámara de vigilancia {cam}. {ESC_NOMBRE.get(esc_, '')}. Simulación procedural con recuadros de detección."
    with video_box:
        estado_ph = st.empty()
        ph = st.empty()
        desc_ph = st.empty()
        info = st.empty()
    with sem_box:
        sem_ph = st.empty()
    if ss.reproduciendo:
        estado_ph.markdown("<span class='estado-video ev-vivo' data-a11y='Estado del video: en vivo, procesando.'>● EN VIVO · procesando video…</span>",
                           unsafe_allow_html=True)
        sim = Sim(PERFILES[cam], esc_, modo, seed=int(time.time() * 1000) % 100000)
        sim.precalentar(30)
        total = 30 * FPS
        for t in range(total):
            t0 = time.time()
            sim.step(1.0 / FPS)
            mostrar_img(ph, render_frame(t, esc_, cam, night, rain, det, cctv, sim), alt_video)
            if t % 6 == 0:
                sem_ph.markdown(html_sem(sim, cam), unsafe_allow_html=True)
            if t % 24 == 0:
                desc_ph.markdown(f"<div class='desc-escena' data-a11y='Descripción de la escena. {atr(descripcion_escena(cam, esc_, sim, night, rain))}'>"
                                 f"📝 <b>Descripción de la escena:</b> {esc(descripcion_escena(cam, esc_, sim, night, rain))}</div>", unsafe_allow_html=True)
            time.sleep(max(0.0, 1.0 / FPS - (time.time() - t0)))
        for _, ev in sim.eventos[-6:]:
            log(f"{cam} · {ev}")
        ss.reproduciendo = False
        estado_ph.markdown("<span class='estado-video ev-pausa' data-a11y='Estado del video: en pausa.'>⏸ EN PAUSA</span>", unsafe_allow_html=True)
        info.caption("Señal en pausa para ahorrar ancho de banda. Pulsa ▶ Reproducir para continuar.")
    else:
        sim = poster_sim(cam, esc_, modo)
        estado_ph.markdown("<span class='estado-video ev-pausa' data-a11y='Estado del video: vista previa, en pausa.'>⏸ VISTA PREVIA</span>", unsafe_allow_html=True)
        mostrar_img(ph, render_frame(POSTER_T[esc_], esc_, cam, night, rain, det, cctv, sim), alt_video)
        desc_ph.markdown(f"<div class='desc-escena' data-a11y='Descripción de la escena. {atr(descripcion_escena(cam, esc_, sim, night, rain))}'>"
                         f"📝 <b>Descripción de la escena:</b> {esc(descripcion_escena(cam, esc_, sim, night, rain))}</div>", unsafe_allow_html=True)
        sem_ph.markdown(html_sem(sim, cam), unsafe_allow_html=True)
        info.caption("Vista previa. Pulsa ▶ Reproducir para ver el video en vivo (simulación procedural).")


def crear_mapa(lats, lons, nombres, estados, textos, centro, zoom):
    alerta = [i for i, e in enumerate(estados) if e == "Alerta"]
    normal = [i for i, e in enumerate(estados) if e != "Alerta"]

    def trazo(idx, nombre, color, size, pref):
        kw = dict(lat=[lats[i] for i in idx], lon=[lons[i] for i in idx], mode="markers+text",
                  text=[pref + nombres[i] for i in idx], textposition="top right", name=nombre,
                  marker=dict(size=size, color=color), hovertext=[textos[i] for i in idx], hoverinfo="text")
        try:
            return go.Scattermap(**kw)
        except AttributeError:
            return go.Scattermapbox(**kw)

    fig = go.Figure([trazo(normal, "✔ Normal (punto pequeño)", "#1de9a6", 14, "✔ "), trazo(alerta, "⚠ Alerta (punto grande)", "#ff5252", 24, "⚠ ")])
    try:
        fig.update_layout(map=dict(style="carto-darkmatter", center=centro, zoom=zoom))
    except Exception:
        fig.update_layout(mapbox=dict(style="carto-darkmatter", center=centro, zoom=zoom))
    fig.update_layout(height=520, margin=dict(l=0, r=0, t=0, b=0), showlegend=True, template="plotly_dark",
                      legend=dict(orientation="h", y=1.02, font=dict(size=14)))
    return fig


def cb_mapa(dlat=0.0, dlon=0.0, dz=0, centrar=False):
    ss = st.session_state
    if centrar:
        ss.map_lat, ss.map_lon, ss.map_zoom = MAPA_CENTRO0[0], MAPA_CENTRO0[1], 12
        return
    paso = 0.008 * (2 ** (12 - ss.map_zoom))
    ss.map_lat += dlat * paso
    ss.map_lon += dlon * paso
    ss.map_zoom = int(min(17, max(8, ss.map_zoom + dz)))


def pagina_mapa():
    ss = st.session_state
    migas("Mapa de Cámaras")
    st.header("🗺️ Mapa de cámaras")
    st.caption("Coordenadas referenciales (aproximadas). Alerta = punto grande con ⚠; normal = punto pequeño con ✔.")
    ayuda("El mapa muestra dónde están las cámaras. Si no puede ver el mapa, use la «Lista accesible» más abajo: dice lo mismo con texto. "
          "Puede mover el mapa con los botones, sin arrastrar.")
    lats, lons, nombres, estados, textos = [], [], [], [], []
    for cam, (la, lo) in CAMARAS.items():
        esc_ = escenario_de(cam)
        lats.append(la)
        lons.append(lo)
        nombres.append(cam)
        estados.append("Alerta" if esc_ != "normal" else "Normal")
        textos.append(f"{cam}<br>{'ALERTA: ' + ESC_NOMBRE[esc_] if esc_ != 'normal' else 'Normal'}<br>Lat {la:.4f}, Lon {lo:.4f}")
    n_al = estados.count("Alerta")

    st.markdown("**Mover el mapa (alternativa a arrastrar):**")
    b = st.columns(7)
    b[0].button("⬆ Norte", on_click=cb_mapa, kwargs=dict(dlat=1), use_container_width=True, key="m_n")
    b[1].button("⬇ Sur", on_click=cb_mapa, kwargs=dict(dlat=-1), use_container_width=True, key="m_s")
    b[2].button("⬅ Oeste", on_click=cb_mapa, kwargs=dict(dlon=-1), use_container_width=True, key="m_o")
    b[3].button("➡ Este", on_click=cb_mapa, kwargs=dict(dlon=1), use_container_width=True, key="m_e")
    b[4].button("➕ Acercar", on_click=cb_mapa, kwargs=dict(dz=1), use_container_width=True, key="m_z1")
    b[5].button("➖ Alejar", on_click=cb_mapa, kwargs=dict(dz=-1), use_container_width=True, key="m_z2")
    b[6].button("⌖ Centrar", on_click=cb_mapa, kwargs=dict(centrar=True), use_container_width=True, key="m_c")

    fig = crear_mapa(lats, lons, nombres, estados, textos, dict(lat=ss.map_lat, lon=ss.map_lon), ss.map_zoom)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(f"<div class='alt-grafico' data-a11y='Descripción del mapa. Mapa de Tulcán con {len(nombres)} cámaras, {n_al} en alerta y "
                f"{len(nombres) - n_al} normales. La lista accesible siguiente describe cada cámara.'>♿ <b>Descripción del mapa:</b> "
                f"{len(nombres)} cámaras en Tulcán; {n_al} en alerta y {len(nombres) - n_al} normales. Use la lista accesible para el detalle.</div>",
                unsafe_allow_html=True)

    st.subheader("📋 Lista accesible de cámaras (alternativa al mapa)")
    orden = sorted(range(len(nombres)), key=lambda i: (estados[i] != "Alerta", nombres[i]))
    cols = st.columns(2)
    for k, i in enumerate(orden):
        cam, est = nombres[i], estados[i]
        esc_ = escenario_de(cam)
        tipo_zona = PERFILES[cam]["tipo"].capitalize()
        lectura = (f"Cámara {cam}. Zona: {tipo_zona}. Estado: {'alerta, ' + ESC_NOMBRE[esc_] if est == 'Alerta' else 'normal'}. "
                   f"Ubicación aproximada: latitud {lats[i]:.4f}, longitud {lons[i]:.4f}.")
        with cols[k % 2]:
            st.markdown(f"<div class='card {'sev-critica' if est == 'Alerta' else 'sev-ok'}' data-a11y='{atr(lectura)}'>"
                        f"<div class='tag'>{'⚠️ ALERTA' if est == 'Alerta' else '✔️ NORMAL'}</div><div class='t'>{esc(cam)}</div>"
                        f"<div class='d'>Zona: {esc(tipo_zona)} · {esc(ESC_NOMBRE[esc_]) if est == 'Alerta' else 'Sin anomalías'}</div>"
                        f"<div class='m'>Lat {lats[i]:.4f} · Lon {lons[i]:.4f}</div></div>", unsafe_allow_html=True)
            st.button("📹 Ver en vivo", key=f"mapcam_{k}", on_click=cb_ver, args=(cam,), use_container_width=True)

    st.subheader("Tabla de cámaras")
    st.dataframe(pd.DataFrame({"Cámara": nombres, "Latitud": lats, "Longitud": lons, "Estado": estados}),
                 use_container_width=True, hide_index=True)


def pagina_semaforos():
    migas("Semáforos Inteligentes")
    st.header("🚦 Semáforos inteligentes con sensores")
    st.markdown("Cada cruce tiene **sensores de lazo** en los carriles de aproximación. El controlador mide la demanda "
                "(vehículos en cola o llegando, ponderados por tipo) y **da el verde a la vía con más tráfico**, respetando "
                "un verde mínimo, un verde máximo y el ámbar. Si detecta una ambulancia, **le da prioridad inmediata**. "
                "Aquí se compara contra un semáforo de **tiempo fijo** con la misma llegada de vehículos.")
    st.markdown("<div class='leyenda' data-a11y='Leyenda de semáforos. Verde, círculo con V: circulen. Ámbar, rombo con A: precaución. Rojo, cuadrado con R: deténgase.'>"
                "<span><span class='lamp l-verde'><i>V</i></span> 🟢 Verde · circulen</span>"
                "<span><span class='lamp l-ambar'><i>A</i></span> 🟡 Ámbar · precaución</span>"
                "<span><span class='lamp l-rojo'><i>R</i></span> 🔴 Rojo · deténgase</span></div>", unsafe_allow_html=True)
    ayuda("Paso 1: elija la cámara. Paso 2: elija la condición del tráfico. Paso 3: pulse «Comparar». Verá cuánto espera cada vehículo con cada modo.")
    c1, c2, c3 = st.columns(3)
    cam = c1.selectbox("Cámara / cruce", list(CAMARAS), key="sem_cam")
    cond = c2.selectbox("Condición", ["Tráfico normal", "Congestión severa", "Vehículo de emergencia"], key="sem_cond")
    seg = c3.slider("Duración simulada (s)", 60, 600, 240, 30)
    esc_ = {"Tráfico normal": "normal", "Congestión severa": "congestion", "Vehículo de emergencia": "emergencia"}[cond]
    b1, b2 = st.columns(2)
    una = b1.button("Comparar en esta cámara", type="primary", use_container_width=True)
    todas = b2.button("Comparar en todas las cámaras", use_container_width=True)

    if una:
        with st.spinner("⏳ Simulando ambos modos con la misma llegada de vehículos..."):
            sims = {m: correr_headless(cam, esc_, m, seg) for m in ("fijo", "adaptativo")}
        rf, ra = sims["fijo"].resumen(), sims["adaptativo"].resumen()
        mejora = (rf["espera"] - ra["espera"]) / rf["espera"] * 100 if rf["espera"] > 0 else 0.0
        st.success(f"✅ Comparación lista. Con sensores cada vehículo espera {ra['espera']:.1f} s; con tiempo fijo, {rf['espera']:.1f} s "
                   f"({'mejora' if mejora >= 0 else 'empeora'} de {abs(mejora):.0f} %).")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Espera media por vehículo", f"{ra['espera']:.1f} s", f"{ra['espera'] - rf['espera']:+.1f} s vs fijo", delta_color="inverse")
        k2.metric("Cola máxima (detenidos)", ra["cola_max"], f"{ra['cola_max'] - rf['cola_max']:+d} vs fijo", delta_color="inverse")
        k3.metric("Vehículos atendidos", ra["atendidos"], f"{ra['atendidos'] - rf['atendidos']:+d} vs fijo")
        k4.metric("Mejora en espera", f"{mejora:.0f} %")
        df = pd.DataFrame([
            {"Modo": "Tiempo fijo", "Espera media (s)": rf["espera"], "Cola máx.": rf["cola_max"], "Atendidos": rf["atendidos"], "Caudal (veh/min)": rf["caudal"]},
            {"Modo": "Adaptativo (sensores)", "Espera media (s)": ra["espera"], "Cola máx.": ra["cola_max"], "Atendidos": ra["atendidos"], "Caudal (veh/min)": ra["caudal"]},
        ])
        st.dataframe(df.style.format({"Espera media (s)": "{:.2f}", "Caudal (veh/min)": "{:.1f}"}), use_container_width=True, hide_index=True)
        fig = px.bar(df, x="Modo", y="Espera media (s)", color="Modo", template="plotly_dark", title="Tiempo de espera medio por vehículo",
                     text_auto=".1f")
        mostrar_grafico(fig, f"Gráfico de barras con dos barras. Tiempo fijo: {rf['espera']:.1f} segundos de espera media. "
                             f"Adaptativo con sensores: {ra['espera']:.1f} segundos. {'La barra adaptativa es más baja, es decir, mejor.' if ra['espera'] < rf['espera'] else 'La barra adaptativa no es más baja en esta simulación.'}",
                        key="g_sem_barras")
        h = pd.DataFrame(sims["adaptativo"].hist)
        if not h.empty:
            g = go.Figure()
            g.add_trace(go.Scatter(x=h["t"], y=h["P"], name="Demanda vía principal", mode="lines"))
            g.add_trace(go.Scatter(x=h["t"], y=h["C"], name="Demanda calle transversal", mode="lines", line=dict(dash="dash")))
            g.add_trace(go.Scatter(x=h["t"], y=h["verde_P"] * max(1.0, float(h[["P", "C"]].max().max())), name="Verde vía principal",
                                   mode="lines", line=dict(shape="hv", dash="dot")))
            g.update_layout(template="plotly_dark", title="Sensores y fase del primer cruce (modo adaptativo)",
                            xaxis_title="Tiempo (s)", yaxis_title="Demanda")
            mostrar_grafico(g, f"Líneas durante {int(h['t'].max())} segundos. Demanda máxima en la vía principal: {h['P'].max():.1f}; "
                               f"en la calle transversal: {h['C'].max():.1f}. La línea punteada marca cuándo la vía principal tuvo luz verde.",
                            key="g_sem_lineas")
    if todas:
        filas = []
        prog = st.progress(0.0, text="Preparando simulación…")
        for n, c in enumerate(CAMARAS):
            rf = correr_headless(c, esc_, "fijo", min(seg, 180)).resumen()
            ra = correr_headless(c, esc_, "adaptativo", min(seg, 180)).resumen()
            filas.append({"Cámara": c, "Espera fijo (s)": rf["espera"], "Espera adaptativo (s)": ra["espera"],
                          "Mejora (%)": (rf["espera"] - ra["espera"]) / rf["espera"] * 100 if rf["espera"] > 0 else 0.0})
            prog.progress((n + 1) / len(CAMARAS), text=f"Simulando cámara {n + 1} de {len(CAMARAS)}: {c}")
        prog.empty()
        dft = pd.DataFrame(filas)
        st.success(f"✅ Simulación terminada en {len(CAMARAS)} cámaras. Mejora media: {dft['Mejora (%)'].mean():.0f} %.")
        st.dataframe(dft.style.format({"Espera fijo (s)": "{:.1f}", "Espera adaptativo (s)": "{:.1f}", "Mejora (%)": "{:.0f}"}),
                     use_container_width=True, hide_index=True)


def pagina_video_real():
    migas("Análisis de Video Real")
    st.header("🎞️ Análisis de video real")
    st.markdown("Sube una grabación real de cámara de seguridad. Se detecta **movimiento** (sustracción de fondo MOG2) "
                "y **personas** (HOG de OpenCV) y se genera una serie de tiempo de actividad. "
                "Son técnicas clásicas: no reemplazan a un modelo de deep learning, pero funcionan sin descargar nada.")
    ayuda("Paso 1: suba un video. Paso 2: ajuste las opciones si quiere. Paso 3: pulse «Analizar video». "
          "Para parar en cualquier momento, pulse «Detener análisis». Al final tendrá un resumen en texto, un gráfico y un archivo CSV.")
    up = st.file_uploader("Video (mp4, avi, mov, mkv) — obligatorio", type=["mp4", "avi", "mov", "mkv"])
    c1, c2, c3 = st.columns(3)
    max_frames = c1.slider("Máx. fotogramas a procesar", 60, 1500, 400, 20)
    sens = c2.slider("Umbral de movimiento (menor = más sensible)", 8, 80, 30)
    usar_hog = c3.toggle("Detectar personas (más lento)", value=True)
    a1, a2 = st.columns(2)
    analizar = a1.button("▶ Analizar video", type="primary", use_container_width=True, disabled=up is None)
    detener = a2.button("⏹ Detener análisis", use_container_width=True)
    if up is None:
        st.info("ℹ️ Sube un video para comenzar. El botón «Analizar video» se activa cuando haya un archivo.")
    if detener:
        st.info("⏹ Análisis detenido. Puede cambiar las opciones y volver a pulsar «Analizar video».")
    elif up is not None and analizar:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(up.name)[1])
        tmp.write(up.getbuffer())
        tmp.close()
        st.markdown("<span class='estado-video ev-vivo' data-a11y='Estado: analizando el video, espere.'>⏳ ANALIZANDO…</span>", unsafe_allow_html=True)
        ph, prog = st.empty(), st.progress(0.0, text="Iniciando análisis…")
        try:
            df = analizar_video(tmp.name, max_frames, sens, usar_hog, ph, prog)
        finally:
            os.remove(tmp.name)
        prog.empty()
        if df is None or df.empty:
            st.error("⛔ No se pudo leer el video. Qué hacer: pruebe con otro archivo o convierta el video a H.264 (mp4).")
            return
        st.success(f"✅ Análisis completo: {len(df)} fotogramas.")
        pico, pers, ocup = int(df["Objetos_en_movimiento"].max()), int(df["Personas"].max()), df["Ocupacion_escena_pct"].max()
        st.markdown(f"<div class='desc-escena' data-a11y='Resumen del análisis. Pico de objetos en movimiento {pico}. Máximo de personas {pers}. Ocupación máxima de la escena {ocup:.1f} por ciento.'>"
                    f"📝 <b>Resumen en texto:</b> se analizaron {len(df)} fotogramas ({df['Tiempo_s'].max():.1f} s). El pico fue de {pico} objetos en movimiento y "
                    f"{pers} personas a la vez. La escena llegó a estar ocupada por movimiento un {ocup:.1f} %.</div>", unsafe_allow_html=True)
        k1, k2, k3 = st.columns(3)
        k1.metric("Pico de objetos en movimiento", pico)
        k2.metric("Máx. personas detectadas", pers)
        k3.metric("Ocupación máx. de escena", f"{ocup:.1f} %")
        fig = px.line(df, x="Tiempo_s", y=["Objetos_en_movimiento", "Personas"], template="plotly_dark",
                      title="Actividad detectada en el tiempo")
        mostrar_grafico(fig, f"Líneas de actividad a lo largo de {df['Tiempo_s'].max():.1f} segundos. Objetos en movimiento: máximo {pico}, "
                             f"promedio {df['Objetos_en_movimiento'].mean():.1f}. Personas: máximo {pers}.", key="g_video")
        st.download_button("⬇️ Descargar resultados (CSV)", df.to_csv(index=False).encode("utf-8"), "analisis_video.csv", "text/csv")


def calcular_sus(resp):
    return sum((r - 1) if i % 2 == 0 else (5 - r) for i, r in enumerate(resp)) * 2.5


SUS_ITEMS = [
    "Creo que me gustaría usar este sistema con frecuencia.",
    "Encontré el sistema innecesariamente complejo.",
    "Pensé que el sistema era fácil de usar.",
    "Creo que necesitaría ayuda de un experto para usarlo.",
    "Las funciones del sistema están bien integradas.",
    "Hubo demasiada inconsistencia en el sistema.",
    "La mayoría de la gente aprendería a usarlo rápidamente.",
    "Encontré el sistema muy incómodo de usar.",
    "Me sentí muy seguro usando el sistema.",
    "Necesité aprender muchas cosas antes de poder usarlo.",
]


def cb_guardar_ihm():
    ss = st.session_state
    faltan = [i + 1 for i in range(len(SUS_ITEMS)) if ss.get(f"sus_{i}") is None]
    if faltan:
        ss.ihm_msg = ("error", f"⛔ Falta responder {len(faltan)} pregunta(s) del cuestionario SUS: {', '.join(map(str, faltan))}. "
                               "Qué hacer: elija un número del 1 al 5 en cada una y vuelva a pulsar «Guardar evaluación».")
        return
    resp = [ss[f"sus_{i}"] for i in range(len(SUS_ITEMS))]
    df = ss.df_pruebas
    sus = calcular_sus(resp)
    nuevo = pd.DataFrame([{"ID_Prueba": f"USR-{len(df) + 1:03d}", "Rol": ss.ihm_rol, "Eficiencia (seg)": ss.ihm_efi,
                           "Eficacia (%)": ss.ihm_efic, "Satisfacción (SUS 0-100)": sus,
                           "Carga Cognitiva (NASA 0-100)": float(ss.ihm_carga), "Origen": "Real"}])
    ss.df_pruebas = pd.concat([df, nuevo], ignore_index=True)
    ss.ihm_msg = ("ok", f"✅ Evaluación guardada. SUS calculado: {sus:.1f}")
    avisar(f"Evaluación guardada. SUS calculado: {sus:.1f}", "ok")
    for i in range(len(SUS_ITEMS)):
        ss[f"sus_{i}"] = None
    ss.ihm_efi, ss.ihm_carga, ss.ihm_efic = 3.5, 25, 100


def nivel_sus(x):
    return "Excelente (>80)" if x > 80 else ("Aceptable (>68)" if x > 68 else "Deficiente")


def pagina_ihm():
    ss = st.session_state
    migas("Pruebas IHM")
    st.header("🧪 Análisis de Interacción Hombre-Máquina")
    ayuda("Aquí se miden la rapidez, el éxito y la satisfacción de las personas que prueban el sistema. "
          "Abajo puede registrar una nueva prueba: complete los campos marcados con * y pulse «Guardar evaluación».")
    df = ss.df_pruebas
    n_demo = int((df["Origen"] == "Demo").sum())
    if n_demo:
        st.warning(f"⚠️ {n_demo} de {len(df)} registros son **datos de demostración generados aleatoriamente**. "
                   "Reemplázalos por pruebas reales antes de presentar resultados.")
        st.button("🗑️ Eliminar datos de demostración", on_click=lambda: ss.__setitem__("df_pruebas", df[df["Origen"] != "Demo"].reset_index(drop=True)))
    if df.empty:
        st.info("No hay pruebas registradas. Agrega una abajo.")
    else:
        sus, nasa = df["Satisfacción (SUS 0-100)"].mean(), df["Carga Cognitiva (NASA 0-100)"].mean()
        efi = df["Eficiencia (seg)"].mean()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Eficiencia prom.", f"{efi:.1f} s", f"{efi - 4.0:+.1f} s vs meta 4 s", delta_color="inverse")
        c2.metric("Eficacia prom.", f"{df['Eficacia (%)'].mean():.1f} %")
        c3.metric("Satisfacción (SUS)", f"{sus:.1f} / 100", nivel_sus(sus), delta_color="off")
        c4.metric("Carga cognitiva (NASA-TLX)", f"{nasa:.1f} / 100", "Baja" if nasa < 40 else "Alta", delta_color="off")
        st.markdown(f"<div class='desc-escena' data-a11y='Resultado en texto. Satisfacción SUS {sus:.1f} de 100, nivel {nivel_sus(sus)}. Carga cognitiva {nasa:.1f}, {'baja' if nasa < 40 else 'alta'}.'>"
                    f"📝 <b>Resultado en texto:</b> la satisfacción es {sus:.1f} de 100 ({nivel_sus(sus)}); la carga mental es "
                    f"{'baja' if nasa < 40 else 'alta'} ({nasa:.1f}); la eficiencia media es {efi:.1f} s.</div>", unsafe_allow_html=True)
        st.write("---")
        g1, g2 = st.columns(2)
        with g1:
            fig1 = px.scatter(df, x="Carga Cognitiva (NASA 0-100)", y="Satisfacción (SUS 0-100)", color="Rol",
                              size="Eficacia (%)", template="plotly_dark", title="Satisfacción vs. carga mental")
            mostrar_grafico(fig1, f"Gráfico de puntos con {len(df)} pruebas. Cada punto es una persona: a menor carga mental suele haber mayor satisfacción. "
                                  f"Satisfacción media {sus:.1f}; carga media {nasa:.1f}.", key="g_ihm_1")
        with g2:
            fig2 = px.box(df, x="Rol", y="Eficiencia (seg)", color="Rol", points="all", template="plotly_dark",
                          title="Tiempo de respuesta por rol")
            med = df.groupby("Rol")["Eficiencia (seg)"].median()
            mostrar_grafico(fig2, "Cajas por rol con el tiempo de respuesta. Medianas: " + "; ".join(f"{r}: {v:.1f} s" for r, v in med.items()) + ".",
                            key="g_ihm_2")
        st.dataframe(df, use_container_width=True, height=220)
        st.download_button("⬇️ Exportar pruebas (CSV)", df.to_csv(index=False).encode("utf-8"), "pruebas_ihm.csv", "text/csv")

    st.write("---")
    st.subheader("Registrar nueva prueba")
    st.caption("Los campos con * son obligatorios.")
    f1, f2 = st.columns(2)
    f1.selectbox("Perfil evaluador *", ["Operador ECU", "Policía Nacional", "Agente Tránsito", "Autoridad Municipal"], key="ihm_rol")
    f1.slider("Eficiencia (segundos para reaccionar) *", 1.0, 10.0, 3.5, key="ihm_efi", help="Cuántos segundos tardó la persona en reaccionar.")
    f1.radio("Eficacia (resolvió la tarea) *", [100, 50, 0], horizontal=True, key="ihm_efic", help="100 = la resolvió; 50 = a medias; 0 = no pudo.")
    f2.slider("Carga cognitiva (NASA-TLX) *", 0, 100, 25, key="ihm_carga", help="Menor puntaje = la interfaz cansa menos.")
    st.markdown("**Cuestionario SUS** — 1 = totalmente en desacuerdo, 5 = totalmente de acuerdo *")
    for i, txt in enumerate(SUS_ITEMS):
        st.radio(f"{i + 1}. {txt}", [1, 2, 3, 4, 5], index=None, horizontal=True, key=f"sus_{i}")
    hechas = sum(1 for i in range(len(SUS_ITEMS)) if ss.get(f"sus_{i}") is not None)
    st.progress(hechas / len(SUS_ITEMS), text=f"Progreso del cuestionario: {hechas} de {len(SUS_ITEMS)} preguntas respondidas")
    if hechas < len(SUS_ITEMS):
        st.caption(f"⚠️ Faltan {len(SUS_ITEMS) - hechas} pregunta(s) por responder.")
    else:
        st.caption("✅ Cuestionario completo. Ya puede guardar.")
    st.button("💾 Guardar evaluación", type="primary", on_click=cb_guardar_ihm)
    if ss.ihm_msg:
        (st.success if ss.ihm_msg[0] == "ok" else st.error)(ss.ihm_msg[1])


CRIT_UAT = [
    "1. El sistema cubre puntos estratégicos de Tulcán (Terminal, mercados, avenidas, frontera).",
    "2. La interfaz prioriza las alertas críticas y reduce la carga cognitiva.",
    "3. Las pruebas de usabilidad reales confirman alta satisfacción (SUS > 68; ideal > 80).",
    "4. Los controles de video (reproducir/detener) y despacho responden correctamente.",
    "5. Las alertas quedan registradas en bitácora y pueden exportarse.",
    "6. Los semáforos con sensores dan prioridad a la vía con más tráfico y a los vehículos de emergencia.",
]


def cb_uat_pedir():
    ss = st.session_state
    crit = [ss.get(f"uat_c{i}", False) for i in range(len(CRIT_UAT))]
    if not all(crit):
        ss.uat_msg = ("error", "⚠️ Debes cumplir y marcar todos los criterios para aprobar. "
                              f"Faltan {len(crit) - sum(crit)} por marcar.")
        ss.uat_confirm = False
    elif not ss.get("uat_firma", "").strip():
        ss.uat_msg = ("error", "⚠️ La firma es obligatoria. Escriba el nombre del responsable del proyecto.")
        ss.uat_confirm = False
    else:
        ss.uat_msg = None
        ss.uat_confirm = True


def cb_uat_cancelar():
    st.session_state.uat_confirm = False


def cb_uat_aprobar():
    ss = st.session_state
    df = ss.df_pruebas
    sus_real = df[df["Origen"] == "Real"]["Satisfacción (SUS 0-100)"]
    resueltos = sum(1 for i in ss.incidentes if i["estado"] == "Resuelto")
    firma, cargo = ss.uat_firma.strip(), ss.uat_cargo
    crit = [ss.get(f"uat_c{i}", False) for i in range(len(CRIT_UAT))]
    acta = (f"ACTA DE ACEPTACIÓN - OJO DE TULCÁN\nFecha: {datetime.now():%Y-%m-%d %H:%M}\n"
            f"Responsable: {firma} ({cargo})\nCriterios cumplidos: {sum(crit)}/{len(crit)}\n"
            f"Pruebas IHM registradas: {len(df)} (reales: {len(sus_real)})\n"
            f"Incidentes resueltos en sesión: {resueltos}\n")
    ss.uat_acta = dict(texto=acta, firma=firma, cargo=cargo)
    ss.uat_confirm = False
    ss.uat_msg = None
    ss.uat_balloons = True
    avisar(f"Sistema aprobado por {firma} ({cargo}). El acta está lista para descargar.", "ok", sonido=True)


def cb_uat_reset():
    ss = st.session_state
    ss.uat_acta = None
    for i in range(len(CRIT_UAT)):
        ss[f"uat_c{i}"] = False
    ss.uat_firma = ""


def pagina_uat():
    ss = st.session_state
    migas("Certificación UAT")
    st.header("✅ Pruebas de Aceptación del Usuario (UAT)")
    st.info("El cliente valida que el prototipo resuelve el problema de «falta de cámaras y respuesta lenta en Tulcán».")
    ayuda("Marque cada criterio que el sistema cumple, escriba el nombre de quien firma y pulse «Aprobar pase a producción». "
          "Se le pedirá confirmar antes de aprobar. Al final podrá descargar el acta.")
    df = ss.df_pruebas
    sus_real = df[df["Origen"] == "Real"]["Satisfacción (SUS 0-100)"]
    st.caption(f"SUS con pruebas reales: {sus_real.mean():.1f} (n={len(sus_real)})" if len(sus_real) else
               "Aún no hay pruebas SUS reales registradas.")
    if ss.get("uat_balloons"):
        ss.uat_balloons = False
        st.balloons()
    if ss.uat_acta:
        a = ss.uat_acta
        st.success(f"✅ Sistema aprobado por {a['firma']} ({a['cargo']}).")
        st.download_button("⬇️ Descargar acta", a["texto"].encode("utf-8"), "acta_uat.txt", "text/plain")
        st.text(a["texto"])
        st.button("↺ Iniciar una nueva certificación", on_click=cb_uat_reset)
        return
    st.write("### Criterios de aceptación")
    for i, txt in enumerate(CRIT_UAT):
        st.checkbox(txt, key=f"uat_c{i}")
    marc = sum(1 for i in range(len(CRIT_UAT)) if ss.get(f"uat_c{i}", False))
    st.progress(marc / len(CRIT_UAT), text=f"Criterios marcados: {marc} de {len(CRIT_UAT)}")
    st.write("### Firma electrónica")
    st.text_input("Nombre del responsable del proyecto: *", key="uat_firma", placeholder="Nombre y apellido",
                  help="Obligatorio. Es quien firma el acta.")
    if not ss.get("uat_firma", "").strip():
        st.caption("⚠️ La firma es obligatoria.")
    st.selectbox("Cargo: *", ["Alcaldía de Tulcán", "Director ECU 911", "Supervisor de Proyecto UPEC"], key="uat_cargo")
    st.button("Aprobar pase a producción", type="primary", on_click=cb_uat_pedir)
    if ss.uat_msg:
        st.error(ss.uat_msg[1])
    if ss.uat_confirm:
        st.warning(f"¿Confirma que {ss.uat_firma.strip()} ({ss.uat_cargo}) aprueba el pase a producción? Se generará el acta.")
        c1, c2 = st.columns(2)
        c1.button("✅ Sí, aprobar", on_click=cb_uat_aprobar, type="primary", use_container_width=True)
        c2.button("↩ No, volver", on_click=cb_uat_cancelar, use_container_width=True)


# =========================================================
# MAIN
# =========================================================
NAV = ["🎛️ Centro de Comando", "🗺️ Mapa de Cámaras", "🚦 Semáforos Inteligentes", "🎞️ Análisis de Video Real",
       "🧪 Pruebas IHM", "✅ Certificación UAT"]


def main():
    init_state()
    with st.sidebar:
        st.markdown("<div class='brand'><span class='ojo' aria-hidden='true'>👁️</span> Ojo de Tulcán</div>", unsafe_allow_html=True)
        st.caption("Sistema Inteligente de Monitoreo Urbano")
        st.markdown("**Menú principal**")
        menu = st.radio("Navegación", NAV, key="menu", label_visibility="collapsed")
        st.write("---")
        st.button("➕ Generar alerta de prueba", on_click=cb_nueva_alerta, use_container_width=True)
        st.caption("Los datos de alertas, unidades y video del panel son una simulación de demostración.")
        st.caption("♿ Accesibilidad: botón en la esquina inferior derecha o tecla Alt+A.")
        inyectar_accesibilidad()
    mostrar_aviso()
    if st.session_state.sonar:      # compatibilidad con el flujo original
        st.session_state.sonar = False
    {NAV[0]: pagina_dashboard, NAV[1]: pagina_mapa, NAV[2]: pagina_semaforos, NAV[3]: pagina_video_real,
     NAV[4]: pagina_ihm, NAV[5]: pagina_uat}[menu]()


if __name__ == "__main__":
    main()