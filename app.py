import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi Evolusi Struktur Tektonik",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi Evolusi Struktur Tektonik Lempeng")
st.markdown("Visualisasi animasi 60 FPS pembentukan **Accretionary Prism, Trench, Forearc Basin, Magma Chamber, Sheeted Dikes, dan Suture Zone**.")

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

    // Air Laut (memanjang hingga Forearc Basin)
    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, midX + 55, astTop - seaLevel + 15);

    // --- Lempeng Samudra + Slab Menunjam ---
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);
    const endY = oceanTop + subLen * Math.sin(SUB_ANGLE);

    // 1a. Litosfer Mantel Samudra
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

    // 1b. Kerak Samudra (Basaltik)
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

    // 1c. Lapisan Sedimen Pelagis di atas Kerak Samudra (menuju palung)
    ctx.fillStyle = "#eab308";
    ctx.fillRect(0, oceanTop - sedThick, trenchX, sedThick);

    // --- Lempeng Benua + Forearc + Busur Vulkanik + Back-arc ---
    const contTop = h * 0.33;
    const contBot = h * 0.56;
    const volcX = midX + 125;
    const volcHeight = Math.max(0, (progress - 0.2) * 58);
    const forearcX = midX + 35;

    // Litosfer Benua
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(midX + 10, contBot, w - (midX + 10), 22);

    // Kerak Benua (membentuk cekungan Forearc & Back-arc)
    ctx.fillStyle = "#78350f";
    ctx.strokeStyle = "#b45309";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(trenchX + 12, oceanTop + 4); // Dasar dinding dalam palung
    ctx.lineTo(forearcX - 15, contTop + 14); // Cekungan Forearc
    ctx.lineTo(forearcX + 25, contTop + 14);
    ctx.lineTo(volcX - 38, contTop);      // Kaki gunung api
    ctx.lineTo(volcX, contTop - volcHeight); // Puncak Stratovolcano
    ctx.lineTo(volcX + 38, contTop);
    ctx.lineTo(volcX + 65, contTop + 8);  // Cekungan Back-arc
    ctx.lineTo(volcX + 125, contTop + 8);
    ctx.lineTo(w, contTop);
    ctx.lineTo(w, contBot);
    ctx.lineTo(midX + 15, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Endapan Sedimen di Forearc Basin & Back-arc Basin
    if (progress > 0.1) {{
      ctx.fillStyle = "#ca8a04";
      // Forearc sediment
      ctx.beginPath();
      ctx.moveTo(forearcX - 14, contTop + 14);
      ctx.lineTo(forearcX + 24, contTop + 14);
      ctx.lineTo(forearcX + 18, contTop + 14 - progress * 9);
      ctx.lineTo(forearcX - 10, contTop + 14 - progress * 9);
      ctx.closePath();
      ctx.fill();

      // Back-arc sediment
      ctx.beginPath();
      ctx.moveTo(volcX + 65, contTop + 8);
      ctx.lineTo(volcX + 125, contTop + 8);
      ctx.lineTo(volcX + 118, contTop + 8 - progress * 6);
      ctx.lineTo(volcX + 70, contTop + 8 - progress * 6);
      ctx.closePath();
      ctx.fill();
    }}

    // --- ACCRETIONARY PRISM (PRISMA AKRESI) & IMBRICATE THRUST FAULTS ---
    if (progress > 0.05) {{
      const prismW = 18 + progress * 44;
      const prismH = 12 + progress * 34;
      const prismApexX = trenchX + prismW * 0.65;
      const prismApexY = oceanTop - prismH + 14;

      // Baji Prisma Akresi (Sedimen terkeruk)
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

      // Garis-garis Imbricate Thrust Faults di dalam Prisma Akresi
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

    // --- PARTIAL MELTING, MAGMA CHAMBER & VOLCANIC ARC ---
    if (progress > 0.22) {{
      const slabMeltY = oceanTop + (volcX - trenchX) * Math.tan(SUB_ANGLE);
      const chamberY = contBot - 18;

      // Jalur naik magma (diapir) dari slab ke dapur magma
      ctx.fillStyle = "rgba(249, 115, 22, 0.85)";
      ctx.beginPath();
      ctx.moveTo(volcX - 14, slabMeltY);
      ctx.lineTo(volcX + 14, slabMeltY);
      ctx.lineTo(volcX + 22, chamberY);
      ctx.lineTo(volcX - 22, chamberY);
      ctx.closePath();
      ctx.fill();

      // Dapur Magma (Magma Chamber)
      ctx.beginPath();
      ctx.ellipse(volcX, chamberY, 24, 11, 0, 0, Math.PI * 2);
      ctx.fill();

      // Pipa kepundan ke puncak gunung api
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

    // Slab Samudra Menunjam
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

    // Sedimen Pelagis
    ctx.fillStyle = "#eab308";
    ctx.fillRect(0, oceanTop - 5, trenchX, 5);

    // Lempeng Samudra Overriding + Island Arc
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

    // Prisma Akresi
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

    // Kerak Samudra Lama
    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = "#475569";
    ctx.fillRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.strokeRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.fillRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);
    ctx.strokeRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);

    // Sedimen Pelagis menebal menjauhi ridge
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

    // Kerak Samudra Baru (Gabbro + Sheeted Dikes + Pillow Basalt)
    if (halfGap > 2) {{
      const ridgeH = Math.min(20, halfGap * 0.18);

      // Lapisan Gabbro & Sheeted Dikes
      ctx.fillStyle = "#334155";
      ctx.beginPath();
      ctx.moveTo(leftEdge, crustBot);
      ctx.lineTo(leftEdge, crustTop);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH, rightEdge, crustTop);
      ctx.lineTo(rightEdge, crustBot);
      ctx.closePath();
      ctx.fill();

      // Garis vertikal Sheeted Dikes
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

      // Lapisan Pillow Basalt di bagian paling atas
      ctx.fillStyle = "#475569";
      ctx.beginPath();
      ctx.moveTo(leftEdge, crustTop);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH, rightEdge, crustTop);
      ctx.lineTo(rightEdge, crustTop + 6);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH + 6, leftEdge, crustTop + 6);
      ctx.closePath();
      ctx.fill();

      // Axial Magma Chamber di bawah Rift Valley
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

    // Kerak Benua Kiri
    ctx.fillStyle = "#78350f";
    ctx.strokeStyle = "#b45309";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, contTop);
    ctx.lineTo(midX - 95, contTop + 6); // Foreland Basin Kiri
    ctx.quadraticCurveTo(midX - 25, contTop - uplift, midX, contTop - uplift * 0.92);
    ctx.lineTo(midX, contBot + root * 0.92);
    ctx.quadraticCurveTo(midX - 25, contBot + root, midX - 95, contBot);
    ctx.lineTo(0, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Kerak Benua Kanan
    ctx.fillStyle = "#92400e";
    ctx.beginPath();
    ctx.moveTo(w, contTop);
    ctx.lineTo(midX + 95, contTop + 6); // Foreland Basin Kanan
    ctx.quadraticCurveTo(midX + 25, contTop - uplift, midX, contTop - uplift * 0.92);
    ctx.lineTo(midX, contBot + root * 0.92);
    ctx.quadraticCurveTo(midX + 25, contBot + root, midX + 95, contBot);
    ctx.lineTo(w, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.08) {{
      // Endapan Foreland Basin
      ctx.fillStyle = "#eab308";
      ctx.fillRect(midX - 115, contTop + 2, 35, 4);
      ctx.fillRect(midX + 80, contTop + 2, 35, 4);

      // Sesar-sesar naik (Thrust Faults) di kedua sayap orogen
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

      // Suture Zone & Ophiolite Slivers (Sisa kerak samudra terjepit)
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
