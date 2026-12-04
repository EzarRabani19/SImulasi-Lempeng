import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(
    page_title="Simulasi Tektonik Lempeng",
    page_icon="🌋",
    layout="wide"
)

st.title("Simulasi Penampang Tektonik Lempeng (Divergen & Konvergen)")
st.markdown("Visualisasi model kinematik dan struktur kerak bumi berdasarkan jenis batas lempeng, kecepatan relatif, dan evolusi waktu geologi.")

# --- SIDEBAR KONTROL ---
st.sidebar.header("Parameter Simulasi")

mode = st.sidebar.selectbox(
    "1. Jenis Batas Lempeng",
    [
        "Divergen (Seafloor Spreading)",
        "Konvergen: Subduksi (Samudra - Benua)",
        "Konvergen: Subduksi (Samudra - Samudra)",
        "Konvergen: Kolisi (Benua - Benua)"
    ]
)

speed = st.sidebar.slider(
    "2. Kecepatan Relatif Lempeng (cm/tahun)",
    min_value=1.0,
    max_value=15.0,
    value=5.0,
    step=0.5
)

time_myr = st.sidebar.slider(
    "3. Evolusi Waktu Geologi (Juta Tahun)",
    min_value=0.0,
    max_value=20.0,
    value=8.0,
    step=0.5
)

sub_angle_deg = 35
if "Subduksi" in mode:
    sub_angle_deg = st.sidebar.slider(
        "4. Sudut Penunjaman / Dip Slab (°)",
        min_value=15,
        max_value=65,
        value=35,
        step=5
    )

show_convection = st.sidebar.checkbox("Tampilkan Arus Konveksi Astenosfer", value=True)
show_quakes = st.sidebar.checkbox("Tampilkan Hiposentrum Gempa", value=True)

# Kalkulasi pergeseran total (1 cm/tahun = 10 km / Juta Tahun)
displacement_km = min(speed * time_myr, 140.0)

# --- RENDER GRAFIK PENAMPANG ---
fig, ax = plt.subplots(figsize=(12, 6))
fig.patch.set_facecolor("#0f172a")
ax.set_facecolor("#020617")

X_MIN, X_MAX = -200, 200
Y_MIN, Y_MAX = -160, 75
ax.set_xlim(X_MIN, X_MAX)
ax.set_ylim(Y_MIN, Y_MAX)

# Lapisan Astenosfer / Mantel Atas
ax.axhspan(Y_MIN, -20, color="#c2410c", alpha=0.85)
ax.axhspan(Y_MIN, -80, color="#9a3412", alpha=0.65)
ax.text(-190, -145, "ASTENOSFER / MANTEL ATAS (ρ ≈ 3.3 g/cm³)", color="#fed7aa", fontsize=8.5, fontweight="bold")

np.random.seed(42)  # Konsistensi posisi titik gempa per parameter

