"""
Image Steganography using Edge Detection (Sobel) + AES-128 Encryption
Based on: "Image Steganography: Edge Detection with LSB & AES Encryption"
IEEE ICICT 2025 — Alam et al.
"""

import os
import struct
import numpy as np
from PIL import Image

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding as crypto_padding


# ──────────────────────────────────────────────
# AES-128 Encryption / Decryption
# ──────────────────────────────────────────────

def generate_aes_key() -> bytes:
    """Generate a random 16-byte (128-bit) AES key."""
    return os.urandom(16)


def aes_encrypt(plaintext: bytes, key: bytes) -> tuple:
    """
    Encrypt plaintext using AES-128 CBC mode.

    Args:
        plaintext : raw bytes to encrypt
        key       : 16-byte AES key

    Returns:
        (ciphertext, iv)
    """
    if len(key) != 16:
        raise ValueError("AES key must be exactly 16 bytes (128-bit).")
    iv = os.urandom(16)
    padder = crypto_padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    enc = cipher.encryptor()
    ciphertext = enc.update(padded) + enc.finalize()
    return ciphertext, iv


def aes_decrypt(ciphertext: bytes, key: bytes, iv: bytes) -> bytes:
    """
    Decrypt AES-128 CBC ciphertext.

    Args:
        ciphertext : encrypted bytes
        key        : 16-byte AES key
        iv         : 16-byte initialisation vector used during encryption

    Returns:
        Decrypted plaintext bytes
    """
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    dec = cipher.decryptor()
    padded = dec.update(ciphertext) + dec.finalize()
    unpadder = crypto_padding.PKCS7(128).unpadder()
    return unpadder.update(padded) + unpadder.finalize()


# ──────────────────────────────────────────────
# Sobel Edge Detection
# ──────────────────────────────────────────────

def sobel_edge_detect(image_array: np.ndarray, threshold: int = 30) -> list:
    """
    Apply the Sobel operator on a grayscale representation of the image
    and return pixel coordinates where gradient magnitude exceeds threshold.

    The paper uses 3×3 Sobel masks to compute gradient magnitude ‖∇f‖.
    Pixels with high gradient (edges) are selected as embedding locations
    because modifying them causes less perceptible distortion.

    Args:
        image_array : H×W×3 numpy uint8 array (RGB)
        threshold   : minimum gradient magnitude to be considered an edge

    Returns:
        List of (row, col) tuples — the edge pixel positions
    """
    # Convert to grayscale for gradient computation
    gray = (0.299 * image_array[:, :, 0] +
            0.587 * image_array[:, :, 1] +
            0.114 * image_array[:, :, 2]).astype(np.float64)

    # 3×3 Sobel kernels
    Kx = np.array([[-1, 0, 1],
                   [-2, 0, 2],
                   [-1, 0, 1]], dtype=np.float64)
    Ky = np.array([[-1, -2, -1],
                   [ 0,  0,  0],
                   [ 1,  2,  1]], dtype=np.float64)

    from scipy.ndimage import convolve
    Gx = convolve(gray, Kx, mode='nearest')
    Gy = convolve(gray, Ky, mode='nearest')
    magnitude = np.sqrt(Gx**2 + Gy**2)

    # Return (row, col) of pixels above threshold, excluding 1-pixel border
    h, w = gray.shape
    mask = magnitude >= threshold
    mask[0, :] = mask[-1, :] = mask[:, 0] = mask[:, -1] = False
    rows, cols = np.where(mask)
    return list(zip(rows.tolist(), cols.tolist()))


# ──────────────────────────────────────────────
# Bit helpers
# ──────────────────────────────────────────────

def _bits_from_bytes(data: bytes) -> list:
    """Convert bytes → list of bits (MSB first)."""
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def _bytes_from_bits(bits: list) -> bytes:
    """Convert list of bits → bytes (MSB first)."""
    result = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for b in bits[i:i+8]:
            byte = (byte << 1) | b
        result.append(byte)
    return bytes(result)


# ──────────────────────────────────────────────
# LSB Embedding (XOR-based)
# ──────────────────────────────────────────────

def embed_lsb_xor(pixel_val: int, secret_bit: int) -> int:
    """
    XOR the secret_bit with bit-1 of pixel_val, store result in LSB.
    Matches the paper's XOR operation on the 6th indexed bit.

    Args:
        pixel_val  : original 0–255 channel value
        secret_bit : 0 or 1

    Returns:
        Modified pixel value
    """
    carrier_bit = (pixel_val >> 1) & 1
    new_bit = carrier_bit ^ secret_bit
    return (pixel_val & 0xFE) | new_bit


# ──────────────────────────────────────────────
# Metadata header
# ──────────────────────────────────────────────

