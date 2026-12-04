import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi HD Evolusi Struktur & Sesar Tektonik",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi HD Penampang Tektonik Lempeng, Stratigrafi & Kinematika Sesar")
st.markdown(
    "Visualisasi resolusi tinggi (High-DPI) dengan perlapisan kerak-mantel detail serta "
    "**animasi kinematika sesar aktif** (*megathrust, imbricate thrusts, outer-rise normal faults, "
    "rift horst-graben, dan listric fold-thrust belt*)."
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

show_fault_kinematics = st.sidebar.checkbox("Tampilkan Animasi Kinematika Sesar", value=True)
show_labels = st.sidebar.checkbox("Tampilkan Label Struktur & Lapisan", value=True)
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
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #f8fafc;
    overflow: hidden;
  }}
  #hud {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(90deg, #0f172a, #1e293b, #0f172a);
    border-bottom: 1px solid rgba(56, 189, 248, 0.25);
    padding: 10px 22px;
    border-radius: 14px 14px 0 0;
    font-size: 13px;
  }}
  .metric strong {{
    color: #38bdf8;
    font-variant-numeric: tabular-nums;
  }}
  .main-grid {{
    display: grid;
    grid-template-columns: 1fr 325px;
    border-radius: 0 0 14px 14px;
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
    height: 580px;
  }}
  #legend {{
    position: absolute;
    top: 12px;
    left: 14px;
    background: rgba(15, 23, 42, 0.78);
    backdrop-filter: blur(8px);
    border: 1px solid rgba(148, 163, 184, 0.2);
    padding: 8px 14px;
    border-radius: 16px;
    font-size: 11px;
    pointer-events: none;
    display: flex;
    flex-wrap: wrap;
    gap: 5px 13px;
    max-width: 580px;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    gap: 5px;
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }}
  #eventSidebar {{
    background: radial-gradient(circle at top right, #0f172a, #020617);
    padding: 14px 16px;
    height: 580px;
    display: flex;
    flex-direction: column;
    border-left: 1px solid rgba(30, 41, 59, 0.8);
  }}
  #eventSidebar h3 {{
    margin: 0 0 10px 0;
    font-size: 12.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #38bdf8;
    padding-bottom: 6px;
    border-bottom: 1px solid rgba(56, 189, 248, 0.18);
  }}
  #eventList {{
    flex: 1;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding-right: 4px;
  }}
  .ev-card {{
    background: rgba(15, 23, 42, 0.75);
    border-left: 3px solid #38bdf8;
    border-radius: 9px;
    padding: 8px 11px;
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
    line-height: 1.4;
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
      <div class="leg-row"><div class="dot" style="background:#facc15;"></div> Sedimen Berlapis</div>
      <div class="leg-row"><div class="dot" style="background:#f59e0b;"></div> Prisma Akresi</div>
      <div class="leg-row"><div class="dot" style="background:#b45309;"></div> Kerak Benua Atas</div>
      <div class="leg-row"><div class="dot" style="background:#78350f;"></div> Kerak Benua Bawah</div>
      <div class="leg-row"><div class="dot" style="background:#475569;"></div> Basalt / Sheeted Dikes</div>
      <div class="leg-row"><div class="dot" style="background:#334155;"></div> Gabro</div>
      <div class="leg-row"><div class="dot" style="background:#1e293b; border:1px solid #64748b;"></div> Mantel Litosfer</div>
      <div class="leg-row"><div class="dot" style="background:#a855f7;"></div> Metamorfisme</div>
      <div class="leg-row"><div class="dot" style="background:#ef4444;"></div> Sesar & Gempa</div>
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
const SHOW_FAULTS = {"true" if show_fault_kinematics else "false"};
const SHOW_LABELS = {"true" if show_labels else "false"};
const SHOW_CONV = {"true" if show_convection else "false"};
const SHOW_QUAKES = {"true" if show_quakes else "false"};

let W = 800;
let H = 580;

// High-DPI Retina Scaling agar garis, tekstur, dan teks sangat tajam (HD)
function resize() {{
  const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
  W = canvas.clientWidth;
  H = 580;
  canvas.width = Math.floor(W * dpr);
  canvas.height = Math.floor(H * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
}}
window.addEventListener('resize', resize);
resize();

let disp = 0;
let timeMyr = 0;
let convPhase = 0;
let faultPhase = 0;
let wavePhase = 0;
let quakes = [];
let magmaBubbles = [];
let ashParticles = [];
let ventPlumes = [];
let totalQuakes = 0;
let triggeredEvents = new Set();

const GEOLOGIC_STAGES = {{
  subduction_oc: [
    {{ id: "oc1", prog: 0.02, cat: "struct", title: "Flexural Bending & Outer Rise Normal Faults", desc: "Lempeng samudra melengkung sebelum menunjam, mengaktifkan sesar turun ekstensional di outer rise dan membentuk palung." }},
    {{ id: "oc2", prog: 0.10, cat: "struct", title: "Offscraping & Imbricate Thrust Faulting", desc: "Sedimen pelagis terkeruk dari kerak samudra yang menunjam, menumpuk di sepanjang bidang sesar naik (imbricate thrusts) membentuk prisma akresi." }},
    {{ id: "oc3", prog: 0.18, cat: "struct", title: "Megathrust Slip & Forearc Turbidite Strata", desc: "Pergeseran aktif pada bidang kontak antar-lempeng (megathrust) memicu gempa besar; cekungan forearc terisi perlapisan sedimen turbidit." }},
    {{ id: "oc4", prog: 0.26, cat: "meta", title: "Blueschist–Eclogite Facies & Slab Dehydration", desc: "Pada kedalaman >80 km, lapisan basalt-gabro mengalami metamorfisme tekanan tinggi dan melepaskan fluida H₂O ke baji mantel." }},
    {{ id: "oc5", prog: 0.34, cat: "magma", title: "Flux Melting & Lower-Upper Crustal Magma Chamber", desc: "Pencairan parsial mantel menghasilkan magma yang menerobos batas Conrad (kerak bawah-atas) dan membentuk dapur magma." }},
    {{ id: "oc6", prog: 0.48, cat: "magma", title: "Stratovolcano Eruption & Geothermal Alteration", desc: "Magma naik ke permukaan membentuk busur gunung api berlapis dan sistem hidrotermal di sekitarnya." }},
    {{ id: "oc7", prog: 0.65, cat: "struct", title: "Back-arc Normal Faulting & Wadati–Benioff Zone", desc: "Ekstensi kerak belakang busur mengaktifkan sesar turun, sementara hiposentrum gempa dalam terekam sepanjang slab." }}
  ],
  subduction_oo: [
    {{ id: "oo1", prog: 0.03, cat: "struct", title: "Intra-Oceanic Trench & Outer Rise Faults", desc: "Lempeng samudra tua menunjam di bawah lempeng samudra muda dengan sesar turun pada zona pelengkungan outer rise." }},
    {{ id: "oo2", prog: 0.14, cat: "struct", title: "Imbricate Accretionary Wedge & Megathrust", desc: "Sedimen laut dalam terkeruk melalui sesar-sesar naik imbricate di dinding dalam palung." }},
    {{ id: "oo3", prog: 0.25, cat: "meta", title: "Slab Dehydration & Mantle Wedge Melting", desc: "Dehidrasi kerak samudra memicu pencairan parsial astenosfer di atas bidang subduksi." }},
    {{ id: "oo4", prog: 0.36, cat: "magma", title: "Submarine Pillow Basalt & Seamount Growth", desc: "Magma meletus di dasar laut membentuk gunung api bawah laut berlapis lava bantal dan breksi vulkanik." }},
    {{ id: "oo5", prog: 0.55, cat: "magma", title: "Volcanic Island Arc Emergence", desc: "Pertumbuhan gunung api menembus muka air laut membentuk kepulauan busur vulkanik (Island Arc)." }}
  ],
  divergent: [
    {{ id: "dv1", prog: 0.03, cat: "struct", title: "Rift Valley & Conjugate Normal Faults (Horst-Graben)", desc: "Gaya ekstensional menipiskan litosfer dan membentuk sistem sesar turun bertangga (graben) di lembah rekahan tengah." }},
    {{ id: "dv2", prog: 0.14, cat: "magma", title: "Asthenospheric Upwelling & Axial Magma Chamber", desc: "Astenosfer naik mengisi zona penipisan litosfer dan membentuk kantong magma akibat dekompresi." }},
    {{ id: "dv3", prog: 0.26, cat: "magma", title: "Ophiolite Stratigraphy: Gabbro, Sheeted Dikes & Basalt", desc: "Terbentuk perlapisan kerak samudra baru secara simetris: lapisan gabro di bawah, sheeted dikes di tengah, dan pillow basalt di atas." }},
    {{ id: "dv4", prog: 0.42, cat: "meta", title: "Hydrothermal Vents (Black Smokers)", desc: "Sirkulasi air laut melalui rekahan sesar turun memicu alterasi hidrotermal dan menyemburkan mineral sulfida." }},
    {{ id: "dv5", prog: 0.62, cat: "struct", title: "Thermal Subsidence & Pelagic Stratification", desc: "Kerak samudra mendingin dan tenggelam menjauhi punggungan sambil tertimbun perlapisan sedimen pelagis." }}
  ],
  collision: [
    {{ id: "cl1", prog: 0.03, cat: "struct", title: "Oceanic Closure & Continental Margin Collision", desc: "Cekungan samudra purba menutup dan dua kerak benua berlapis mulai bertumbukan." }},
    {{ id: "cl2", prog: 0.15, cat: "meta", title: "Suture Zone & Ophiolite Obduction Thrust", desc: "Kepingan kerak samudra terjepit dan terangkat ke atas benua sepanjang sesar sungkup zona sutura." }},
    {{ id: "cl3", prog: 0.28, cat: "struct", title: "Listric Fold-Thrust Belt & Duplex Structures", desc: "Pemendekan kerak melipat lapisan sedimen dan mengaktifkan rangkaian sesar naik listric yang berakar di bidang décollement." }},
    {{ id: "cl4", prog: 0.45, cat: "meta", title: "Barrovian Regional Metamorphism & Lower Crustal Root", desc: "Penebalan kerak bawah memicu metamorfisme regional suhu-tekanan tinggi serta pembentukan akar pegunungan." }},
    {{ id: "cl5", prog: 0.62, cat: "struct", title: "Foreland Basin Flexure & Molasse Strata", desc: "Beban pegunungan melengkungkan kerak di depannya membentuk cekungan foreland yang terisi perlapisan sedimen molase." }}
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

function organicWave(x, amp = 2.2, freq = 0.025) {{
  return Math.sin(x * freq) * amp + Math.cos(x * freq * 2.3 + 1.1) * (amp * 0.42);
}}

// Pola tekstur HD dengan detail kristal, foliasi, dan perlapisan
function createStratifiedPattern(baseHex, accentHex, style="grain") {{
  const pCanvas = document.createElement('canvas');
  pCanvas.width = 96;
  pCanvas.height = 96;
  const pCtx = pCanvas.getContext('2d');
  pCtx.fillStyle = baseHex;
  pCtx.fillRect(0, 0, 96, 96);

  if (style === "granite") {{
    pCtx.fillStyle = accentHex;
    for (let i = 0; i < 85; i++) {{
      const rx = (i * 29) % 96;
      const ry = (i * 43) % 96;
      pCtx.beginPath();
      pCtx.ellipse(rx, ry, (i % 2) + 0.9, (i % 2) + 0.5, i * 0.5, 0, Math.PI * 2);
      pCtx.fill();
    }}
  }} else if (style === "gneiss") {{
    // Tekstur foliasi kerak benua bawah
    pCtx.strokeStyle = accentHex;
    pCtx.lineWidth = 1.2;
    for (let y = 6; y < 96; y += 10) {{
      pCtx.beginPath();
      for (let x = 0; x <= 96; x += 8) {{
        const wy = y + Math.sin(x * 0.13 + y) * 2.2;
        if (x === 0) pCtx.moveTo(x, wy);
        else pCtx.lineTo(x, wy);
      }}
      pCtx.stroke();
    }}
  }} else if (style === "basalt") {{
    pCtx.fillStyle = accentHex;
    for (let i = 0; i < 70; i++) {{
      const rx = (i * 19) % 96;
      const ry = (i * 37) % 96;
      pCtx.fillRect(rx, ry, 2, 1.2);
    }}
  }} else if (style === "gabbro") {{
    pCtx.strokeStyle = accentHex;
    pCtx.lineWidth = 1;
    for (let i = 0; i < 40; i++) {{
      const rx = (i * 23) % 96;
      const ry = (i * 41) % 96;
      pCtx.beginPath();
      pCtx.moveTo(rx - 2, ry - 2);
      pCtx.lineTo(rx + 2, ry + 2);
      pCtx.stroke();
    }}
  }} else if (style === "sediment") {{
    // Perlapisan sedimen halus
    pCtx.strokeStyle = accentHex;
    pCtx.lineWidth = 1;
    for (let y = 3; y < 96; y += 5) {{
      pCtx.beginPath();
      pCtx.moveTo(0, y);
      pCtx.lineTo(96, y);
      pCtx.stroke();
    }}
  }}
  return ctx.createPattern(pCanvas, 'repeat');
}}

const patUpperCont = createStratifiedPattern('#92400e', 'rgba(254, 243, 199, 0.16)', 'granite');
const patLowerCont = createStratifiedPattern('#5c280a', 'rgba(253, 186, 116, 0.16)', 'gneiss');
const patBasalt    = createStratifiedPattern('#334155', 'rgba(15, 23, 42, 0.42)', 'basalt');
const patGabbro    = createStratifiedPattern('#1e293b', 'rgba(148, 163, 184, 0.16)', 'gabbro');
const patSediment  = createStratifiedPattern('#eab308', 'rgba(113, 63, 18, 0.35)', 'sediment');
const patPrism     = createStratifiedPattern('#d97706', 'rgba(69, 26, 3, 0.3)', 'gneiss');

// Menggambar bidang sesar dengan animasi panah slip kinematik bergerak
function drawAnimatedFault(points, slipDir = 1, color = "#ef4444", width = 1.6) {{
  if (points.length < 2) return;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.beginPath();
  traceSmoothCurve(points);
  ctx.stroke();

  if (SHOW_FAULTS) {{
    // Hitung titik tengah bidang sesar & sudut kemiringannya untuk animasi panah gerak relatif
    const midIdx = Math.floor(points.length * 0.5);
    const p1 = points[Math.max(0, midIdx - 1)];
    const p2 = points[Math.min(points.length - 1, midIdx + 1)];
    const ang = Math.atan2(p2.y - p1.y, p2.x - p1.x);
    const nx = -Math.sin(ang);
    const ny = Math.cos(ang);

    // Offset berosilasi sepanjang bidang sesar (efek animasi slip)
    const slide = Math.sin(faultPhase) * 4.5 * slipDir;
    const cx = p1.x + Math.cos(ang) * slide;
    const cy = p1.y + Math.sin(ang) * slide;

    // Panah Hanging Wall (atas sesar)
    drawMiniSlipArrow(cx + nx * 5, cy + ny * 5, ang + (slipDir > 0 ? 0 : Math.PI), color);
    // Panah Footwall (bawah sesar, berlawanan arah)
    drawMiniSlipArrow(cx - nx * 5, cy - ny * 5, ang + (slipDir > 0 ? Math.PI : 0), "rgba(248, 250, 252, 0.85)");
  }}
  ctx.restore();
}}

function drawMiniSlipArrow(x, y, angle, color) {{
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(-7, 0);
  ctx.lineTo(7, 0);
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(8, 0);
  ctx.lineTo(3, -3);
  ctx.lineTo(3, 3);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}}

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
  gradWater.addColorStop(0, "rgba(14, 165, 233, 0.44)");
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

  ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
  ctx.strokeStyle = "rgba(56, 189, 248, 0.38)";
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
  const cy = h * 0.82;
  const ry = h * 0.12;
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

function getSubductingSlabTopY(x, trenchX, oceanTop, subAngle) {{
  const bendStart = trenchX - 105;
  const bulgeCenter = trenchX - 125;
  const outerBulge = -4.5 * Math.exp(-Math.pow((x - bulgeCenter) / 30, 2));
  const undul = organicWave(x, 1.4, 0.03);

  if (x <= bendStart) {{
    return oceanTop + outerBulge + undul;
  }} else if (x <= trenchX) {{
    const t = (x - bendStart) / 105;
    const flexDip = 14 * (t * t * (3 - 2 * t));
    return oceanTop + outerBulge + flexDip + undul * (1 - t);
  }} else {{
    const dx = x - trenchX;
    const curveDrop = 0.00065 * dx * dx;
    return (oceanTop + 14) + dx * Math.tan(subAngle) + curveDrop;
  }}
}}

function render() {{
  const w = W;
  const h = H;
  const maxDisp = w * 0.26;

  if (PLAYING) {{
    if (disp < maxDisp) {{
      disp += SPEED * 0.11;
      timeMyr += SPEED * 0.0035;
    }}
    convPhase += SPEED * 0.25;
    faultPhase += SPEED * 0.025;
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

  // Astenosfer dengan gradasi suhu berlapis
  const astTop = h * 0.58;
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
  const seaLevel = h * 0.34;

  // =========================================================================
  // 1. SUBDUKSI (SAMUDRA - BENUA)
  // =========================================================================
  if (MODE === "subduction_oc") {{
    const trenchX = midX - 25;
    const oceanTop = h * 0.42;
    const basaltThick = 8;
    const gabbroThick = 11;
    const crustThick = basaltThick + gabbroThick;
    const lithoThick = 24;
    const subLen = disp * 1.48;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(0, midX + 55, seaLevel, astTop + 10);

    const topPts = [];
    const basaltBotPts = [];
    const crustBotPts = [];
    const lithoBotPts = [];

    for (let x = 0; x <= endX; x += 6) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE);
      const yNext = getSubductingSlabTopY(x + 4, trenchX, oceanTop, SUB_ANGLE);
      const localAng = Math.atan2(yNext - y, 4);
      const pX = -Math.sin(localAng);
      const pY = Math.cos(localAng);

      const distFromTip = Math.max(0, endX - x);
      const tipTaper = x > trenchX ? Math.min(1.0, distFromTip / 35) : 1.0;
      const bT = basaltThick * (0.4 + 0.6 * tipTaper);
      const gT = gabbroThick * (0.35 + 0.65 * tipTaper);
      const lT = lithoThick * tipTaper;

      topPts.push({{ x, y }});
      basaltBotPts.push({{ x: x + pX * bT, y: y + pY * bT }});
      crustBotPts.push({{ x: x + pX * (bT + gT), y: y + pY * (bT + gT) }});
      lithoBotPts.push({{ x: x + pX * (bT + gT + lT), y: y + pY * (bT + gT + lT) }});
    }}

    if (topPts.length > 2) {{
      // Lapisan 4: Litosfer Mantel Samudra
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      traceSmoothCurve(crustBotPts);
      for (let i = lithoBotPts.length - 1; i >= 0; i--) ctx.lineTo(lithoBotPts[i].x, lithoBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      // Lapisan 3: Kerak Samudra Bawah (Gabro)
      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(basaltBotPts);
      for (let i = crustBotPts.length - 1; i >= 0; i--) ctx.lineTo(crustBotPts[i].x, crustBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      // Lapisan 2: Kerak Samudra Atas (Pillow Basalt & Sheeted Dikes)
      ctx.fillStyle = patBasalt;
      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      traceSmoothCurve(topPts);
      for (let i = basaltBotPts.length - 1; i >= 0; i--) ctx.lineTo(basaltBotPts[i].x, basaltBotPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Zona Metamorfisme Tekanan Tinggi (Blueschist - Eclogite)
      if (progress > 0.24) {{
        const metaPtsTop = topPts.filter(p => p.x > trenchX + 25);
        const metaPtsBot = crustBotPts.filter(p => p.x > trenchX + 25 - crustThick);
        if (metaPtsTop.length > 2) {{
          ctx.fillStyle = "rgba(147, 51, 234, 0.75)";
          ctx.beginPath();
          traceSmoothCurve(metaPtsTop);
          for (let i = metaPtsBot.length - 1; i >= 0; i--) ctx.lineTo(metaPtsBot[i].x, metaPtsBot[i].y);
          ctx.closePath();
          ctx.fill();
        }}
      }}

      // Lapisan 1: Sedimen Pelagis Berlapis di atas Kerak Samudra
      const sedTopPts = [];
      const sedBotPts = topPts.filter(p => p.x <= trenchX + 4);
      sedBotPts.forEach(p => sedTopPts.push({{ x: p.x, y: p.y - 5.5 }}));
      if (sedBotPts.length > 2) {{
        ctx.fillStyle = patSediment;
        ctx.beginPath();
        traceSmoothCurve(sedTopPts);
        for (let i = sedBotPts.length - 1; i >= 0; i--) ctx.lineTo(sedBotPts[i].x, sedBotPts[i].y);
        ctx.closePath();
        ctx.fill();
      }}

      // Animasi Sesar Turun di Outer Rise (Normal Faults)
      for (let fx = trenchX - 115; fx <= trenchX - 65; fx += 24) {{
        const fy = getSubductingSlabTopY(fx, trenchX, oceanTop, SUB_ANGLE);
        drawAnimatedFault(
          [{{ x: fx - 2, y: fy - 5 }}, {{ x: fx + 4, y: fy + 9 }}, {{ x: fx + 9, y: fy + 20 }}],
          1,
          "#38bdf8",
          1.3
        );
      }}

      // Animasi Bidang Sesar Megathrust (Kontak Subduksi Utama)
      const megaPts = topPts.filter(p => p.x >= trenchX && p.x <= trenchX + 85);
      if (megaPts.length > 2) {{
        drawAnimatedFault(megaPts, 1, "#ef4444", 2.2);
      }}
    }}

    // --- Lempeng Benua Berlapis (Upper Crust Granitik, Lower Crust Granulitik, Mantel Litosfer) ---
    const contTop = h * 0.33;
    const contBot = h * 0.58;
    const volcX = midX + 125;
    const volcHeight = Math.max(0, (progress - 0.22) * 64);
    const forearcX = midX + 35;

    const contSurface = [];
    const conradPts = []; // Batas Kerak Atas - Kerak Bawah (Conrad Discontinuity)
    const contMoho = [];  // Batas Kerak - Mantel (Moho Discontinuity)
    const contLab = [];   // Batas Litosfer - Astenosfer (LAB)

    for (let x = trenchX + 14; x <= w; x += 6) {{
      const forearcDip = 15 * Math.exp(-Math.pow((x - forearcX) / 28, 2));
      const volcPeak = volcHeight * Math.exp(-Math.pow((x - volcX) / 24, 2));
      const backarcDip = 9 * Math.exp(-Math.pow((x - (volcX + 95)) / 36, 2));
      const trenchWall = 26 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 14);
      const undul = organicWave(x, 2.0, 0.025);

      const surfY = contTop + trenchWall + forearcDip - volcPeak + backarcDip + undul;
      contSurface.push({{ x, y: surfY }});

      const mohoRoot = (volcHeight * 0.38) * Math.exp(-Math.pow((x - volcX) / 36, 2));
      const tapLeft = 1 - Math.exp(-Math.max(0, x - (trenchX + 14)) / 22);
      const mohoY = contBot - 16 * (1 - tapLeft) + mohoRoot + organicWave(x, 2.8, 0.022);
      const conradY = (surfY + mohoY) * 0.52 + organicWave(x, 2.2, 0.028);

      conradPts.push({{ x, y: conradY }});
      contMoho.push({{ x, y: mohoY }});
      contLab.push({{ x, y: mohoY + 22 * tapLeft + organicWave(x, 2.5, 0.02) }});
    }}

    // Lapisan 4 Benua: Mantel Litosfer
    ctx.fillStyle = "#0f172a";
    ctx.beginPath();
    traceSmoothCurve(contMoho);
    for (let i = contLab.length - 1; i >= 0; i--) ctx.lineTo(contLab[i].x, contLab[i].y);
    ctx.closePath();
    ctx.fill();

    // Lapisan 3 Benua: Kerak Bawah (Lower Crust / Granulite-Gneiss)
    ctx.fillStyle = patLowerCont;
    ctx.beginPath();
    traceSmoothCurve(conradPts);
    for (let i = contMoho.length - 1; i >= 0; i--) ctx.lineTo(contMoho[i].x, contMoho[i].y);
    ctx.closePath();
    ctx.fill();

    // Lapisan 2 Benua: Kerak Atas (Upper Crust / Granitic)
    ctx.fillStyle = patUpperCont;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    traceSmoothCurve(contSurface);
    for (let i = conradPts.length - 1; i >= 0; i--) ctx.lineTo(conradPts[i].x, conradPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Lapisan 1 Benua: Perlapisan Sedimen Forearc & Back-arc Basin
    if (progress > 0.12) {{
      ctx.fillStyle = patSediment;
      // Forearc Strata (3 lapisan progresif)
      for (let layer = 0; layer < 3; layer++) {{
        const lFrac = (layer + 1) / 3;
        if (progress >= lFrac * 0.15) {{
          ctx.beginPath();
          ctx.moveTo(forearcX - 24 + layer * 3, contTop + 11 - layer * 2);
          ctx.quadraticCurveTo(forearcX, contTop + 26 - layer * 3, forearcX + 26 - layer * 3, contTop + 11 - layer * 2);
          ctx.quadraticCurveTo(forearcX, contTop + 12 - layer * 3, forearcX - 24 + layer * 3, contTop + 11 - layer * 2);
          ctx.fill();
        }}
      }}

      // Back-arc Basin Strata + Sesar Turun Ekstensional Back-arc
      const baX = volcX + 95;
      ctx.beginPath();
      ctx.moveTo(baX - 30, contTop + 3);
      ctx.quadraticCurveTo(baX, contTop + 15, baX + 30, contTop + 3);
      ctx.quadraticCurveTo(baX, contTop + 4 - progress * 3, baX - 30, contTop + 3);
      ctx.fill();

      drawAnimatedFault([{{ x: baX - 22, y: contTop }}, {{ x: baX - 14, y: contTop + 16 }}], 1, "#38bdf8", 1.3);
      drawAnimatedFault([{{ x: baX + 22, y: contTop }}, {{ x: baX + 14, y: contTop + 16 }}], -1, "#38bdf8", 1.3);
    }}

    // --- ACCRETIONARY PRISM & ANIMASI IMBRICATE THRUST FAULTS ---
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

      // Animasi Sesar Naik Imbricate (Imbricate Thrust Faults)
      const numSlices = Math.floor(2 + progress * 4);
      for (let i = 1; i <= numSlices; i++) {{
        const frac = i / (numSlices + 1);
        const sx = trenchX + frac * (prismW * 0.72);
        const sy = trenchY + 3;
        const tx = sx + 9 * frac;
        const ty = trenchY - prismH * 0.78 * Math.sin(frac * Math.PI * 0.85);
        drawAnimatedFault(
          [{{ x: sx, y: sy }}, {{ x: sx + 5, y: (sy + ty) / 2 }}, {{ x: tx, y: ty }}],
          -1,
          "#ef4444",
          1.4
        );
      }}

      drawLabel("Outer Rise Normal Faults", trenchX - 95, oceanTop - 4, trenchX - 115, h * 0.24, "right");
      drawLabel("Megathrust & Trench", trenchX + 10, trenchY + 6, trenchX - 30, h * 0.18, "right");
      drawLabel("Accretionary Prism (Imbricate Thrusts)", prismApexX, prismApexY, prismApexX + 5, h * 0.11, "center");
      drawLabel("Forearc Stratified Basin", forearcX, contTop + 10, forearcX + 15, h * 0.19, "center");
    }}

    // --- DEHYDRATION MELTING, MAGMA CHAMBER & VOLCANIC ARC ---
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
      drawLabel("Magma Chamber (Conrad)", volcX, chamberY, volcX + 75, chamberY + 10, "left");
      drawLabel("Stratovolcano & Geothermal", volcX, contTop - volcHeight, volcX + 55, h * 0.11, "left");
      drawLabel("Back-arc Graben", volcX + 95, contTop + 6, volcX + 125, h * 0.21, "left");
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
    const basaltThick = 8;
    const gabbroThick = 11;
    const crustThick = basaltThick + gabbroThick;
    const subLen = disp * 1.48;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(0, w, seaLevel, astTop + 10);

    const topPts = [], midPts = [], botPts = [];
    for (let x = 0; x <= endX; x += 6) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE);
      const yNext = getSubductingSlabTopY(x + 4, trenchX, oceanTop, SUB_ANGLE);
      const localAng = Math.atan2(yNext - y, 4);
      const pX = -Math.sin(localAng);
      const pY = Math.cos(localAng);
      const distFromTip = Math.max(0, endX - x);
      const tipTaper = x > trenchX ? Math.min(1.0, distFromTip / 35) : 1.0;

      topPts.push({{ x, y }});
      midPts.push({{ x: x + pX * basaltThick * tipTaper, y: y + pY * basaltThick * tipTaper }});
      botPts.push({{ x: x + pX * crustThick * (0.35 + 0.65 * tipTaper), y: y + pY * crustThick * (0.35 + 0.65 * tipTaper) }});
    }}

    if (topPts.length > 2) {{
      // Lapisan Gabro
      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(midPts);
      for (let i = botPts.length - 1; i >= 0; i--) ctx.lineTo(botPts[i].x, botPts[i].y);
      ctx.closePath();
      ctx.fill();

      // Lapisan Basalt
      ctx.fillStyle = patBasalt;
      ctx.strokeStyle = "#64748b";
      ctx.beginPath();
      traceSmoothCurve(topPts);
      for (let i = midPts.length - 1; i >= 0; i--) ctx.lineTo(midPts[i].x, midPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      if (progress > 0.24) {{
        const metaPtsTop = topPts.filter(p => p.x > trenchX + 25);
        const metaPtsBot = botPts.filter(p => p.x > trenchX + 25 - crustThick);
        if (metaPtsTop.length > 2) {{
          ctx.fillStyle = "rgba(147, 51, 234, 0.75)";
          ctx.beginPath();
          traceSmoothCurve(metaPtsTop);
          for (let i = metaPtsBot.length - 1; i >= 0; i--) ctx.lineTo(metaPtsBot[i].x, metaPtsBot[i].y);
          ctx.closePath();
          ctx.fill();
        }}
      }}

      // Sedimen Pelagis Berlapis
      const sedBot = topPts.filter(p => p.x <= trenchX + 4);
      const sedTop = sedBot.map(p => ({{ x: p.x, y: p.y - 5 }}));
      if (sedBot.length > 2) {{
        ctx.fillStyle = patSediment;
        ctx.beginPath();
        traceSmoothCurve(sedTop);
        for (let i = sedBot.length - 1; i >= 0; i--) ctx.lineTo(sedBot[i].x, sedBot[i].y);
        ctx.closePath();
        ctx.fill();
      }}

      // Animasi Megathrust
      const megaPts = topPts.filter(p => p.x >= trenchX && p.x <= trenchX + 80);
      if (megaPts.length > 2) drawAnimatedFault(megaPts, 1, "#ef4444", 2.1);
    }}

    // Overriding Oceanic Plate Berlapis
    const islX = midX + 108;
    const islH = Math.max(0, (progress - 0.18) * 68);
    const overTopPts = [], overMidPts = [], overBotPts = [];
    for (let x = trenchX + 14; x <= w; x += 6) {{
      const islPeak = islH * Math.exp(-Math.pow((x - islX) / 22, 2));
      const trenchLip = 12 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 14);
      const undul = organicWave(x, 2.0, 0.025);
      const topY = oceanTop + trenchLip - islPeak + undul;
      overTopPts.push({{ x, y: topY }});
      overMidPts.push({{ x, y: oceanTop + basaltThick + undul }});
      overBotPts.push({{ x, y: oceanTop + crustThick + 4 * Math.exp(-Math.max(0, x - (trenchX + 14)) / 20) + organicWave(x, 2.5, 0.02) }});
    }}

    ctx.fillStyle = patGabbro;
    ctx.beginPath();
    traceSmoothCurve(overMidPts);
    for (let i = overBotPts.length - 1; i >= 0; i--) ctx.lineTo(overBotPts[i].x, overBotPts[i].y);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = patBasalt;
    ctx.strokeStyle = "#64748b";
    ctx.beginPath();
    traceSmoothCurve(overTopPts);
    for (let i = overMidPts.length - 1; i >= 0; i--) ctx.lineTo(overMidPts[i].x, overMidPts[i].y);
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

      // Imbricate Thrust Faults
      for (let i = 1; i <= 3; i++) {{
        const frac = i / 4;
        const sx = trenchX + frac * (prismW * 0.7);
        drawAnimatedFault([{{ x: sx, y: trenchY + 2 }}, {{ x: sx + 7, y: trenchY - prismH * 0.65 * frac }}], -1, "#ef4444", 1.3);
      }}

      drawLabel("Oceanic Trench & Megathrust", trenchX, trenchY, trenchX - 55, h * 0.22, "right");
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
  // 3. DIVERGEN (SEAFLOOR SPREADING, OFIOLIT BERLAPIS & RIFT NORMAL FAULTS)
  // =========================================================================
  else if (MODE === "divergent") {{
    drawOceanWater(0, w, seaLevel, astTop + 10);

    const halfGap = disp * 0.72;
    const leftEdge = midX - halfGap;
    const rightEdge = midX + halfGap;
    const crustTop = h * 0.44;
    const basaltBot = h * 0.50;
    const crustBot = h * 0.58;

    // Kerak Samudra Lama Berlapis (Pillow Basalt atas + Gabbro bawah)
    [ [0, leftEdge], [rightEdge, w] ].forEach(([x0, x1]) => {{
      if (x1 - x0 <= 2) return;
      const tPts = [], mPts = [], bPts = [];
      for (let x = x0; x <= x1; x += 6) {{
        tPts.push({{ x, y: crustTop + organicWave(x, 2.0, 0.025) }});
        mPts.push({{ x, y: basaltBot + organicWave(x, 2.2, 0.025) }});
        bPts.push({{ x, y: crustBot + organicWave(x, 3.0, 0.02) }});
      }}
      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(mPts);
      for (let i = bPts.length - 1; i >= 0; i--) ctx.lineTo(bPts[i].x, bPts[i].y);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = patBasalt;
      ctx.strokeStyle = "#475569";
      ctx.beginPath();
      traceSmoothCurve(tPts);
      for (let i = mPts.length - 1; i >= 0; i--) ctx.lineTo(mPts[i].x, mPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }});

    // Sedimen Pelagis Berlapis menebal menjauhi punggungan
    if (halfGap > 5) {{
      ctx.fillStyle = patSediment;
      ctx.beginPath();
      ctx.moveTo(0, crustTop - 10);
      ctx.quadraticCurveTo(leftEdge * 0.5, crustTop - 2, leftEdge, crustTop);
      ctx.lineTo(0, crustTop + 1);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(w, crustTop - 10);
      ctx.quadraticCurveTo(rightEdge + (w - rightEdge) * 0.5, crustTop - 2, rightEdge, crustTop);
      ctx.lineTo(w, crustTop + 1);
      ctx.closePath();
      ctx.fill();
    }}

    if (halfGap > 2) {{
      const ridgeH = Math.min(22, halfGap * 0.20);
      const ridgePts = [], dikeBotPts = [], ridgeBotPts = [];
      for (let x = leftEdge; x <= rightEdge; x += 4) {{
        const norm = (x - midX) / halfGap;
        const flank = ridgeH * Math.exp(-norm * norm * 3.2);
        const riftNotch = (ridgeH * 0.32) * Math.exp(-norm * norm * 35);
        const topY = crustTop - flank + riftNotch + organicWave(x, 1.2, 0.05);
        const domeUp = 16 * Math.exp(-norm * norm * 4.5);
        const botY = crustBot - domeUp + organicWave(x, 2.0, 0.03);

        ridgePts.push({{ x, y: topY }});
        dikeBotPts.push({{ x, y: (topY + botY) * 0.52 }});
        ridgeBotPts.push({{ x, y: botY }});
      }}

      // Lapisan Bawah Baru: Gabro
      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(dikeBotPts);
      for (let i = ridgeBotPts.length - 1; i >= 0; i--) ctx.lineTo(ridgeBotPts[i].x, ridgeBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      // Lapisan Tengah Baru: Sheeted Dike Complex
      ctx.fillStyle = patBasalt;
      ctx.beginPath();
      traceSmoothCurve(ridgePts);
      for (let i = dikeBotPts.length - 1; i >= 0; i--) ctx.lineTo(dikeBotPts[i].x, dikeBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = "rgba(148, 163, 184, 0.42)";
      ctx.lineWidth = 1.1;
      for (let i = 0; i < ridgePts.length; i += 2) {{
        ctx.beginPath();
        ctx.moveTo(ridgePts[i].x, ridgePts[i].y + 4);
        ctx.lineTo(ridgePts[i].x, dikeBotPts[i].y);
        ctx.stroke();
      }}

      // Axial Magma Chamber
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(midX - 32, crustBot + 10);
      ctx.bezierCurveTo(midX - 24, crustBot - 18, midX - 6, crustTop - ridgeH + 10, midX, crustTop - ridgeH + 8);
      ctx.bezierCurveTo(midX + 6, crustTop - ridgeH + 10, midX + 24, crustBot - 18, midX + 32, crustBot + 10);
      ctx.closePath();
      ctx.fill();

      // Animasi Conjugate Normal Faults (Horst-Graben di tepi Rift Valley)
      if (halfGap > 18) {{
        const fOff = Math.min(28, halfGap * 0.35);
        drawAnimatedFault(
          [{{ x: midX - fOff, y: crustTop - ridgeH * 0.4 }}, {{ x: midX - fOff + 8, y: crustTop + 14 }}],
          1,
          "#ef4444",
          1.5
        );
        drawAnimatedFault(
          [{{ x: midX + fOff, y: crustTop - ridgeH * 0.4 }}, {{ x: midX + fOff - 8, y: crustTop + 14 }}],
          -1,
          "#ef4444",
          1.5
        );
      }}

      if (progress > 0.35) {{
        spawnVentPlume(midX - 10, crustTop - ridgeH + 4);
        spawnVentPlume(midX + 10, crustTop - ridgeH + 4);
        drawLabel("Black Smokers (Hydrothermal)", midX + 10, crustTop - ridgeH + 2, midX + 85, h * 0.21, "left");
      }}

      spawnQuake(midX, crustTop - ridgeH + 10);
      drawLabel("Rift Normal Faults (Graben)", midX - 18, crustTop - ridgeH + 6, midX - 20, h * 0.13, "center");
      drawLabel("Sheeted Dikes & Gabbro", midX - halfGap * 0.45, crustTop + 18, midX - halfGap * 0.6 - 45, h * 0.24, "right");
      drawLabel("Axial Magma Chamber", midX, crustBot - 4, midX + 85, crustBot + 15, "left");
    }}

    drawArrow(midX - 60, h * 0.27, midX - 135, h * 0.27);
    drawArrow(midX + 60, h * 0.27, midX + 135, h * 0.27);
  }}

  // =========================================================================
  // 4. KOLISI (BENUA - BENUA, STRATIGRAFI TERLIPAT & LISTRIC THRUST FAULTS)
  // =========================================================================
  else if (MODE === "collision") {{
    const contTop = h * 0.39;
    const contBot = h * 0.58;
    const uplift = progress * 72;
    const root = progress * 68;

    const leftSedPts = [], leftTopPts = [], leftMidPts = [], leftBotPts = [];
    for (let x = 0; x <= midX; x += 6) {{
      const dMid = midX - x;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const foldWave = (progress * 4.5) * Math.sin(dMid * 0.16) * Math.exp(-dMid / 95);
      const mtn = uplift * Math.exp(-Math.pow(dMid / 48, 2)) + foldWave;
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      const topY = contTop + foreland - mtn + organicWave(x, 2.0, 0.025);
      const botY = contBot + cRoot + organicWave(x, 3.0, 0.02);

      leftSedPts.push({{ x, y: topY - 4.5 }});
      leftTopPts.push({{ x, y: topY }});
      leftMidPts.push({{ x, y: (topY + botY) * 0.52 }});
      leftBotPts.push({{ x, y: botY }});
    }}

    const rightSedPts = [], rightTopPts = [], rightMidPts = [], rightBotPts = [];
    for (let x = midX; x <= w; x += 6) {{
      const dMid = x - midX;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const foldWave = (progress * 4.5) * Math.sin(dMid * 0.16) * Math.exp(-dMid / 95);
      const mtn = uplift * Math.exp(-Math.pow(dMid / 48, 2)) + foldWave;
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      const topY = contTop + foreland - mtn + organicWave(x, 2.0, 0.025);
      const botY = contBot + cRoot + organicWave(x, 3.0, 0.02);

      rightSedPts.push({{ x, y: topY - 4.5 }});
      rightTopPts.push({{ x, y: topY }});
      rightMidPts.push({{ x, y: (topY + botY) * 0.52 }});
      rightBotPts.push({{ x, y: botY }});
    }}

    // Lapisan Kerak Benua Kiri (Lower Crust + Upper Crust + Sedimen Terlipat)
    ctx.fillStyle = patLowerCont;
    ctx.beginPath();
    traceSmoothCurve(leftMidPts);
    for (let i = leftBotPts.length - 1; i >= 0; i--) ctx.lineTo(leftBotPts[i].x, leftBotPts[i].y);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = patUpperCont;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    traceSmoothCurve(leftTopPts);
    for (let i = leftMidPts.length - 1; i >= 0; i--) ctx.lineTo(leftMidPts[i].x, leftMidPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = patSediment;
    ctx.beginPath();
    traceSmoothCurve(leftSedPts);
    for (let i = leftTopPts.length - 1; i >= 0; i--) ctx.lineTo(leftTopPts[i].x, leftTopPts[i].y);
    ctx.closePath();
    ctx.fill();

    // Lapisan Kerak Benua Kanan
    ctx.fillStyle = patLowerCont;
    ctx.beginPath();
    traceSmoothCurve(rightMidPts);
    for (let i = rightBotPts.length - 1; i >= 0; i--) ctx.lineTo(rightBotPts[i].x, rightBotPts[i].y);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = "#92400e";
    ctx.beginPath();
    traceSmoothCurve(rightTopPts);
    for (let i = rightMidPts.length - 1; i >= 0; i--) ctx.lineTo(rightMidPts[i].x, rightMidPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = patSediment;
    ctx.beginPath();
    traceSmoothCurve(rightSedPts);
    for (let i = rightTopPts.length - 1; i >= 0; i--) ctx.lineTo(rightTopPts[i].x, rightTopPts[i].y);
    ctx.closePath();
    ctx.fill();

    if (progress > 0.08) {{
      if (progress > 0.40) {{
        const gradMeta = ctx.createRadialGradient(midX, contBot + 10, 4, midX, contBot + 10, 44);
        gradMeta.addColorStop(0, "rgba(168, 85, 247, 0.88)");
        gradMeta.addColorStop(1, "rgba(126, 34, 206, 0)");
        ctx.fillStyle = gradMeta;
        ctx.beginPath();
        ctx.arc(midX, contBot + 10, 44, 0, Math.PI * 2);
        ctx.fill();
        drawLabel("Regional Metamorphism (HP/HT)", midX - 18, contBot + 12, midX - 85, contBot + 42, "right");
      }}

      // Endapan Molase di Foreland Basin
      ctx.fillStyle = "#fde047";
      ctx.beginPath();
      ctx.ellipse(midX - 105, contTop + 2, 24, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(midX + 105, contTop + 2, 24, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();

      // Animasi Listric Thrust Faults di kedua sayap pegunungan lipatan
      [-1, 1].forEach(side => {{
        for (let i = 1; i <= 3; i++) {{
          const bx = midX + side * (i * 25);
          const by = contTop - uplift * Math.exp(-Math.pow((i * 25) / 48, 2));
          const midFaultX = bx - side * 8;
          const midFaultY = (by + contBot) * 0.5;
          const endFaultX = bx - side * 22;
          const endFaultY = contBot + root * 0.45;
          drawAnimatedFault(
            [{{ x: bx, y: by }}, {{ x: midFaultX, y: midFaultY }}, {{ x: endFaultX, y: endFaultY }}],
            side,
            "#ef4444",
            1.6
          );
        }}
      }});

      // Suture Zone & Ophiolite Obduction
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
      drawLabel("Listric Fold-Thrust Belt", midX - 30, contTop - uplift * 0.65, midX - 95, h * 0.13, "right");
      drawLabel("Suture & Ophiolite Obduction", midX, contTop - uplift, midX + 70, h * 0.13, "left");
      drawLabel("Foreland Molasse Strata", midX + 105, contTop + 2, midX + 135, h * 0.25, "left");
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

  // Soft edge vignette kiri-kanan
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

components.html(html_code, height=635)
