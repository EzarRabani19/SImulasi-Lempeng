import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
from scipy.ndimage import uniform_filter, median_filter

st.set_page_config(page_title="High-Res ML Well Log Digitizer", layout="wide")
st.title("High-Resolution ML Well Log Digitizer")
st.caption("2x Sub-Pixel Super-Resolution + K-Means Pixel Classification + Sub-Pixel Centroid Viterbi Tracer.")

def numpy_kmeans(features, n_clusters=4, max_iter=25, seed=42):
    rng = np.random.default_rng(seed)
    n_samples, n_features = features.shape

    if n_samples > 20000:
        sample_idx = rng.choice(n_samples, size=20000, replace=False)
        train_data = features[sample_idx]
    else:
        train_data = features

    lum = train_data[:, 3]
    quantiles = np.linspace(0.05, 0.95, n_clusters)
    centers = np.zeros((n_clusters, n_features), dtype=np.float32)
    for k, q in enumerate(quantiles):
        idx = int(np.argmin(np.abs(lum - np.quantile(lum, q))))
        centers[k] = train_data[idx]

    for _ in range(max_iter):
        dists = np.linalg.norm(train_data[:, None, :] - centers[None, :, :], axis=2)
        labels_train = np.argmin(dists, axis=1)

        new_centers = np.copy(centers)
        for k in range(n_clusters):
            cluster_pts = train_data[labels_train == k]
            if len(cluster_pts) > 0:
                new_centers[k] = cluster_pts.mean(axis=0)

        if np.allclose(centers, new_centers, atol=1e-4):
            centers = new_centers
            break
        centers = new_centers

    full_dists = np.linalg.norm(features[:, None, :] - centers[None, :, :], axis=2)
    full_labels = np.argmin(full_dists, axis=1)
    return full_labels, centers, full_dists

def ml_digitize_highres(img_pil, crop_box, continuity_weight, smooth_win, upscale_factor=2):
    cropped = img_pil.crop(crop_box).convert("RGB")
    orig_w, orig_h = cropped.size

    # 1. Super-Resolution Bicubic Upsampling agar lekukan tipis & spike terbaca sub-pixel
    hi_w = orig_w * upscale_factor
    hi_h = orig_h * upscale_factor
    cropped_hi = cropped.resize((hi_w, hi_h), resample=Image.Resampling.BICUBIC)

    arr = np.array(cropped_hi, dtype=np.float32) / 255.0
    h, w, _ = arr.shape

    # 2. Ekstraksi Fitur Multi-Skala
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    local_mean = uniform_filter(gray, size=7 * upscale_factor)
    local_contrast = gray - local_mean

    v_density = uniform_filter(1.0 - gray, size=(25 * upscale_factor, 1))
    h_density = uniform_filter(1.0 - gray, size=(1, 25 * upscale_factor))

    features = np.stack([
        arr[:, :, 0],
        arr[:, :, 1],
        arr[:, :, 2],
        gray,
        local_contrast,
        v_density,
        h_density
    ], axis=-1).reshape(-1, 7)

    # 3. K-Means Pixel Classification
    labels, centers, full_dists = numpy_kmeans(features, n_clusters=4)

    curve_scores = -centers[:, 3] - 1.6 * centers[:, 4] - 0.5 * (centers[:, 5] + centers[:, 6])
    curve_cluster = int(np.argmax(curve_scores))

    dist_to_curve = full_dists[:, curve_cluster]
    prob_map = np.exp(-dist_to_curve * 4.5).reshape(h, w)
    ml_mask = (labels.reshape(h, w) == curve_cluster).astype(np.uint8)

    border_px = 3 * upscale_factor
    if w > border_px * 3:
        prob_map[:, :border_px] = 0.0
        prob_map[:, -border_px:] = 0.0
        ml_mask[:, :border_px] = 0
        ml_mask[:, -border_px:] = 0

    # 4. Viterbi Dynamic Programming (dengan jendela langkah lebar untuk menangkap spike tajam)
    cost_matrix = -prob_map
    dp = np.zeros((h, w), dtype=np.float32)
    backtrack = np.zeros((h, w), dtype=np.int32)
    dp[0, :] = cost_matrix[0, :]

    max_step = max(12, int(w * 0.22))

    for y in range(1, h):
        prev_dp = dp[y - 1, :]
        for x in range(w):
            x_start = max(0, x - max_step)
            x_end = min(w, x + max_step + 1)
            candidates = np.arange(x_start, x_end)

            trans_penalty = continuity_weight * (np.abs(candidates - x) / float(w)) ** 1.8
            total_costs = prev_dp[candidates] + trans_penalty

            best_idx = int(np.argmin(total_costs))
            dp[y, x] = cost_matrix[y, x] + total_costs[best_idx]
            backtrack[y, x] = candidates[best_idx]

    x_path = np.zeros(h, dtype=int)
    x_path[-1] = int(np.argmin(dp[-1, :]))
    for y in range(h - 2, -1, -1):
        x_path[y] = backtrack[y + 1, x_path[y + 1]]

    # 5. Sub-Pixel Refinement (Center of Mass probabilitas di sekitar jalur Viterbi)
    x_subpixel = np.zeros(h, dtype=float)
    radius = 3 * upscale_factor
    for y in range(h):
        cx = x_path[y]
        x0 = max(0, cx - radius)
        x1 = min(w, cx + radius + 1)
        weights = prob_map[y, x0:x1] ** 2
        w_sum = np.sum(weights)
        if w_sum > 1e-6:
            xs = np.arange(x0, x1, dtype=float)
            x_subpixel[y] = np.sum(xs * weights) / w_sum
        else:
            x_subpixel[y] = float(cx)

    if smooth_win > 1:
        k_s = int(smooth_win)
        if k_s % 2 == 0:
            k_s += 1
        x_final = median_filter(x_subpixel, size=k_s)
    else:
        x_final = x_subpixel

    return cropped_hi, prob_map, x_final, (h, w)

