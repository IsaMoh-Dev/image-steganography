# The Invisible Message

A Streamlit dashboard that hides UTF-8 text in RGB images using least significant bit (LSB) steganography, extracts messages, and measures image quality.

Steganography hides the presence of a message; it does not encrypt the contents. Anyone who knows this app's format can extract the message. Do not use it to protect sensitive information. Encrypt sensitive text separately before embedding it.

## Features

- Encode messages into RGB images and export a lossless PNG.
- Decode messages created by this app.
- Compare original and stego-images using mean squared error (MSE) and peak signal-to-noise ratio (PSNR).
- Report structural similarity (SSIM) as a visual similarity score.
- Calculate payload capacity and run repeatable experiments at multiple payload lengths.
- View an experiment table and PSNR chart.
- Download the original and stego-images as PNG and export experiment results as CSV.

## Run locally

Python 3.10 or newer is recommended.

### Quick launch on Windows

After installing the project dependencies once, run:

```powershell
cd C:\Projects\image-steganography
python -m streamlit run app.py
```

For the first run, install the dependencies from the project folder:

```powershell
python -m pip install -r requirements.txt
```

Streamlit prints the local app URL. Press `Ctrl+C` in PowerShell to stop it.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Streamlit prints a local URL, usually `http://localhost:8501`.

## Capacity and encoding

The encoder stores one message bit in each RGB channel's least significant bit, giving three usable bits per pixel. An 8-byte header stores a four-byte signature and a four-byte payload length, so available UTF-8 payload is `floor(width × height × 3 / 8) - 8` bytes. Messages are encoded as UTF-8 and stego-images must be saved in a lossless format; JPEG can alter the embedded bits.

## Quality metrics

MSE is the average squared difference between original and stego RGB channel values; lower is better. PSNR is calculated with an 8-bit data range of 255; higher is better. SSIM is included as a structural visual similarity score, where values closer to 1 indicate closer similarity. The analysis experiment varies payload size while keeping the source image fixed. Larger payloads generally change more channel values, increasing MSE and lowering PSNR, though the exact values depend on the payload bits and source pixels. Per-channel changes are at most one level.

The analysis experiment uses deterministic printable ASCII payloads at exactly the requested byte counts.

## Project structure

- `app.py` — Streamlit interface, navigation, experiments, and visualizations.
- `steganography.py` — LSB encoding/decoding, capacity, image loading, metrics, and PNG output.
- `requirements.txt` — Python dependencies.