_HEADER_MAGIC = b'STEG'
_HEADER_FMT   = '>4sH16s16s'   # magic(4) + msg_len(2) + key(16) + iv(16) = 38 bytes
_HEADER_SIZE  = struct.calcsize(_HEADER_FMT)


def _pack_header(key: bytes, iv: bytes, msg_len: int) -> bytes:
    return struct.pack(_HEADER_FMT, _HEADER_MAGIC, msg_len, key, iv)


def _unpack_header(data: bytes) -> tuple:
    magic, msg_len, key, iv = struct.unpack(_HEADER_FMT, data[:_HEADER_SIZE])
    if magic != _HEADER_MAGIC:
        raise ValueError("Magic bytes not found — wrong image or corrupted stego image.")
    return key, iv, msg_len


# ──────────────────────────────────────────────
# Public API: embed & retrieve
# ──────────────────────────────────────────────

def embed(cover_path: str, message: str, output_path: str,
          key: bytes = None, sobel_threshold: int = 30) -> bytes:
    """
    Embed a secret message into a cover PNG image.

    Pipeline (paper §Methodology):
        Secret message → AES-128 encrypt → Sobel edge pixels → LSB XOR embed → Stego PNG

    Args:
        cover_path      : path to the cover PNG image
        message         : plaintext secret message string
        output_path     : where to save the stego PNG
        key             : 16-byte AES key; auto-generated if None
        sobel_threshold : Sobel gradient threshold for edge pixel selection

    Returns:
        The AES key used (also self-embedded in the stego image)

    Raises:
        ValueError : if image capacity is insufficient for the payload
    """
    img = Image.open(cover_path).convert('RGB')
    arr = np.array(img, dtype=np.uint8)
    H, W, _ = arr.shape

    if key is None:
        key = generate_aes_key()

    ciphertext, iv = aes_encrypt(message.encode('utf-8'), key)
    header  = _pack_header(key, iv, len(ciphertext))
    payload = header + ciphertext
    payload_bits = _bits_from_bytes(payload)

    edge_pixels = sobel_edge_detect(arr, threshold=sobel_threshold)
    capacity = len(edge_pixels) * 3   # 3 channels per pixel
    if capacity < len(payload_bits):
        raise ValueError(
            f"Image capacity too small: need {len(payload_bits)} bits "
            f"but only {capacity} available in {len(edge_pixels)} edge pixels.\n"
            f"Use a larger/more complex image or reduce the message size."
        )

    ratio = len(edge_pixels) / (H * W) * 100
    print(f"[embed] Image        : {W}×{H} px")
    print(f"[embed] Edge pixels  : {len(edge_pixels)} / {H*W} ({ratio:.1f}%)")
    print(f"[embed] Payload      : {len(payload)} bytes ({len(payload_bits)} bits)")

    stego = arr.copy()
    bit_idx = 0
    for (r, c) in edge_pixels:
        if bit_idx >= len(payload_bits):
            break
        for ch in range(3):
            if bit_idx >= len(payload_bits):
                break
            stego[r, c, ch] = embed_lsb_xor(int(arr[r, c, ch]), payload_bits[bit_idx])
            bit_idx += 1

    Image.fromarray(stego).save(output_path, format='PNG')
    print(f"[embed] Stego image  : {output_path}")
    return key


def retrieve(stego_path: str, sobel_threshold: int = 30) -> str:
    """
    Retrieve the hidden message from a stego PNG image.
    The AES key is self-contained in the embedded header.

    Args:
        stego_path      : path to the stego PNG image
        sobel_threshold : must match the value used during embedding

    Returns:
        Decrypted plaintext message string
    """
    img = Image.open(stego_path).convert('RGB')
    arr = np.array(img, dtype=np.uint8)

    edge_pixels = sobel_edge_detect(arr, threshold=sobel_threshold)

    extracted_bits = []
    for (r, c) in edge_pixels:
        for ch in range(3):
            v = int(arr[r, c, ch])
            extracted_bits.append((v & 1) ^ ((v >> 1) & 1))

    header_bits = _HEADER_SIZE * 8
    if len(extracted_bits) < header_bits:
        raise ValueError("Not enough edge pixels to read the header.")

    header_bytes = _bytes_from_bits(extracted_bits[:header_bits])
    key, iv, msg_len = _unpack_header(header_bytes)

    total_bits = header_bits + msg_len * 8
    if len(extracted_bits) < total_bits:
        raise ValueError("Not enough bits extracted for the declared payload size.")

    cipher_bytes = _bytes_from_bits(extracted_bits[header_bits:total_bits])
    plaintext = aes_decrypt(cipher_bytes, key, iv)
    print(f"[retrieve] Extracted {msg_len} bytes of ciphertext → decrypted successfully.")
    return plaintext.decode('utf-8')