# 1. DIVERGEN
if mode == "Divergen (Seafloor Spreading)":
    ax.axhspan(-25, 8, color="#0284c7", alpha=0.45)
    ax.text(-190, 2, "Muka Air Laut", color="#7dd3fc", fontsize=8)

    half_gap = displacement_km * 0.55
    left_edge = -half_gap
    right_edge = half_gap

    # Kerak Samudra Lama
    ax.fill_between([X_MIN, left_edge], -22, -5, color="#334155", edgecolor="#64748b", lw=1.2)
    ax.fill_between([right_edge, X_MAX], -22, -5, color="#334155", edgecolor="#64748b", lw=1.2)

    # Pembentukan Kerak Baru & Intrusi Magma di Mid-Ocean Ridge
    if half_gap > 1:
        ridge_x = np.linspace(left_edge, right_edge, 150)
        ridge_top = -5 + 7.5 * np.exp(-(ridge_x / (half_gap * 0.45 + 2)) ** 2)
        ax.fill_between(ridge_x, -45, ridge_top, color="#f97316")
        ax.fill_between(ridge_x, ridge_top - 4.5, ridge_top, color="#475569", edgecolor="#94a3b8", lw=0.8)
        ax.text(0, ridge_top.max() + 3, "Mid-Ocean Ridge", color="#fdba74", fontsize=8.5, ha="center", fontweight="bold")

    if show_quakes and half_gap > 2:
        n_q = int(speed * 1.5)
        qx = np.random.uniform(-half_gap * 0.35, half_gap * 0.35, n_q)
        qy = np.random.uniform(-22, -4, n_q)
        ax.scatter(qx, qy, color="#ef4444", s=45, zorder=6, edgecolors="white", lw=0.6, label="Gempa Dangkal (<30 km)")

    ax.annotate("", xy=(-150, 22), xytext=(-80, 22), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))
    ax.annotate("", xy=(150, 22), xytext=(80, 22), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))

    summary_title = "Mekanisme Divergen (Pemekaran Lantai Samudra)"
    summary_text = (
        f"Dalam kurun **{time_myr:.1f} juta tahun** dengan kecepatan **{speed:.1f} cm/tahun**, lempeng telah bergeser "
        f"sejauh **{displacement_km:.1f} km**. Dekompresi pada zona rekahan memicu *partial melting* mantel sehingga "
        "magma basaltik naik membentuk kerak samudra baru dan aktivitas gempa dangkal."
    )

# 2. KONVERGEN: SUBDUKSI (SAMUDRA - BENUA)
elif mode == "Konvergen: Subduksi (Samudra - Benua)":
    ax.fill_between([X_MIN, 12], -35, 8, color="#0284c7", alpha=0.45)

    # Kerak Benua (Kanan)
    cont_x = np.linspace(0, X_MAX, 180)
    arc_height = (displacement_km / 140.0) * 32.0
    trench_dip = (displacement_km / 140.0) * 10.0 * np.exp(-((cont_x - 4) / 8.0) ** 2)
    cont_top = 5 - trench_dip + arc_height * np.exp(-((cont_x - 65) / 22.0) ** 2)
    ax.fill_between(cont_x, -35, cont_top, color="#854d0e", edgecolor="#ca8a04", lw=1.2)
    ax.text(120, -18, "KERAK BENUA\n(ρ ≈ 2.7 g/cm³)", color="#fef08a", fontsize=8.5, ha="center", fontweight="bold")

    # Kerak Samudra (Kiri) + Slab Menunjam
    sub_rad = np.radians(sub_angle_deg)
    sub_len = displacement_km * 1.25
    ax.fill_between([X_MIN, 0], -22, -5, color="#334155", edgecolor="#64748b", lw=1.2)
    ax.text(-110, -15, "KERAK SAMUDRA\n(ρ ≈ 3.0 g/cm³)", color="#cbd5e1", fontsize=8.5, ha="center", fontweight="bold")

    if sub_len > 1:
        end_x = sub_len * np.cos(sub_rad)
        end_y = -5 - sub_len * np.sin(sub_rad)
        slab_x = np.array([0, end_x, end_x, 0])
        slab_y = np.array([-5, end_y, end_y - 17, -22])
        ax.fill(slab_x, slab_y, color="#334155", edgecolor="#64748b", lw=1.2)

        # Partial melting & Busur Vulkanik saat slab mencapai kedalaman > 60 km
        if abs(end_y) > 45:
            melt_x = 65
            melt_y = -5 - melt_x * np.tan(sub_rad)
            ax.fill([melt_x - 8, melt_x + 8, melt_x + 2, melt_x - 2],
                    [melt_y, melt_y, 5 + arc_height, 5 + arc_height],
                    color="#f97316", alpha=0.9)
            ax.text(65, 5 + arc_height + 4, "Busur Gunung Api", color="#fdba74", fontsize=8.5, ha="center", fontweight="bold")

        if show_quakes:
            n_q = int(speed * 2.0)
            t_rand = np.random.uniform(0.05, 1.0, n_q)
            qx = t_rand * end_x
            qy = -8 - t_rand * (sub_len * np.sin(sub_rad))
            ax.scatter(qx, qy, color="#ef4444", s=45, zorder=6, edgecolors="white", lw=0.6, label="Zona Gempa Benioff")

    ax.annotate("", xy=(-55, 22), xytext=(-125, 22), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))
    ax.annotate("", xy=(55, 22), xytext=(125, 22), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))

    summary_title = "Mekanisme Konvergen: Subduksi (Samudra - Benua)"
    summary_text = (
        f"Kerak samudra yang lebih padat menunjam dengan sudut **{sub_angle_deg}°** di bawah kerak benua sejauh "
        f"**{displacement_km:.1f} km**. Dehidrasi mineral pada kedalaman tertentu menurunkan titik leleh mantel di atasnya "
        "dan membentuk busur magmatik kontinental serta zona kegempaan Benioff."
    )

