import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi Animasi Tektonik Lempeng",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi Animasi Penampang Tektonik Lempeng")
st.markdown("Gunakan kontrol di sebelah kiri untuk memilih jenis batas lempeng, kecepatan pergerakan, serta memutar atau menjeda animasi.")

# --- SIDEBAR KONTROL ---
st.sidebar.header("Kontrol Simulasi")

mode_label = st.sidebar.selectbox(
    "1. Jenis Batas Lempeng",
    [
        "Divergen (Seafloor Spreading)",
        "Konvergen: Subduksi (Samudra - Benua)",
        "Konvergen: Subduksi (Samudra - Samudra)",
        "Konvergen: Kolisi (Benua - Benua)"
    ]
)

speed = st.sidebar.slider(
    "2. Kecepatan Lempeng (cm/tahun)",
    min_value=1.0,
    max_value=15.0,
    value=5.0,
    step=0.5
)

sub_angle = 35
if "Subduksi" in mode_label:
    sub_angle = st.sidebar.slider(
        "3. Sudut Penunjaman / Dip (°)",
        min_value=20,
        max_value=60,
        value=35,
        step=5
    )

show_convection = st.sidebar.checkbox("Tampilkan Arus Konveksi Mantel", value=True)
show_quakes = st.sidebar.checkbox("Tampilkan Gelombang Gempa", value=True)

# Tombol Kontrol Animasi
if "is_playing" not in st.session_state:
    st.session_state.is_playing = True
if "reset_seed" not in st.session_state:
    st.session_state.reset_seed = 0

col_btn1, col_btn2 = st.sidebar.columns(2)
if col_btn1.button("⏯ Play / Pause", use_container_width=True):
    st.session_state.is_playing = not st.session_state.is_playing
if col_btn2.button("🔄 Reset", use_container_width=True):
    st.session_state.reset_seed += 1
    st.session_state.is_playing = True

# Mapping mode ke kode internal JS
mode_map = {
    "Divergen (Seafloor Spreading)": "divergent",
    "Konvergen: Subduksi (Samudra - Benua)": "subduction_oc",
    "Konvergen: Subduksi (Samudra - Samudra)": "subduction_oo",
    "Konvergen: Kolisi (Benua - Benua)": "collision"
}
js_mode = mode_map[mode_label]
is_playing_js = "true" if st.session_state.is_playing else "false"
show_conv_js = "true" if show_convection else "false"
show_quakes_js = "true" if show_quakes else "false"

# --- KOMPONEN ANIMASI INTERAKTIF 60 FPS ---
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
    font-size: 14px;
  }}
  .metric strong {{
    color: #38bdf8;
    font-variant-numeric: tabular-nums;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 480px;
    background: #020617;
    border: 1px solid #1e293b;
    border-top: none;
    border-radius: 0 0 8px 8px;
  }}
  #legend {{
    position: absolute;
    top: 56px;
    left: 16px;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid #334155;
    padding: 10px 12px;
    border-radius: 6px;
    font-size: 12px;
    pointer-events: none;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 4px;
  }}
  .leg-row:last-child {{ margin-bottom: 0; }}
  .box {{ width: 12px; height: 12px; border-radius: 2px; }}
</style>
</head>
<body>

<div id="hud">
  <div class="metric">Mode: <strong>{mode_label}</strong></div>
  <div class="metric">Waktu Geologi: <strong id="timeVal">0.0</strong> Juta Tahun</div>
  <div class="metric">Pergeseran: <strong id="dispVal">0.0</strong> km</div>
  <div class="metric">Gempa Terekam: <strong id="quakeVal">0</strong></div>
</div>

<div id="legend">
  <div class="leg-row"><div class="box" style="background:#0284c7;"></div> Laut / Samudra</div>
  <div class="leg-row"><div class="box" style="background:#854d0e;"></div> Kerak Benua (2.7 g/cm³)</div>
  <div class="leg-row"><div class="box" style="background:#334155;"></div> Kerak Samudra (3.0 g/cm³)</div>
  <div class="leg-row"><div class="box" style="background:#ea580c;"></div> Astenosfer / Magma</div>
  <div class="leg-row"><div class="box" style="background:#ef4444; border-radius:50%;"></div> Hiposentrum Gempa</div>
</div>

<canvas id="c"></canvas>

<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');