def build_las_2(depths, values, well_name, curve_name, unit, step):
    lines = [
        "~VERSION INFORMATION",
        " VERS.                  2.0 : CWLS LOG ASCII STANDARD - VERSION 2.0",
        " WRAP.                   NO : ONE LINE PER DEPTH STEP",
        "~WELL INFORMATION",
        f" STRT.M        {depths[0]:10.4f} : START DEPTH",
        f" STOP.M        {depths[-1]:10.4f} : STOP DEPTH",
        f" STEP.M        {step:10.4f} : STEP",
        " NULL.           -999.2500 : NULL VALUE",
        f" WELL.         {well_name:<12} : WELL NAME",
        "~CURVE INFORMATION",
        " DEPT.M                     : DEPTH",
        f" {curve_name:<10}.{unit:<15} : HIGH-RES ML DIGITIZED CURVE",
        "~ASCII LOG DATA"
    ]
    for d, v in zip(depths, values):
        lines.append(f" {d:10.4f} {v:10.4f}")
    return "\n".join(lines)

with st.sidebar:
    st.header("1. Upload Gambar Log")
    uploaded_file = st.file_uploader("Upload gambar well log (PNG/JPG)", type=["png", "jpg", "jpeg"])

    st.header("2. Skala Track & Kedalaman")
    well_name = st.text_input("Nama Sumur", value="WELL-01")
    curve_name = st.text_input("Nama Kurva", value="GR")
    curve_unit = st.text_input("Satuan Kurva", value="API")

    c_s1, c_s2 = st.columns(2)
    with c_s1:
        scale_left = st.number_input("Skala Kiri", value=0.0, step=10.0)
        top_depth = st.number_input("Top Depth (m)", value=1500.0, step=10.0)
    with c_s2:
        scale_right = st.number_input("Skala Kanan", value=150.0, step=10.0)
        base_depth = st.number_input("Base Depth (m)", value=1600.0, step=10.0)

    sample_step = st.number_input(
        "Resolusi Sampling Output (m)",
        value=0.05,
        min_value=0.005,
        max_value=1.0,
        step=0.01,
        format="%.3f",
        help="Semakin kecil (misal 0.02 - 0.05 m), semakin rapat titik data yang diekspor."
    )

    st.header("3. Detail & Akurasi ML Tracer")
    upscale_factor = st.selectbox("Super-Resolution Upsampling", [1, 2, 3], index=1, help="2x atau 3x membuat deteksi lekukan tajam jauh lebih detail.")
    continuity_weight = st.slider(
        "Kekakuan Kontinuitas Kurva",
        min_value=0.1,
        max_value=5.0,
        value=0.6,
        step=0.1,
        help="Nilai kecil (0.4 - 0.8) menangkap spike tajam/thin beds; nilai besar meredam lonjakan."
    )
    smooth_win = st.slider("Smoothing Tambahan (1 = Tanpa Smoothing)", 1, 11, 1, step=2)

