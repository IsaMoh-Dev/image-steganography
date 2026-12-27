"""Core LSB image steganography and image quality metrics."""

from __future__ import annotations

import io
import struct

import numpy as np
from PIL import Image, UnidentifiedImageError
from skimage.metrics import mean_squared_error, peak_signal_noise_ratio, structural_similarity

HEADER = b"STEG"
HEADER_SIZE = len(HEADER) + 4  # magic marker + unsigned 32-bit payload length


def open_rgb_image(source) -> Image.Image:
    """Load an image safely and normalize it to RGB."""
    try:
        image = Image.open(source)
        image.load()
        if image.width < 1 or image.height < 1:
            raise ValueError("The image has no pixels.")
        return image.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("That file could not be read as an image. Try a PNG or JPEG.") from exc


def capacity_bytes(image: Image.Image) -> int:
    """Return message bytes available after reserving the framing header."""
    return max(0, (image.width * image.height * 3) // 8 - HEADER_SIZE)


def encode_message(image: Image.Image, message: str) -> Image.Image:
    """Embed UTF-8 text in the RGB channel LSBs, with a framed payload."""
    if not message:
        raise ValueError("Enter a message before encoding.")
    payload = message.encode("utf-8")
    available = capacity_bytes(image)
    if len(payload) > available:
        raise ValueError(f"Message is {len(payload):,} bytes, but this image can hold {available:,} bytes.")

    framed = HEADER + struct.pack(">I", len(payload)) + payload
    bits = np.unpackbits(np.frombuffer(framed, dtype=np.uint8), bitorder="big")
    pixels = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
    flat = pixels.reshape(-1)
    flat[: bits.size] = (flat[: bits.size] & 0xFE) | bits
    return Image.fromarray(pixels, mode="RGB")


def decode_message(image: Image.Image) -> str:
    """Read and validate the framed UTF-8 payload from RGB channel LSBs."""
    flat = np.asarray(image.convert("RGB"), dtype=np.uint8).reshape(-1)
    header_bits = (HEADER_SIZE * 8)
    if flat.size < header_bits:
        raise ValueError("This image is too small to contain a message header.")
    header = np.packbits(flat[:header_bits] & 1, bitorder="big").tobytes()
    if header[:4] != HEADER:
        raise ValueError("No message from this app was found in the image.")
    size = struct.unpack(">I", header[4:8])[0]
    if size > capacity_bytes(image):
        raise ValueError("The embedded message length is invalid or the image is damaged.")
    end = header_bits + size * 8
    payload = np.packbits(flat[header_bits:end] & 1, bitorder="big").tobytes()
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("The embedded message is damaged and cannot be decoded as UTF-8.") from exc


def compare_images(original: Image.Image, modified: Image.Image) -> tuple[float, float, float]:
    """Calculate MSE, PSNR, and structural similarity for matching RGB images."""
    a = np.asarray(original.convert("RGB"), dtype=np.uint8)
    b = np.asarray(modified.convert("RGB"), dtype=np.uint8)
    if a.shape != b.shape:
        raise ValueError("Images must have the same dimensions to compare quality.")
    mse = float(mean_squared_error(a, b))
    psnr = float(peak_signal_noise_ratio(a, b, data_range=255))
    # SSIM needs a neighborhood of at least 3x3; tiny images use normalized pixel similarity.
    side = min(a.shape[0], a.shape[1], 7)
    if side < 3:
        ssim = 1.0 - mse / (255.0**2)
    else:
        if side % 2 == 0:
            side -= 1
        ssim = float(structural_similarity(a, b, data_range=255, channel_axis=-1, win_size=side))
    return mse, psnr, ssim


def png_bytes(image: Image.Image) -> bytes:
    """Serialize an image as lossless PNG."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
