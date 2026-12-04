import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Simulasi HD Tektonik, Kinematika Sesar & Interactive Zoom",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi HD Tektonik Lempeng, Kinematika Sesar & Interactive Zoom")
st.markdown(
    "Anotasi panah sesar telah dikoreksi sesuai kaidah **Hanging Wall (HW) vs Footwall (FW)**: "
    "panah **Merah** menunjukkan pergerakan naik (*thrust/reverse up-dip*), sedangkan panah **Biru** menunjukkan pergerakan turun (*normal down-dip*)."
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

show_fault_kinematics = st.sidebar.checkbox("Tampilkan Animasi Panah Slip Sesar", value=True)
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
  * {{ box-sizing: border-box; user-select: none; }}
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
    cursor: grab;
  }}
  .canvas-wrap:active {{
    cursor: grabbing;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 590px;
  }}
  #legend {{
    position: absolute;
    top: 12px;
    left: 14px;
    background: rgba(15, 23, 42, 0.82);
    backdrop-filter: blur(8px);
    border: 1px solid rgba(148, 163, 184, 0.22);
    padding: 8px 14px;
    border-radius: 16px;
    font-size: 11px;
    pointer-events: none;
    display: flex;
    flex-wrap: wrap;
    gap: 5px 12px;
    max-width: 580px;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    gap: 5px;
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }}
  #zoomControls {{
    position: absolute;
    bottom: 14px;
    left: 14px;
    display: flex;
    align-items: center;
    gap: 6px;
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(8px);
    border: 1px solid rgba(56, 189, 248, 0.3);
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11.5px;
  }}
  #zoomControls button {{
    background: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s;
  }}
  #zoomControls button:hover {{
    border-color: #38bdf8;
    color: #38bdf8;
  }}
  #zoomBadge {{
    color: #38bdf8;
    font-weight: 700;
    min-width: 44px;
    text-align: center;
    font-variant-numeric: tabular-nums;
  }}
  #eventSidebar {{
    background: radial-gradient(circle at top right, #0f172a, #020617);
    padding: 14px 16px;
    height: 590px;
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
    user-select: text;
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
  <div class="canvas-wrap" id="canvasWrap">
    <div id="legend">
      <div class="leg-row"><div class="dot" style="background:#0ea5e9;"></div> Laut</div>
      <div class="leg-row"><div class="dot" style="background:#facc15;"></div> Sedimen Berlapis</div>
      <div class="leg-row"><div class="dot" style="background:#f59e0b;"></div> Prisma Akresi</div>
      <div class="leg-row"><div class="dot" style="background:#b45309;"></div> Kerak Benua Atas</div>
      <div class="leg-row"><div class="dot" style="background:#78350f;"></div> Kerak Benua Bawah</div>
      <div class="leg-row"><div class="dot" style="background:#475569;"></div> Pillow Basalt / Dikes</div>
      <div class="leg-row"><div class="dot" style="background:#334155;"></div> Gabro</div>
      <div class="leg-row"><div class="dot" style="background:#1e293b; border:1px solid #64748b;"></div> Mantel Litosfer</div>
      <div class="leg-row"><div class="dot" style="background:#a855f7;"></div> Metamorfisme</div>
      <div class="leg-row"><div class="dot" style="background:#ef4444;"></div> Sesar Naik (HW ↑)</div>
      <div class="leg-row"><div class="dot" style="background:#38bdf8;"></div> Sesar Turun (HW ↓)</div>
    </div>

    <canvas id="c"></canvas>

    <div id="zoomControls">
      <button onclick="zoomStep(1.25)">+</button>
      <span id="zoomBadge">100%</span>
      <button onclick="zoomStep(0.8)">−</button>
      <button onclick="resetCamera()">Reset View</button>
      <span style="color:#94a3b8; margin-left:4px;">Scroll: Zoom | Drag: Geser</span>
    </div>
  </div>

  <div id="eventSidebar">
    <h3>Kronologi Peristiwa Geologi</h3>
    <div id="eventList"></div>
  </div>
</div>

<script>
const canvas = document.getElementById('c');
const wrap = document.getElementById('canvasWrap');
const ctx = canvas.getContext('2d');
const eventListEl = document.getElementById('eventList');
const zoomBadge = document.getElementById('zoomBadge');

const MODE = "{mode_map[mode_label]}";
const SPEED = {speed};
const SUB_ANGLE = {sub_angle} * Math.PI / 180;
const PLAYING = {"true" if st.session_state.is_playing else "false"};
const SHOW_FAULTS = {"true" if show_fault_kinematics else "false"};
const SHOW_LABELS = {"true" if show_labels else "false"};
const SHOW_CONV = {"true" if show_convection else "false"};
const SHOW_QUAKES = {"true" if show_quakes else "false"};

let W = 800;
let H = 590;
let dpr = 1;

let cam = {{
  scale: 1.0,
  offsetX: 0,
  offsetY: 0,
  isDragging: false,
  lastX: 0,
  lastY: 0
}};

function updateZoomBadge() {{
  zoomBadge.textContent = `${{Math.round(cam.scale * 100)}}%`;
}}

function resetCamera() {{
  cam.scale = 1.0;
  cam.offsetX = 0;
  cam.offsetY = 0;
  updateZoomBadge();
}}

function zoomStep(factor) {{
  const cx = W * 0.5;
  const cy = H * 0.5;
  const newScale = Math.min(4.5, Math.max(0.65, cam.scale * factor));
  const ratio = newScale / cam.scale;
  cam.offsetX = cx - (cx - cam.offsetX) * ratio;
  cam.offsetY = cy - (cy - cam.offsetY) * ratio;
  cam.scale = newScale;
  updateZoomBadge();
}}

wrap.addEventListener('wheel', (e) => {{
  e.preventDefault();
  const rect = canvas.getBoundingClientRect();
  const mouseX = e.clientX - rect.left;
  const mouseY = e.clientY - rect.top;
  const factor = e.deltaY < 0 ? 1.14 : 0.88;
  const newScale = Math.min(4.5, Math.max(0.65, cam.scale * factor));
  const ratio = newScale / cam.scale;

  cam.offsetX = mouseX - (mouseX - cam.offsetX) * ratio;
  cam.offsetY = mouseY - (mouseY - cam.offsetY) * ratio;
  cam.scale = newScale;
  updateZoomBadge();
}}, {{ passive: false }});

wrap.addEventListener('mousedown', (e) => {{
  if (e.target.tagName === 'BUTTON') return;
  cam.isDragging = true;
  cam.lastX = e.clientX;
  cam.lastY = e.clientY;
}});

window.addEventListener('mousemove', (e) => {{
  if (!cam.isDragging) return;
  cam.offsetX += e.clientX - cam.lastX;
  cam.offsetY += e.clientY - cam.lastY;
  cam.lastX = e.clientX;
  cam.lastY = e.clientY;
}});

window.addEventListener('mouseup', () => {{
  cam.isDragging = false;
}});

function resize() {{
  dpr = Math.min(window.devicePixelRatio || 1, 2.5);
  W = canvas.clientWidth;
  H = 590;
  canvas.width = Math.floor(W * dpr);
  canvas.height = Math.floor(H * dpr);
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
    {{ id: "oc1", prog: 0.02, cat: "struct", title: "Flexural Bending & Outer Rise Normal Faults", desc: "Lempeng samudra melengkung sebelum menunjam; blok hanging wall sesar turun amblas (down-dip) membentuk graben di outer rise." }},
    {{ id: "oc2", prog: 0.10, cat: "struct", title: "Offscraping & Imbricate Thrust Faulting", desc: "Sedimen pelagis terkeruk dan terdorong naik (up-dip thrusting) di sepanjang sesar-sesar naik imbricate membentuk prisma akresi." }},
    {{ id: "oc3", prog: 0.18, cat: "struct", title: "Megathrust Slip & Forearc Turbidite Strata", desc: "Lempeng samudra (footwall) menunjam ke bawah lempeng benua (hanging wall) pada bidang kontak megathrust; cekungan forearc terisi turbidit." }},
    {{ id: "oc4", prog: 0.26, cat: "meta", title: "Blueschist–Eclogite Facies & Slab Dehydration", desc: "Pada kedalaman >80 km, kerak samudra mengalami metamorfisme tekanan tinggi dan melepaskan fluida H₂O ke baji mantel." }},
    {{ id: "oc5", prog: 0.34, cat: "magma", title: "Flux Melting & Conrad Magma Chamber", desc: "Pencairan parsial mantel menghasilkan magma yang menerobos batas Conrad dan membentuk dapur magma." }},
    {{ id: "oc6", prog: 0.48, cat: "magma", title: "Stratovolcano Eruption & Geothermal System", desc: "Magma naik membentuk gunung api strato berlapis lava-piroklastik dan sistem alterasi hidrotermal." }},
    {{ id: "oc7", prog: 0.65, cat: "struct", title: "Back-arc Normal Faulting & Wadati–Benioff Zone", desc: "Ekstensi kerak belakang busur menurunkan blok graben; gempa dalam terekam sepanjang slab." }}
  ],
  subduction_oo: [
    {{ id: "oo1", prog: 0.03, cat: "struct", title: "Intra-Oceanic Trench & Outer Rise Normal Faults", desc: "Lempeng samudra tua menunjam di bawah lempeng samudra muda disertai sesar turun pada zona pelengkungan." }},
    {{ id: "oo2", prog: 0.14, cat: "struct", title: "Imbricate Accretionary Wedge & Megathrust", desc: "Sedimen laut dalam terdorong naik melalui sesar-sesar naik imbricate di dinding dalam palung." }},
    {{ id: "oo3", prog: 0.25, cat: "meta", title: "Slab Dehydration & Mantle Wedge Melting", desc: "Dehidrasi kerak samudra memicu pencairan parsial astenosfer di atas bidang subduksi." }},
    {{ id: "oo4", prog: 0.36, cat: "magma", title: "Submarine Pillow Basalt & Seamount Growth", desc: "Magma meletus di dasar laut membentuk gunung api bawah laut berlapis lava bantal." }},
    {{ id: "oo5", prog: 0.55, cat: "magma", title: "Volcanic Island Arc Emergence", desc: "Pertumbuhan gunung api menembus muka air laut membentuk kepulauan busur vulkanik (Island Arc)." }}
  ],
  divergent: [
    {{ id: "dv1", prog: 0.03, cat: "struct", title: "Rift Valley & Conjugate Normal Faults (Horst-Graben)", desc: "Gaya ekstensional menurunkan blok pusat (hanging wall turun) di sepanjang sesar turun bertangga dengan offset perlapisan nyata." }},
    {{ id: "dv2", prog: 0.14, cat: "magma", title: "Asthenospheric Upwelling & Axial Magma Chamber", desc: "Astenosfer naik mengisi zona penipisan litosfer dan membentuk kantong magma akibat dekompresi." }},
    {{ id: "dv3", prog: 0.26, cat: "magma", title: "Ophiolite Stratigraphy: Gabbro, Sheeted Dikes & Pillow Basalt", desc: "Terbentuk perlapisan kerak samudra baru secara simetris: gabro di bawah, sheeted dikes di tengah, pillow basalt di atas." }},
    {{ id: "dv4", prog: 0.42, cat: "meta", title: "Hydrothermal Vents (Black Smokers)", desc: "Sirkulasi air laut melalui rekahan sesar turun memicu alterasi hidrotermal dan menyemburkan mineral sulfida." }},
    {{ id: "dv5", prog: 0.62, cat: "struct", title: "Thermal Subsidence & Pelagic Stratification", desc: "Kerak samudra mendingin dan tenggelam menjauhi punggungan sambil tertimbun perlapisan sedimen pelagis." }}
  ],
  collision: [
    {{ id: "cl1", prog: 0.03, cat: "struct", title: "Oceanic Closure & Continental Margin Collision", desc: "Cekungan samudra purba menutup dan dua kerak benua berlapis mulai bertumbukan." }},
    {{ id: "cl2", prog: 0.15, cat: "meta", title: "Suture Zone & Ophiolite Obduction Thrust", desc: "Kepingan kerak samudra terdorong naik (obduksi) ke atas benua sepanjang sesar sungkup zona sutura." }},
    {{ id: "cl3", prog: 0.28, cat: "struct", title: "Listric Thrust Faults & Hanging-Wall Uplift", desc: "Blok hanging wall terdorong naik bertingkat (up-dip) di sepanjang sesar naik listric, memotong dan melipat perlapisan sedimen." }},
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

function organicWave(x, amp = 2.0, freq = 0.025) {{
  return Math.sin(x * freq) * amp + Math.cos(x * freq * 2.3 + 1.1) * (amp * 0.42);
}}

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
  }} else if (style === "pillow") {{
    pCtx.strokeStyle = accentHex;
    pCtx.lineWidth = 1.2;
    for (let row = 0; row < 6; row++) {{
      for (let col = 0; col < 6; col++) {{
        const cx = col * 16 + (row % 2) * 8;
        const cy = row * 16 + 8;
        pCtx.beginPath();
        pCtx.ellipse(cx, cy, 7.5, 5.5, 0, 0, Math.PI * 2);
        pCtx.stroke();
      }}
    }}
  }} else if (style === "gabbro") {{
    pCtx.strokeStyle = accentHex;
    pCtx.lineWidth = 1.1;
    for (let i = 0; i < 45; i++) {{
      const rx = (i * 23) % 96;
      const ry = (i * 41) % 96;
      pCtx.beginPath();
      pCtx.moveTo(rx - 2.5, ry - 2);
      pCtx.lineTo(rx + 2.5, ry + 2);
      pCtx.stroke();
    }}
  }} else if (style === "sediment") {{
    pCtx.strokeStyle = accentHex;
    pCtx.lineWidth = 1.1;
    for (let y = 3; y < 96; y += 4.5) {{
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
const patBasalt    = createStratifiedPattern('#334155', 'rgba(148, 163, 184, 0.25)', 'pillow');
const patGabbro    = createStratifiedPattern('#1e293b', 'rgba(148, 163, 184, 0.18)', 'gabbro');
const patSediment  = createStratifiedPattern('#eab308', 'rgba(113, 63, 18, 0.42)', 'sediment');
const patPrism     = createStratifiedPattern('#d97706', 'rgba(69, 26, 3, 0.32)', 'gneiss');

// =========================================================================
// FUNGSI ANOTASI & ANIMASI PANAH SESAR YANG BENAR SECARA GEOLOGI STRUKTUR
// faultType: "reverse" (Hanging Wall naik up-dip) | "normal" (Hanging Wall turun down-dip)
// =========================================================================
function drawGeologicFault(points, faultType = "reverse", width = 1.6) {{
  if (points.length < 2) return;
  const color = faultType === "reverse" ? "#ef4444" : "#38bdf8";

  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.beginPath();
  traceSmoothCurve(points);
  ctx.stroke();

  if (SHOW_FAULTS) {{
    const midIdx = Math.floor(points.length * 0.5);
    const p1 = points[Math.max(0, midIdx - 1)];
    const p2 = points[Math.min(points.length - 1, midIdx + 1)];

    // Pastikan vektor mengarah dari titik atas (y kecil) ke titik bawah (y besar) = arah DOWN-DIP
    let topPt = p1, botPt = p2;
    if (p1.y > p2.y) {{
      topPt = p2;
      botPt = p1;
    }}

    const dx = botPt.x - topPt.x;
    const dy = botPt.y - topPt.y;
    const len = Math.hypot(dx, dy) || 1;

    // Vektor satuan DOWN-DIP (mengarah ke bawah menyusuri bidang sesar, dy >= 0)
    const downDipX = dx / len;
    const downDipY = dy / len;

    // Vektor satuan UP-DIP (mengarah ke atas menyusuri bidang sesar, dy <= 0)
    const upDipX = -downDipX;
    const upDipY = -downDipY;

    // Vektor tegak lurus bidang sesar:
    // Normal (-downDipY, downDipX) dan (downDipY, -downDipX).
    // Hanging Wall SELALU berada di sisi atas bidang sesar (y lebih kecil => ny < 0)!
    let hwNormX = -downDipY;
    let hwNormY = downDipX;
    if (hwNormY > 0) {{
      hwNormX = -hwNormX;
      hwNormY = -hwNormY;
    }}
    const fwNormX = -hwNormX;
    const fwNormY = -hwNormY;

    // Tentukan vektor slip masing-masing blok sesuai jenis sesar:
    // - Reverse / Thrust Fault: Hanging Wall bergerak UP-DIP (naik), Footwall bergerak DOWN-DIP (turun)
    // - Normal Fault: Hanging Wall bergerak DOWN-DIP (turun), Footwall bergerak UP-DIP (naik)
    const hwSlipX = faultType === "reverse" ? upDipX : downDipX;
    const hwSlipY = faultType === "reverse" ? upDipY : downDipY;
    const fwSlipX = -hwSlipX;
    const fwSlipY = -hwSlipY;

    // Animasi pulsa pergeseran searah slip sesar (0..1)
    const cycle = (faultPhase % 1.0) - 0.5;
    const animDist = cycle * 7.5;

    const midX = (topPt.x + botPt.x) * 0.5;
    const midY = (topPt.y + botPt.y) * 0.5;
    const sep = 4.8; // jarak panah dari garis sesar

    // Posisi pusat panah Hanging Wall (di atas garis sesar)
    const hwCenterX = midX + hwNormX * sep + hwSlipX * animDist;
    const hwCenterY = midY + hwNormY * sep + hwSlipY * animDist;
    const hwAngle = Math.atan2(hwSlipY, hwSlipX);
    // Tentukan sisi sirip harpoon agar menghadap menjauhi bidang sesar
    const hwBarbSide = (hwSlipX * hwNormY - hwSlipY * hwNormX) > 0 ? -1 : 1;

    // Posisi pusat panah Footwall (di bawah garis sesar)
    const fwCenterX = midX + fwNormX * sep + fwSlipX * animDist;
    const fwCenterY = midY + fwNormY * sep + fwSlipY * animDist;
    const fwAngle = Math.atan2(fwSlipY, fwSlipX);
    const fwBarbSide = (fwSlipX * fwNormY - fwSlipY * fwNormX) > 0 ? -1 : 1;

    // Gambar Half-Arrow (Harpoon) Geologi Struktur
    drawHarpoonArrow(hwCenterX, hwCenterY, hwAngle, hwBarbSide, color);
    drawHarpoonArrow(fwCenterX, fwCenterY, fwAngle, fwBarbSide, "rgba(248, 250, 252, 0.92)");
  }}
  ctx.restore();
}}

// Simbol panah satu sisi (harpoon / half-arrow) standar penampang geologi struktur
function drawHarpoonArrow(x, y, angle, barbSide, color) {{
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 1.45;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  ctx.beginPath();
  ctx.moveTo(-6.5, 0);
  ctx.lineTo(6.5, 0);
  ctx.lineTo(2.2, barbSide * 3.4);
  ctx.stroke();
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
  ctx.lineWidth = 1.0 / Math.sqrt(cam.scale);
  ctx.beginPath();
  ctx.moveTo(targetX, targetY);
  ctx.bezierCurveTo(targetX, (targetY + labelY)/2, labelX, (targetY + labelY)/2, labelX, labelY);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(targetX, targetY, 2.8, 0, Math.PI * 2);
  ctx.fillStyle = "#38bdf8";
  ctx.fill();

  ctx.font = "600 10.5px 'Segoe UI', sans-serif";
  const metrics = ctx.measureText(text);
  const pad = 8;
  const boxW = metrics.width + pad * 2;
  const boxH = 19;
  let drawX = labelX - boxW / 2;
  if (align === "left") drawX = labelX;
  if (align === "right") drawX = labelX - boxW;

  ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
  ctx.strokeStyle = "rgba(56, 189, 248, 0.38)";
  ctx.beginPath();
  ctx.roundRect(drawX, labelY - boxH + 5, boxW, boxH, 9.5);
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

function getOuterRiseFaultThrow(x, trenchX, progress) {{
  const maxThrow = progress * 6.5;
  let throwY = 0;
  const f1 = trenchX - 110;
  const f2 = trenchX - 88;
  const f3 = trenchX - 75;
  const f4 = trenchX - 55;
  if (x > f1 && x < f2) throwY += maxThrow;
  if (x > f3 && x < f4) throwY += maxThrow * 1.2;
  return throwY;
}}

function getSubductingSlabTopY(x, trenchX, oceanTop, subAngle, progress = 0) {{
  const bendStart = trenchX - 105;
  const bulgeCenter = trenchX - 125;
  const outerBulge = -4.5 * Math.exp(-Math.pow((x - bulgeCenter) / 30, 2));
  const undul = organicWave(x, 1.4, 0.03);
  const grabenDrop = getOuterRiseFaultThrow(x, trenchX, progress);

  if (x <= bendStart) {{
    return oceanTop + outerBulge + undul + grabenDrop;
  }} else if (x <= trenchX) {{
    const t = (x - bendStart) / 105;
    const flexDip = 14 * (t * t * (3 - 2 * t));
    return oceanTop + outerBulge + flexDip + undul * (1 - t) + grabenDrop;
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
    faultPhase += SPEED * 0.009;
    wavePhase += 0.04;
  }}

  const progress = Math.min(1.0, disp / maxDisp);
  checkGeologicEvents(progress);

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  const gradSky = ctx.createLinearGradient(0, 0, 0, h * 0.52);
  gradSky.addColorStop(0, "#020617");
  gradSky.addColorStop(1, "#0f172a");
  ctx.fillStyle = gradSky;
  ctx.fillRect(0, 0, w, h);

  ctx.save();
  ctx.translate(cam.offsetX, cam.offsetY);
  ctx.scale(cam.scale, cam.scale);

  const astTop = h * 0.58;
  const gradMantle = ctx.createLinearGradient(0, astTop - 15, 0, h * 1.4);
  gradMantle.addColorStop(0, "#f97316");
  gradMantle.addColorStop(0.35, "#c2410c");
  gradMantle.addColorStop(1, "#7c2d12");
  ctx.fillStyle = gradMantle;
  ctx.beginPath();
  ctx.moveTo(-w * 0.5, h * 1.5);
  for (let x = -w * 0.5; x <= w * 1.5; x += 12) {{
    ctx.lineTo(x, astTop + organicWave(x, 3.5, 0.02));
  }}
  ctx.lineTo(w * 1.5, h * 1.5);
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
    const basaltThick = 8.5;
    const gabbroThick = 11.5;
    const crustThick = basaltThick + gabbroThick;
    const lithoThick = 24;
    const subLen = disp * 1.48;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(-w * 0.4, midX + 55, seaLevel, astTop + 10);

    const topPts = [];
    const basaltBotPts = [];
    const crustBotPts = [];
    const lithoBotPts = [];

    for (let x = -w * 0.4; x <= endX; x += 4) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE, progress);
      const yNext = getSubductingSlabTopY(x + 3, trenchX, oceanTop, SUB_ANGLE, 0);
      const localAng = Math.atan2(yNext - y, 3);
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
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      traceSmoothCurve(crustBotPts);
      for (let i = lithoBotPts.length - 1; i >= 0; i--) ctx.lineTo(lithoBotPts[i].x, lithoBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(basaltBotPts);
      for (let i = crustBotPts.length - 1; i >= 0; i--) ctx.lineTo(crustBotPts[i].x, crustBotPts[i].y);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = patBasalt;
      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      traceSmoothCurve(topPts);
      for (let i = basaltBotPts.length - 1; i >= 0; i--) ctx.lineTo(basaltBotPts[i].x, basaltBotPts[i].y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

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

      const sedTopPts = [];
      const sedBotPts = topPts.filter(p => p.x <= trenchX + 4);
      sedBotPts.forEach(p => sedTopPts.push({{ x: p.x, y: p.y - 6 }}));
      if (sedBotPts.length > 2) {{
        ctx.fillStyle = patSediment;
        ctx.beginPath();
        traceSmoothCurve(sedTopPts);
        for (let i = sedBotPts.length - 1; i >= 0; i--) ctx.lineTo(sedBotPts[i].x, sedBotPts[i].y);
        ctx.closePath();
        ctx.fill();
      }}

      // 1) Sesar Turun Graben Outer Rise (Hanging Wall bergerak turun down-dip)
      const fPairs = [
        [trenchX - 110, 1],
        [trenchX - 88, -1],
        [trenchX - 75, 1],
        [trenchX - 55, -1]
      ];
      fPairs.forEach(([fx, dipDir]) => {{
        const fy = getSubductingSlabTopY(fx - dipDir * 3, trenchX, oceanTop, SUB_ANGLE, 0);
        drawGeologicFault(
          [{{ x: fx - dipDir * 2, y: fy - 7 }}, {{ x: fx + dipDir * 5, y: fy + 18 }}],
          "normal",
          1.45
        );
      }});

      // 2) Megathrust: Lempeng Benua (Hanging Wall) naik relatif terhadap Slab (Footwall) yang menunjam ke bawah
      const megaPts = topPts.filter(p => p.x >= trenchX + 4 && p.x <= trenchX + 95);
      if (megaPts.length > 2) {{
        drawGeologicFault(megaPts, "reverse", 2.2);
      }}
    }}

    // --- Lempeng Benua Berlapis ---
    const contTop = h * 0.33;
    const contBot = h * 0.58;
    const volcX = midX + 125;
    const volcHeight = Math.max(0, (progress - 0.22) * 64);
    const forearcX = midX + 35;
    const baX = volcX + 95;

    const contSurface = [];
    const conradPts = [];
    const contMoho = [];
    const contLab = [];

    for (let x = trenchX + 14; x <= w * 1.4; x += 5) {{
      const forearcDip = 15 * Math.exp(-Math.pow((x - forearcX) / 28, 2));
      const volcPeak = volcHeight * Math.exp(-Math.pow((x - volcX) / 24, 2));
      const baGraben = (x > baX - 18 && x < baX + 18) ? (progress * 8.5) : 0;
      const backarcDip = 7 * Math.exp(-Math.pow((x - baX) / 36, 2)) + baGraben;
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

    ctx.fillStyle = "#0f172a";
    ctx.beginPath();
    traceSmoothCurve(contMoho);
    for (let i = contLab.length - 1; i >= 0; i--) ctx.lineTo(contLab[i].x, contLab[i].y);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = patLowerCont;
    ctx.beginPath();
    traceSmoothCurve(conradPts);
    for (let i = contMoho.length - 1; i >= 0; i--) ctx.lineTo(contMoho[i].x, contMoho[i].y);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = patUpperCont;
    ctx.strokeStyle = "#d97706";
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    traceSmoothCurve(contSurface);
    for (let i = conradPts.length - 1; i >= 0; i--) ctx.lineTo(conradPts[i].x, conradPts[i].y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    if (progress > 0.12) {{
      ctx.fillStyle = patSediment;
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

      ctx.beginPath();
      ctx.rect(baX - 16, contTop + 6, 32, progress * 7);
      ctx.fill();

      // 3) Sesar Turun Back-arc Graben (Hanging wall turun ke arah tengah graben)
      drawGeologicFault([{{ x: baX - 21, y: contTop - 2 }}, {{ x: baX - 14, y: contTop + 23 }}], "normal", 1.55);
      drawGeologicFault([{{ x: baX + 21, y: contTop - 2 }}, {{ x: baX + 14, y: contTop + 23 }}], "normal", 1.55);
    }}

    // --- ACCRETIONARY PRISM & IMBRICATE THRUST FAULTS ---
    if (progress > 0.06) {{
      const trenchY = getSubductingSlabTopY(trenchX, trenchX, oceanTop, SUB_ANGLE, 0);
      const prismW = 22 + progress * 52;
      const prismH = 14 + progress * 36;
      const numSlices = 4;

      for (let i = numSlices; i >= 1; i--) {{
        const sliceGrowth = Math.max(0, Math.min(1, (progress * 1.35) - (i - 1) * 0.16));
        if (sliceGrowth <= 0) continue;

        const baseLeftX = trenchX + (i - 1) * (prismW * 0.18);
        const baseRightX = baseLeftX + prismW * 0.36;
        const thrustUp = sliceGrowth * (10 + i * 6.5);
        const peakX = baseRightX - 4;
        const peakY = trenchY - thrustUp;

        ctx.fillStyle = i % 2 === 0 ? patPrism : patSediment;
        ctx.strokeStyle = "#fde047";
        ctx.lineWidth = 1.0;
        ctx.beginPath();
        ctx.moveTo(baseLeftX, trenchY + 2);
        ctx.quadraticCurveTo((baseLeftX + peakX) * 0.5, peakY - 2, peakX, peakY);
        ctx.lineTo(baseRightX + 6, trenchY + 8);
        ctx.lineTo(baseLeftX + 4, trenchY + 10);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        // 4) Sesar Naik Imbricate: Hanging wall (kanan/atas) terdorong naik (up-dip ke kiri atas)
        drawGeologicFault(
          [{{ x: baseLeftX, y: trenchY + 2 }}, {{ x: (baseLeftX + peakX) * 0.5, y: (trenchY + peakY) * 0.5 }}, {{ x: peakX, y: peakY }}],
          "reverse",
          1.55
        );
      }}

      drawLabel("Outer Rise Graben (Normal)", trenchX - 88, oceanTop + 2, trenchX - 115, h * 0.24, "right");
      drawLabel("Megathrust & Trench", trenchX + 10, trenchY + 6, trenchX - 30, h * 0.18, "right");
      drawLabel("Accretionary Prism (Imbricate Thrusts)", trenchX + prismW * 0.45, trenchY - prismH * 0.85, trenchX + 15, h * 0.11, "center");
      drawLabel("Forearc Stratified Basin", forearcX, contTop + 10, forearcX + 20, h * 0.19, "center");
    }}

    if (progress > 0.24) {{
      const slabMeltY = getSubductingSlabTopY(volcX, trenchX, oceanTop, SUB_ANGLE, 0);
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
      drawLabel("Back-arc Graben (Normal)", baX, contTop + 8, baX + 35, h * 0.21, "left");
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
    const basaltThick = 8.5;
    const gabbroThick = 11.5;
    const crustThick = basaltThick + gabbroThick;
    const subLen = disp * 1.48;
    const endX = trenchX + subLen * Math.cos(SUB_ANGLE);

    drawOceanWater(-w * 0.4, w * 1.4, seaLevel, astTop + 10);

    const topPts = [], midPts = [], botPts = [];
    for (let x = -w * 0.4; x <= endX; x += 5) {{
      const y = getSubductingSlabTopY(x, trenchX, oceanTop, SUB_ANGLE, progress);
      const yNext = getSubductingSlabTopY(x + 3, trenchX, oceanTop, SUB_ANGLE, 0);
      const localAng = Math.atan2(yNext - y, 3);
      const pX = -Math.sin(localAng);
      const pY = Math.cos(localAng);
      const distFromTip = Math.max(0, endX - x);
      const tipTaper = x > trenchX ? Math.min(1.0, distFromTip / 35) : 1.0;

      topPts.push({{ x, y }});
      midPts.push({{ x: x + pX * basaltThick * tipTaper, y: y + pY * basaltThick * tipTaper }});
      botPts.push({{ x: x + pX * crustThick * (0.35 + 0.65 * tipTaper), y: y + pY * crustThick * (0.35 + 0.65 * tipTaper) }});
    }}

    if (topPts.length > 2) {{
      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(midPts);
      for (let i = botPts.length - 1; i >= 0; i--) ctx.lineTo(botPts[i].x, botPts[i].y);
      ctx.closePath();
      ctx.fill();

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

      const sedBot = topPts.filter(p => p.x <= trenchX + 4);
      const sedTop = sedBot.map(p => ({{ x: p.x, y: p.y - 5.5 }}));
      if (sedBot.length > 2) {{
        ctx.fillStyle = patSediment;
        ctx.beginPath();
        traceSmoothCurve(sedTop);
        for (let i = sedBot.length - 1; i >= 0; i--) ctx.lineTo(sedBot[i].x, sedBot[i].y);
        ctx.closePath();
        ctx.fill();
      }}

      const megaPts = topPts.filter(p => p.x >= trenchX + 4 && p.x <= trenchX + 85);
      if (megaPts.length > 2) drawGeologicFault(megaPts, "reverse", 2.1);
    }}

    const islX = midX + 108;
    const islH = Math.max(0, (progress - 0.18) * 68);
    const overTopPts = [], overMidPts = [], overBotPts = [];
    for (let x = trenchX + 14; x <= w * 1.4; x += 6) {{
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
      const trenchY = getSubductingSlabTopY(trenchX, trenchX, oceanTop, SUB_ANGLE, 0);
      const prismW = 18 + progress * 42;
      const prismH = 12 + progress * 30;
      for (let i = 3; i >= 1; i--) {{
        const sliceGrowth = Math.max(0, Math.min(1, (progress * 1.3) - (i - 1) * 0.2));
        if (sliceGrowth <= 0) continue;
        const bx = trenchX + (i - 1) * (prismW * 0.22);
        const rx = bx + prismW * 0.4;
        const py = trenchY - sliceGrowth * (8 + i * 6);
        ctx.fillStyle = i % 2 === 0 ? patPrism : patSediment;
        ctx.strokeStyle = "#fde047";
        ctx.beginPath();
        ctx.moveTo(bx, trenchY + 2);
        ctx.quadraticCurveTo((bx + rx) * 0.5, py - 2, rx - 3, py);
        ctx.lineTo(rx + 5, trenchY + 7);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        drawGeologicFault([{{ x: bx, y: trenchY + 2 }}, {{ x: rx - 3, y: py }}], "reverse", 1.45);
      }}

      drawLabel("Oceanic Trench & Megathrust", trenchX, trenchY, trenchX - 55, h * 0.22, "right");
      drawLabel("Accretionary Wedge (Thrusts)", trenchX + prismW * 0.5, trenchY - prismH * 0.8, trenchX + 15, h * 0.13, "center");
    }}

    if (progress > 0.24) {{
      const slabMeltY = getSubductingSlabTopY(islX, trenchX, oceanTop, SUB_ANGLE, 0);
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
  // 3. DIVERGEN (SEAFLOOR SPREADING, OFIOLIT BERLAPIS & HORST-GRABEN RIFT)
  // =========================================================================
  else if (MODE === "divergent") {{
    drawOceanWater(-w * 0.4, w * 1.4, seaLevel, astTop + 10);

    const halfGap = disp * 0.72;
    const leftEdge = midX - halfGap;
    const rightEdge = midX + halfGap;
    const crustTop = h * 0.44;
    const basaltBot = h * 0.50;
    const crustBot = h * 0.58;

    [ [-w * 0.4, leftEdge], [rightEdge, w * 1.4] ].forEach(([x0, x1]) => {{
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

    if (halfGap > 5) {{
      ctx.fillStyle = patSediment;
      ctx.beginPath();
      ctx.moveTo(-w * 0.4, crustTop - 11);
      ctx.quadraticCurveTo(leftEdge * 0.5, crustTop - 2, leftEdge, crustTop);
      ctx.lineTo(-w * 0.4, crustTop + 1);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(w * 1.4, crustTop - 11);
      ctx.quadraticCurveTo(rightEdge + (w - rightEdge) * 0.5, crustTop - 2, rightEdge, crustTop);
      ctx.lineTo(w * 1.4, crustTop + 1);
      ctx.closePath();
      ctx.fill();
    }}

    if (halfGap > 2) {{
      const ridgeH = Math.min(24, halfGap * 0.22);
      const ridgePts = [], dikeBotPts = [], ridgeBotPts = [];
      for (let x = leftEdge; x <= rightEdge; x += 3) {{
        const norm = (x - midX) / halfGap;
        const flank = ridgeH * Math.exp(-norm * norm * 3.2);
        const absX = Math.abs(x - midX);
        let grabenStep = 0;
        if (halfGap > 16) {{
          if (absX < 10) grabenStep = Math.min(11, halfGap * 0.14);
          else if (absX < 22) grabenStep = Math.min(5.5, halfGap * 0.07);
        }}
        const topY = crustTop - flank + grabenStep + organicWave(x, 1.0, 0.05);
        const domeUp = 16 * Math.exp(-norm * norm * 4.5);
        const botY = crustBot - domeUp + organicWave(x, 2.0, 0.03);

        ridgePts.push({{ x, y: topY }});
        dikeBotPts.push({{ x, y: (topY + botY) * 0.52 }});
        ridgeBotPts.push({{ x, y: botY }});
      }}

      ctx.fillStyle = patGabbro;
      ctx.beginPath();
      traceSmoothCurve(dikeBotPts);
      for (let i = ridgeBotPts.length - 1; i >= 0; i--) ctx.lineTo(ridgeBotPts[i].x, ridgeBotPts[i].y);
      ctx.closePath();
      ctx.fill();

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

      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(midX - 32, crustBot + 10);
      ctx.bezierCurveTo(midX - 24, crustBot - 18, midX - 6, crustTop - ridgeH + 12, midX, crustTop - ridgeH + 10);
      ctx.bezierCurveTo(midX + 6, crustTop - ridgeH + 12, midX + 24, crustBot - 18, midX + 32, crustBot + 10);
      ctx.closePath();
      ctx.fill();

      // Sesar Turun Bertangga (Horst & Graben Normal Faults: Hanging wall di tengah bergerak turun)
      if (halfGap > 16) {{
        [-1, 1].forEach(side => {{
          drawGeologicFault(
            [{{ x: midX + side * 24, y: crustTop - ridgeH * 0.75 }}, {{ x: midX + side * 18, y: crustTop + 16 }}],
            "normal",
            1.55
          );
          drawGeologicFault(
            [{{ x: midX + side * 12, y: crustTop - ridgeH * 0.5 }}, {{ x: midX + side * 7, y: crustTop + 20 }}],
            "normal",
            1.55
          );
        }});
      }}

      if (progress > 0.35) {{
        spawnVentPlume(midX - 14, crustTop - ridgeH + 5);
        spawnVentPlume(midX + 14, crustTop - ridgeH + 5);
        drawLabel("Black Smokers (Hydrothermal)", midX + 14, crustTop - ridgeH + 3, midX + 85, h * 0.21, "left");
      }}

      spawnQuake(midX, crustTop - ridgeH + 12);
      drawLabel("Graben Rift (Normal Faults)", midX - 11, crustTop - ridgeH + 8, midX - 20, h * 0.13, "center");
      drawLabel("Sheeted Dikes & Gabbro", midX - halfGap * 0.45, crustTop + 18, midX - halfGap * 0.6 - 45, h * 0.24, "right");
      drawLabel("Axial Magma Chamber", midX, crustBot - 4, midX + 85, crustBot + 15, "left");
    }}

    drawArrow(midX - 60, h * 0.27, midX - 135, h * 0.27);
    drawArrow(midX + 60, h * 0.27, midX + 135, h * 0.27);
  }}

  // =========================================================================
  // 4. KOLISI (BENUA - BENUA, STRATIGRAFI TERLIPAT & THRUST OFFSET NYATA)
  // =========================================================================
  else if (MODE === "collision") {{
    const contTop = h * 0.39;
    const contBot = h * 0.58;
    const uplift = progress * 72;
    const root = progress * 68;

    function getThrustBlockOffset(dMid, prog) {{
      let offset = 0;
      if (dMid < 75) offset += prog * 7.5;
      if (dMid < 50) offset += prog * 9.5;
      if (dMid < 25) offset += prog * 11.0;
      return offset;
    }}

    const leftSedPts = [], leftTopPts = [], leftMidPts = [], leftBotPts = [];
    for (let x = -w * 0.4; x <= midX; x += 4) {{
      const dMid = midX - x;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const foldWave = (progress * 4.2) * Math.sin(dMid * 0.16) * Math.exp(-dMid / 95);
      const thrustLift = getThrustBlockOffset(dMid, progress);
      const mtn = uplift * 0.65 * Math.exp(-Math.pow(dMid / 48, 2)) + foldWave + thrustLift;
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      const topY = contTop + foreland - mtn + organicWave(x, 2.0, 0.025);
      const botY = contBot + cRoot + organicWave(x, 3.0, 0.02);

      leftSedPts.push({{ x, y: topY - 5 }});
      leftTopPts.push({{ x, y: topY }});
      leftMidPts.push({{ x, y: (topY + botY) * 0.52 }});
      leftBotPts.push({{ x, y: botY }});
    }}

    const rightSedPts = [], rightTopPts = [], rightMidPts = [], rightBotPts = [];
    for (let x = midX; x <= w * 1.4; x += 4) {{
      const dMid = x - midX;
      const foreland = 7 * Math.exp(-Math.pow((dMid - 105) / 28, 2));
      const foldWave = (progress * 4.2) * Math.sin(dMid * 0.16) * Math.exp(-dMid / 95);
      const thrustLift = getThrustBlockOffset(dMid, progress);
      const mtn = uplift * 0.65 * Math.exp(-Math.pow(dMid / 48, 2)) + foldWave + thrustLift;
      const cRoot = root * Math.exp(-Math.pow(dMid / 52, 2));
      const topY = contTop + foreland - mtn + organicWave(x, 2.0, 0.025);
      const botY = contBot + cRoot + organicWave(x, 3.0, 0.02);

      rightSedPts.push({{ x, y: topY - 5 }});
      rightTopPts.push({{ x, y: topY }});
      rightMidPts.push({{ x, y: (topY + botY) * 0.52 }});
      rightBotPts.push({{ x, y: botY }});
    }}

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

      ctx.fillStyle = "#fde047";
      ctx.beginPath();
      ctx.ellipse(midX - 105, contTop + 2, 24, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(midX + 105, contTop + 2, 24, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();

      // Listric Thrust Faults: Hanging wall (sisi dalam pegunungan) terdorong naik (up-dip) ke arah foreland
      [-1, 1].forEach(side => {{
        [25, 50, 75].forEach(dist => {{
          const bx = midX + side * dist;
          const by = contTop - uplift * 0.65 * Math.exp(-Math.pow(dist / 48, 2)) - getThrustBlockOffset(dist - 2, progress);
          const midFaultX = bx - side * 8;
          const midFaultY = (by + contBot) * 0.5;
          const endFaultX = bx - side * 22;
          const endFaultY = contBot + root * 0.45;
          drawGeologicFault(
            [{{ x: bx, y: by }}, {{ x: midFaultX, y: midFaultY }}, {{ x: endFaultX, y: endFaultY }}],
            "reverse",
            1.75
          );
        }});
      }});

      const peakMtn = uplift * 0.65 + getThrustBlockOffset(1, progress);
      ctx.fillStyle = "#334155";
      ctx.strokeStyle = "#fde047";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(midX - 4, contTop - peakMtn);
      ctx.quadraticCurveTo(midX + 6, (contTop + contBot)/2, midX - 2, contBot + root);
      ctx.lineTo(midX + 4, contBot + root);
      ctx.quadraticCurveTo(midX + 12, (contTop + contBot)/2, midX + 4, contTop - peakMtn);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      spawnQuake(midX + (Math.random() - 0.5) * 45, contTop + 15);
      drawLabel("Listric Fold-Thrust Belt (Uplift)", midX - 50, contTop - uplift * 0.55, midX - 95, h * 0.13, "right");
      drawLabel("Suture & Ophiolite Obduction", midX, contTop - peakMtn, midX + 70, h * 0.13, "left");
      drawLabel("Foreland Molasse Strata", midX + 105, contTop + 2, midX + 135, h * 0.25, "left");
      drawLabel("Isostatic Crustal Root", midX, contBot + root * 0.85, midX + 80, contBot + root * 0.85 + 8, "left");
    }}

    drawArrow(45, h * 0.25, 105, h * 0.25);
    drawArrow(w - 45, h * 0.25, w - 105, h * 0.25);
  }}

  for (let i = magmaBubbles.length - 1; i >= 0; i--) {{
    let p = magmaBubbles[i];
    if (PLAYING) p.y += p.vy;
    ctx.fillStyle = "#fde047";
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
    ctx.fill();
    if (p.y <= p.yEnd) magmaBubbles.splice(i, 1);
  }}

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

  ctx.restore();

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

components.html(html_code, height=645)