if uploaded_file is not None:
    img_pil = Image.open(uploaded_file)
    img_w, img_h = img_pil.size

    st.subheader("Langkah 1: Posisikan Kotak Merah Tepat di Dalam 1 Track Kurva")
    col_sl1, col_sl2, col_sl3, col_sl4 = st.columns(4)
    with col_sl1:
        x_left_pct = st.slider("Kiri Track (%)", 0.0, 98.0, 16.5, step=0.25)
    with col_sl2:
        x_right_pct = st.slider("Kanan Track (%)", 2.0, 100.0, 35.0, step=0.25)
    with col_sl3:
        y_top_pct = st.slider("Atas Track (Bawah Header, %)", 0.0, 98.0, 10.5, step=0.25)
    with col_sl4:
        y_bot_pct = st.slider("Bawah Track (%)", 2.0, 100.0, 98.0, step=0.25)

    left_px = int(img_w * min(x_left_pct, x_right_pct - 1.0) / 100.0)
    right_px = int(img_w * max(x_right_pct, x_left_pct + 1.0) / 100.0)
    top_px = int(img_h * min(y_top_pct, y_bot_pct - 1.0) / 100.0)
    bot_px = int(img_h * max(y_bot_pct, y_top_pct + 1.0) / 100.0)

    col_prev, col_res = st.columns([1, 2.5])

    with col_prev:
        st.markdown("**Preview Area Crop (Kotak Merah)**")
        fig_prev, ax_prev = plt.subplots(figsize=(4.5, 8), dpi=150)
        ax_prev.imshow(img_pil)
        rect = patches.Rectangle(
            (left_px, top_px),
            right_px - left_px,
            bot_px - top_px,
            linewidth=1.5,
            edgecolor="red",
            facecolor="none"
        )
        ax_prev.add_patch(rect)
        ax_prev.set_title("Area Crop Track", fontsize=9)
        ax_prev.axis("off")
        st.pyplot(fig_prev)

    with col_res:
        st.markdown("**Hasil Digitasi High-Resolution (Sub-Pixel ML)**")
        with st.spinner("Memproses Super-Resolution & Sub-Pixel Viterbi Tracing..."):
            cropped_hi, prob_map, x_final, (crop_h, crop_w) = ml_digitize_highres(
                img_pil=img_pil,
                crop_box=(left_px, top_px, right_px, bot_px),
                continuity_weight=continuity_weight,
                smooth_win=smooth_win,
                upscale_factor=upscale_factor
            )

        x_norm = np.clip(x_final / max(1.0, float(crop_w - 1)), 0.0, 1.0)
        curve_vals = scale_left + x_norm * (scale_right - scale_left)

        pixel_depths = np.linspace(top_depth, base_depth, crop_h)
        target_depths = np.arange(top_depth, base_depth + sample_step * 0.5, sample_step)
        resampled_vals = np.interp(target_depths, pixel_depths, curve_vals)

        # Kontrol Zoom Interval Kedalaman untuk inspeksi detail tinggi
        z_col1, z_col2 = st.columns(2)
        with z_col1:
            zoom_top = st.number_input("Zoom Top Depth (m)", value=float(top_depth), min_value=float(top_depth), max_value=float(base_depth), step=5.0)
        with z_col2:
            zoom_base = st.number_input("Zoom Base Depth (m)", value=float(base_depth), min_value=float(top_depth), max_value=float(base_depth), step=5.0)

        fig_out, axes = plt.subplots(1, 3, figsize=(12, 9), dpi=200)

        # Konversi batas zoom kedalaman ke indeks piksel Y
        y_zoom_top = int(np.interp(zoom_top, [top_depth, base_depth], [0, crop_h - 1]))
        y_zoom_bot = int(np.interp(zoom_base, [top_depth, base_depth], [0, crop_h - 1]))
        if y_zoom_bot <= y_zoom_top:
            y_zoom_top, y_zoom_bot = 0, crop_h - 1

        axes[0].imshow(cropped_hi, aspect="auto")
        axes[0].plot(x_final, np.arange(crop_h), color="red", linewidth=1.0, alpha=0.9, label="Sub-Pixel ML")
        axes[0].set_ylim(y_zoom_bot, y_zoom_top)
        axes[0].set_title("1. Overlay High-Res", fontsize=9.5, fontweight="bold")
        axes[0].legend(loc="lower right", fontsize=8)

        axes[1].imshow(prob_map, cmap="inferno", aspect="auto")
        axes[1].set_ylim(y_zoom_bot, y_zoom_top)
        axes[1].set_title("2. ML Probability Map", fontsize=9.5, fontweight="bold")
        axes[1].set_yticks([])

        axes[2].plot(resampled_vals, target_depths, color="#154360", linewidth=1.0)
        axes[2].set_ylim(zoom_base, zoom_top)
        axes[2].set_xlim(min(scale_left, scale_right), max(scale_left, scale_right))
        axes[2].grid(True, which="both", linestyle="--", linewidth=0.4, alpha=0.6)
        axes[2].set_title(f"3. {curve_name} ({curve_unit}) - Step {sample_step}m", fontsize=9.5, fontweight="bold")
        axes[2].set_ylabel("Depth (m)")

        plt.tight_layout()
        st.pyplot(fig_out)

    st.subheader("Langkah 2: Download Hasil Digitasi High-Res")
    df_export = pd.DataFrame({
        "DEPTH": np.round(target_depths, 4),
        curve_name: np.round(resampled_vals, 4)
    })

    c_d1, c_d2 = st.columns(2)
    with c_d1:
        st.download_button(
            label=f"Download {curve_name} (.CSV - {len(df_export)} titik)",
            data=df_export.to_csv(index=False).encode("utf-8"),
            file_name=f"{well_name}_{curve_name}_HighRes.csv",
            mime="text/csv"
        )
    with c_d2:
        las_text = build_las_2(target_depths, resampled_vals, well_name, curve_name, curve_unit, sample_step)
        st.download_button(
            label=f"Download {curve_name} (.LAS 2.0)",
            data=las_text.encode("utf-8"),
            file_name=f"{well_name}_{curve_name}_HighRes.las",
            mime="text/plain"
        )
else:
    st.info("Upload gambar wireline well log di sidebar kiri untuk memulai digitasi High-Resolution.")
