import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi Evolusi Struktur Tektonik",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi Evolusi Struktur Tektonik Lempeng")
st.markdown(
    "Visualisasi penampang geologi organik untuk pembentukan **Accretionary Prism, Trench, "
    "Forearc Basin, Magma Chamber, Sheeted Dikes, dan Suture Zone**."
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
    "2. Kecepatan Konvergensi/Divergensi (cm/thn)",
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

show_labels = st.sidebar.checkbox("Tampilkan Label Struktur Geologi", value=True)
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
    background: #0f172a;
    border: 1px solid #1e293b;
    padding: 10px 18px;
    border-radius: 10px 10px 0 0;
    font-size: 13.5px;
  }}
  .metric strong {{
    color: #38bdf8;
    font-variant-numeric: tabular-nums;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 550px;
    background: #020617;
    border: 1px solid #1e293b;
    border-top: none;
    border-radius: 0 0 10px 10px;
  }}
  #legend {{
    position: absolute;
    top: 52px;
    left: 14px;
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(6px);
    border: 1px solid rgba(148, 163, 184, 0.25);
    padding: 10px 14px;
    border-radius: 8px;
    font-size: 11.5px;
    pointer-events: none;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px 16px;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    gap: 7px;
  }}
  .box {{ width: 12px; height: 12px; border-radius: 3px; flex-shrink: 0; }}
</style>
</head>
<body>

<div id="hud">
  <div class="metric">Skenario: <strong>{mode_label}</strong></div>
  <div class="metric">Waktu Geologi: <strong id="timeVal">0.0</strong> Ma</div>
  <div class="metric">Pergeseran: <strong id="dispVal">0.0</strong> km</div>
  <div class="metric">Event Seismik: <strong id="quakeVal">0</strong></div>
</div>

<div id="legend">
  <div class="leg-row"><div class="box" style="background:linear-gradient(#0284c7, #0369a1);"></div> Kolom Air Laut</div>
  <div class="leg-row"><div class="box" style="background:linear-gradient(#facc15, #ca8a04);"></div> Sedimen Pelagis / Cekungan</div>
  <div class="leg-row"><div class="box" style="background:linear-gradient(#f59e0b, #b45309);"></div> Accretionary Prism</div>
  <div class="leg-row"><div class="box" style="background:linear-gradient(#92400e, #451a03);"></div> Kerak Benua (Granitik)</div>
  <div class="leg-row"><div class="box" style="background:linear-gradient(#475569, #1e293b);"></div> Kerak Samudra (Basaltik)</div>
  <div class="leg-row"><div class="box" style="background:#1e293b; border:1px solid #475569;"></div> Mantel Litosfer</div>
  <div class="leg-row"><div class="box" style="background:linear-gradient(#f97316, #9a3412);"></div> Astenosfer / Magma</div>
  <div class="leg-row"><div class="box" style="background:#ef4444; border-radius:50%;"></div> Hiposentrum Gempa</div>
</div>

<canvas id="c"></canvas>

<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');

const MODE = "{mode_map[mode_label]}";
const SPEED = {speed};
const SUB_ANGLE = {sub_angle} * Math.PI / 180;
const PLAYING = {"true" if st.session_state.is_playing else "false"};
const SHOW_LABELS = {"true" if show_labels else "false"};
const SHOW_CONV = {"true" if show_convection else "false"};
const SHOW_QUAKES = {"true" if show_quakes else "false"};

