#!/usr/bin/env python3
"""
CLI for Image Steganography (Edge Detection + AES-128)
======================================================

Usage examples
--------------
# Embed a message
python main.py embed --cover cover.png --output stego.png --message "Top secret data"

# Retrieve a message
python main.py retrieve --stego stego.png

# Embed with a specific AES key (hex)
python main.py embed --cover cover.png --output stego.png --message "Hello" --key aabbccddeeff00112233445566778899

# Adjust Sobel threshold (default 30)
python main.py embed --cover cover.png --output stego.png --message "Hello" --threshold 20
"""

import argparse
import sys
import os

# Allow running from project root without installing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from steganography import embed, retrieve, generate_aes_key


def cmd_embed(args):
    key = None
    if args.key:
        key = bytes.fromhex(args.key)
        if len(key) != 16:
            print("ERROR: AES key must be 32 hex characters (16 bytes / 128-bit).")
            sys.exit(1)

    used_key = embed(
        cover_path=args.cover,
        message=args.message,
        output_path=args.output,
        key=key,
        sobel_threshold=args.threshold,
    )
    print(f"\n✅  Embedding successful!")
    print(f"    Stego image : {args.output}")
    print(f"    AES key     : {used_key.hex()}")
    print("\n⚠️  The AES key is embedded inside the stego image automatically.")
    print("    Keep the stego image safe — it contains both the hidden data and the key.\n")


def cmd_retrieve(args):
    try:
        message = retrieve(
            stego_path=args.stego,
            sobel_threshold=args.threshold,
        )
        print(f"\n✅  Hidden message recovered:\n")
        print(f"    {message}\n")
    except Exception as e:
        print(f"ERROR during retrieval: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Image Steganography — Sobel Edge Detection + AES-128 LSB Embedding",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    # ── embed sub-command ──
    embed_parser = subparsers.add_parser('embed', help='Hide a message inside a PNG image')
    embed_parser.add_argument('--cover',     required=True, help='Path to cover PNG image')
    embed_parser.add_argument('--output',    required=True, help='Output stego PNG path')
    embed_parser.add_argument('--message',   required=True, help='Secret message to hide')
    embed_parser.add_argument('--key',       default=None,  help='AES key as 32 hex chars (auto-generated if omitted)')
    embed_parser.add_argument('--threshold', type=int, default=30, help='Sobel edge threshold (default: 30)')
    embed_parser.set_defaults(func=cmd_embed)

    # ── retrieve sub-command ──
    ret_parser = subparsers.add_parser('retrieve', help='Extract hidden message from a stego PNG')
    ret_parser.add_argument('--stego',     required=True, help='Path to stego PNG image')
    ret_parser.add_argument('--threshold', type=int, default=30, help='Sobel edge threshold (default: 30)')
    ret_parser.set_defaults(func=cmd_retrieve)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
