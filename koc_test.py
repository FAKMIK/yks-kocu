"""JARVIS Personal System - Streamlit uygulaması.

Kurulum: pip install -r requirements.txt
API anahtarı: .streamlit/secrets.toml içine GEMINI_API_KEY = "..."
"""

from __future__ import annotations

import hashlib
import ast
from contextlib import contextmanager
import ipaddress
import io
import json
import html
import os
import re
import socket
import sqlite3
import time
import uuid
import hmac
from html.parser import HTMLParser
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

import requests
import streamlit as st
import pandas as pd
try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

try:
    from google import genai
except ImportError:
    genai = None

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import matplotlib.pyplot as plt
except ImportError:
    plt = None


# Sayfa yapılandırması Streamlit komutları arasında ilk sırada olmalıdır.
st.set_page_config(page_title="JARVIS · Kişisel Komuta Odası", page_icon="🌹", layout="wide")

st.markdown("""
<style>
:root { --ink:#14233b; --muted:#68778e; --brand:#3858d6; --mint:#79e0bd; --gold:#ffce73; --line:#e4e9f1; --paper:#f5f7fb; }
html, body, [data-testid="stAppViewContainer"] { background-color:var(--paper); }
[data-testid="stAppViewContainer"] .main { color:var(--ink); font-family:Inter,'Segoe UI',Roboto,sans-serif; }
[data-testid="stMainBlockContainer"] { max-width:1320px; padding-top:1.8rem; padding-bottom:4rem; }
h1,h2,h3 { color:var(--ink); font-weight:700; letter-spacing:-.025em; }
h1 { font-size:2.15rem; } h2 { font-size:1.55rem; } h3 { font-size:1.15rem; }
p, label, [data-testid="stCaptionContainer"] { color:var(--muted); }
[data-testid="stSidebar"] { background:#14233b; border-right:1px solid #23334e; }
[data-testid="stSidebar"] * { color:#e8eef9; }
.side-brand { display:flex; align-items:center; gap:10px; margin:.3rem 0 1.35rem; font-weight:800; letter-spacing:.04em; color:#fff; }
.side-mark { display:grid; place-items:center; width:36px; height:36px; border-radius:12px; background:linear-gradient(135deg,#79e0bd,#9daeff); color:#14233b; font-weight:900; }
.side-nav-label { color:#8fa2bd; font-size:.68rem; font-weight:800; letter-spacing:.16em; margin:1.1rem 0 .45rem; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { padding:.62rem .72rem; border-radius:10px; transition:background .15s ease; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#ffffff0c; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) { background:#ffffff15; color:#fff; }
[data-testid="stSidebar"] [data-testid="stRadio"] label p { color:inherit; font-weight:600; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:3px; }
[data-testid="stSidebar"] [data-testid="stMetric"] { background:#1c2d49; border-color:#314462; }
[data-testid="stSidebar"] [data-testid="stMetricLabel"] p { color:#aab8ce; }
.stButton button,.stDownloadButton button { min-height:2.65rem; border-radius:11px; font-weight:650; transition:transform .16s ease, box-shadow .16s ease, background .16s ease; }
.stButton button { background:var(--brand); color:white; border:1px solid var(--brand); box-shadow:0 5px 14px #3858d622; }
.stButton button:hover { background:#2947c3; color:white; border-color:#2947c3; transform:translateY(-1px); box-shadow:0 8px 20px #3858d633; }
.stDownloadButton button { background:#e8edff; color:#2a45ae; border:1px solid #d7dfff; }
.stTextInput input,.stTextArea textarea,.stDateInput input,.stTimeInput input { border-radius:10px; border-color:var(--line); background:white; }
[data-testid="stMetric"] { background:white; border:1px solid var(--line); border-radius:15px; padding:15px 17px; box-shadow:0 3px 12px #23334e08; }
[data-testid="stMetricLabel"] p { font-size:.8rem; font-weight:600; letter-spacing:.025em; }
[data-testid="stMetricValue"] { color:var(--ink); font-weight:750; }
[data-testid="stTabs"] [data-baseweb="tab-list"] { gap:7px; background:#e9edf5; padding:6px; border-radius:14px; }
[data-testid="stTabs"] [data-baseweb="tab"] { height:42px; border-radius:10px; padding:0 15px; color:#5c6b83; font-weight:600; }
[data-testid="stTabs"] [aria-selected="true"] { background:white; color:var(--brand); box-shadow:0 2px 8px #14233b12; }
[data-testid="stExpander"] { background:white; border:1px solid var(--line); border-radius:12px; }
[data-testid="stChatMessage"] { border:1px solid var(--line); border-radius:15px; background:white; padding:1rem 1.2rem; }
[data-testid="stChatInput"] textarea { border-radius:15px; border-color:#d6deec; background:white; }
.hero-card { position:relative; overflow:hidden; display:flex; align-items:center; justify-content:space-between; gap:1.5rem; min-height:245px; padding:2rem 2.4rem; margin:.25rem 0 1.35rem; border-radius:24px; color:white; background:linear-gradient(115deg,#152741 0%,#223f70 57%,#3959d5 100%); box-shadow:0 18px 45px #1d37602a; }
.hero-card:after { content:''; position:absolute; width:280px; height:280px; border-radius:50%; right:16%; top:-190px; background:#79e0bd20; }
.hero-copy { position:relative; z-index:1; max-width:620px; }
.hero-eyebrow { color:#a9f1d8; text-transform:uppercase; font-size:.75rem; font-weight:750; letter-spacing:.15em; }
.hero-card h1 { color:white; font-size:clamp(2rem,4vw,3rem); line-height:1.08; margin:.55rem 0 .8rem; }
.hero-card p { color:#d0d9e9; font-size:1rem; max-width:520px; margin:0; }
.hero-pill { display:inline-flex; margin-top:1.25rem; padding:.48rem .8rem; border:1px solid #ffffff35; border-radius:999px; background:#ffffff12; color:#f2f6ff; font-size:.8rem; }
.hero-art { width:min(31%,300px); min-width:180px; position:relative; z-index:1; }
.hero-card { background:radial-gradient(ellipse at 82% 48%,#7658db38,transparent 35%),radial-gradient(ellipse at 68% 95%,#e74b6830,transparent 38%),linear-gradient(115deg,#0a0d15 0%,#121a2b 58%,#1d2040 100%);border:1px solid #ffffff18; }
.ai-portrait { width:min(34%,320px);min-width:200px;aspect-ratio:1;position:relative;z-index:1;display:grid;place-items:center;isolation:isolate;animation:portrait-float 7s ease-in-out infinite; }
.ai-portrait:before { content:"";position:absolute;inset:12%;border-radius:50%;background:radial-gradient(circle,#9464ff40,transparent 67%);filter:blur(12px); }
.ai-portrait svg { position:relative;width:76%;height:76%;filter:drop-shadow(0 12px 30px #060812aa); }
.ai-portrait-ring { position:absolute;inset:8%;border:1px solid #9d83ff62;border-radius:50%;box-shadow:0 0 26px #8064ff1c,inset 0 0 22px #8064ff12; }
.ai-portrait-ring.ring-a { inset:2%;border-style:dashed;border-color:#e45b8a47;animation:reactor-spin 38s linear infinite; }
.ai-portrait-ring.ring-b { inset:17%;border-color:#5e9dff6b;animation:reactor-spin 26s linear infinite reverse; }
.ai-portrait-caption { position:absolute;bottom:3%;text-align:center;color:#d3c6ff;font:700 .63rem ui-monospace,Consolas,monospace;letter-spacing:.16em; }
@keyframes portrait-float { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-5px); } }
.home-priority-grid { margin:0 0 1.8rem; }
.st-key-home_weather_panel,.st-key-home_tasks_panel { min-height:250px;height:100%;padding:1.1rem 1.2rem;border:1px solid #ffffff14;border-radius:20px;background:linear-gradient(145deg,#111827dc,#0d121ddd);box-shadow:0 16px 42px #0003,inset 0 1px 0 #ffffff0a;backdrop-filter:blur(15px); }
.home-panel-head { display:flex;justify-content:space-between;align-items:center;gap:.7rem;margin-bottom:.8rem; }
.home-panel-head h3 { margin:0;color:#f1effa;font-size:1rem; }
.home-panel-tag { color:#aaa0c5;font-size:.66rem;font-weight:800;letter-spacing:.12em; }
.home-weather-reading { display:flex;align-items:center;gap:1rem;margin:.5rem 0 .75rem; }
.home-weather-temp { font-size:3.3rem;line-height:1;font-weight:720;letter-spacing:-.07em;color:#f8f7ff;font-variant-numeric:tabular-nums; }
.home-weather-summary { color:#bbb8ce;font-size:.86rem;line-height:1.5; }
.home-weather-meta { display:flex;gap:.5rem;flex-wrap:wrap;margin-top:.6rem; }
.home-weather-meta span { padding:.35rem .55rem;border:1px solid #ffffff12;border-radius:10px;color:#c0bdd0;background:#ffffff06;font-size:.72rem; }
.home-task-row { display:flex;align-items:flex-start;gap:.65rem;padding:.65rem 0;border-bottom:1px solid #ffffff0c; }
.home-task-row:last-child { border-bottom:0; }
.home-task-check { color:#81e1b4;font-weight:800; }
.home-task-copy { color:#eeeaf7;font-size:.83rem;line-height:1.45; }
.home-task-copy.is-done { color:#7f899c;text-decoration:line-through; }
.home-task-meta { display:block;color:#8f91a5;font-size:.68rem;margin-top:.18rem; }
.home-empty-task { padding:.85rem;border:1px dashed #ffffff20;border-radius:14px;color:#b7b3c7;font-size:.82rem;line-height:1.5; }
.home-start-button button { background:linear-gradient(100deg,#7256db,#a452c5 58%,#d44d79)!important;color:white!important; }
.ai-assistant-chip { display:inline-flex;align-items:center;gap:.5rem;color:#ded7f4;font-size:.74rem; }
.ai-assistant-chip i { width:7px;height:7px;border-radius:50%;background:#71dcaa;box-shadow:0 0 12px #71dcaa; }
.hero-badge { color:#e5dcff;border-color:#b39bff30;background:#9a79ff14; }
.hero-eyebrow { color:#c9baff!important; }