const MODE = "{js_mode}";
const SPEED = {speed};
const SUB_ANGLE = {sub_angle} * Math.PI / 180;
const PLAYING = {is_playing_js};
const SHOW_CONV = {show_conv_js};
const SHOW_QUAKES = {show_quakes_js};
const SEED = {st.session_state.reset_seed};

function resize() {{
  canvas.width = canvas.clientWidth;
  canvas.height = 480;
}}
window.addEventListener('resize', resize);
resize();

let disp = 0;          // piksel pergeseran
let timeMyr = 0;       // juta tahun
let convPhase = 0;
let quakes = [];
let magmaParticles = [];
let totalQuakes = 0;

function spawnQuake(x, y) {{
  if (!SHOW_QUAKES || !PLAYING) return;
  if (Math.random() < (SPEED / 140)) {{
    quakes.push({{
      x: x + (Math.random() - 0.5) * 18,
      y: y + (Math.random() - 0.5) * 18,
      r: 2,
      alpha: 1.0
    }});
    totalQuakes++;
  }}
}}

function spawnMagma(x, yStart, yEnd) {{
  if (!PLAYING) return;
  if (Math.random() < 0.25) {{
    magmaParticles.push({{
      x: x + (Math.random() - 0.5) * 10,
      y: yStart,
      yEnd: yEnd,
      vy: -0.8 - Math.random() * 0.7,
      size: 2.5 + Math.random() * 3
    }});
  }}
}}

function drawArrow(x1, y1, x2, y2, color="#38bdf8") {{
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  const angle = Math.atan2(y2 - y1, x2 - x1);
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - 9 * Math.cos(angle - 0.4), y2 - 9 * Math.sin(angle - 0.4));
  ctx.lineTo(x2 - 9 * Math.cos(angle + 0.4), y2 - 9 * Math.sin(angle + 0.4));
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}}

function drawConvection(w, h) {{
  if (!SHOW_CONV) return;
  const cy = h * 0.76;
  const ry = h * 0.16;
  const rx = w * 0.16;
  const dir = (MODE === "divergent") ? 1 : -1;

  [-1, 1].forEach(side => {{
    const cx = w * 0.5 + side * (w * 0.23);
    const clockwise = (side === 1) ? (dir === 1) : (dir === -1);

    ctx.save();
    ctx.strokeStyle = "rgba(253, 186, 116, 0.32)";
    ctx.lineWidth = 2.5;
    ctx.setLineDash([10, 8]);
    ctx.lineDashOffset = clockwise ? -convPhase : convPhase;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    const topDir = clockwise ? 1 : -1;
    drawArrow(cx - 12 * topDir, cy - ry, cx + 12 * topDir, cy - ry, "rgba(253, 186, 116, 0.7)");
  }});
}}

