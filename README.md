# Image Steganography — Sobel Edge Detection + AES-128 Encryption

> Python implementation of the research paper:  
> **"Image Steganography: Edge Detection with LSB & AES Encryption"**  
> Alam et al. — *IEEE ICICT 2025*

---

## Overview

This system hides secret messages inside PNG images using a **two-layer security** approach:

1. **AES-128 Encryption** — the message is encrypted before embedding
2. **Sobel Edge-based LSB Embedding** — encrypted bits are hidden in edge pixels only

Even if an attacker detects the stego image, the message remains encrypted.

```
Secret Message → AES-128 Encrypt → Sobel Edge Detection → LSB XOR Embed → Stego PNG
```

---

## Project Structure

```
image_steganography/
├── main.py                  # CLI entry point
├── requirements.txt
├── README.md
├── src/
│   ├── steganography.py     # Core: AES + Sobel + LSB logic
│   └── metrics.py           # PSNR / MSE / RMSE evaluation
└── tests/
    └── test_steganography.py
```

---

## Installation

### Prerequisites
- Python 3.10 or newer

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/image-steganography.git
cd image-steganography

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Usage

### Embed a secret message

```bash
python main.py embed \
  --cover  samples/cover.png \
  --output samples/stego.png \
  --message "This is a secret message"
```

Output:
```
[embed] Edge pixels: 18432 / 65536 (28.1%)
[embed] Payload: 64 bytes (512 bits)
[embed] Stego image saved → samples/stego.png

✅  Embedding successful!
    Stego image : samples/stego.png
    AES key     : 3f8a...c1b2
```

---

### Retrieve the hidden message

```bash
python main.py retrieve --stego samples/stego.png
```

Output:
```
[retrieve] Successfully extracted and decrypted message (48 bytes ciphertext).

✅  Hidden message recovered:

    This is a secret message
```

---

### Advanced options

```bash
# Use a specific AES-128 key (32 hex characters = 16 bytes)
python main.py embed \
  --cover cover.png \
  --output stego.png \
  --message "Hello" \
  --key aabbccddeeff00112233445566778899

# Adjust Sobel edge threshold (lower = more edge pixels = higher capacity)
python main.py embed \
  --cover cover.png \
  --output stego.png \
  --message "Hello" \
  --threshold 20
```

---

### Evaluate image quality (PSNR / MSE / RMSE)

```python
from src.metrics import print_metrics

print_metrics("samples/cover.png", "samples/stego.png", label="(512-byte payload)")
```

Output:
```
─────────────────────────────────────────────
  Quality Metrics (512-byte payload)
─────────────────────────────────────────────
  PSNR  :      68.32 dB
  MSE   :   0.002700
  RMSE  :   0.051962
─────────────────────────────────────────────
```

---

## Run Tests

```bash
# Run full test suite
pytest tests/ -v

# Run with coverage
pip install pytest-cov
pytest tests/ -v --cov=src --cov-report=term-missing
```

---

## Algorithm Details

### AES-128 Encryption
- Random 128-bit key generated per session
- CBC mode with random IV
- 10 rounds: SubBytes → ShiftRows → MixColumns → AddRoundKey
- Key + IV self-embedded in the stego image header

### Sobel Edge Detection
- 3×3 Sobel kernels compute gradient magnitude `‖∇f‖`
- Pixels exceeding the threshold are selected as embedding locations
- Edge-region embedding minimises perceptible distortion in smooth areas

### LSB XOR Embedding
- Ciphertext bits XOR-ed with carrier bits at edge pixel positions
- 1 bit per RGB channel → 3 bits per edge pixel
- Header (40 bytes) stores magic, key, IV, and payload length

### Hash-based Seed Positions
Four fixed positions derived from image dimensions anchor the retrieval metadata.

---

## Results (Paper Benchmarks)

| Image   | Payload | PSNR (dB) | MSE     | RMSE   |
|---------|---------|-----------|---------|--------|
| Lenna   | 512 B   | 68.32     | 0.0027  | 0.0519 |
| Lenna   | 128 B   | 74.67     | 0.0007  | 0.0260 |
| Baboon  | 512 B   | 68.89     | 0.0026  | 0.0512 |
| Parrot  | 128 B   | 77.58     | 0.0005  | 0.0223 |

All PSNR values exceed 60 dB, meaning the stego images are visually indistinguishable from the originals.

---

## Limitations & Future Work

- Currently supports PNG only (lossless compression required)
- Payload limited by number of edge pixels in the cover image
- Future: ML-based adaptive pixel selection, JPEG support, audio/video steganography

---

## Citation

```bibtex
@inproceedings{alam2025steganography,
  title     = {Image Steganography: Edge Detection with LSB \& AES Encryption},
  author    = {Alam, Sheikh Thanbir and Mou, Munira Tabassum and Hassan, Md Maruf and Bhuiyan, Touhid},
  booktitle = {2025 IEEE 8th International Conference on Information and Computer Technologies (ICICT)},
  year      = {2025}
}
```

---

## License

MIT License — see `LICENSE` for details.
