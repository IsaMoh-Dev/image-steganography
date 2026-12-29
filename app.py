"""The Invisible Message: a Streamlit image steganography dashboard."""

from __future__ import annotations

import io
import hashlib

import pandas as pd
import streamlit as st
import altair as alt
from PIL import Image

from steganography import capacity_bytes, compare_images, decode_message, encode_message, open_rgb_image, png_bytes

st.set_page_config(page_title="The Invisible Message", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --ink:#edf2ff; --muted:#92a0bd; --line:rgba(154,173,220,.14); --panel:#111a2b; --accent:#8b7cff; --mint:#68e0c0; }
.stApp { background: radial-gradient(ellipse at 78% -15%, #26345b 0%, transparent 42%), linear-gradient(145deg,#090e19,#0d1422 55%,#101827); color:var(--ink); font-family:'DM Sans',sans-serif; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#101929,#0b111d); border-right:1px solid var(--line); }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.035em; }
h1 { font-size:2.6rem !important; margin-bottom:.25rem !important; }
.hero { padding:1.3rem 0 1.2rem; animation:rise .45s ease-out; }
.eyebrow { color:var(--mint); text-transform:uppercase; letter-spacing:.16em; font-size:.72rem; font-weight:700; margin-bottom:.6rem; }
.subtle { color:var(--muted); font-size:1.02rem; }
.card { background:linear-gradient(145deg,rgba(24,36,58,.93),rgba(15,24,39,.95)); border:1px solid var(--line); border-radius:18px; padding:1.25rem 1.35rem; box-shadow:0 14px 42px rgba(0,0,0,.13); }
.metric-label { color:var(--muted); font-size:.78rem; font-weight:600; text-transform:uppercase; letter-spacing:.09em; }
.metric-value { font:600 1.65rem 'Space Grotesk',sans-serif; margin-top:.35rem; }
.stButton>button,.stDownloadButton>button { border-radius:11px; border:1px solid rgba(139,124,255,.45); background:linear-gradient(120deg,#7968ee,#9b6ff1); color:white; font-weight:700; min-height:2.8rem; box-shadow:0 8px 22px rgba(122,102,235,.18); transition:transform .15s,filter .15s; }
.stButton>button:hover,.stDownloadButton>button:hover { transform:translateY(-1px); filter:brightness(1.1); }
[data-testid="stFileUploader"] section { border:1px dashed rgba(145,158,201,.4); border-radius:15px; background:rgba(15,24,39,.55); }
.st-key-encode-message textarea,.st-key-decoded-message-display textarea { background-color:#111a2b !important; color:#edf2ff !important; -webkit-text-fill-color:#edf2ff !important; caret-color:#68e0c0; }
.st-key-encode-message textarea::placeholder { color:#92a0bd !important; opacity:1; }
.st-key-encode-message label,.st-key-decoded-message-display label { color:#edf2ff !important; }
.st-key-decoded-message-display textarea:disabled { opacity:1; }
[data-testid="stMetric"] { background:linear-gradient(145deg,rgba(24,36,58,.93),rgba(15,24,39,.95)); border:1px solid var(--line); padding:1rem 1.15rem; border-radius:16px; }
[data-testid="stMetricLabel"] { color:var(--muted); }
.stTabs [data-baseweb="tab-list"] { gap:.45rem; background:rgba(11,17,29,.7); border-radius:12px; padding:.3rem; }
.stTabs [data-baseweb="tab"] { border-radius:9px; }
div[data-testid="stProgressBar"] > div > div { background:linear-gradient(90deg,#68e0c0,#8b7cff); }
@keyframes rise { from {opacity:0;transform:translateY(7px)} to {opacity:1;transform:translateY(0)} }
@media (max-width:700px) { h1 {font-size:2rem !important;} .card {padding:1rem;} }
</style>
""", unsafe_allow_html=True)

if "encoded_png" not in st.session_state:
    st.session_state.encoded_png = None
if "encoded_message" not in st.session_state:
    st.session_state.encoded_message = ""
st.session_state.setdefault("encoded_signature", None)
st.session_state.setdefault("decoded_message", None)
st.session_state.setdefault("decoded_signature", None)
st.session_state.setdefault("experiment_rows", [])
st.session_state.setdefault("experiment_signature", None)


def image_signature(image: Image.Image) -> tuple[tuple[int, int], str]:
    """Identify image content across Streamlit reruns."""
    pixels = image.convert("RGB")
    return pixels.size, hashlib.sha256(pixels.tobytes()).hexdigest()

with st.sidebar:
    st.markdown("<div style='padding:1.05rem .3rem 1.25rem'><div style='font-size:1.8rem;color:#8b7cff'>◈</div><div style='font:700 1.12rem Space Grotesk'>INVISIBLE MESSAGE</div><div style='color:#92a0bd;font-size:.8rem;margin-top:.25rem'>IMAGE STEGANOGRAPHY LAB</div></div>", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("<div class='metric-label'>METHOD</div><div style='margin:.45rem 0 1rem'>RGB Least Significant Bit</div><div class='metric-label'>OUTPUT</div><div style='margin:.45rem 0'>Lossless PNG</div>", unsafe_allow_html=True)
    st.caption("A small pixel change. Hidden text, not encryption.")

page = st.segmented_control(
    "Workspace",
    options=["Encode", "Decode", "Analysis"],
    format_func=lambda item: {
        "Encode": ":material/lock: Encode",
        "Decode": ":material/lock_open: Decode",
        "Analysis": ":material/analytics: Analysis",
    }[item],
    default="Encode",
    required=True,
    key="workspace-navigation",
    label_visibility="collapsed",
    width="stretch",
    wrap=True,
)

st.markdown("<div class='hero'><div class='eyebrow'>Digital image security · mini project</div><h1>The Invisible Message</h1><div class='subtle'>Hide a message in plain sight, then measure the visual impact.</div></div>", unsafe_allow_html=True)

def uploader(key: str):
    file = st.file_uploader("Choose a color image", type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"], key=key)
    if file is None:
        return None
    try:
        return open_rgb_image(file)
    except ValueError as exc:
        st.error(str(exc))
        return None

if page == "Encode":
    st.subheader("Encode a message")
    st.write("Choose an image and add a UTF-8 message. The encoded image is saved as PNG to preserve its hidden bits.")
    col1, col2 = st.columns([1.03, .97], gap="large")
    with col1:
        original = uploader("encode-image")
        message = st.text_area("Secret message", height=145, placeholder="Write the message you want to hide…", max_chars=100000, key="encode-message")
        current_signature = (image_signature(original), message) if original and message else None
        if st.session_state.encoded_signature != current_signature:
            st.session_state.encoded_png = None
            st.session_state.encoded_message = ""
            st.session_state.pop("encoded_original", None)
            st.session_state.encoded_signature = None
        if original:
            cap = capacity_bytes(original)
            st.info(f"Available payload: **{cap:,} bytes** · {original.width:,} × {original.height:,} pixels")
        if original and message:
            st.progress(min(len(message.encode("utf-8")) / max(capacity_bytes(original), 1), 1.0), text=f"{len(message.encode('utf-8')):,} / {capacity_bytes(original):,} UTF-8 bytes")
        if st.button("✦  Encode message", width="stretch", disabled=original is None):
            try:
                stego = encode_message(original, message)
                st.session_state.encoded_png = png_bytes(stego)
                st.session_state.encoded_message = message
                st.session_state.encoded_original = png_bytes(original)
                st.session_state.encoded_signature = current_signature
                st.success("Message embedded successfully.")
            except (ValueError, UnicodeError) as exc:
                st.error(str(exc))
    with col2:
        st.markdown("<div class='card'><div class='metric-label'>HOW IT WORKS</div><h3 style='margin:.5rem 0'>One bit at a time</h3><p style='color:#92a0bd'>Each payload bit replaces the least significant bit of one RGB channel value. The visual change per channel is at most one level out of 255.</p></div>", unsafe_allow_html=True)

    if st.session_state.encoded_png and st.session_state.encoded_signature == current_signature:
        stego = Image.open(io.BytesIO(st.session_state.encoded_png)).convert("RGB")
        original_data = st.session_state.get("encoded_original")
        original = Image.open(io.BytesIO(original_data)).convert("RGB") if original_data else None
        st.markdown("### Image comparison")
        left, right = st.columns(2)
        with left:
            st.image(original, caption="Original image", width="stretch", alt="Source image before the message was hidden")
        with right:
            st.image(stego, caption="Stego-image · PNG", width="stretch", alt="PNG image with the message hidden in its RGB channel bits")
        mse, psnr, ssim = compare_images(original, stego)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("MSE", f"{mse:.6f}", help="Mean squared error across all RGB channel values; lower is better.")
        m2.metric("PSNR", "∞ dB" if mse == 0 else f"{psnr:.2f} dB", help="Peak signal-to-noise ratio; higher is better.")
        m3.metric("Visual similarity", f"{ssim:.6f}", help="Structural similarity (SSIM); values closer to 1 indicate more similar images.")
        m4.metric("Payload", f"{len(st.session_state.encoded_message.encode('utf-8')):,} bytes")
        original_png = st.session_state.encoded_original
        download_original, download_stego = st.columns(2)
        with download_original:
            st.download_button(
                "Download original image (PNG)",
                original_png,
                file_name="original_image.png",
                mime="image/png",
                width="stretch",
                icon=":material/download:",
            )
        with download_stego:
            st.download_button(
                "Download stego-image (PNG)",
                st.session_state.encoded_png,
                file_name="stego_image.png",
                mime="image/png",
                width="stretch",
                icon=":material/download:",
            )

elif page == "Decode":
    st.subheader("Decode a message")
    st.write("Upload a PNG stego-image created with this app to reveal its hidden text.")
    image = uploader("decode-image")
    if image:
        st.image(image, caption=f"Input image · {image.width} × {image.height}", width=520, alt="Uploaded image being checked for a hidden message")
        current_signature = image_signature(image)
        if st.session_state.decoded_signature != current_signature:
            st.session_state.decoded_message = None
            st.session_state.decoded_signature = None
        if st.button("◉  Extract message", width="stretch"):
            try:
                st.session_state.decoded_message = decode_message(image)
                st.session_state.decoded_signature = current_signature
                st.success("Message extracted.")
            except ValueError as exc:
                st.session_state.decoded_message = None
                st.session_state.decoded_signature = None
                st.error(str(exc))
        if st.session_state.decoded_signature == current_signature and st.session_state.decoded_message is not None:
            st.success("Message extracted.")
            st.text_area("Hidden message", value=st.session_state.decoded_message, height=170, disabled=True, key="decoded-message-display")
            st.download_button("Download extracted text", st.session_state.decoded_message.encode("utf-8"), file_name="hidden_message.txt", mime="text/plain", width="stretch")

else:
    st.subheader("Capacity & quality analysis")
    st.write("Measure how payload size affects distortion for the selected image. The three experiment levels are generated from the image capacity.")
    original = uploader("analysis-image")
    if original:
        cap = capacity_bytes(original)
        st.metric("Maximum UTF-8 payload", f"{cap:,} bytes", help="The RGB channel LSBs provide 3 bits per pixel. Eight header bytes store the signature and payload length.")
        st.caption(f"Capacity formula: floor(width × height × 3 ÷ 8) − {8} header bytes. The image must also have enough room for the header.")
        if cap < 3:
            st.warning("This image is too small to run the three payload experiments.")
        else:
            levels = [max(1, round(cap * ratio)) for ratio in (.05, .25, .60)]
            levels = list(dict.fromkeys(min(cap, n) for n in levels))
            lengths = st.multiselect("Payload sizes (bytes)", options=list(range(1, cap + 1)) if cap <= 5000 else levels, default=levels, help="Default levels use 5%, 25%, and 60% of available capacity.")
            current_signature = (image_signature(original), tuple(sorted(lengths)))
            if st.session_state.experiment_signature != current_signature:
                st.session_state.experiment_rows = []
                st.session_state.experiment_signature = None
            if st.button("Run quality experiment", width="stretch", disabled=not lengths):
                rows = []
                for length in lengths:
                    # Deterministic, printable ASCII keeps every requested byte in the payload.
                    text = "".join(chr(32 + ((i * 37 + 11) % 95)) for i in range(length))
                    stego = encode_message(original, text)
                    mse, psnr, ssim = compare_images(original, stego)
                    rows.append({"Payload (bytes)": len(text.encode("utf-8")), "Capacity used (%)": len(text.encode("utf-8")) / cap * 100, "MSE": mse, "PSNR (dB)": psnr, "SSIM": ssim})
                st.session_state.experiment_rows = rows
                st.session_state.experiment_signature = current_signature
            rows = st.session_state.experiment_rows if st.session_state.experiment_signature == current_signature else []
            if rows:
                df = pd.DataFrame(rows)
                st.dataframe(df.style.format({"Capacity used (%)": "{:.2f}%", "MSE": "{:.6f}", "PSNR (dB)": "{:.2f}", "SSIM": "{:.6f}"}), width="stretch", hide_index=True, alt="Measured image quality metrics for each tested payload size")
                st.download_button(
                    "Download experiment results (CSV)",
                    df.to_csv(index=False).encode("utf-8"),
                    file_name="steganography_quality_experiment.csv",
                    mime="text/csv",
                    icon=":material/download:",
                )
                chart = alt.Chart(df).mark_line(point=alt.OverlayMarkDef(filled=True, size=80), strokeWidth=3, color="#8b7cff").encode(x=alt.X("Payload (bytes):Q", title="Payload size (bytes)"), y=alt.Y("PSNR (dB):Q", title="PSNR (dB)"), tooltip=["Payload (bytes)", "Capacity used (%)", "MSE", "PSNR (dB)"]).properties(height=300, title="Image quality as payload grows").configure_view(strokeOpacity=0).configure_axis(gridColor="#26334a", labelColor="#a9b5ce", titleColor="#dce5fa").configure_title(color="#edf2ff", anchor="start")
                st.altair_chart(chart, width="stretch", alt="Measured PSNR values for the selected payload sizes")
                st.markdown("<div class='card'><div class='metric-label'>READING THE RESULTS</div><p style='margin:.6rem 0 0;color:#c0cbe0'>As more bits are embedded, more RGB channel LSBs are replaced. Each changed channel moves by only one intensity level, so per-channel error remains small; MSE generally rises and PSNR falls as payload grows. Capacity is fixed by image dimensions, while measured distortion also depends on the actual bits and pixel values.</p></div>", unsafe_allow_html=True)

