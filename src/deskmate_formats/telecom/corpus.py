"""Deterministic synthetic transfer corpus for modem and terminal experiments.

Every file is generated from an explicit recipe, so the bytes are reproducible
without carrying binaries in Git.  The manifest records each file's size and
SHA-256; the sizes exercise a 128-byte block, a 1024-byte block, a block-aligned
non-zero length and a buffer boundary.
"""
from hashlib import sha256
from pathlib import Path

CRLF_MULTILINE = (
    'DESKMATE TELECOM QUALIFICATION 001\r\n'
    'STATION A TO STATION B\r\n'
    'STATION B ACKNOWLEDGES MESSAGE\r\n'
    'END OF SYNTHETIC TEST MESSAGE\r\n'
)


def _pattern(length, seed=37, bias=11):
    return bytes(((index * seed) + bias) & 0xFF for index in range(length))


def recipes():
    """Ordered ``(name, kind, bytes)`` recipes; the order is the manifest order."""
    return [
        ('short-ascii.txt', 'ascii', b'STATION A TO STATION B\r\n'),
        ('multiline-crlf.txt', 'ascii', CRLF_MULTILINE.encode('ascii')),
        ('control-highbit.bin', 'binary',
         bytes(list(range(0x00, 0x20)) + list(range(0x7F, 0x100)))),
        ('unaligned-1000.bin', 'binary', _pattern(1000)),
        ('block-1024.bin', 'binary', _pattern(1024, seed=17, bias=5)),
        ('block-128.bin', 'binary', _pattern(128, seed=7, bias=3)),
        ('note.txt', 'ascii',
         'DESKMATE TELECOM QUALIFICATION 001\r\n'
         'SYNTHETIC NOTE FOR TRANSFER TESTING\r\n'
         'NO REAL ACCOUNT OR SERVICE IS INVOLVED\r\n'.encode('ascii')),
    ]


def descriptor(name, kind, data):
    return {'name': name, 'kind': kind, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def build(directory):
    """Write the corpus into ``directory`` and return its manifest."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    files = []
    for name, kind, data in recipes():
        target = directory / name
        target.write_bytes(data)
        files.append(descriptor(name, kind, data))
    return {'corpus': 'telecom-001', 'version': 1, 'files': files}


def compare(source, received):
    """Return the byte-exact comparison record for one transferred file."""
    source_bytes = Path(source).read_bytes()
    received_bytes = Path(received).read_bytes()
    record = {
        'source': {'bytes': len(source_bytes), 'sha256': sha256(source_bytes).hexdigest()},
        'received': {'bytes': len(received_bytes), 'sha256': sha256(received_bytes).hexdigest()},
    }
    record['identical'] = source_bytes == received_bytes
    if not record['identical']:
        limit = min(len(source_bytes), len(received_bytes))
        offset = next((index for index in range(limit)
                       if source_bytes[index] != received_bytes[index]), limit)
        record['first_difference_offset'] = offset
        record['padding_bytes'] = max(0, len(received_bytes) - len(source_bytes))
        record['truncated_bytes'] = max(0, len(source_bytes) - len(received_bytes))
    return record