# 3. KONVERGEN: SUBDUKSI (SAMUDRA - SAMUDRA)
elif mode == "Konvergen: Subduksi (Samudra - Samudra)":
    ax.axhspan(-30, 8, color="#0284c7", alpha=0.45)

    # Kerak Samudra Overriding (Kanan)
    over_x = np.linspace(0, X_MAX, 180)
    island_height = (displacement_km / 140.0) * 26.0
    over_top = -5 + island_height * np.exp(-((over_x - 60) / 16.0) ** 2)
    ax.fill_between(over_x, -22, over_top, color="#334155", edgecolor="#64748b", lw=1.2)

    # Kerak Samudra Subducting (Kiri)
    sub_rad = np.radians(sub_angle_deg)
    sub_len = displacement_km * 1.25
    ax.fill_between([X_MIN, 0], -22, -5, color="#1e293b", edgecolor="#64748b", lw=1.2)

    if sub_len > 1:
        end_x = sub_len * np.cos(sub_rad)
        end_y = -5 - sub_len * np.sin(sub_rad)
        slab_x = np.array([0, end_x, end_x, 0])
        slab_y = np.array([-5, end_y, end_y - 17, -22])
        ax.fill(slab_x, slab_y, color="#1e293b", edgecolor="#64748b", lw=1.2)

        if abs(end_y) > 45:
            melt_x = 60
            melt_y = -5 - melt_x * np.tan(sub_rad)
            ax.fill([melt_x - 6, melt_x + 6, melt_x + 1.5, melt_x - 1.5],
                    [melt_y, melt_y, -5 + island_height, -5 + island_height],
                    color="#f97316", alpha=0.9)
            ax.text(60, -5 + island_height + 15, "Busur Kepulauan Vulkanik\n(Island Arc)", color="#fdba74", fontsize=8.5, ha="center", fontweight="bold")

        if show_quakes:
            n_q = int(speed * 2.0)
            t_rand = np.random.uniform(0.05, 1.0, n_q)
            qx = t_rand * end_x
            qy = -8 - t_rand * (sub_len * np.sin(sub_rad))
            ax.scatter(qx, qy, color="#ef4444", s=45, zorder=6, edgecolors="white", lw=0.6, label="Zona Gempa Benioff")

    ax.annotate("", xy=(-55, 22), xytext=(-125, 22), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))
    ax.annotate("", xy=(55, 22), xytext=(125, 22), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))

    summary_title = "Mekanisme Konvergen: Subduksi (Samudra - Samudra)"
    summary_text = (
        f"Lempeng samudra yang lebih tua dan dingin menunjam di bawah lempeng samudra yang lebih muda dengan dip **{sub_angle_deg}°**. "
        "Aktivitas magmatisme bawah laut membangun deretan gunung api yang muncul ke permukaan sebagai **Busur Kepulauan (Island Arc)**."
    )

