import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi Evolusi & Peristiwa Tektonik Lempeng",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi Evolusi Struktur & Peristiwa Geologi Tektonik Lempeng")
st.markdown(
    "Visualisasi penampang geologi organik untuk pembentukan **Accretionary Prism, Trench, "
    "Forearc Basin, Magma Chamber, Sheeted Dikes, dan Suture Zone** beserta kronologi peristiwa geologi."
)

# --- SIDEBAR KONTROL ---
st.sidebar.header("Parameter Geologi")

mode_label = st.sidebar.selectbox(
    "1. Skenario Batas Lempeng",
    [
        "Konvergen: Subduksi (Samudra - Benua)",
        "Konvergen: Subduksi (Samudra - Samudra)",
        "Divergen (Seafloor Spreading)",
        "Konvergen: Kolisi (Benua - Benua)"
    ]
)

speed = st.sidebar.slider(
    "2. Kecepatan Relatif Lempeng (cm/thn)",
    min_value=1.0,
    max_value=15.0,
    value=6.0,
    step=0.5
)

sub_angle = 35
if "Subduksi" in mode_label:
    sub_angle = st.sidebar.slider(
        "3. Sudut Subduksi / Dip Slab (°)",
        min_value=20,
        max_value=60,
        value=35,
        step=5
    )

show_labels = st.sidebar.checkbox("Tampilkan Label Struktur & Proses", value=True)
show_convection = st.sidebar.checkbox("Tampilkan Arus Konveksi Mantel", value=True)
show_quakes = st.sidebar.checkbox("Tampilkan Hiposentrum Gempa", value=True)

if "is_playing" not in st.session_state:
    st.session_state.is_playing = True
if "reset_seed" not in st.session_state:
    st.session_state.reset_seed = 0

col_b1, col_b2 = st.sidebar.columns(2)
if col_b1.button("⏯ Play / Pause", use_container_width=True):
    st.session_state.is_playing = not st.session_state.is_playing
if col_b2.button("🔄 Reset", use_container_width=True):
    st.session_state.reset_seed += 1
    st.session_state.is_playing = True

mode_map = {
    "Konvergen: Subduksi (Samudra - Benua)": "subduction_oc",
    "Konvergen: Subduksi (Samudra - Samudra)": "subduction_oo",
    "Divergen (Seafloor Spreading)": "divergent",
    "Konvergen: Kolisi (Benua - Benua)": "collision"
}