function render() {{
  const w = canvas.width;
  const h = canvas.height;
  const maxDisp = w * 0.24;

  if (PLAYING) {{
    if (disp < maxDisp) {{
      disp += SPEED * 0.12;
      timeMyr += SPEED * 0.0035;
    }}
    convPhase += SPEED * 0.25;
  }}

  ctx.clearRect(0, 0, w, h);

  // Langit
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, w, h);

  // Astenosfer / Mantel
  const mantleTop = h * 0.50;
  const gradMantle = ctx.createLinearGradient(0, mantleTop, 0, h);
  gradMantle.addColorStop(0, "#ea580c");
  gradMantle.addColorStop(0.5, "#c2410c");
  gradMantle.addColorStop(1, "#7c2d12");
  ctx.fillStyle = gradMantle;
  ctx.fillRect(0, mantleTop, w, h - mantleTop);

  drawConvection(w, h);

  const midX = w * 0.5;
  const seaLevel = h * 0.36;

  // 1. DIVERGEN
  if (MODE === "divergent") {{
    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, w, mantleTop - seaLevel + 10);

    const leftEdge = midX - disp * 0.65;
    const rightEdge = midX + disp * 0.65;
    const crustTop = h * 0.42;
    const crustBot = h * 0.52;

    // Magma naik mengisi celah
    if (disp > 2) {{
      const ridgeH = Math.min(22, disp * 0.2);
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(leftEdge, crustBot + 15);
      ctx.lineTo(leftEdge, crustTop);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH, rightEdge, crustTop);
      ctx.lineTo(rightEdge, crustBot + 15);
      ctx.closePath();
      ctx.fill();

      // Kerak baru membeku
      ctx.fillStyle = "#475569";
      ctx.beginPath();
      ctx.moveTo(leftEdge, crustTop);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH, rightEdge, crustTop);
      ctx.lineTo(rightEdge, crustTop + 10);
      ctx.quadraticCurveTo(midX, crustTop - ridgeH + 10, leftEdge, crustTop + 10);
      ctx.closePath();
      ctx.fill();

      spawnQuake(midX, crustTop + 5);
    }}

    // Kerak Samudra Kiri & Kanan
    ctx.fillStyle = "#334155";
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 1.5;
    ctx.fillRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.strokeRect(0, crustTop, leftEdge, crustBot - crustTop);
    ctx.fillRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);
    ctx.strokeRect(rightEdge, crustTop, w - rightEdge, crustBot - crustTop);

    drawArrow(midX - 70, h * 0.25, midX - 150, h * 0.25);
    drawArrow(midX + 70, h * 0.25, midX + 150, h * 0.25);
  }}

  // 2. SUBDUKSI (SAMUDRA - BENUA)
  else if (MODE === "subduction_oc") {{
    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, midX + 15, mantleTop - seaLevel + 10);

    const oceanTop = h * 0.42;
    const oceanThick = 24;
    const subLen = disp * 1.35;

    // Kerak Samudra Kiri + Slab Menunjam
    ctx.fillStyle = "#334155";
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, oceanTop);
    ctx.lineTo(midX, oceanTop);
    const endX = midX + subLen * Math.cos(SUB_ANGLE);
    const endY = oceanTop + subLen * Math.sin(SUB_ANGLE);
    ctx.lineTo(endX, endY);
    ctx.lineTo(endX - oceanThick * Math.sin(SUB_ANGLE), endY + oceanThick * Math.cos(SUB_ANGLE));
    ctx.lineTo(midX, oceanTop + oceanThick);
    ctx.lineTo(0, oceanTop + oceanThick);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Kerak Benua Kanan + Gunung Api
    const contTop = h * 0.34;
    const contBot = h * 0.54;
    const volcHeight = Math.max(0, (disp - 35) * 0.45);
    const volcX = midX + 95;

    ctx.fillStyle = "#854d0e";
    ctx.strokeStyle = "#ca8a04";
    ctx.beginPath();
    ctx.moveTo(midX, contTop + 12);
    ctx.lineTo(midX + 25, contTop);
    ctx.lineTo(volcX - 30, contTop);
    ctx.lineTo(volcX, contTop - volcHeight);
    ctx.lineTo(volcX + 30, contTop);
    ctx.lineTo(w, contTop);
    ctx.lineTo(w, contBot);
    ctx.lineTo(midX, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Kantong Magma & Pipa Vulkanik
    if (disp > 35) {{
      const slabMeltY = oceanTop + 95 * Math.tan(SUB_ANGLE);
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(volcX - 10, slabMeltY);
      ctx.lineTo(volcX + 10, slabMeltY);
      ctx.lineTo(volcX + 3, contTop - volcHeight + 2);
      ctx.lineTo(volcX - 3, contTop - volcHeight + 2);
      ctx.closePath();
      ctx.fill();
      spawnMagma(volcX, slabMeltY, contTop - volcHeight);
    }}

    if (subLen > 5) {{
      const t = Math.random();
      spawnQuake(midX + t * (endX - midX), oceanTop + t * (endY - oceanTop) + 8);
    }}

    drawArrow(midX - 140, h * 0.22, midX - 65, h * 0.22);
    drawArrow(midX + 140, h * 0.22, midX + 65, h * 0.22);
  }}

  // 3. SUBDUKSI (SAMUDRA - SAMUDRA)
  else if (MODE === "subduction_oo") {{
    ctx.fillStyle = "rgba(2, 132, 199, 0.45)";
    ctx.fillRect(0, seaLevel, w, mantleTop - seaLevel + 10);

    const oceanTop = h * 0.43;
    const thick = 22;
    const subLen = disp * 1.35;

    // Lempeng Menunjam (Kiri)
    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = "#64748b";
    ctx.beginPath();
    ctx.moveTo(0, oceanTop);
    ctx.lineTo(midX, oceanTop);
    const endX = midX + subLen * Math.cos(SUB_ANGLE);
    const endY = oceanTop + subLen * Math.sin(SUB_ANGLE);
    ctx.lineTo(endX, endY);
    ctx.lineTo(endX - thick * Math.sin(SUB_ANGLE), endY + thick * Math.cos(SUB_ANGLE));
    ctx.lineTo(midX, oceanTop + thick);
    ctx.lineTo(0, oceanTop + thick);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Lempeng Overriding (Kanan) + Busur Kepulauan Vulkanik
    const islandH = Math.max(0, (disp - 35) * 0.55);
    const islX = midX + 90;
    ctx.fillStyle = "#334155";
    ctx.beginPath();
    ctx.moveTo(midX, oceanTop + 8);
    ctx.lineTo(midX + 20, oceanTop);
    ctx.lineTo(islX - 25, oceanTop);
    ctx.lineTo(islX, oceanTop - islandH);
    ctx.lineTo(islX + 25, oceanTop);
    ctx.lineTo(w, oceanTop);
    ctx.lineTo(w, oceanTop + thick);
    ctx.lineTo(midX, oceanTop + thick);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (disp > 35) {{
      const slabMeltY = oceanTop + 90 * Math.tan(SUB_ANGLE);
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(islX - 8, slabMeltY);
      ctx.lineTo(islX + 8, slabMeltY);
      ctx.lineTo(islX + 2, oceanTop - islandH + 2);
      ctx.lineTo(islX - 2, oceanTop - islandH + 2);
      ctx.closePath();
      ctx.fill();
      spawnMagma(islX, slabMeltY, oceanTop - islandH);
    }}

    if (subLen > 5) {{
      const t = Math.random();
      spawnQuake(midX + t * (endX - midX), oceanTop + t * (endY - oceanTop) + 8);
    }}

    drawArrow(midX - 140, h * 0.22, midX - 65, h * 0.22);
    drawArrow(midX + 140, h * 0.22, midX + 65, h * 0.22);
  }}

  // 4. KOLISI (BENUA - BENUA)
  else if (MODE === "collision") {{
    const contTop = h * 0.38;
    const contBot = h * 0.54;
    const uplift = disp * 0.45;
    const root = disp * 0.48;

    // Kerak Benua Kiri
    ctx.fillStyle = "#854d0e";
    ctx.strokeStyle = "#ca8a04";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, contTop);
    ctx.lineTo(midX - 55, contTop);
    ctx.quadraticCurveTo(midX - 15, contTop - uplift, midX, contTop - uplift * 0.9);
    ctx.lineTo(midX, contBot + root * 0.9);
    ctx.quadraticCurveTo(midX - 15, contBot + root, midX - 55, contBot);
    ctx.lineTo(0, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Kerak Benua Kanan
    ctx.fillStyle = "#713f12";
    ctx.beginPath();
    ctx.moveTo(w, contTop);
    ctx.lineTo(midX + 55, contTop);
    ctx.quadraticCurveTo(midX + 15, contTop - uplift, midX, contTop - uplift * 0.9);
    ctx.lineTo(midX, contBot + root * 0.9);
    ctx.quadraticCurveTo(midX + 15, contBot + root, midX + 55, contBot);
    ctx.lineTo(w, contBot);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Garis Sutura
    ctx.save();
    ctx.strokeStyle = "#fef08a";
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(midX, contTop - uplift * 0.9);
    ctx.lineTo(midX, contBot + root * 0.9);
    ctx.stroke();
    ctx.restore();

    if (disp > 3) {{
      spawnQuake(midX, contTop + 20);
    }}

    drawArrow(midX - 140, h * 0.20, midX - 65, h * 0.20);
    drawArrow(midX + 140, h * 0.20, midX + 65, h * 0.20);
  }}

  // Render Partikel Magma Naik
  for (let i = magmaParticles.length - 1; i >= 0; i--) {{
    let p = magmaParticles[i];
    if (PLAYING) p.y += p.vy;
    ctx.fillStyle = "#fde047";
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
    ctx.fill();
    if (p.y <= p.yEnd) magmaParticles.splice(i, 1);
  }}

  // Render Gelombang Gempa (Seismic Ripples)
  for (let i = quakes.length - 1; i >= 0; i--) {{
    let q = quakes[i];
    if (PLAYING) {{
      q.r += 0.55;
      q.alpha -= 0.025;
    }}
    ctx.save();
    ctx.strokeStyle = `rgba(239, 68, 68, ${{q.alpha}})`;
    ctx.fillStyle = `rgba(239, 68, 68, ${{q.alpha * 0.6}})`;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(q.x, q.y, q.r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(q.x, q.y, 3, 0, Math.PI * 2);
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

components.html(html_code, height=540)