function resize() {{
  canvas.width = canvas.clientWidth;
  canvas.height = 550;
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
let totalQuakes = 0;

// Pola tekstur butiran batuan halus (noise pattern)
function createRockPattern(baseHex, dotHex) {{
  const pCanvas = document.createElement('canvas');
  pCanvas.width = 48;
  pCanvas.height = 48;
  const pCtx = pCanvas.getContext('2d');
  pCtx.fillStyle = baseHex;
  pCtx.fillRect(0, 0, 48, 48);
  pCtx.fillStyle = dotHex;
  for (let i = 0; i < 35; i++) {{
    const rx = (i * 19) % 48;
    const ry = (i * 31) % 48;
    pCtx.beginPath();
    pCtx.arc(rx, ry, (i % 2) + 0.6, 0, Math.PI * 2);
    pCtx.fill();
  }}
  return ctx.createPattern(pCanvas, 'repeat');
}}

const patGranite = createRockPattern('#78350f', 'rgba(254, 243, 199, 0.14)');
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

// Fungsi menggambar gelombang laut halus
function drawOceanWater(xStart, xEnd, yTop, yBottom) {{
  const gradWater = ctx.createLinearGradient(0, yTop, 0, yBottom);
  gradWater.addColorStop(0, "rgba(14, 165, 233, 0.48)");
  gradWater.addColorStop(1, "rgba(3, 105, 161, 0.78)");
  ctx.fillStyle = gradWater;

  ctx.beginPath();
  ctx.moveTo(xStart, yBottom);
  ctx.lineTo(xStart, yTop);
  for (let x = xStart; x <= xEnd; x += 12) {{
    const wy = yTop + Math.sin(x * 0.035 + wavePhase) * 2.2;
    ctx.lineTo(x, wy);
  }}
  ctx.lineTo(xEnd, yBottom);
  ctx.closePath();
  ctx.fill();
}}

// Fungsi menggambar kurva mulus melewati array titik (Catmull-Rom / Smooth Quadratic)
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

function drawLabel(text, targetX, targetY, labelX, labelY, align="center") {{
  if (!SHOW_LABELS) return;
  ctx.save();
  ctx.strokeStyle = "rgba(148, 163, 184, 0.75)";
  ctx.lineWidth = 1.1;
  ctx.beginPath();
  ctx.moveTo(targetX, targetY);
  ctx.quadraticCurveTo(targetX, labelY, labelX, labelY);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(targetX, targetY, 3, 0, Math.PI * 2);
  ctx.fillStyle = "#38bdf8";
  ctx.fill();

  ctx.font = "600 11.5px 'Segoe UI', sans-serif";
  const metrics = ctx.measureText(text);
  const pad = 7;
  const boxW = metrics.width + pad * 2;
  const boxH = 20;
  let drawX = labelX - boxW / 2;
  if (align === "left") drawX = labelX;
  if (align === "right") drawX = labelX - boxW;

  ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
  ctx.strokeStyle = "rgba(56, 189, 248, 0.45)";
  ctx.beginPath();
  ctx.roundRect(drawX, labelY - boxH + 5, boxW, boxH, 5);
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
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  const angle = Math.atan2(y2 - y1, x2 - x1);
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - 8 * Math.cos(angle - 0.4), y2 - 8 * Math.sin(angle - 0.4));
  ctx.lineTo(x2 - 8 * Math.cos(angle + 0.4), y2 - 8 * Math.sin(angle + 0.4));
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
    ctx.strokeStyle = "rgba(253, 186, 116, 0.30)";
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

// Hitung profil y kerak samudra yang melengkung halus (flexural bending) menuju palung
function getSubductingSlabTopY(x, trenchX, oceanTop, subAngle, subLen) {{
  const bendStart = trenchX - 85;
  if (x <= bendStart) {{
    return oceanTop;
  }} else if (x <= trenchX) {{
    // Kurva kelengkungan mulus sebelum masuk zona subduksi
    const t = (x - bendStart) / 85;
    const flexDip = 14 * (t * t * (3 - 2 * t));
    return oceanTop + flexDip;
  }} else {{
    const dx = x - trenchX;
    return (oceanTop + 14) + dx * Math.tan(subAngle);
  }}
}}

function render() {{
  const w = canvas.width;
  const h = canvas.height;
  const maxDisp = w * 0.24;

  if (PLAYING) {{
    if (disp < maxDisp) {{
      disp += SPEED * 0.11;
      timeMyr += SPEED * 0.0035;
    }}
    convPhase += SPEED * 0.25;
    wavePhase += 0.04;
  }}

  ctx.clearRect(0, 0, w, h);

  // Langit dengan gradasi halus
  const gradSky = ctx.createLinearGradient(0, 0, 0, h * 0.5);
  gradSky.addColorStop(0, "#020617");
  gradSky.addColorStop(1, "#0f172a");
  ctx.fillStyle = gradSky;
  ctx.fillRect(0, 0, w, h);

  // Astenosfer dengan gradasi panas
  const astTop = h * 0.57;
  const gradMantle = ctx.createLinearGradient(0, astTop - 15, 0, h);
  gradMantle.addColorStop(0, "#f97316");
  gradMantle.addColorStop(0.35, "#c2410c");
  gradMantle.addColorStop(1, "#7c2d12");
  ctx.fillStyle = gradMantle;
  ctx.fillRect(0, astTop, w, h - astTop);

  drawConvection(w, h);

  const midX = w * 0.5;
  const seaLevel = h * 0.35;
  const progress = Math.min(1.0, disp / maxDisp);

  // =========================================================================
  // 1. SUBDUKSI (SAMUDRA - BENUA)
  // =========================================================================
  if (MODE === "subduction_oc") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.42;
    const crustThick = 18;
    const lithoThick = 24;
    const subLen = disp * 1.45;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(0, midX + 60, seaLevel, astTop + 10);

    // Bangun titik-titik kurva mulus untuk lempeng samudra yang melengkung
    const topPts = [];
    const crustBotPts = [];
    const lithoBotPts = [];
    const perpX = -Math.sin(SUB_ANGLE);
    const perpY = Math.cos(SUB_ANGLE);

    for (let x = 0; x <= endX; x += 6) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE, subLen);
      topPts.push({{ x, y }});
      if (x <= trenchX) {{
        crustBotPts.push({{ x, y: y + crustThick }});
        lithoBotPts.push({{ x, y: y + crustThick + lithoThick }});
      }} else {{
        crustBotPts.push({{ x: x + perpX * crustThick, y: y + perpY * crustThick }});
        lithoBotPts.push({{ x: x + perpX * (crustThick + lithoThick), y: y + perpY * (crustThick + lithoThick) }});
      }}
    }}

    if (topPts.length > 2) {{
      // 1a. Litosfer Mantel Samudra
      ctx.fillStyle = "#1e293b";
      ctx.beginPath();
      traceSmoothCurve(crustBotPts);
      for (let i = lithoBotPts.length - 1; i >= 0; i--) ctx.lineTo(lithoBotPts[i].x, lithoBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      // 1b. Kerak Samudra (Tekstur Basaltik)
      ctx.fillStyle = patBasalt;
      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      traceSmoothCurve(topPts);
      for (let i = crustBotPts.length - 1; i >= 0; i--) ctx.lineTo(crustBotPts[i].x, crustBotPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // 1c. Lapisan Sedimen Pelagis di atas Kerak Samudra
      ctx.strokeStyle = "#facc15";
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      const sedPts = topPts.filter(p => p.x <= trenchX + 4);
      traceSmoothCurve(sedPts);
      ctx.stroke();
    }}

    // --- Lempeng Benua Organik (Forearc + Gunung Api + Back-arc) ---
    const contTop = h * 0.33;
    const contBot = h * 0.57;
    const volcX = midX + 128;
    const volcHeight = Math.max(0, (progress - 0.18) * 64);
    const forearcX = midX + 35;

    // Litosfer Benua (bawah bergelombang halus)
    ctx.fillStyle = "#1e293b";
    ctx.beginPath();
    ctx.moveTo(midX + 12, contBot);
    ctx.quadraticCurveTo(volcX, contBot + 14, w, contBot);
    ctx.lineTo(w, contBot + 24);
    ctx.quadraticCurveTo(volcX, contBot + 38, midX + 12, contBot + 24);
    ctx.closePath();
    ctx.fill();

    // Profil topografi mulus Kerak Benua
    const contSurface = [];
    for (let x = trenchX + 14; x <= w; x += 6) {{
      // Cekungan Forearc (gaussian dip)
      const forearcDip = 15 * Math.exp(-Math.pow((x - forearcX) / 28, 2));
      // Gunung Api Stratovolcano (kurva eksponensial mulus)
      const volcPeak = volcHeight * Math.exp(-Math.pow((x - volcX) / 24, 2));
      // Cekungan Back-arc
      const backarcDip = 9 * Math.exp(-Math.pow((x - (volcX + 95)) / 36, 2));
      // Transisi naik dari dinding palung
      const trenchWall = 26 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 14);

      const y = contTop + trenchWall + forearcDip - volcPeak + backarcDip;
      contSurface.push({{ x, y }});
    }}

    ctx.fillStyle = patGranite;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    traceSmoothCurve(contSurface);
    ctx.lineTo(w, contBot);
    ctx.quadraticCurveTo(volcX, contBot + 14, midX + 12, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Endapan Sedimen di Forearc & Back-arc Basin
    if (progress > 0.1) {{
      ctx.fillStyle = "#eab308";
      // Forearc Basin Sediment
      ctx.beginPath();
      const faStart = forearcX - 24;
      const faEnd = forearcX + 26;
      const faBaseY = contTop + 14;
      ctx.moveTo(faStart, faBaseY - 4);
      ctx.quadraticCurveTo(forearcX, faBaseY + 12, faEnd, faBaseY - 4);
      ctx.quadraticCurveTo(forearcX, faBaseY - 4 - progress * 5, faStart, faBaseY - 4);
      ctx.fill();

      // Back-arc Basin Sediment
      const baX = volcX + 95;
      ctx.beginPath();
      ctx.moveTo(baX - 30, contTop + 3);
      ctx.quadraticCurveTo(baX, contTop + 14, baX + 30, contTop + 3);
      ctx.quadraticCurveTo(baX, contTop + 4 - progress * 3, baX - 30, contTop + 3);
      ctx.fill();
    }}

    // --- ACCRETIONARY PRISM (PRISMA AKRESI ORGANIK) ---
    if (progress > 0.05) {{
      const trenchY = getSubductingSlabTopY(trenchX, trenchX, oceanTop, SUB_ANGLE, subLen);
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

      // Imbricate Thrust Faults (garis lengkung sesar naik)
      const numSlices = Math.floor(2 + progress * 5);
      ctx.strokeStyle = "rgba(69, 26, 3, 0.75)";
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

      drawLabel("Trench (Palung)", trenchX, trenchY, trenchX - 65, h * 0.25, "right");
      drawLabel("Accretionary Prism", prismApexX, prismApexY, prismApexX - 15, h * 0.15, "center");
      drawLabel("Forearc Basin", forearcX, contTop + 10, forearcX + 10, h * 0.23, "center");
    }}

    // --- PARTIAL MELTING, MAGMA CHAMBER & VOLCANIC ARC ---
    if (progress > 0.20) {{
      const slabMeltY = getSubductingSlabTopY(volcX, trenchX, oceanTop, SUB_ANGLE, subLen);
      const chamberY = contBot - 16;

      // Plume magma naik melengkung lembut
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

      drawLabel("Magma Chamber", volcX, chamberY, volcX + 85, chamberY + 10, "left");
      drawLabel("Volcanic Arc", volcX, contTop - volcHeight, volcX + 65, h * 0.14, "left");
      drawLabel("Back-arc Basin", volcX + 95, contTop + 6, volcX + 135, h * 0.23, "left");
    }}

    if (subLen > 5 && topPts.length > 2) {{
      const idx = Math.floor(Math.random() * topPts.length);
      spawnQuake(topPts[idx].x, topPts[idx].y + 8);
    }}

    drawArrow(65, h * 0.28, 130, h * 0.28);
    drawArrow(w - 65, h * 0.28, w - 130, h * 0.28);
  }}

  // =========================================================================
  // 2. SUBDUKSI (SAMUDRA - SAMUDRA)
  // =========================================================================
  else if (MODE === "subduction_oo") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.43;
    const crustThick = 18;
    const subLen = disp * 1.45;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(0, w, seaLevel, astTop + 10);

    const topPts = [];
    const botPts = [];
    const perpX = -Math.sin(SUB_ANGLE);
    const perpY = Math.cos(SUB_ANGLE);

    for (let x = 0; x <= endX; x += 6) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE, subLen);
      topPts.push({{ x, y }});
      if (x <= trenchX) {{
        botPts.push({{ x, y: y + crustThick }});
      }} else {{
        botPts.push({{ x: x + perpX * crustThick, y: y + perpY * crustThick }});
      }}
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

      ctx.strokeStyle = "#facc15";
      ctx.lineWidth = 4;
      ctx.beginPath();
      traceSmoothCurve(topPts.filter(p => p.x <= trenchX + 4));
      ctx.stroke();
    }}

    // Lempeng Overriding + Island Arc Organik
    const islX = midX + 108;
    const islH = Math.max(0, (progress - 0.18) * 68);
    const overPts = [];
    for (let x = trenchX + 14; x <= w; x += 6) {{
      const islPeak = islH * Math.exp(-Math.pow((x - islX) / 22, 2));
      const trenchLip = 12 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 14);
      overPts.push({{ x, y: oceanTop + trenchLip - islPeak }});
    }}

    ctx.fillStyle = patBasalt;
    ctx.strokeStyle = "#64748b";
    ctx.beginPath();
    traceSmoothCurve(overPts);
    ctx.lineTo(w, oceanTop + crustThick);
    ctx.lineTo(trenchX + 18, oceanTop + crustThick + 8);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.05) {{
      const trenchY = getSubductingSlabTopY(trenchX, trenchX, oceanTop, SUB_ANGLE, subLen);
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

      drawLabel("Oceanic Trench", trenchX, trenchY, trenchX - 60, h * 0.25, "right");
      drawLabel("Accretionary Wedge", trenchX + prismW * 0.5, trenchY - prismH * 0.8, trenchX + 15, h * 0.15, "center");
    }}

    if (progress > 0.20) {{
      const slabMeltY = getSubductingSlabTopY(islX, trenchX, oceanTop, SUB_ANGLE, subLen);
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

      drawLabel("Volcanic Island Arc", islX, oceanTop - islH, islX + 60, h * 0.15, "left");
    }}

    if (subLen > 5 && topPts.length > 2) {{
      const idx = Math.floor(Math.random() * topPts.length);
      spawnQuake(topPts[idx].x, topPts[idx].y + 8);
    }}

    drawArrow(65, h * 0.28, 130, h * 0.28);
    drawArrow(w - 65, h * 0.28, w - 130, h * 0.28);
  }}

  // =========================================================================
  // 3. DIVERGEN (SEAFLOOR SPREADING & SHEETED DIKES)
  // =========================================================================
  else if (MODE === "divergent") {{
    drawOceanWater(0, w, seaLevel, astTop + 10);

    const halfGap = disp * 0.72;
    const leftEdge = midX - halfGap;
    const rightEdge = midX + halfGap;
    const crustTop = h * 0.44;
    const crustBot = h * 0.57;

    // Kerak Samudra Lama
    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = "#475569";
    ctx.fillRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.strokeRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.fillRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);
    ctx.strokeRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);

    // Sedimen Pelagis melengkung halus menebal menjauhi punggungan
    if (halfGap > 5) {{
      ctx.fillStyle = "#eab308";
      ctx.beginPath();
      ctx.moveTo(0, crustTop - 9);
      ctx.quadraticCurveTo(leftEdge * 0.5, crustTop - 2, leftEdge, crustTop);
      ctx.lineTo(0, crustTop);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(w, crustTop - 9);
      ctx.quadraticCurveTo(rightEdge + (w - rightEdge) * 0.5, crustTop - 2, rightEdge, crustTop);
      ctx.lineTo(w, crustTop);
      ctx.closePath();
      ctx.fill();
    }}

    if (halfGap > 2) {{
      const ridgeH = Math.min(22, halfGap * 0.20);
      const ridgePts = [];
      for (let x = leftEdge; x <= rightEdge; x += 4) {{
        const norm = (x - midX) / halfGap;
        // Bentuk gunung punggungan dengan sedikit lekukan rift valley di tengah
        const flank = ridgeH * Math.exp(-norm * norm * 3.2);
        const riftNotch = (ridgeH * 0.28) * Math.exp(-norm * norm * 35);
        ridgePts.push({{ x, y: crustTop - flank + riftNotch }});
      }}

      ctx.fillStyle = patBasalt;
      ctx.beginPath();
      traceSmoothCurve(ridgePts);
      ctx.lineTo(rightEdge, crustBot);
      ctx.lineTo(leftEdge, crustBot);
      ctx.closePath();
      ctx.fill();

      // Sheeted Dike Complex
      ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
      ctx.lineWidth = 1.1;
      for (let i = 0; i < ridgePts.length; i += 2) {{
        ctx.beginPath();
        ctx.moveTo(ridgePts[i].x, ridgePts[i].y + 5);
        ctx.lineTo(ridgePts[i].x, crustBot);
        ctx.stroke();
      }}

      // Axial Magma Chamber berbentuk kubah organik
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(midX - 28, crustBot + 10);
      ctx.bezierCurveTo(midX - 22, crustBot - 15, midX - 6, crustTop - ridgeH + 10, midX, crustTop - ridgeH + 8);
      ctx.bezierCurveTo(midX + 6, crustTop - ridgeH + 10, midX + 22, crustBot - 15, midX + 28, crustBot + 10);
      ctx.closePath();
      ctx.fill();

      spawnQuake(midX, crustTop - ridgeH + 10);
      drawLabel("Mid-Ocean Ridge & Rift", midX, crustTop - ridgeH + 6, midX, h * 0.17, "center");
      drawLabel("Sheeted Dike Complex", midX - halfGap * 0.45, crustTop + 18, midX - halfGap * 0.6 - 50, h * 0.25, "right");
      drawLabel("Axial Magma Chamber", midX, crustBot - 4, midX + 85, crustBot + 15, "left");
    }}

    drawArrow(midX - 60, h * 0.25, midX - 140, h * 0.25);
    drawArrow(midX + 60, h * 0.25, midX + 140, h * 0.25);
  }}

  // =========================================================================
  // 4. KOLISI (BENUA - BENUA & SUTURE ZONE ORGANIK)
  // =========================================================================
  else if (MODE === "collision") {{
    const contTop = h * 0.39;
    const contBot = h * 0.57;
    const uplift = progress * 72;
    const root = progress * 68;

    // Profil permukaan pegunungan lipatan (multi-ridge fold belt)
    const leftTopPts = [];
    const leftBotPts = [];
    for (let x = 0; x <= midX; x += 6) {{
      const dMid = midX - x;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const mtn = uplift * Math.exp(-Math.pow(dMid / 48, 2)) * (1 + 0.08 * Math.sin(dMid * 0.25));
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      leftTopPts.push({{ x, y: contTop + foreland - mtn }});
      leftBotPts.push({{ x, y: contBot + cRoot }});
    }}

    const rightTopPts = [];
    const rightBotPts = [];
    for (let x = midX; x <= w; x += 6) {{
      const dMid = x - midX;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const mtn = uplift * Math.exp(-Math.pow(dMid / 48, 2)) * (1 + 0.08 * Math.sin(dMid * 0.25));
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      rightTopPts.push({{ x, y: contTop + foreland - mtn }});
      rightBotPts.push({{ x, y: contBot + cRoot }});
    }}

    // Kerak Benua Kiri
    ctx.fillStyle = patGranite;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    traceSmoothCurve(leftTopPts);
    for (let i = leftBotPts.length - 1; i >= 0; i--) ctx.lineTo(leftBotPts[i].x, leftBotPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Kerak Benua Kanan
    ctx.fillStyle = "#92400e";
    ctx.beginPath();
    traceSmoothCurve(rightTopPts);
    for (let i = rightBotPts.length - 1; i >= 0; i--) ctx.lineTo(rightBotPts[i].x, rightBotPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.08) {{
      // Endapan Foreland Basin
      ctx.fillStyle = "#eab308";
      ctx.beginPath();
      ctx.ellipse(midX - 105, contTop + 5, 22, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(midX + 105, contTop + 5, 22, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();

      // Thrust Faults melengkung (listric thrusts)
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

      // Suture Zone melengkung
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
      drawLabel("Orogenic Fold-Thrust Belt", midX - 30, contTop - uplift * 0.65, midX - 95, h * 0.15, "right");
      drawLabel("Suture Zone (Ophiolite)", midX, contTop - uplift, midX + 75, h * 0.15, "left");
      drawLabel("Foreland Basin", midX + 105, contTop + 5, midX + 150, h * 0.27, "left");
      drawLabel("Crustal Root", midX, contBot + root * 0.85, midX + 85, contBot + root * 0.85 + 8, "left");
    }}

    drawArrow(65, h * 0.25, 130, h * 0.25);
    drawArrow(w - 65, h * 0.25, w - 130, h * 0.25);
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

components.html(html_code, height=600)import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi Evolusi Struktur Tektonik",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi Evolusi Struktur Tektonik Lempeng")
st.markdown(
    "Visualisasi animasi 60 FPS pembentukan **Accretionary Prism, Trench, Forearc Basin, "
    "Magma Chamber, Sheeted Dikes, dan Suture Zone**."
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
    "2. Kecepatan Konvergensi/Divergensi (cm/thn)",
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

show_labels = st.sidebar.checkbox("Tampilkan Label Struktur Geologi", value=True)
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
    background: #0f172a;
    border: 1px solid #1e293b;
    padding: 10px 18px;
    border-radius: 8px 8px 0 0;
    font-size: 13.5px;
  }}
  .metric strong {{
    color: #38bdf8;
    font-variant-numeric: tabular-nums;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 540px;
    background: #020617;
    border: 1px solid #1e293b;
    border-top: none;
    border-radius: 0 0 8px 8px;
  }}
  #legend {{
    position: absolute;
    top: 52px;
    left: 14px;
    background: rgba(15, 23, 42, 0.88);
    backdrop-filter: blur(4px);
    border: 1px solid #334155;
    padding: 9px 12px;
    border-radius: 6px;
    font-size: 11.5px;
    pointer-events: none;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 14px;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .box {{ width: 11px; height: 11px; border-radius: 2px; flex-shrink: 0; }}
</style>
</head>
<body>

<div id="hud">
  <div class="metric">Skenario: <strong>{mode_label}</strong></div>
  <div class="metric">Waktu Geologi: <strong id="timeVal">0.0</strong> Ma</div>
  <div class="metric">Pemendekan / Pemekaran: <strong id="dispVal">0.0</strong> km</div>
  <div class="metric">Event Seismik: <strong id="quakeVal">0</strong></div>
</div>

<div id="legend">
  <div class="leg-row"><div class="box" style="background:#0284c7;"></div> Kolom Air Laut</div>
  <div class="leg-row"><div class="box" style="background:#eab308;"></div> Sedimen Pelagis / Cekungan</div>
  <div class="leg-row"><div class="box" style="background:#d97706;"></div> Accretionary Prism (Melange)</div>
  <div class="leg-row"><div class="box" style="background:#78350f;"></div> Kerak Benua (Granitik)</div>
  <div class="leg-row"><div class="box" style="background:#334155;"></div> Kerak Samudra (Basaltik)</div>
  <div class="leg-row"><div class="box" style="background:#1e293b; border:1px solid #64748b;"></div> Mantel Litosfer</div>
  <div class="leg-row"><div class="box" style="background:#ea580c;"></div> Astenosfer / Magma</div>
  <div class="leg-row"><div class="box" style="background:#ef4444; border-radius:50%;"></div> Hiposentrum Gempa</div>
</div>

<canvas id="c"></canvas>

<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');

const MODE = "{mode_map[mode_label]}";
const SPEED = {speed};
const SUB_ANGLE = {sub_angle} * Math.PI / 180;
const PLAYING = {"true" if st.session_state.is_playing else "false"};
const SHOW_LABELS = {"true" if show_labels else "false"};
const SHOW_CONV = {"true" if show_convection else "false"};
const SHOW_QUAKES = {"true" if show_quakes else "false"};
const SEED = {st.session_state.reset_seed};

function resize() {{
  canvas.width = canvas.clientWidth;
  canvas.height = 540;
}}
window.addEventListener('resize', resize);
resize();

let disp = 0;
let timeMyr = 0;
let convPhase = 0;
let quakes = [];
let magmaBubbles = [];
let ashParticles = [];
let totalQuakes = 0;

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
  if (Math.random() < 0.3) {{
    magmaBubbles.push({{
      x: x + (Math.random() - 0.5) * 12,
      y: yStart,
      yEnd: yEnd,
      vy: -0.9 - Math.random() * 0.7,
      size: 2 + Math.random() * 2.5
    }});
  }}
}}

function spawnAsh(x, y) {{
  if (!PLAYING) return;
  if (Math.random() < 0.25) {{
    ashParticles.push({{
      x: x + (Math.random() - 0.5) * 6,
      y: y,
      vx: 0.4 + Math.random() * 0.6,
      vy: -0.6 - Math.random() * 0.5,
      size: 3 + Math.random() * 4,
      alpha: 0.75
    }});
  }}
}}

function drawLabel(text, targetX, targetY, labelX, labelY, align="center") {{
  if (!SHOW_LABELS) return;
  ctx.save();
  ctx.strokeStyle = "rgba(148, 163, 184, 0.75)";
  ctx.fillStyle = "#f8fafc";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(targetX, targetY);
  ctx.lineTo(labelX, labelY);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(targetX, targetY, 2.5, 0, Math.PI * 2);
  ctx.fillStyle = "#38bdf8";
  ctx.fill();

  ctx.font = "600 11.5px 'Segoe UI', sans-serif";
  const metrics = ctx.measureText(text);
  const pad = 5;
  const boxW = metrics.width + pad * 2;
  const boxH = 18;
  let drawX = labelX - boxW / 2;
  if (align === "left") drawX = labelX;
  if (align === "right") drawX = labelX - boxW;

  ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
  ctx.strokeStyle = "#334155";
  ctx.fillRect(drawX, labelY - boxH + 4, boxW, boxH);
  ctx.strokeRect(drawX, labelY - boxH + 4, boxW, boxH);

  ctx.fillStyle = "#f1f5f9";
  ctx.textAlign = "left";
  ctx.fillText(text, drawX + pad, labelY - 1);
  ctx.restore();
}}

function drawArrow(x1, y1, x2, y2, color="#38bdf8") {{
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  const angle = Math.atan2(y2 - y1, x2 - x1);
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - 8 * Math.cos(angle - 0.4), y2 - 8 * Math.sin(angle - 0.4));
  ctx.lineTo(x2 - 8 * Math.cos(angle + 0.4), y2 - 8 * Math.sin(angle + 0.4));
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}}

