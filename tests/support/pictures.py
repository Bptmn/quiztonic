"""Hand-built image bytes."""

import struct
import zlib


def png_header_only(width: int, height: int) -> bytes:
    """A PNG whose header states ``width`` x ``height`` and whose pixels are never there."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IEND", b"")
