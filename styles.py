"""CraveArc visual system."""
CSS = '''
<style>
:root { --ink:#122033; --muted:#64748b; --cream:#fffaf5; --orange:#ff5a36; --orange-dark:#e94625; --teal:#0fa89a; --lime:#b8e23b; --line:#e8edf3; }
.stApp { background:linear-gradient(180deg,#fff8f4 0,#ffffff 34%); color:var(--ink); }
header[data-testid="stHeader"] { background:rgba(255,250,245,.92); border-bottom:1px solid #f4e5de; }
#MainMenu, footer { visibility:hidden; }
.block-container { max-width:1180px; padding-top:1.5rem; padding-bottom:3rem; }
.brand { font-size:1.75rem; font-weight:850; letter-spacing:-.065em; color:var(--ink); line-height:1; } .brand span { color:var(--orange); }
.app-header { background:#fff; border:1px solid #f1e5df; box-shadow:0 8px 24px rgba(24,40,62,.07); border-radius:18px; padding:.9rem 1.1rem; margin:0 0 1.25rem; display:flex; align-items:center; justify-content:space-between; gap:1rem; }.app-header .tagline{font-size:.78rem;color:var(--muted);font-weight:700;letter-spacing:.02em;margin-top:.23rem}.app-header .brand{font-size:1.6rem}
.eyebrow { font-size:.75rem; text-transform:uppercase; letter-spacing:.12em; font-weight:800; color:var(--orange-dark); }
.hero { background:radial-gradient(circle at 78% 20%,#ffc952 0 2%,transparent 18%),linear-gradient(120deg,#152b45,#23476c); border-radius:26px; padding:3.2rem 3.4rem; color:white; overflow:hidden; position:relative; }
.hero h1 { font-size:clamp(2.2rem,5vw,4.5rem); line-height:1.02; letter-spacing:-.065em; margin:.3rem 0 1rem; max-width:680px; } .hero p { max-width:520px; color:#d9e8f5; font-size:1.05rem; }
.hero-badge { display:inline-block; padding:.45rem .8rem; background:rgba(255,255,255,.13); border:1px solid rgba(255,255,255,.2); border-radius:99px; font-weight:700; }
.section-title { margin:2.5rem 0 1rem; font-size:1.45rem; letter-spacing:-.04em; }.section-sub { color:var(--muted); margin-top:-.8rem; }
.food-card,.restaurant-card,.metric-card,.summary-card { background:#fff; border:1px solid var(--line); border-radius:18px; padding:1rem; box-shadow:0 10px 26px rgba(20,42,68,.06); height:100%; }
.food-emoji,.restaurant-emoji { display:flex; align-items:center; justify-content:center; background:linear-gradient(145deg,#fff2dc,#ffe2d5); border-radius:14px; font-size:2.35rem; min-height:92px; overflow:hidden; }.restaurant-emoji{min-height:112px;font-size:3.5rem;}.food-image{width:100%;height:92px;object-fit:cover;display:block}
.card-title { font-weight:800; font-size:1rem; margin:.75rem 0 .2rem; }.muted { color:var(--muted); font-size:.84rem; }.price { font-weight:850; font-size:1.08rem; }
.chip { display:inline-block; padding:.2rem .52rem; border-radius:99px; background:#edf9f6; color:#087f74; font-size:.72rem; font-weight:800; margin-right:.25rem; }.chip.orange { background:#fff0eb;color:#c83c21; }.chip.dark {background:#edf2f7;color:#334155;}
.metric-value { font-size:1.75rem; font-weight:850; letter-spacing:-.05em; }.metric-label {font-size:.8rem;color:var(--muted);font-weight:700;}
.status { padding:.3rem .65rem; border-radius:99px; font-size:.75rem; font-weight:800; display:inline-block; }.status-placed{background:#fff2cf;color:#8a5b00}.status-preparing{background:#e8f0ff;color:#2757a5}.status-out-for-delivery{background:#e6f8f4;color:#087e70}.status-delivered{background:#eaf7d2;color:#4a7704}.status-cancelled{background:#ffe9e9;color:#b22222}
.timeline { display:flex; gap:.45rem; align-items:flex-start; margin:1.1rem 0; }.step { flex:1; text-align:center; color:#94a3b8; font-size:.75rem; font-weight:700; position:relative; }.step:before { content:'✓'; display:block; margin:auto auto .35rem; width:28px;height:28px;line-height:28px;border-radius:50%;background:#e8edf3;color:#94a3b8; }.step.active {color:var(--ink)}.step.active:before {background:var(--teal);color:white}.step.current:before {background:var(--orange);color:white;box-shadow:0 0 0 5px #ffede8}
div.stButton > button { background:var(--orange); color:#fff; border:0; border-radius:10px; font-weight:800; padding:.55rem .9rem; transition:.2s; } div.stButton > button:hover {background:var(--orange-dark); transform:translateY(-1px);}
div[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); padding:.8rem 1rem; border-radius:16px; } .stTextInput input,.stSelectbox div[data-baseweb="select"]>div,.stTextArea textarea { border-radius:10px!important; }
@media(max-width:700px){.block-container{padding-left:1rem;padding-right:1rem}.app-header{padding:.75rem .85rem}.app-header .tagline{display:none}.hero{padding:2rem 1.4rem}.hero h1{font-size:2.5rem}.food-emoji{min-height:72px}.timeline{gap:.1rem}.step{font-size:.62rem}}
</style>'''