# 4. KONVERGEN: KOLISI (BENUA - BENUA)
else:
    uplift = (displacement_km / 140.0) * 45.0
    crustal_root = (displacement_km / 140.0) * 45.0

    x_left = np.linspace(X_MIN, 0, 150)
    top_left = 5 + uplift * np.exp(-(x_left / 38.0) ** 2)
    bot_left = -35 - crustal_root * np.exp(-(x_left / 38.0) ** 2)
    ax.fill_between(x_left, bot_left, top_left, color="#854d0e", edgecolor="#ca8a04", lw=1.2)

    x_right = np.linspace(0, X_MAX, 150)
    top_right = 5 + uplift * np.exp(-(x_right / 38.0) ** 2)
    bot_right = -35 - crustal_root * np.exp(-(x_right / 38.0) ** 2)
    ax.fill_between(x_right, bot_right, top_right, color="#713f12", edgecolor="#ca8a04", lw=1.2)

    # Zona Sutura / Sesar Naik
    ax.plot([0, 0], [-35 - crustal_root, 5 + uplift], color="#fef08a", ls="--", lw=1.5, label="Zona Sutura")
    if uplift > 5:
        ax.text(0, 5 + uplift + 4, "Pegunungan Lipatan (Orogenesa)", color="#fde047", fontsize=8.5, ha="center", fontweight="bold")

    if show_quakes and displacement_km > 2:
        n_q = int(speed * 2.0)
        qx = np.random.uniform(-35, 35, n_q)
        qy = np.random.uniform(-35 - crustal_root * 0.6, 5 + uplift * 0.4, n_q)
        ax.scatter(qx, qy, color="#ef4444", s=45, zorder=6, edgecolors="white", lw=0.6, label="Gempa Kerak Dangkal-Menengah")

    ax.annotate("", xy=(-55, 32), xytext=(-125, 32), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))
    ax.annotate("", xy=(55, 32), xytext=(125, 32), arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2.5))

    summary_title = "Mekanisme Konvergen: Kolisi (Benua - Benua)"
    summary_text = (
        f"Kedua kerak benua memiliki daya apung tinggi (ρ ≈ 2.7 g/cm³) sehingga menahan penunjaman. "
        f"Pemendekan kerak sejauh **{displacement_km:.1f} km** menghasilkan penebalan kerak (*crustal root*) dan pengangkatan pegunungan lipatan tinggi."
    )

# Arus Konveksi Astenosfer
if show_convection:
    theta = np.linspace(0, 2 * np.pi, 100)
    for cx, direction in [(-95, -1 if "Divergen" in mode else 1), (95, 1 if "Divergen" in mode else -1)]:
        cy, rx, ry = -85, 55, 32
        ax.plot(cx + rx * np.cos(theta), cy + ry * np.sin(theta), color="#fed7aa", ls=":", alpha=0.45, lw=1.5)
        ax.annotate(
            "",
            xy=(cx + (15 * direction), cy + ry),
            xytext=(cx - (15 * direction), cy + ry),
            arrowprops=dict(arrowstyle="->", color="#fdba74", lw=1.8, alpha=0.8)
        )

ax.tick_params(colors="#94a3b8", labelsize=9)
ax.set_xlabel("Jarak Horizontal (km)", color="#cbd5e1", fontsize=10)
ax.set_ylabel("Kedalaman / Elevasi (km)", color="#cbd5e1", fontsize=10)
ax.set_title(
    f"{mode}  |  t = {time_myr:.1f} Ma  |  v = {speed:.1f} cm/thn  |  Δx = {displacement_km:.1f} km",
    color="#f8fafc", fontsize=11.5, fontweight="bold", pad=12
)
ax.grid(True, linestyle="--", alpha=0.15, color="#94a3b8")

st.pyplot(fig)

# --- RINGKASAN ANALISIS GEOLOGI ---
st.subheader(summary_title)
st.info(summary_text)