function drawConvection(w, h) {{
  if (!SHOW_CONV) return;
  const cy = h * 0.80;
  const ry = h * 0.14;
  const rx = w * 0.16;
  const dir = (MODE === "divergent") ? 1 : -1;

  [-1, 1].forEach(side => {{
    const cx = w * 0.5 + side * (w * 0.24);
    const clockwise = (side === 1) ? (dir === 1) : (dir === -1);

    ctx.save();
    ctx.strokeStyle = "rgba(253, 186, 116, 0.28)";
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 7]);
    ctx.lineDashOffset = clockwise ? -convPhase : convPhase;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    const topDir = clockwise ? 1 : -1;
    drawArrow(cx - 12 * topDir, cy - ry, cx + 12 * topDir, cy - ry, "rgba(253, 186, 116, 0.65)");
  }});
}}

function render() {{
  const w = canvas.width;
  const h = canvas.height;
  const maxDisp = w * 0.24;

  if (PLAYING) {{
    if (disp < maxDisp) {{
      disp += SPEED * 0.11;
      timeMyr += SPEED * 0.0035;
    }}
    convPhase += SPEED * 0.25;
  }}

  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, w, h);

  // Astenosfer
  const astTop = h * 0.56;
  const gradMantle = ctx.createLinearGradient(0, astTop, 0, h);
  gradMantle.addColorStop(0, "#ea580c");
  gradMantle.addColorStop(0.5, "#c2410c");
  gradMantle.addColorStop(1, "#7c2d12");
  ctx.fillStyle = gradMantle;
  ctx.fillRect(0, astTop, w, h - astTop);

  drawConvection(w, h);

  const midX = w * 0.5;
  const seaLevel = h * 0.34;
  const progress = Math.min(1.0, disp / maxDisp);

  // =========================================================================
  // 1. SUBDUKSI (SAMUDRA - BENUA)
  // =========================================================================
  if (MODE === "subduction_oc") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.42;
    const sedThick = 6;
    const crustThick = 18;
    const lithoThick = 24;
    const subLen = disp * 1.45;

    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, midX + 55, astTop - seaLevel + 15);

    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);
    const endY = oceanTop + subLen * Math.sin(SUB_ANGLE);

    // Litosfer Mantel Samudra
    ctx.fillStyle = "#1e293b";
    ctx.beginPath();
    ctx.moveTo(0, oceanTop + crustThick);
    ctx.lineTo(trenchX, oceanTop + crustThick);
    ctx.lineTo(endX - crustThick * Math.sin(SUB_ANGLE), endY + crustThick * Math.cos(SUB_ANGLE));
    ctx.lineTo(endX - (crustThick + lithoThick) * Math.sin(SUB_ANGLE), endY + (crustThick + lithoThick) * Math.cos(SUB_ANGLE));
    ctx.lineTo(trenchX, oceanTop + crustThick + lithoThick);
    ctx.lineTo(0, oceanTop + crustThick + lithoThick);
    ctx.closePath();
    ctx.fill();

    // Kerak Samudra (Basaltik)
    ctx.fillStyle = "#334155";
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(0, oceanTop);
    ctx.lineTo(trenchX, oceanTop);
    ctx.lineTo(endX, endY);
    ctx.lineTo(endX - crustThick * Math.sin(SUB_ANGLE), endY + crustThick * Math.cos(SUB_ANGLE));
    ctx.lineTo(trenchX, oceanTop + crustThick);
    ctx.lineTo(0, oceanTop + crustThick);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Sedimen Pelagis
    ctx.fillStyle = "#eab308";
    ctx.fillRect(0, oceanTop - sedThick, trenchX, sedThick);

    // Lempeng Benua + Forearc + Busur Vulkanik + Back-arc
    const contTop = h * 0.33;
    const contBot = h * 0.56;
    const volcX = midX + 125;
    const volcHeight = Math.max(0, (progress - 0.2) * 58);
    const forearcX = midX + 35;

    ctx.fillStyle = "#1e293b";
    ctx.fillRect(midX + 10, contBot, w - (midX + 10), 22);

    ctx.fillStyle = "#78350f";
    ctx.strokeStyle = "#b45309";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(trenchX + 12, oceanTop + 4);
    ctx.lineTo(forearcX - 15, contTop + 14);
    ctx.lineTo(forearcX + 25, contTop + 14);
    ctx.lineTo(volcX - 38, contTop);
    ctx.lineTo(volcX, contTop - volcHeight);
    ctx.lineTo(volcX + 38, contTop);
    ctx.lineTo(volcX + 65, contTop + 8);
    ctx.lineTo(volcX + 125, contTop + 8);
    ctx.lineTo(w, contTop);
    ctx.lineTo(w, contBot);
    ctx.lineTo(midX + 15, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.1) {{
      ctx.fillStyle = "#ca8a04";
      ctx.beginPath();
      ctx.moveTo(forearcX - 14, contTop + 14);
      ctx.lineTo(forearcX + 24, contTop + 14);
      ctx.lineTo(forearcX + 18, contTop + 14 - progress * 9);
      ctx.lineTo(forearcX - 10, contTop + 14 - progress * 9);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(volcX + 65, contTop + 8);
      ctx.lineTo(volcX + 125, contTop + 8);
      ctx.lineTo(volcX + 118, contTop + 8 - progress * 6);
      ctx.lineTo(volcX + 70, contTop + 8 - progress * 6);
      ctx.closePath();
      ctx.fill();
    }}

    // Accretionary Prism & Imbricate Thrust Faults
    if (progress > 0.05) {{
      const prismW = 18 + progress * 44;
      const prismH = 12 + progress * 34;
      const prismApexX = trenchX + prismW * 0.65;
      const prismApexY = oceanTop - prismH + 14;

      ctx.fillStyle = "#d97706";
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(trenchX, oceanTop);
      ctx.lineTo(prismApexX, prismApexY);
      ctx.lineTo(trenchX + prismW, oceanTop + 10);
      ctx.lineTo(trenchX + 14, oceanTop + 14);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      const numSlices = Math.floor(2 + progress * 5);
      ctx.strokeStyle = "#451a03";
      ctx.lineWidth = 1.3;
      for (let i = 1; i <= numSlices; i++) {{
        const frac = i / (numSlices + 1);
        const startX = trenchX + frac * (prismW * 0.75);
        const startY = oceanTop + frac * 6;
        const topX = startX + 10 * frac;
        const topY = oceanTop - (prismH - 12) * Math.sin(frac * Math.PI * 0.85);
        ctx.beginPath();
        ctx.moveTo(startX, startY);
        ctx.quadraticCurveTo(startX + 4, (startY + topY) / 2, topX, topY);
        ctx.stroke();
      }}

      drawLabel("Trench (Palung)", trenchX, oceanTop, trenchX - 65, h * 0.25, "right");
      drawLabel("Accretionary Prism", prismApexX, prismApexY, prismApexX - 15, h * 0.16, "center");
      drawLabel("Forearc Basin", forearcX + 5, contTop + 10, forearcX + 10, h * 0.23, "center");
    }}

    if (progress > 0.22) {{
      const slabMeltY = oceanTop + (volcX - trenchX) * Math.tan(SUB_ANGLE);
      const chamberY = contBot - 18;

      ctx.fillStyle = "rgba(249, 115, 22, 0.85)";
      ctx.beginPath();
      ctx.moveTo(volcX - 14, slabMeltY);
      ctx.lineTo(volcX + 14, slabMeltY);
      ctx.lineTo(volcX + 22, chamberY);
      ctx.lineTo(volcX - 22, chamberY);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.ellipse(volcX, chamberY, 24, 11, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(volcX - 4, chamberY - 8);
      ctx.lineTo(volcX + 4, chamberY - 8);
      ctx.lineTo(volcX + 2, contTop - volcHeight + 1);
      ctx.lineTo(volcX - 2, contTop - volcHeight + 1);
      ctx.closePath();
      ctx.fill();

      spawnMagma(volcX, slabMeltY, contTop - volcHeight);
      if (volcHeight > 12) spawnAsh(volcX, contTop - volcHeight);

      drawLabel("Magma Chamber", volcX, chamberY, volcX + 85, chamberY + 12, "left");
      drawLabel("Volcanic Arc", volcX, contTop - volcHeight, volcX + 65, h * 0.15, "left");
      drawLabel("Back-arc Basin", volcX + 95, contTop + 5, volcX + 135, h * 0.24, "left");
    }}

    if (subLen > 5) {{
      const t = Math.random();
      spawnQuake(trenchX + t * (endX - trenchX), oceanTop + t * (endY - oceanTop) + 6);
    }}

    drawArrow(65, h * 0.28, 130, h * 0.28);
    drawArrow(w - 65, h * 0.28, w - 130, h * 0.28);
  }}

  // =========================================================================
  // 2. SUBDUKSI (SAMUDRA - SAMUDRA)
  // =========================================================================
  else if (MODE === "subduction_oo") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.43;
    const crustThick = 18;
    const subLen = disp * 1.45;

    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, w, astTop - seaLevel + 15);

    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);
    const endY = oceanTop + subLen * Math.sin(SUB_ANGLE);

    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = "#64748b";
    ctx.beginPath();
    ctx.moveTo(0, oceanTop);
    ctx.lineTo(trenchX, oceanTop);
    ctx.lineTo(endX, endY);
    ctx.lineTo(endX - crustThick * Math.sin(SUB_ANGLE), endY + crustThick * Math.cos(SUB_ANGLE));
    ctx.lineTo(trenchX, oceanTop + crustThick);
    ctx.lineTo(0, oceanTop + crustThick);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#eab308";
    ctx.fillRect(0, oceanTop - 5, trenchX, 5);

    const islX = midX + 105;
    const islH = Math.max(0, (progress - 0.2) * 65);
    ctx.fillStyle = "#334155";
    ctx.beginPath();
    ctx.moveTo(trenchX + 12, oceanTop + 5);
    ctx.lineTo(midX + 35, oceanTop + 4);
    ctx.lineTo(islX - 30, oceanTop);
    ctx.lineTo(islX, oceanTop - islH);
    ctx.lineTo(islX + 30, oceanTop);
    ctx.lineTo(w, oceanTop);
    ctx.lineTo(w, oceanTop + crustThick);
    ctx.lineTo(trenchX + 16, oceanTop + crustThick);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.05) {{
      const prismW = 16 + progress * 38;
      const prismH = 10 + progress * 28;
      ctx.fillStyle = "#d97706";
      ctx.strokeStyle = "#fde047";
      ctx.beginPath();
      ctx.moveTo(trenchX, oceanTop);
      ctx.lineTo(trenchX + prismW * 0.65, oceanTop - prismH + 10);
      ctx.lineTo(trenchX + prismW, oceanTop + 6);
      ctx.lineTo(trenchX + 12, oceanTop + 10);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      drawLabel("Oceanic Trench", trenchX, oceanTop, trenchX - 60, h * 0.25, "right");
      drawLabel("Accretionary Wedge", trenchX + prismW * 0.6, oceanTop - prismH + 10, trenchX + 15, h * 0.16, "center");
    }}

    if (progress > 0.22) {{
      const slabMeltY = oceanTop + (islX - trenchX) * Math.tan(SUB_ANGLE);
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(islX - 10, slabMeltY);
      ctx.lineTo(islX + 10, slabMeltY);
      ctx.lineTo(islX + 3, oceanTop - islH + 2);
      ctx.lineTo(islX - 3, oceanTop - islH + 2);
      ctx.closePath();
      ctx.fill();
      spawnMagma(islX, slabMeltY, oceanTop - islH);
      if (islH > 45) spawnAsh(islX, oceanTop - islH);

      drawLabel("Volcanic Island Arc", islX, oceanTop - islH, islX + 60, h * 0.16, "left");
    }}

    if (subLen > 5) {{
      const t = Math.random();
      spawnQuake(trenchX + t * (endX - trenchX), oceanTop + t * (endY - oceanTop) + 6);
    }}

    drawArrow(65, h * 0.28, 130, h * 0.28);
    drawArrow(w - 65, h * 0.28, w - 130, h * 0.28);
  }}

  // =========================================================================
  // 3. DIVERGEN (SEAFLOOR SPREADING & SHEETED DIKES)
  // =========================================================================
  else if (MODE === "divergent") {{
    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, w, astTop - seaLevel + 15);

    const halfGap = disp * 0.72;
    const leftEdge = midX - halfGap;
    const rightEdge = midX + halfGap;
    const crustTop = h * 0.44;
    const crustBot = h * 0.56;

    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = "#475569";
    ctx.fillRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.strokeRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.fillRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);
    ctx.strokeRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);

    if (halfGap > 5) {{
      ctx.fillStyle = "#eab308";
      ctx.beginPath();
      ctx.moveTo(0, crustTop - 8);
      ctx.lineTo(leftEdge, crustTop);
      ctx.lineTo(0, crustTop);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(w, crustTop - 8);
      ctx.lineTo(rightEdge, crustTop);
      ctx.lineTo(w, crustTop);
      ctx.closePath();
      ctx.fill();
    }}

    if (halfGap > 2) {{
      const ridgeH = Math.min(20, halfGap * 0.18);

      ctx.fillStyle = "#334155";
      ctx.beginPath();
      ctx.moveTo(leftEdge, crustBot);
      ctx.lineTo(leftEdge, crustTop);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH, rightEdge, crustTop);
      ctx.lineTo(rightEdge, crustBot);
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 1;
      for (let dx = leftEdge + 6; dx < rightEdge; dx += 7) {{
        const distNorm = Math.abs(dx - midX) / halfGap;
        const topY = crustTop - ridgeH * (1 - distNorm * distNorm);
        ctx.beginPath();
        ctx.moveTo(dx, topY + 5);
        ctx.lineTo(dx, crustBot);
        ctx.stroke();
      }}

      ctx.fillStyle = "#475569";
      ctx.beginPath();
      ctx.moveTo(leftEdge, crustTop);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH, rightEdge, crustTop);
      ctx.lineTo(rightEdge, crustTop + 6);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH + 6, leftEdge, crustTop + 6);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(midX - 24, crustBot + 10);
      ctx.lineTo(midX + 24, crustBot + 10);
      ctx.lineTo(midX + 6, crustTop - ridgeH + 4);
      ctx.lineTo(midX - 6, crustTop - ridgeH + 4);
      ctx.closePath();
      ctx.fill();

      spawnQuake(midX, crustTop - ridgeH + 8);
      drawLabel("Mid-Ocean Ridge & Rift", midX, crustTop - ridgeH, midX, h * 0.18, "center");
      drawLabel("Sheeted Dike Complex", midX - halfGap * 0.45, crustTop + 18, midX - halfGap * 0.6 - 50, h * 0.26, "right");
      drawLabel("Axial Magma Chamber", midX, crustBot - 5, midX + 85, crustBot + 15, "left");
    }}

    drawArrow(midX - 60, h * 0.25, midX - 140, h * 0.25);
    drawArrow(midX + 60, h * 0.25, midX + 140, h * 0.25);
  }}

  // =========================================================================
  // 4. KOLISI (BENUA - BENUA & SUTURE ZONE)
  // =========================================================================
  else if (MODE === "collision") {{
    const contTop = h * 0.39;
    const contBot = h * 0.56;
    const uplift = progress * 68;
    const root = progress * 65;

    ctx.fillStyle = "#78350f";
    ctx.strokeStyle = "#b45309";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, contTop);
    ctx.lineTo(midX - 95, contTop + 6);
    ctx.quadraticCurveTo(midX - 25, contTop - uplift, midX, contTop - uplift * 0.92);
    ctx.lineTo(midX, contBot + root * 0.92);
    ctx.quadraticCurveTo(midX - 25, contBot + root, midX - 95, contBot);
    ctx.lineTo(0, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#92400e";
    ctx.beginPath();
    ctx.moveTo(w, contTop);
    ctx.lineTo(midX + 95, contTop + 6);
    ctx.quadraticCurveTo(midX + 25, contTop - uplift, midX, contTop - uplift * 0.92);
    ctx.lineTo(midX, contBot + root * 0.92);
    ctx.quadraticCurveTo(midX + 25, contBot + root, midX + 95, contBot);
    ctx.lineTo(w, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.08) {{
      ctx.fillStyle = "#eab308";
      ctx.fillRect(midX - 115, contTop + 2, 35, 4);
      ctx.fillRect(midX + 80, contTop + 2, 35, 4);

      ctx.strokeStyle = "#451a03";
      ctx.lineWidth = 1.4;
      [-1, 1].forEach(side => {{
        for (let i = 1; i <= 3; i++) {{
          const bx = midX + side * (i * 22);
          const by = contTop - uplift * (1 - i * 0.25);
          ctx.beginPath();
          ctx.moveTo(bx, by);
          ctx.lineTo(bx - side * 14, contBot + root * (1 - i * 0.25));
          ctx.stroke();
        }}
      }});

      ctx.fillStyle = "#334155";
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(midX - 4, contTop - uplift * 0.92);
      ctx.lineTo(midX + 4, contTop - uplift * 0.92);
      ctx.lineTo(midX + 2, contBot + root * 0.92);
      ctx.lineTo(midX - 2, contBot + root * 0.92);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      spawnQuake(midX + (Math.random() - 0.5) * 40, contTop + 15);
      drawLabel("Orogenic Belt & Thrusts", midX - 25, contTop - uplift * 0.7, midX - 95, h * 0.16, "right");
      drawLabel("Suture Zone (Ophiolite)", midX, contTop - uplift * 0.92, midX + 75, h * 0.16, "left");
      drawLabel("Foreland Basin", midX + 95, contTop + 4, midX + 145, h * 0.28, "left");
      drawLabel("Crustal Root", midX, contBot + root * 0.8, midX + 85, contBot + root * 0.8 + 10, "left");
    }}

    drawArrow(65, h * 0.25, 130, h * 0.25);
    drawArrow(w - 65, h * 0.25, w - 130, h * 0.25);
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

components.html(html_code, height=600)