html_code = f"""
<!DOCTYPE html>
<html>
<head>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0;
    background-color: #020617;
    font-family: 'Segoe UI', system-ui, sans-serif;
    color: #f8fafc;
    overflow: hidden;
  }}
  #hud {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(90deg, #0f172a, #1e293b, #0f172a);
    border-bottom: 1px solid rgba(56, 189, 248, 0.2);
    padding: 10px 22px;
    border-radius: 16px 16px 0 0;
    font-size: 13px;
  }}
  .metric strong {{
    color: #38bdf8;
    font-variant-numeric: tabular-nums;
  }}
  .main-grid {{
    display: grid;
    grid-template-columns: 1fr 325px;
    border-radius: 0 0 16px 16px;
    overflow: hidden;
    background: #020617;
  }}
  .canvas-wrap {{
    position: relative;
    background: #020617;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 560px;
  }}
  /* Legenda mengambang tanpa kotak kaku */
  #legend {{
    position: absolute;
    top: 12px;
    left: 14px;
    background: rgba(15, 23, 42, 0.65);
    backdrop-filter: blur(8px);
    padding: 8px 14px;
    border-radius: 20px;
    font-size: 11px;
    pointer-events: none;
    display: flex;
    flex-wrap: wrap;
    gap: 6px 14px;
    max-width: 520px;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }}
  #eventSidebar {{
    background: radial-gradient(circle at top right, #0f172a, #020617);
    padding: 14px 16px;
    height: 560px;
    display: flex;
    flex-direction: column;
  }}
  #eventSidebar h3 {{
    margin: 0 0 10px 0;
    font-size: 12.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #38bdf8;
    padding-bottom: 6px;
    border-bottom: 1px solid rgba(56, 189, 248, 0.15);
  }}
  #eventList {{
    flex: 1;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 9px;
    padding-right: 4px;
  }}
  .ev-card {{
    background: rgba(15, 23, 42, 0.72);
    border-left: 3px solid #38bdf8;
    border-radius: 10px;
    padding: 9px 12px;
    animation: fadeIn 0.35s ease;
  }}
  .ev-card.magma {{ border-left-color: #f97316; }}
  .ev-card.meta {{ border-left-color: #a855f7; }}
  .ev-card.struct {{ border-left-color: #eab308; }}
  .ev-time {{
    font-size: 10.5px;
    color: #94a3b8;
    font-weight: 600;
    margin-bottom: 2px;
  }}
  .ev-title {{
    font-size: 12px;
    font-weight: 700;
    color: #f1f5f9;
    margin-bottom: 3px;
  }}
  .ev-desc {{
    font-size: 11px;
    color: #cbd5e1;
    line-height: 1.42;
  }}
  @keyframes fadeIn {{
    from {{ opacity: 0; transform: translateY(4px); }}
    to {{ opacity: 1; transform: translateY(0); }}
  }}
</style>
</head>
<body>

<div id="hud">
  <div class="metric">Skenario: <strong>{mode_label}</strong></div>
  <div class="metric">Waktu Geologi: <strong id="timeVal">0.0</strong> Ma</div>
  <div class="metric">Pergeseran: <strong id="dispVal">0.0</strong> km</div>
  <div class="metric">Event Seismik: <strong id="quakeVal">0</strong></div>
</div>

<div class="main-grid">
  <div class="canvas-wrap">
    <div id="legend">
      <div class="leg-row"><div class="dot" style="background:#0ea5e9;"></div> Laut</div>
      <div class="leg-row"><div class="dot" style="background:#facc15;"></div> Sedimen</div>
      <div class="leg-row"><div class="dot" style="background:#f59e0b;"></div> Accretionary Prism</div>
      <div class="leg-row"><div class="dot" style="background:#a855f7;"></div> Metamorfisme</div>
      <div class="leg-row"><div class="dot" style="background:#92400e;"></div> Kerak Benua</div>
      <div class="leg-row"><div class="dot" style="background:#475569;"></div> Kerak Samudra</div>
      <div class="leg-row"><div class="dot" style="background:#f97316;"></div> Astenosfer / Magma</div>
      <div class="leg-row"><div class="dot" style="background:#ef4444;"></div> Gempa</div>
    </div>
    <canvas id="c"></canvas>
  </div>

  <div id="eventSidebar">
    <h3>Kronologi Peristiwa Geologi</h3>
    <div id="eventList"></div>
  </div>
</div>

<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
const eventListEl = document.getElementById('eventList');

const MODE = "{mode_map[mode_label]}";
const SPEED = {speed};
const SUB_ANGLE = {sub_angle} * Math.PI / 180;
const PLAYING = {"true" if st.session_state.is_playing else "false"};
const SHOW_LABELS = {"true" if show_labels else "false"};
const SHOW_CONV = {"true" if show_convection else "false"};
const SHOW_QUAKES = {"true" if show_quakes else "false"};

function resize() {{
  canvas.width = canvas.clientWidth;
  canvas.height = 560;
}}
window.addEventListener('resize', resize);
resize();

let disp = 0;
let timeMyr = 0;
let convPhase = 0;
let wavePhase = 0;
let quakes = [];
let magmaBubbles = [];
let ashParticles = [];
let ventPlumes = [];
let totalQuakes = 0;
let triggeredEvents = new Set();

const GEOLOGIC_STAGES = {{
  subduction_oc: [
    {{ id: "oc1", prog: 0.02, cat: "struct", title: "Flexural Bending & Outer Rise Faulting", desc: "Lempeng samudra melengkung sebelum menunjam, memicu sesar-sesar turun ekstensional di outer rise dan membentuk palung (trench)." }},
    {{ id: "oc2", prog: 0.10, cat: "struct", title: "Sediment Offscraping & Accretionary Prism", desc: "Sedimen pelagis dan turbidit terkeruk dari slab yang menunjam, menumpuk membentuk prisma akresi dengan sesar naik imbricate." }},
    {{ id: "oc3", prog: 0.18, cat: "struct", title: "Forearc Basin & Megathrust Seismicity", desc: "Cekungan muka busur terbentuk di belakang punggungan akresi dan terisi endapan turbidit; gesekan antar-lempeng memicu gempa megathrust." }},
    {{ id: "oc4", prog: 0.26, cat: "meta", title: "Blueschist–Eclogite Metamorphism & Slab Dehydration", desc: "Pada kedalaman 80–120 km, mineral hidro pada kerak samudra mengalami metamorfisme tekanan tinggi dan melepaskan fluida H₂O ke mantle wedge." }},
    {{ id: "oc5", prog: 0.34, cat: "magma", title: "Flux Partial Melting & Magma Chamber Emplacement", desc: "Fluida menurunkan titik leleh peridotit mantel (flux melting), menghasilkan magma kalk-alkalin yang naik membentuk dapur magma di dasar kerak benua." }},
    {{ id: "oc6", prog: 0.48, cat: "magma", title: "Volcanic Arc Eruption & Hydrothermal System", desc: "Magma menerobos permukaan membentuk busur gunung api strato, disertai sirkulasi fluida hidrotermal dan alterasi batuan di sekitarnya." }},
    {{ id: "oc7", prog: 0.65, cat: "struct", title: "Back-arc Extension & Wadati–Benioff Zone", desc: "Peregangan kerak di belakang busur membentuk cekungan back-arc, sementara gempa dalam terekam hingga kedalaman >300 km di dalam slab." }}
  ],
  subduction_oo: [
    {{ id: "oo1", prog: 0.03, cat: "struct", title: "Intra-Oceanic Trench & Outer Rise", desc: "Lempeng samudra yang lebih tua dan dingin menunjam di bawah lempeng samudra muda, membentuk palung laut dalam." }},
    {{ id: "oo2", prog: 0.14, cat: "struct", title: "Accretionary Wedge & Forearc", desc: "Endapan sedimen laut dalam terkeruk di dinding dalam palung membentuk baji akresi." }},
    {{ id: "oo3", prog: 0.25, cat: "meta", title: "Subduction Metamorphism & Fluid Release", desc: "Dehidrasi kerak basaltik pada zona subduksi melepaskan fluida ke astenosfer di atasnya." }},
    {{ id: "oo4", prog: 0.36, cat: "magma", title: "Submarine Volcanism & Seamount Growth", desc: "Pencairan parsial mantel menghasilkan magma basaltik-andesitik yang meletus di dasar laut membentuk gunung api bawah laut." }},
    {{ id: "oo5", prog: 0.55, cat: "magma", title: "Volcanic Island Arc Emergence", desc: "Akumulasi lava dan piroklastik menembus muka air laut, membentuk deretan kepulauan vulkanik (Island Arc) dan cekungan back-arc." }}
  ],
  divergent: [
    {{ id: "dv1", prog: 0.03, cat: "struct", title: "Lithospheric Thinning & Rift Valley Faulting", desc: "Gaya tarik ekstensional menipiskan litosfer dan membentuk lembah rekahan (rift valley) yang dibatasi sesar-sesar turun bertangga." }},
    {{ id: "dv2", prog: 0.14, cat: "magma", title: "Decompression Melting & Axial Magma Chamber", desc: "Penurunan tekanan pada astenosfer yang naik memicu pencairan parsial (decompression melting) dan membentuk kantong magma di sumbu punggungan." }},
    {{ id: "dv3", prog: 0.26, cat: "magma", title: "Sheeted Dike Intrusion & Pillow Basalt Extrusion", desc: "Magma menyusup vertikal sebagai kompleks korok berlapis (sheeted dikes) dan membeku cepat di dasar laut sebagai lava bantal (pillow basalt)." }},
    {{ id: "dv4", prog: 0.42, cat: "meta", title: "Hydrothermal Circulation & Black Smokers", desc: "Air laut meresap ke rekahan kerak panas, memicu metamorfisme hidrotermal dan menyemburkan mineral sulfida (black smokers)." }},
    {{ id: "dv5", prog: 0.62, cat: "struct", title: "Thermal Subsidence & Pelagic Sedimentation", desc: "Kerak samudra baru mendingin, bertambah padat, dan tenggelam menjauhi punggungan sambil tertutup sedimen pelagis." }}
  ],
  collision: [
    {{ id: "cl1", prog: 0.03, cat: "struct", title: "Oceanic Closure & Continental Margin Collision", desc: "Cekungan samudra purba menutup sepenuhnya; dua massa kerak benua dengan daya apung tinggi mulai bertumbukan." }},
    {{ id: "cl2", prog: 0.15, cat: "meta", title: "Suture Zone & Ophiolite Obduction", desc: "Sisa kerak samudra dan mantel terjepit di zona sutura, sebagian terangkat ke atas benua sebagai kompleks ofiolit." }},
    {{ id: "cl3", prog: 0.28, cat: "struct", title: "Fold-Thrust Belt & Crustal Shortening", desc: "Pemendekan kerak horizontal menghasilkan sesar-sesar naik (listric thrust faults) dan lipatan pegunungan berskala regional." }},
    {{ id: "cl4", prog: 0.45, cat: "meta", title: "Barrovian Regional Metamorphism & Anatexis", desc: "Penebalan kerak meningkatkan suhu dan tekanan di bagian dalam orogen, memicu metamorfisme regional dan peleburan granit." }},
    {{ id: "cl5", prog: 0.62, cat: "struct", title: "Crustal Root Isostasy & Foreland Molasse Basin", desc: "Akar kerak mendalam menopang pegunungan tinggi secara isostatik, sementara erosi pegunungan mengisi cekungan foreland dengan sedimen molase." }}
  ]
}};

function checkGeologicEvents(progress) {{
  const stages = GEOLOGIC_STAGES[MODE] || [];
  stages.forEach(st => {{
    if (progress >= st.prog && !triggeredEvents.has(st.id)) {{
      triggeredEvents.add(st.id);
      const card = document.createElement('div');
      card.className = `ev-card ${{st.cat}}`;
      card.innerHTML = `
        <div class="ev-time">t = ${{timeMyr.toFixed(1)}} Ma  |  Δx = ${{(timeMyr * SPEED * 10).toFixed(0)}} km</div>
        <div class="ev-title">${{st.title}}</div>
        <div class="ev-desc">${{st.desc}}</div>
      `;
      eventListEl.prepend(card);
    }}
  }});
}}

// Fungsi undulasi organik alami agar tidak ada garis lurus kaku
function organicWave(x, amp = 2.5, freq = 0.025) {{
  return Math.sin(x * freq) * amp + Math.cos(x * freq * 2.3 + 1.1) * (amp * 0.45);
}}

function createRockPattern(baseHex, dotHex) {{
  const pCanvas = document.createElement('canvas');
  pCanvas.width = 64;
  pCanvas.height = 64;
  const pCtx = pCanvas.getContext('2d');
  pCtx.fillStyle = baseHex;
  pCtx.fillRect(0, 0, 64, 64);
  pCtx.fillStyle = dotHex;
  for (let i = 0; i < 45; i++) {{
    const rx = (i * 23) % 64;
    const ry = (i * 37) % 64;
    pCtx.beginPath();
    pCtx.ellipse(rx, ry, (i % 2) + 0.8, (i % 2) + 0.5, i, 0, Math.PI * 2);
    pCtx.fill();
  }}
  return ctx.createPattern(pCanvas, 'repeat');
}}

const patGranite = createRockPattern('#78350f', 'rgba(254, 243, 199, 0.13)');
const patBasalt  = createRockPattern('#334155', 'rgba(15, 23, 42, 0.35)');
const patPrism   = createRockPattern('#d97706', 'rgba(69, 26, 3, 0.25)');

function spawnQuake(x, y) {{
  if (!SHOW_QUAKES || !PLAYING) return;
  if (Math.random() < (SPEED / 130)) {{
    quakes.push({{
      x: x + (Math.random() - 0.5) * 14,
      y: y + (Math.random() - 0.5) * 14,
      r: 2,
      alpha: 1.0
    }});
    totalQuakes++;
  }}
}}

function spawnMagma(x, yStart, yEnd) {{
  if (!PLAYING) return;
  if (Math.random() < 0.32) {{
    magmaBubbles.push({{
      x: x + (Math.random() - 0.5) * 10,
      y: yStart,
      yEnd: yEnd,
      vy: -0.9 - Math.random() * 0.7,
      size: 2 + Math.random() * 2.5
    }});
  }}
}}

function spawnAsh(x, y) {{
  if (!PLAYING) return;
  if (Math.random() < 0.28) {{
    ashParticles.push({{
      x: x + (Math.random() - 0.5) * 5,
      y: y,
      vx: 0.45 + Math.random() * 0.65,
      vy: -0.55 - Math.random() * 0.45,
      size: 3.5 + Math.random() * 4.5,
      alpha: 0.72
    }});
  }}
}}

function spawnVentPlume(x, y) {{
  if (!PLAYING) return;
  if (Math.random() < 0.35) {{
    ventPlumes.push({{
      x: x + (Math.random() - 0.5) * 6,
      y: y,
      vy: -0.65 - Math.random() * 0.4,
      size: 2 + Math.random() * 2.5,
      alpha: 0.8
    }});
  }}
}}

function drawOceanWater(xStart, xEnd, yTop, yBottom) {{
  const gradWater = ctx.createLinearGradient(0, yTop, 0, yBottom);
  gradWater.addColorStop(0, "rgba(14, 165, 233, 0.45)");
  gradWater.addColorStop(1, "rgba(3, 105, 161, 0.78)");
  ctx.fillStyle = gradWater;

  ctx.beginPath();
  ctx.moveTo(xStart, yBottom);
  ctx.lineTo(xStart, yTop);
  for (let x = xStart; x <= xEnd; x += 10) {{
    const wy = yTop + Math.sin(x * 0.035 + wavePhase) * 2.2;
    ctx.lineTo(x, wy);
  }}
  ctx.lineTo(xEnd, yBottom);
  ctx.closePath();
  ctx.fill();
}}

function traceSmoothCurve(points) {{
  if (points.length < 2) return;
  ctx.moveTo(points[0].x, points[0].y);
  for (let i = 0; i < points.length - 1; i++) {{
    const xc = (points[i].x + points[i + 1].x) / 2;
    const yc = (points[i].y + points[i + 1].y) / 2;
    ctx.quadraticCurveTo(points[i].x, points[i].y, xc, yc);
  }}
  const last = points[points.length - 1];
  ctx.lineTo(last.x, last.y);
}}

// Label berbentuk kapsul melengkung (pill) tanpa sudut kotak
function drawLabel(text, targetX, targetY, labelX, labelY, align="center") {{
  if (!SHOW_LABELS) return;
  ctx.save();
  ctx.strokeStyle = "rgba(148, 163, 184, 0.65)";
  ctx.lineWidth = 1.1;
  ctx.beginPath();
  ctx.moveTo(targetX, targetY);
  ctx.bezierCurveTo(targetX, (targetY + labelY)/2, labelX, (targetY + labelY)/2, labelX, labelY);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(targetX, targetY, 3, 0, Math.PI * 2);
  ctx.fillStyle = "#38bdf8";
  ctx.fill();

  ctx.font = "600 11px 'Segoe UI', sans-serif";
  const metrics = ctx.measureText(text);
  const pad = 9;
  const boxW = metrics.width + pad * 2;
  const boxH = 20;
  let drawX = labelX - boxW / 2;
  if (align === "left") drawX = labelX;
  if (align === "right") drawX = labelX - boxW;

  ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
  ctx.strokeStyle = "rgba(56, 189, 248, 0.35)";
  ctx.beginPath();
  ctx.roundRect(drawX, labelY - boxH + 5, boxW, boxH, 10);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#f8fafc";
  ctx.textAlign = "left";
  ctx.fillText(text, drawX + pad, labelY - 1);
  ctx.restore();
}}

function drawArrow(x1, y1, x2, y2, color="#38bdf8") {{
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.2;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  const angle = Math.atan2(y2 - y1, x2 - x1);
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - 8 * Math.cos(angle - 0.45), y2 - 8 * Math.sin(angle - 0.45));
  ctx.lineTo(x2 - 8 * Math.cos(angle + 0.45), y2 - 8 * Math.sin(angle + 0.45));
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}}

function drawConvection(w, h) {{
  if (!SHOW_CONV) return;
  const cy = h * 0.81;
  const ry = h * 0.13;
  const rx = w * 0.16;
  const dir = (MODE === "divergent") ? 1 : -1;

  [-1, 1].forEach(side => {{
    const cx = w * 0.5 + side * (w * 0.24);
    const clockwise = (side === 1) ? (dir === 1) : (dir === -1);

    ctx.save();
    ctx.strokeStyle = "rgba(253, 186, 116, 0.28)";
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 8]);
    ctx.lineDashOffset = clockwise ? -convPhase : convPhase;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    const topDir = clockwise ? 1 : -1;
    drawArrow(cx - 12 * topDir, cy - ry, cx + 12 * topDir, cy - ry, "rgba(253, 186, 116, 0.7)");
  }});
}}

function getSubductingSlabTopY(x, trenchX, oceanTop, subAngle) {{
  const bendStart = trenchX - 105;
  const bulgeCenter = trenchX - 125;
  const outerBulge = -4.5 * Math.exp(-Math.pow((x - bulgeCenter) / 30, 2));
  const undul = organicWave(x, 1.5, 0.03);

  if (x <= bendStart) {{
    return oceanTop + outerBulge + undul;
  }} else if (x <= trenchX) {{
    const t = (x - bendStart) / 105;
    const flexDip = 14 * (t * t * (3 - 2 * t));
    return oceanTop + outerBulge + flexDip + undul * (1 - t);
  }} else {{
    const dx = x - trenchX;
    // Lengkungan slab yang semakin curam secara halus (progressive dip steepening)
    const curveDrop = 0.00065 * dx * dx;
    return (oceanTop + 14) + dx * Math.tan(subAngle) + curveDrop;
  }}
}}

function render() {{
  const w = canvas.width;
  const h = canvas.height;
  const maxDisp = w * 0.26;

  if (PLAYING) {{
    if (disp < maxDisp) {{
      disp += SPEED * 0.11;
      timeMyr += SPEED * 0.0035;
    }}
    convPhase += SPEED * 0.25;
    wavePhase += 0.04;
  }}

  const progress = Math.min(1.0, disp / maxDisp);
  checkGeologicEvents(progress);

  ctx.clearRect(0, 0, w, h);

  const gradSky = ctx.createLinearGradient(0, 0, 0, h * 0.52);
  gradSky.addColorStop(0, "#020617");
  gradSky.addColorStop(1, "#0f172a");
  ctx.fillStyle = gradSky;
  ctx.fillRect(0, 0, w, h);

  // Astenosfer dengan batas atas bergelombang organik
  const astTop = h * 0.57;
  const gradMantle = ctx.createLinearGradient(0, astTop - 15, 0, h);
  gradMantle.addColorStop(0, "#f97316");
  gradMantle.addColorStop(0.35, "#c2410c");
  gradMantle.addColorStop(1, "#7c2d12");
  ctx.fillStyle = gradMantle;
  ctx.beginPath();
  ctx.moveTo(0, h);
  for (let x = 0; x <= w; x += 12) {{
    ctx.lineTo(x, astTop + organicWave(x, 3.5, 0.02));
  }}
  ctx.lineTo(w, h);
  ctx.closePath();
  ctx.fill();

  drawConvection(w, h);

  const midX = w * 0.5;
  const seaLevel = h * 0.35;

  // =========================================================================
  // 1. SUBDUKSI (SAMUDRA - BENUA)
  // =========================================================================
  if (MODE === "subduction_oc") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.42;
    const crustThick = 18;
    const lithoThick = 24;
    const subLen = disp * 1.48;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(0, midX + 55, seaLevel, astTop + 10);

    const topPts = [];
    const crustBotPts = [];
    const lithoBotPts = [];

    for (let x = 0; x <= endX; x += 6) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE);
      // Hitung kemiringan lokal agar ketebalan slab tetap tegak lurus kurva & meruncing di ujung (thermal assimilation)
      const yNext = getSubductingSlabTopY(x + 4, trenchX, oceanTop, SUB_ANGLE);
      const localAng = Math.atan2(yNext - y, 4);
      const pX = -Math.sin(localAng);
      const pY = Math.cos(localAng);

      const distFromTip = Math.max(0, endX - x);
      const tipTaper = x > trenchX ? Math.min(1.0, distFromTip / 35) : 1.0;
      const cT = crustThick * (0.35 + 0.65 * tipTaper);
      const lT = lithoThick * tipTaper;

      topPts.push({{ x, y }});
      crustBotPts.push({{ x: x + pX * cT, y: y + pY * cT }});
      lithoBotPts.push({{ x: x + pX * (cT + lT), y: y + pY * (cT + lT) }});
    }}

    if (topPts.length > 2) {{
      // Litosfer Mantel Samudra
      ctx.fillStyle = "#1e293b";
      ctx.beginPath();
      traceSmoothCurve(crustBotPts);
      for (let i = lithoBotPts.length - 1; i >= 0; i--) ctx.lineTo(lithoBotPts[i].x, lithoBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      // Kerak Samudra
      ctx.fillStyle = patBasalt;
      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      traceSmoothCurve(topPts);
      for (let i = crustBotPts.length - 1; i >= 0; i--) ctx.lineTo(crustBotPts[i].x, crustBotPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Zona Metamorfisme Tekanan Tinggi (Blueschist - Eclogite)
      if (progress > 0.24) {{
        const metaPtsTop = topPts.filter(p => p.x > trenchX + 25);
        const metaPtsBot = crustBotPts.filter(p => p.x > trenchX + 25 - crustThick);
        if (metaPtsTop.length > 2) {{
          ctx.fillStyle = "rgba(126, 34, 206, 0.72)";
          ctx.beginPath();
          traceSmoothCurve(metaPtsTop);
          for (let i = metaPtsBot.length - 1; i >= 0; i--) ctx.lineTo(metaPtsBot[i].x, metaPtsBot[i].y);
          ctx.closePath();
          ctx.fill();
        }}
      }}

      // Sedimen Pelagis
      ctx.strokeStyle = "#facc15";
      ctx.lineWidth = 4.2;
      ctx.lineCap = "round";
      ctx.beginPath();
      traceSmoothCurve(topPts.filter(p => p.x <= trenchX + 4));
      ctx.stroke();

      // Sesar Turun di Outer Rise
      ctx.strokeStyle = "rgba(248, 250, 252, 0.75)";
      ctx.lineWidth = 1.1;
      for (let fx = trenchX - 110; fx <= trenchX - 65; fx += 18) {{
        const fy = getSubductingSlabTopY(fx, trenchX, oceanTop, SUB_ANGLE);
        ctx.beginPath();
        ctx.moveTo(fx, fy - 2);
        ctx.quadraticCurveTo(fx + 2, fy + 6, fx + 5, fy + 14);
        ctx.stroke();
      }}
    }}

    // Lempeng Benua Organik (atas & dasar Moho bergelombang halus)
    const contTop = h * 0.33;
    const contBot = h * 0.57;
    const volcX = midX + 125;
    const volcHeight = Math.max(0, (progress - 0.22) * 64);
    const forearcX = midX + 35;

    const contSurface = [];
    const contMoho = [];
    const contLab = [];
    for (let x = trenchX + 14; x <= w; x += 6) {{
      const forearcDip = 15 * Math.exp(-Math.pow((x - forearcX) / 28, 2));
      const volcPeak = volcHeight * Math.exp(-Math.pow((x - volcX) / 24, 2));
      const backarcDip = 9 * Math.exp(-Math.pow((x - (volcX + 95)) / 36, 2));
      const trenchWall = 26 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 14);
      const undul = organicWave(x, 2.2, 0.025);

      contSurface.push({{ x, y: contTop + trenchWall + forearcDip - volcPeak + backarcDip + undul }});

      // Akar kerak (Moho) melengkung ke bawah di bawah gunung api (isostasi)
      const mohoRoot = (volcHeight * 0.35) * Math.exp(-Math.pow((x - volcX) / 36, 2));
      const tapLeft = 1 - Math.exp(-Math.max(0, x - (trenchX + 14)) / 22);
      const mohoY = contBot - 16 * (1 - tapLeft) + mohoRoot + organicWave(x, 3.0, 0.022);
      contMoho.push({{ x, y: mohoY }});
      contLab.push({{ x, y: mohoY + 22 * tapLeft + organicWave(x, 2.5, 0.02) }});
    }}

    // Litosfer Mantel Benua
    ctx.fillStyle = "#1e293b";
    ctx.beginPath();
    traceSmoothCurve(contMoho);
    for (let i = contLab.length - 1; i >= 0; i--) ctx.lineTo(contLab[i].x, contLab[i].y);
    ctx.closePath();
    ctx.fill();

    // Kerak Benua
    ctx.fillStyle = patGranite;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    traceSmoothCurve(contSurface);
    for (let i = contMoho.length - 1; i >= 0; i--) ctx.lineTo(contMoho[i].x, contMoho[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Endapan Sedimen Forearc & Back-arc
    if (progress > 0.12) {{
      ctx.fillStyle = "#eab308";
      ctx.beginPath();
      ctx.moveTo(forearcX - 24, contTop + 10);
      ctx.quadraticCurveTo(forearcX, contTop + 26, forearcX + 26, contTop + 10);
      ctx.quadraticCurveTo(forearcX, contTop + 10 - progress * 5, forearcX - 24, contTop + 10);
      ctx.fill();

      const baX = volcX + 95;
      ctx.beginPath();
      ctx.moveTo(baX - 30, contTop + 3);
      ctx.quadraticCurveTo(baX, contTop + 14, baX + 30, contTop + 3);
      ctx.quadraticCurveTo(baX, contTop + 4 - progress * 3, baX - 30, contTop + 3);
      ctx.fill();
    }}

    // Accretionary Prism
    if (progress > 0.06) {{
      const trenchY = getSubductingSlabTopY(trenchX, trenchX, oceanTop, SUB_ANGLE);
      const prismW = 20 + progress * 48;
      const prismH = 12 + progress * 32;
      const prismApexX = trenchX + prismW * 0.58;
      const prismApexY = trenchY - prismH;

      ctx.fillStyle = patPrism;
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(trenchX - 4, trenchY);
      ctx.quadraticCurveTo(trenchX + prismW * 0.3, trenchY - prismH * 0.9, prismApexX, prismApexY);
      ctx.quadraticCurveTo(trenchX + prismW * 0.85, prismApexY + 6, trenchX + prismW, trenchY - 4);
      ctx.quadraticCurveTo(trenchX + prismW * 0.5, trenchY + 12, trenchX - 4, trenchY);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      const numSlices = Math.floor(2 + progress * 5);
      ctx.strokeStyle = "rgba(69, 26, 3, 0.78)";
      ctx.lineWidth = 1.3;
      for (let i = 1; i <= numSlices; i++) {{
        const frac = i / (numSlices + 1);
        const sx = trenchX + frac * (prismW * 0.72);
        const sy = trenchY + 2;
        const tx = sx + 8 * frac;
        const ty = trenchY - prismH * 0.78 * Math.sin(frac * Math.PI * 0.85);
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.quadraticCurveTo(sx + 5, (sy + ty) / 2, tx, ty);
        ctx.stroke();
      }}

      drawLabel("Outer Rise Faults", trenchX - 90, oceanTop - 4, trenchX - 115, h * 0.25, "right");
      drawLabel("Trench", trenchX, trenchY, trenchX - 35, h * 0.20, "right");
      drawLabel("Accretionary Prism", prismApexX, prismApexY, prismApexX, h * 0.12, "center");
      drawLabel("Forearc Basin", forearcX, contTop + 10, forearcX + 10, h * 0.20, "center");
    }}

    // Dehydration Melting, Magma Chamber, Volcanic Arc & Hydrothermal System
    if (progress > 0.24) {{
      const slabMeltY = getSubductingSlabTopY(volcX, trenchX, oceanTop, SUB_ANGLE);
      const chamberY = contBot - 16;

      if (volcHeight > 15) {{
        const gradHydro = ctx.createRadialGradient(volcX, contTop - 4, 2, volcX, contTop - 4, 34);
        gradHydro.addColorStop(0, "rgba(56, 189, 248, 0.45)");
        gradHydro.addColorStop(1, "rgba(56, 189, 248, 0)");
        ctx.fillStyle = gradHydro;
        ctx.beginPath();
        ctx.arc(volcX, contTop - 4, 34, 0, Math.PI * 2);
        ctx.fill();
      }}

      const gradMagma = ctx.createLinearGradient(0, slabMeltY, 0, contTop - volcHeight);
      gradMagma.addColorStop(0, "rgba(249, 115, 22, 0.92)");
      gradMagma.addColorStop(1, "rgba(253, 224, 71, 0.95)");
      ctx.fillStyle = gradMagma;

      ctx.beginPath();
      ctx.moveTo(volcX - 14, slabMeltY);
      ctx.bezierCurveTo(volcX - 8, (slabMeltY + chamberY)/2, volcX - 28, chamberY + 12, volcX - 24, chamberY);
      ctx.bezierCurveTo(volcX - 22, chamberY - 12, volcX - 5, chamberY - 10, volcX - 3, contTop - volcHeight + 2);
      ctx.lineTo(volcX + 3, contTop - volcHeight + 2);
      ctx.bezierCurveTo(volcX + 5, chamberY - 10, volcX + 22, chamberY - 12, volcX + 24, chamberY);
      ctx.bezierCurveTo(volcX + 28, chamberY + 12, volcX + 8, (slabMeltY + chamberY)/2, volcX + 14, slabMeltY);
      ctx.closePath();
      ctx.fill();

      spawnMagma(volcX, slabMeltY, contTop - volcHeight);
      if (volcHeight > 12) spawnAsh(volcX, contTop - volcHeight);

      drawLabel("HP Metamorphism & Dehydration", volcX - 18, slabMeltY + 6, volcX - 35, slabMeltY + 42, "right");
      drawLabel("Magma Chamber", volcX, chamberY, volcX + 75, chamberY + 10, "left");
      drawLabel("Volcanic Arc & Geothermal", volcX, contTop - volcHeight, volcX + 55, h * 0.12, "left");
      drawLabel("Back-arc Basin", volcX + 95, contTop + 6, volcX + 125, h * 0.21, "left");
    }}

    if (subLen > 5 && topPts.length > 2) {{
      const idx = Math.floor(Math.random() * topPts.length);
      spawnQuake(topPts[idx].x, topPts[idx].y + 8);
    }}

    drawArrow(45, h * 0.28, 105, h * 0.28);
    drawArrow(w - 45, h * 0.28, w - 105, h * 0.28);
  }}

  // =========================================================================
  // 2. SUBDUKSI (SAMUDRA - SAMUDRA)
  // =========================================================================
  else if (MODE === "subduction_oo") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.43;
    const crustThick = 18;
    const subLen = disp * 1.48;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(0, w, seaLevel, astTop + 10);

    const topPts = [];
    const botPts = [];

    for (let x = 0; x <= endX; x += 6) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE);
      const yNext = getSubductingSlabTopY(x + 4, trenchX, oceanTop, SUB_ANGLE);
      const localAng = Math.atan2(yNext - y, 4);
      const pX = -Math.sin(localAng);
      const pY = Math.cos(localAng);
      const distFromTip = Math.max(0, endX - x);
      const tipTaper = x > trenchX ? Math.min(1.0, distFromTip / 35) : 1.0;
      const cT = crustThick * (0.35 + 0.65 * tipTaper);

      topPts.push({{ x, y }});
      botPts.push({{ x: x + pX * cT, y: y + pY * cT }});
    }}

    if (topPts.length > 2) {{
      ctx.fillStyle = "#1e293b";
      ctx.strokeStyle = "#64748b";
      ctx.beginPath();
      traceSmoothCurve(topPts);
      for (let i = botPts.length - 1; i >= 0; i--) ctx.lineTo(botPts[i].x, botPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      if (progress > 0.24) {{
        const metaPtsTop = topPts.filter(p => p.x > trenchX + 25);
        const metaPtsBot = botPts.filter(p => p.x > trenchX + 25 - crustThick);
        if (metaPtsTop.length > 2) {{
          ctx.fillStyle = "rgba(126, 34, 206, 0.72)";
          ctx.beginPath();
          traceSmoothCurve(metaPtsTop);
          for (let i = metaPtsBot.length - 1; i >= 0; i--) ctx.lineTo(metaPtsBot[i].x, metaPtsBot[i].y);
          ctx.closePath();
          ctx.fill();
        }}
      }}

      ctx.strokeStyle = "#facc15";
      ctx.lineWidth = 4;
      ctx.lineCap = "round";
      ctx.beginPath();
      traceSmoothCurve(topPts.filter(p => p.x <= trenchX + 4));
      ctx.stroke();
    }}

    const islX = midX + 108;
    const islH = Math.max(0, (progress - 0.18) * 68);
    const overTopPts = [];
    const overBotPts = [];
    for (let x = trenchX + 14; x <= w; x += 6) {{
      const islPeak = islH * Math.exp(-Math.pow((x - islX) / 22, 2));
      const trenchLip = 12 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 14);
      const undul = organicWave(x, 2.0, 0.025);
      overTopPts.push({{ x, y: oceanTop + trenchLip - islPeak + undul }});
      overBotPts.push({{ x, y: oceanTop + crustThick + 4 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 20) + organicWave(x, 2.5, 0.02) }});
    }}

    ctx.fillStyle = patBasalt;
    ctx.strokeStyle = "#64748b";
    ctx.beginPath();
    traceSmoothCurve(overTopPts);
    for (let i = overBotPts.length - 1; i >= 0; i--) ctx.lineTo(overBotPts[i].x, overBotPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.05) {{
      const trenchY = getSubductingSlabTopY(trenchX, trenchX, oceanTop, SUB_ANGLE);
      const prismW = 18 + progress * 40;
      const prismH = 10 + progress * 28;
      ctx.fillStyle = patPrism;
      ctx.strokeStyle = "#fde047";
      ctx.beginPath();
      ctx.moveTo(trenchX - 2, trenchY);
      ctx.quadraticCurveTo(trenchX + prismW * 0.5, trenchY - prismH, trenchX + prismW, trenchY - 4);
      ctx.quadraticCurveTo(trenchX + prismW * 0.5, trenchY + 10, trenchX - 2, trenchY);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      drawLabel("Oceanic Trench", trenchX, trenchY, trenchX - 55, h * 0.22, "right");
      drawLabel("Accretionary Wedge", trenchX + prismW * 0.5, trenchY - prismH * 0.8, trenchX + 15, h * 0.13, "center");
    }}

    if (progress > 0.24) {{
      const slabMeltY = getSubductingSlabTopY(islX, trenchX, oceanTop, SUB_ANGLE);
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(islX - 10, slabMeltY);
      ctx.quadraticCurveTo(islX - 14, oceanTop + 10, islX - 3, oceanTop - islH + 2);
      ctx.lineTo(islX + 3, oceanTop - islH + 2);
      ctx.quadraticCurveTo(islX + 14, oceanTop + 10, islX + 10, slabMeltY);
      ctx.closePath();
      ctx.fill();
      spawnMagma(islX, slabMeltY, oceanTop - islH);
      if (islH > 45) spawnAsh(islX, oceanTop - islH);

      drawLabel("Slab Dehydration", islX - 12, slabMeltY + 5, islX - 35, slabMeltY + 40, "right");
      drawLabel("Volcanic Island Arc", islX, oceanTop - islH, islX + 55, h * 0.13, "left");
    }}

    if (subLen > 5 && topPts.length > 2) {{
      const idx = Math.floor(Math.random() * topPts.length);
      spawnQuake(topPts[idx].x, topPts[idx].y + 8);
    }}

    drawArrow(45, h * 0.28, 105, h * 0.28);
    drawArrow(w - 45, h * 0.28, w - 105, h * 0.28);
  }}

  // =========================================================================
  // 3. DIVERGEN (SEAFLOOR SPREADING & HYDROTHERMAL VENTS)
  // =========================================================================
  else if (MODE === "divergent") {{
    drawOceanWater(0, w, seaLevel, astTop + 10);

    const halfGap = disp * 0.72;
    const leftEdge = midX - halfGap;
    const rightEdge = midX + halfGap;
    const crustTop = h * 0.44;
    const crustBot = h * 0.57;

    // Kerak Samudra Lama dengan batas atas & bawah bergelombang organik
    const leftTop = [], leftBot = [];
    for (let x = 0; x <= leftEdge; x += 6) {{
      leftTop.push({{ x, y: crustTop + organicWave(x, 2.0, 0.025) }});
      leftBot.push({{ x, y: crustBot + organicWave(x, 3.0, 0.02) }});
    }}
    if (leftTop.length > 1) {{
      ctx.fillStyle = "#1e293b";
      ctx.strokeStyle = "#475569";
      ctx.beginPath();
      traceSmoothCurve(leftTop);
      for (let i = leftBot.length - 1; i >= 0; i--) ctx.lineTo(leftBot[i].x, leftBot[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }}

    const rightTop = [], rightBot = [];
    for (let x = rightEdge; x <= w; x += 6) {{
      rightTop.push({{ x, y: crustTop + organicWave(x, 2.0, 0.025) }});
      rightBot.push({{ x, y: crustBot + organicWave(x, 3.0, 0.02) }});
    }}
    if (rightTop.length > 1) {{
      ctx.fillStyle = "#1e293b";
      ctx.strokeStyle = "#475569";
      ctx.beginPath();
      traceSmoothCurve(rightTop);
      for (let i = rightBot.length - 1; i >= 0; i--) ctx.lineTo(rightBot[i].x, rightBot[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }}

    // Sedimen Pelagis
    if (halfGap > 5) {{
      ctx.fillStyle = "#eab308";
      ctx.beginPath();
      ctx.moveTo(0, crustTop - 9);
      ctx.quadraticCurveTo(leftEdge * 0.5, crustTop - 2, leftEdge, crustTop);
      ctx.lineTo(0, crustTop + 1);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(w, crustTop - 9);
      ctx.quadraticCurveTo(rightEdge + (w - rightEdge) * 0.5, crustTop - 2, rightEdge, crustTop);
      ctx.lineTo(w, crustTop + 1);
      ctx.closePath();
      ctx.fill();
    }}

    if (halfGap > 2) {{
      const ridgeH = Math.min(22, halfGap * 0.20);
      const ridgePts = [];
      const ridgeBotPts = [];
      for (let x = leftEdge; x <= rightEdge; x += 4) {{
        const norm = (x - midX) / halfGap;
        const flank = ridgeH * Math.exp(-norm * norm * 3.2);
        const riftNotch = (ridgeH * 0.28) * Math.exp(-norm * norm * 35);
        ridgePts.push({{ x, y: crustTop - flank + riftNotch + organicWave(x, 1.2, 0.05) }});
        // Penipisan litosfer di bawah sumbu pemekaran (asthenospheric upwelling dome)
        const domeUp = 16 * Math.exp(-norm * norm * 4.5);
        ridgeBotPts.push({{ x, y: crustBot - domeUp + organicWave(x, 2.0, 0.03) }});
      }}

      ctx.fillStyle = patBasalt;
      ctx.beginPath();
      traceSmoothCurve(ridgePts);
      for (let i = ridgeBotPts.length - 1; i >= 0; i--) ctx.lineTo(ridgeBotPts[i].x, ridgeBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      // Sheeted Dike Complex
      ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
      ctx.lineWidth = 1.1;
      for (let i = 0; i < ridgePts.length; i += 2) {{
        ctx.beginPath();
        ctx.moveTo(ridgePts[i].x, ridgePts[i].y + 5);
        ctx.lineTo(ridgePts[i].x, ridgeBotPts[i].y);
        ctx.stroke();
      }}

      // Axial Magma Chamber berbentuk kubah organik
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(midX - 32, crustBot + 10);
      ctx.bezierCurveTo(midX - 24, crustBot - 18, midX - 6, crustTop - ridgeH + 10, midX, crustTop - ridgeH + 8);
      ctx.bezierCurveTo(midX + 6, crustTop - ridgeH + 10, midX + 24, crustBot - 18, midX + 32, crustBot + 10);
      ctx.closePath();
      ctx.fill();

      // Black Smokers
      if (progress > 0.35) {{
        spawnVentPlume(midX - 10, crustTop - ridgeH + 4);
        spawnVentPlume(midX + 10, crustTop - ridgeH + 4);
        drawLabel("Black Smokers (Hydrothermal)", midX + 10, crustTop - ridgeH + 2, midX + 85, h * 0.21, "left");
      }}

      spawnQuake(midX, crustTop - ridgeH + 10);
      drawLabel("Mid-Ocean Ridge & Rift", midX, crustTop - ridgeH + 6, midX - 15, h * 0.14, "center");
      drawLabel("Sheeted Dikes & Pillow Basalt", midX - halfGap * 0.45, crustTop + 18, midX - halfGap * 0.6 - 45, h * 0.24, "right");
      drawLabel("Decompression Magma Chamber", midX, crustBot - 4, midX + 85, crustBot + 15, "left");
    }}

    drawArrow(midX - 60, h * 0.27, midX - 135, h * 0.27);
    drawArrow(midX + 60, h * 0.27, midX + 135, h * 0.27);
  }}

  // =========================================================================
  // 4. KOLISI (BENUA - BENUA, OPHIOLITE OBDUCTION & BARROVIAN METAMORPHISM)
  // =========================================================================
  else if (MODE === "collision") {{
    const contTop = h * 0.39;
    const contBot = h * 0.57;
    const uplift = progress * 72;
    const root = progress * 68;

    const leftTopPts = [];
    const leftBotPts = [];
    for (let x = 0; x <= midX; x += 6) {{
      const dMid = midX - x;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const mtn = uplift * Math.exp(-Math.pow(dMid / 48, 2)) * (1 + 0.08 * Math.sin(dMid * 0.25));
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      leftTopPts.push({{ x, y: contTop + foreland - mtn + organicWave(x, 2.2, 0.025) }});
      leftBotPts.push({{ x, y: contBot + cRoot + organicWave(x, 3.0, 0.02) }});
    }}

    const rightTopPts = [];
    const rightBotPts = [];
    for (let x = midX; x <= w; x += 6) {{
      const dMid = x - midX;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const mtn = uplift * Math.exp(-Math.pow(dMid / 48, 2)) * (1 + 0.08 * Math.sin(dMid * 0.25));
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      rightTopPts.push({{ x, y: contTop + foreland - mtn + organicWave(x, 2.2, 0.025) }});
      rightBotPts.push({{ x, y: contBot + cRoot + organicWave(x, 3.0, 0.02) }});
    }}

    ctx.fillStyle = patGranite;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    traceSmoothCurve(leftTopPts);
    for (let i = leftBotPts.length - 1; i >= 0; i--) ctx.lineTo(leftBotPts[i].x, leftBotPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#92400e";
    ctx.beginPath();
    traceSmoothCurve(rightTopPts);
    for (let i = rightBotPts.length - 1; i >= 0; i--) ctx.lineTo(rightBotPts[i].x, rightBotPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.08) {{
      if (progress > 0.40) {{
        const gradMeta = ctx.createRadialGradient(midX, contBot + 10, 4, midX, contBot + 10, 42);
        gradMeta.addColorStop(0, "rgba(168, 85, 247, 0.85)");
        gradMeta.addColorStop(1, "rgba(126, 34, 206, 0)");
        ctx.fillStyle = gradMeta;
        ctx.beginPath();
        ctx.arc(midX, contBot + 10, 42, 0, Math.PI * 2);
        ctx.fill();
        drawLabel("Regional Metamorphism (HP/HT)", midX - 18, contBot + 12, midX - 85, contBot + 42, "right");
      }}

      ctx.fillStyle = "#eab308";
      ctx.beginPath();
      ctx.ellipse(midX - 105, contTop + 5, 22, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(midX + 105, contTop + 5, 22, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = "rgba(69, 26, 3, 0.85)";
      ctx.lineWidth = 1.5;
      [-1, 1].forEach(side => {{
        for (let i = 1; i <= 3; i++) {{
          const bx = midX + side * (i * 24);
          const by = contTop - uplift * Math.exp(-Math.pow((i * 24) / 48, 2));
          ctx.beginPath();
          ctx.moveTo(bx, by);
          ctx.quadraticCurveTo(bx - side * 6, (by + contBot) / 2, bx - side * 18, contBot + root * 0.5);
          ctx.stroke();
        }}
      }});

      ctx.fillStyle = "#334155";
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(midX - 4, contTop - uplift);
      ctx.quadraticCurveTo(midX + 6, (contTop + contBot)/2, midX - 2, contBot + root);
      ctx.lineTo(midX + 4, contBot + root);
      ctx.quadraticCurveTo(midX + 12, (contTop + contBot)/2, midX + 4, contTop - uplift);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      spawnQuake(midX + (Math.random() - 0.5) * 45, contTop + 15);
      drawLabel("Fold-Thrust Belt", midX - 30, contTop - uplift * 0.65, midX - 95, h * 0.14, "right");
      drawLabel("Suture & Ophiolite Obduction", midX, contTop - uplift, midX + 70, h * 0.14, "left");
      drawLabel("Foreland Molasse Basin", midX + 105, contTop + 5, midX + 135, h * 0.26, "left");
      drawLabel("Isostatic Crustal Root", midX, contBot + root * 0.85, midX + 80, contBot + root * 0.85 + 8, "left");
    }}

    drawArrow(45, h * 0.25, 105, h * 0.25);
    drawArrow(w - 45, h * 0.25, w - 105, h * 0.25);
  }}

  // Render Gelembung Magma
  for (let i = magmaBubbles.length - 1; i >= 0; i--) {{
    let p = magmaBubbles[i];
    if (PLAYING) p.y += p.vy;
    ctx.fillStyle = "#fde047";
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
    ctx.fill();
    if (p.y <= p.yEnd) magmaBubbles.splice(i, 1);
  }}

  // Render Abu Vulkanik
  for (let i = ashParticles.length - 1; i >= 0; i--) {{
    let a = ashParticles[i];
    if (PLAYING) {{
      a.x += a.vx;
      a.y += a.vy;
      a.size += 0.12;
      a.alpha -= 0.012;
    }}
    ctx.fillStyle = `rgba(148, 163, 184, ${{a.alpha}})`;
    ctx.beginPath();
    ctx.arc(a.x, a.y, a.size, 0, Math.PI * 2);
    ctx.fill();
    if (a.alpha <= 0) ashParticles.splice(i, 1);
  }}

  // Render Asap Hydrothermal Black Smokers
  for (let i = ventPlumes.length - 1; i >= 0; i--) {{
    let v = ventPlumes[i];
    if (PLAYING) {{
      v.y += v.vy;
      v.size += 0.09;
      v.alpha -= 0.015;
    }}
    ctx.fillStyle = `rgba(30, 41, 59, ${{v.alpha}})`;
    ctx.beginPath();
    ctx.arc(v.x, v.y, v.size, 0, Math.PI * 2);
    ctx.fill();
    if (v.alpha <= 0) ventPlumes.splice(i, 1);
  }}

  // Render Gelombang Gempa
  for (let i = quakes.length - 1; i >= 0; i--) {{
    let q = quakes[i];
    if (PLAYING) {{
      q.r += 0.55;
      q.alpha -= 0.025;
    }}
    ctx.save();
    ctx.strokeStyle = `rgba(239, 68, 68, ${{q.alpha}})`;
    ctx.fillStyle = `rgba(239, 68, 68, ${{q.alpha * 0.7}})`;
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.arc(q.x, q.y, q.r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(q.x, q.y, 2.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    if (q.alpha <= 0) quakes.splice(i, 1);
  }}

  // Soft edge vignette agar tepi kiri-kanan kanvas tidak terpotong kotak kaku
  const edgeFade = ctx.createLinearGradient(0, 0, w, 0);
  edgeFade.addColorStop(0, "rgba(2, 6, 23, 0.92)");
  edgeFade.addColorStop(0.06, "rgba(2, 6, 23, 0)");
  edgeFade.addColorStop(0.94, "rgba(2, 6, 23, 0)");
  edgeFade.addColorStop(1, "rgba(2, 6, 23, 0.92)");
  ctx.fillStyle = edgeFade;
  ctx.fillRect(0, 0, w, h);

  // Update HUD
  document.getElementById('timeVal').textContent = timeMyr.toFixed(1);
  document.getElementById('dispVal').textContent = (timeMyr * SPEED * 10).toFixed(1);
  document.getElementById('quakeVal').textContent = totalQuakes;

  requestAnimationFrame(render);
}}

requestAnimationFrame(render);
</script>
</body>
</html>
"""

components.html(html_code, height=615)
