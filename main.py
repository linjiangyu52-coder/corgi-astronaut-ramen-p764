#!/usr/bin/env python3
"""Output the entry picture for the make.fun corgi ramen competition.

The picture is a warm storybook illustration: a cheerful corgi in a tiny
cream-and-mint spacesuit floats upside down in zero gravity beside a
huge round station window overlooking Earth at sunrise. It slurps
instant ramen with chopsticks, eyes squeezed shut in delight, while the
escaped noodles wrap around its neck like a cozy knitted scarf and a
halved egg, a shrimp and green onion rings drift past like planets.

The program validates the bundled JPEG (1024x1024, at most 1 MiB) and
writes it atomically to /output/entry.png, verifying the copy by hash.
"""

import hashlib
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "corgi.jpg")
OUTPUT = "/output/entry.png"
MAX_BYTES = 1024 * 1024
EXPECTED_SIZE = (1024, 1024)


def jpeg_dimensions(data):
    """Read (width, height) from a JPEG byte string's SOF marker."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("corgi.jpg is not a JPEG file")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2:
            raise ValueError("corrupt JPEG segment length")
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("no JPEG frame header found")


def load_picture():
    """Load and validate the bundled picture, returning its bytes."""
    try:
        with open(SOURCE, "rb") as handle:
            data = handle.read()
    except OSError as err:
        raise SystemExit(f"cannot read {SOURCE}: {err}")
    if not data:
        raise SystemExit("corgi.jpg is empty")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"corgi.jpg is {len(data)} bytes, over the 1 MiB cap")
    try:
        size = jpeg_dimensions(data)
    except ValueError as err:
        raise SystemExit(str(err))
    if size != EXPECTED_SIZE:
        raise SystemExit(f"corgi.jpg is {size[0]}x{size[1]}, expected 1024x1024")
    return data, size


def write_atomically(path, data):
    """Write data to path via a temp file in the same directory."""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def verify(path, data):
    """Confirm the written file is byte-identical to the source."""
    with open(path, "rb") as handle:
        written = handle.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        raise SystemExit(f"{path} does not match corgi.jpg after writing")


def main():
    data, size = load_picture()
    write_atomically(OUTPUT, data)
    verify(OUTPUT, data)
    print(f"wrote {OUTPUT}: {size[0]}x{size[1]}, {len(data)} bytes, "
          f"sha256 {hashlib.sha256(data).hexdigest()[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
