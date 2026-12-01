#!/usr/bin/env python3
"""Cutest Cat Picture Showdown: a tiny orange tabby kitten mid-yawn in a cardboard box — writes the picture to /output/entry.png."""
import os
import shutil
import struct

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cat.jpg")
DEST = "/output/entry.png"

# The bounty gate: /output/entry.png must be a whole PNG or JPEG,
# at most 1 MiB (1,048,576 bytes) and at most 1024 by 1024 pixels.
MAX_BYTES = 1048576
MIN_BYTES = 10000
MAX_WIDTH = 1024
MAX_HEIGHT = 1024
JPEG_MAGIC = b"\xff\xd8\xff"

# JPEG Start-of-Frame markers that carry width and height.
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
}
# Standalone markers with no length field (plus SOI 0xD8 and EOI 0xD9).
STANDALONE_MARKERS = {0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9}


def jpeg_dimensions(data):
    """Read width and height from the JPEG SOF marker (standard library only)."""
    if len(data) < 3 or data[:3] != JPEG_MAGIC:
        raise ValueError("not a valid JPEG file")
    pos = 2
    while pos < len(data) - 1:
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG: expected a marker")
        marker = data[pos + 1]
        # Skip padding 0xFF bytes.
        while marker == 0xFF:
            pos += 1
            marker = data[pos + 1]
        if marker == 0xDA:
            raise ValueError("JPEG scan data reached before any SOF marker")
        if marker in STANDALONE_MARKERS:
            pos += 2
            continue
        if pos + 4 > len(data):
            raise ValueError("truncated JPEG segment")
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2:
            raise ValueError("invalid JPEG segment length")
        if marker in SOF_MARKERS:
            if pos + 9 > len(data):
                raise ValueError("truncated JPEG SOF segment")
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("no SOF marker found in JPEG")


def main():
    os.makedirs("/output", exist_ok=True)
    shutil.copyfile(SOURCE, DEST)
    with open(DEST, "rb") as f:
        data = f.read()
    # Verify what was written is a whole JPEG within the gate.
    if not data.startswith(JPEG_MAGIC):
        raise ValueError("written entry.png does not start with JPEG magic bytes")
    width, height = jpeg_dimensions(data)
    size = len(data)
    if size < MIN_BYTES:
        raise ValueError(
            f"entry.png is only {size} bytes, must be at least {MIN_BYTES} "
            "(a corrupt or near-empty file can never pass as the entry)"
        )
    if size > MAX_BYTES:
        raise ValueError(
            f"entry.png is {size} bytes, must be at most {MAX_BYTES}"
        )
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        raise ValueError(
            f"entry.png is {width}x{height}, must be at most "
            f"{MAX_WIDTH}x{MAX_HEIGHT}"
        )
    # The bounty wants a square frame, so the picture must be square.
    if width != height:
        raise ValueError(
            f"entry.png is {width}x{height}, but the frame must be square"
        )
    # Verify the written file is byte-identical to the source picture.
    with open(SOURCE, "rb") as f:
        source = f.read()
    if data != source:
        raise ValueError("written entry.png does not match cat.jpg")
    print(f"Wrote /output/entry.png: {width}x{height}, {size} bytes")


if __name__ == "__main__":
    main()
