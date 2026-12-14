"""Verify a received file in a stopped guest image against its synthetic source.

The image is opened read-only through the campaign's hardened FAT reader, so this
tool cannot modify the guest.  It reports the native file's exact length, SHA-256
and a byte comparison with the source, including the first differing offset and
any padding or truncation.  Extracted bytes are written to a private working
directory for independent checking; they are not publication candidates.

Nothing here infers a protocol.  A byte-exact result says the guest's file
matches the source we hold; it does not say how the bytes were framed on the
wire.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Imported as a module this file must not change sys.path: an import-time
# insertion of the checkout source would make the origin of deskmate_formats
# depend on import order. A direct script run still resolves the checkout.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats.telecom import corpus  # noqa: E402
from deskmate_formats.telecom.fatdisk import FatError, FatVolume  # noqa: E402


def extract(image, guest_path, output):
    """Return one extracted file's identity and its bytes."""
    volume = FatVolume(image)
    data = volume.read(guest_path)
    entry = volume.stat(guest_path)
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {'image': str(image), 'guest_path': guest_path,
            'attributes': entry.attributes, 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(),
            'extracted_to': str(target)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, help='stopped guest disk image')
    parser.add_argument('--guest-path', required=True,
                        help='path inside the guest volume, e.g. RECVA.TXT')
    parser.add_argument('--source', help='synthetic source file to compare against')
    parser.add_argument('--output', required=True, help='where to write extracted bytes')
    parser.add_argument('--receipt', required=True)
    args = parser.parse_args(argv)

    try:
        record = extract(args.image, args.guest_path, args.output)
    except FatError as exc:
        record = {'image': str(args.image), 'guest_path': args.guest_path,
                  'error': str(exc), 'verified': False}
        Path(args.receipt).write_text(json.dumps(record, indent=1), encoding='utf-8')
        print(json.dumps(record, indent=1))
        return 1
    if args.source:
        record['comparison'] = corpus.compare(args.source, args.output)
        record['verified'] = record['comparison']['identical']
    else:
        record['verified'] = False
        record['comparison'] = None
    Path(args.receipt).write_text(json.dumps(record, indent=1), encoding='utf-8')
    print(json.dumps(record, indent=1))
    return 0 if record['verified'] or not args.source else 1


if __name__ == '__main__':
    raise SystemExit(main())
