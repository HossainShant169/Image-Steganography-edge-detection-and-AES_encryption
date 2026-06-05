"""
Test suite for Image Steganography system
Run: pytest tests/test_steganography.py -v
"""

import os
import sys
import pytest
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from steganography import (
    aes_encrypt, aes_decrypt, generate_aes_key,
    sobel_edge_detect, embed, retrieve,
    _bits_from_bytes, _bytes_from_bits,
)
from metrics import compute_metrics


# ─── Fixtures ────────────────────────────────────────────

def _make_natural_image(path, size=256):
    """Synthetic image with clear edges for testing."""
    arr = np.zeros((size, size, 3), dtype=np.uint8)
    for i in range(size):
        arr[i, :, 0] = i
        arr[:, i, 1] = i
    arr[40:100, 40:200, :] = [200, 100, 50]
    arr[130:210, 30:180, :] = [50, 150, 200]
    Image.fromarray(arr).save(path)
    return path


@pytest.fixture
def natural_image_path(tmp_path):
    return _make_natural_image(str(tmp_path / "cover.png"))


# ─── AES Tests ──────────────────────────────────────────

class TestAES:
    def test_encrypt_decrypt_roundtrip(self):
        key = generate_aes_key()
        original = b"Hello, IEEE ICICT 2025!"
        ciphertext, iv = aes_encrypt(original, key)
        assert ciphertext != original
        assert aes_decrypt(ciphertext, key, iv) == original

    def test_key_must_be_16_bytes(self):
        with pytest.raises(ValueError):
            aes_encrypt(b"test", b"short_key")

    def test_128_byte_payload(self):
        key = generate_aes_key()
        msg = b"A" * 128
        ct, iv = aes_encrypt(msg, key)
        assert aes_decrypt(ct, key, iv) == msg

    def test_512_byte_payload(self):
        key = generate_aes_key()
        msg = b"B" * 512
        ct, iv = aes_encrypt(msg, key)
        assert aes_decrypt(ct, key, iv) == msg


# ─── Bit Conversion ──────────────────────────────────────

class TestBitConversion:
    def test_roundtrip(self):
        data = b"steganography \x00\xff"
        assert _bytes_from_bits(_bits_from_bytes(data)) == data

    def test_known_byte(self):
        assert _bits_from_bytes(b'\xAA') == [1, 0, 1, 0, 1, 0, 1, 0]


# ─── Sobel Edge Detection ────────────────────────────────

class TestSobel:
    def test_detects_edges(self, natural_image_path):
        arr = np.array(Image.open(natural_image_path).convert('RGB'))
        edges = sobel_edge_detect(arr, threshold=20)
        assert len(edges) > 100

    def test_uniform_image_no_edges(self, tmp_path):
        path = str(tmp_path / "uniform.png")
        Image.fromarray(np.full((64, 64, 3), 128, dtype=np.uint8)).save(path)
        arr = np.array(Image.open(path).convert('RGB'))
        assert len(sobel_edge_detect(arr, threshold=10)) == 0

    def test_valid_coordinates(self, natural_image_path):
        arr = np.array(Image.open(natural_image_path).convert('RGB'))
        H, W, _ = arr.shape
        for r, c in sobel_edge_detect(arr, threshold=20):
            assert 0 <= r < H and 0 <= c < W


# ─── End-to-End Tests ────────────────────────────────────

class TestEmbedRetrieve:
    def test_short_message(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego.png")
        msg = "Hello, secret world!"
        embed(natural_image_path, msg, stego)
        assert retrieve(stego) == msg

    def test_128_byte_message(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego128.png")
        msg = "X" * 128
        embed(natural_image_path, msg, stego)
        assert retrieve(stego) == msg

    def test_unicode_message(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego_uni.png")
        msg = "Steganography: স্টেগানোগ্রাফি 🔐"
        embed(natural_image_path, msg, stego)
        assert retrieve(stego) == msg

    def test_custom_key(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego_key.png")
        key = generate_aes_key()
        msg = "Custom key test"
        embed(natural_image_path, msg, stego, key=key)
        assert retrieve(stego) == msg

    def test_output_is_png(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego.png")
        embed(natural_image_path, "test", stego)
        assert Image.open(stego).format == 'PNG'

    def test_dimensions_preserved(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego.png")
        orig_size = Image.open(natural_image_path).size
        embed(natural_image_path, "test", stego)
        assert Image.open(stego).size == orig_size

    def test_wrong_image_raises(self, natural_image_path):
        with pytest.raises((ValueError, Exception)):
            retrieve(natural_image_path)


# ─── Quality Metrics ─────────────────────────────────────

class TestMetrics:
    def test_psnr_above_60db(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego_q.png")
        embed(natural_image_path, "Quality test message!", stego)
        m = compute_metrics(natural_image_path, stego)
        assert m['psnr'] >= 60.0, f"PSNR too low: {m['psnr']} dB"

    def test_mse_small(self, natural_image_path, tmp_path):
        stego = str(tmp_path / "stego_mse.png")
        embed(natural_image_path, "MSE test", stego)
        m = compute_metrics(natural_image_path, stego)
        assert m['mse'] < 0.1

    def test_same_image_infinite_psnr(self, natural_image_path):
        m = compute_metrics(natural_image_path, natural_image_path)
        assert m['psnr'] == float('inf')
        assert m['mse'] == 0.0
