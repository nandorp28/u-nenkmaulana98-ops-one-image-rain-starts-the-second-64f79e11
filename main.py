#!/usr/bin/env python3
"""Write the single entry image for the rain-and-laundry bounty.

The artwork ships beside this script as a real binary file. This program
validates that it is a 1024x1024 PNG under the 1 MiB gate, then copies it
byte for byte to the output directory the harness provides.
"""

import os
import shutil
import struct
import sys
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def source_image() -> Path:
    """Locate entry.png next to this script, wherever the caller runs."""
    return Path(__file__).resolve().parent / "entry.png"


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read width and height from the IHDR chunk of a PNG byte string."""
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png does not start with a PNG signature")
    if data[12:16] != b"IHDR":
        raise ValueError("entry.png is missing its IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def check_gate(path: Path) -> bytes:
    """Return the image bytes after confirming every gate condition."""
    data = path.read_bytes()
    if not data:
        raise ValueError("entry.png is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over {MAX_BYTES}")
    width, height = png_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(f"entry.png is {width}x{height}, not 1024x1024")
    if b"IEND" not in data[-32:]:
        raise ValueError("entry.png looks truncated: no IEND near the end")
    return data


def output_directory() -> Path:
    """Pick the harness output dir, honouring an environment override."""
    for name in ("OUTPUT_DIR", "MAKEFUN_OUTPUT_DIR"):
        value = os.environ.get(name)
        if value:
            return Path(value)
    return Path("/output")


def main() -> int:
    source = source_image()
    if not source.is_file():
        print(f"missing artwork: {source}", file=sys.stderr)
        return 1
    try:
        data = check_gate(source)
    except ValueError as error:
        print(f"gate check failed: {error}", file=sys.stderr)
        return 1

    destination_dir = output_directory()
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / "entry.png"
    shutil.copyfile(source, destination)

    written = destination.read_bytes()
    if written != data:
        print("copied image differs from the source artwork", file=sys.stderr)
        return 1
    # Re-validate what landed on disk, not just what we meant to write:
    # the gate reads the output file, so that file must pass on its own.
    try:
        check_gate(destination)
    except ValueError as error:
        print(f"output gate check failed: {error}", file=sys.stderr)
        return 1
    print(f"wrote {destination} ({len(written)} bytes, 1024x1024 PNG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
