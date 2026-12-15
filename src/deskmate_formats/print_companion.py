"""Inspect the measured Print Companion document profiles without repairing them.

The profiles below come from native RSX OEM DeskMate 03.04.04 documents and
from three single-variable trials recorded in the FR-05 report. Each profile
is the measured shape of one document type, not a general container: bytes
outside the fields named here are exposed as opaque spans, and anything that
disagrees with the measured invariants is rejected.
"""
import argparse
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys

DESCRIPTION_SIZE = 0x17
CARD_TEXT_START = 0xDA
CARD_FRONT_LENGTH_OFFSET = 0x6B
CARD_INSIDE_LENGTH_OFFSET = 0xD8
CARD_STYLE_SIZE = 0x54
CARD_RESERVED = (0x6D, 0x84)
NOTICE_HEADER_SIZE = 0x50
NOTICE_GRAPHICS_LENGTH_OFFSET = 0x67
NOTICE_TEXT_BASE = 0x6B
NOTICE_MIN_GRAPHICS = 0x6A
LETTER_LENGTH_OFFSETS = (0x6A, 0x6C, 0x6E, 0x70)
LETTER_GUARD = (1, 1)
LETTER_TEXT_START = 0x76
TAG_FACE_OFFSET = 0x31
TAG_MINIMUM = 0x40
KINDS = {'crd': 'card', 'per': 'letter', 'not': 'notice', 'ntg': 'tag'}
MAX_BYTES = 0x10000


class PrintCompanionFormatError(ValueError):
    """Invalid boundaries or a layout outside the measured Print Companion profile."""


@dataclass(frozen=True)
class TextField:
    label: str
    offset: int
    declared_length: int | None
    raw: bytes
    text: str


@dataclass(frozen=True)
class PrintCompanionDocument:
    kind: str
    size: int
    sha256: str
    description: str
    face_name: str | None
    fields: tuple[TextField, ...]
    graphics: bytes | None
    opaque: tuple[tuple[int, int, str], ...]
    unsupported: tuple[str, ...]


def _require(condition, message):
    if not condition:
        raise PrintCompanionFormatError(message)


def _decode(raw, where):
    try:
        return raw.decode('cp437')
    except UnicodeDecodeError as exc:
        raise PrintCompanionFormatError(f'unreadable text at {where}') from exc


def _text_run(data, start, limit, where, allow_cr=False):
    """Return one NUL-terminated printable string inside ``limit``.

    Only the Notice body is known to use ``0D`` between lines; every other
    measured field rejects it instead of reinterpreting the character.
    """
    stop = data.find(b'\x00', start, limit)
    _require(stop >= 0, f'unterminated string at {where}')
    raw = data[start:stop]
    _require(raw, f'empty string at {where}')
    allowed = 0x0D if allow_cr else None
    _require(all(32 <= byte < 127 or byte == allowed for byte in raw),
             f'unsupported control byte in {where}')
    return TextField(where, start, len(raw) + 1, raw, _decode(raw, where).replace('\r', '\n'))


def _description(data):
    stop = data.find(b'\x00', 0, DESCRIPTION_SIZE)
    _require(stop > 0, 'missing description terminator')
    raw = data[:stop]
    _require(all(32 <= byte < 127 for byte in raw), 'non-printable description byte')
    _require(not any(data[stop:DESCRIPTION_SIZE]), 'nonzero description padding')
    return _decode(raw, 'description')


def _face(block, offset, where):
    stop = block.find(b'\x00', offset)
    _require(stop > offset, f'missing face name at {where}')
    raw = block[offset:stop]
    _require(stop - offset <= 16 and all(32 < byte < 127 for byte in raw),
             f'unsupported face name at {where}')
    return _decode(raw, where)


def _card(data):
    _require(len(data) >= CARD_TEXT_START, 'truncated card')
    style1 = data[0x17:0x17 + CARD_STYLE_SIZE]
    style2 = data[0x84:0x84 + CARD_STYLE_SIZE]
    _require(style1 == style2, 'per-pane style difference is unsupported')
    _require(not any(data[CARD_RESERVED[0]:CARD_RESERVED[1]]), 'reserved card gap is not zero')
    front_length = int.from_bytes(data[CARD_FRONT_LENGTH_OFFSET:CARD_FRONT_LENGTH_OFFSET + 2], 'little')
    inside_length = int.from_bytes(data[CARD_INSIDE_LENGTH_OFFSET:CARD_INSIDE_LENGTH_OFFSET + 2], 'little')
    _require(front_length >= 2 and inside_length >= 2, 'implausible pane length')
    cursor = CARD_TEXT_START
    fields = []
    for label, declared in (('front', front_length), ('inside', inside_length)):
        stop = cursor + declared - 1
        _require(stop < len(data) and data[stop] == 0, f'{label} length disagrees with text')
        fields.append(_text_run(data, cursor, len(data), label))
        _require(len(fields[-1].raw) + 1 == declared, f'{label} length word disagrees')
        cursor = stop + 1
    _require(cursor == len(data), 'unexpected bytes after the card text')
    return ('card', _face(style1, 0x14, 'card face'), tuple(fields), None,
            ((0x17, CARD_TEXT_START, 'pane styles and pane-one length'),
             (0x6D, 0x84, 'reserved card gap')),
            ())


def _notice(data):
    _require(len(data) >= NOTICE_TEXT_BASE, 'truncated notice')
    span = int.from_bytes(data[NOTICE_GRAPHICS_LENGTH_OFFSET:NOTICE_GRAPHICS_LENGTH_OFFSET + 2], 'little')
    _require(span == 0 or span >= NOTICE_MIN_GRAPHICS,
             'graphics span is smaller than the measured form')
    text_start = NOTICE_TEXT_BASE + span
    _require(text_start < len(data), 'graphics span exceeds the notice')
    graphics = data[NOTICE_TEXT_BASE:text_start] or None
    body = data[text_start:]
    _require(body.endswith(b'\x00') and b'\x00' not in body[:-1], 'notice body is not one string')
    field = _text_run(data, text_start, len(data), 'body', allow_cr=True)
    _require(field.offset + field.declared_length == len(data), 'unexpected bytes after the notice body')
    unsupported = () if graphics is None else (
        'graphics span framing: only the declared length is validated, not its contents',)
    opaque = ((0x17, NOTICE_TEXT_BASE, 'notice header, including the optional graphics span length'),)
    if graphics is not None:
        opaque += ((NOTICE_TEXT_BASE, text_start, 'embedded graphics span'),)
    return ('notice', _face(data, 0x2B, 'notice face'), (field,), graphics, opaque, unsupported)


def _letter(data):
    _require(len(data) >= LETTER_TEXT_START, 'truncated letter')
    lengths = [int.from_bytes(data[o:o + 2], 'little') for o in LETTER_LENGTH_OFFSETS]
    guard = tuple(int.from_bytes(data[o:o + 2], 'little') for o in (0x72, 0x74))
    _require(guard == LETTER_GUARD, 'letter guard words changed')
    _require(all(2 <= n < len(data) for n in lengths), 'implausible letter length word')
    cursor = LETTER_TEXT_START
    labels = ('date', 'salutation', 'body', 'closing')
    fields = []
    for label, declared in zip(labels, lengths):
        stop = cursor + declared - 1
        _require(stop < len(data) and data[stop] == 0, f'{label} length disagrees with text')
        field = _text_run(data, cursor, len(data), label)
        _require(len(field.raw) + 1 == declared, f'{label} length word disagrees')
        fields.append(field)
        cursor = stop + 1
    trailing = data[cursor:]
    _require(len(trailing) <= 2 and not any(trailing), 'unexpected bytes after the letter strings')
    return ('letter', _face(data, 0x2A, 'letter face'), tuple(fields), None,
            ((0x17, LETTER_TEXT_START, 'letter style block and string length table'),),
            (('trailing zero bytes after the closing',) if trailing else ()))


def _tag(data):
    _require(len(data) >= TAG_MINIMUM, 'truncated name tag')
    _require(not any(data[0x36:0x40]), 'name tag gap is not zero')
    field = _text_run(data, TAG_FACE_OFFSET, len(data), 'tag face')
    return ('tag', field.text, (), None,
            ((0x17, TAG_MINIMUM, 'name-tag header including face name'),
             (TAG_MINIMUM, len(data), 'name-tag remainder')),
            ('name-tag body text representation not demonstrated',))


PROFILES = {'card': _card, 'notice': _notice, 'letter': _letter, 'tag': _tag}


def parse_bytes(source, kind):
    """Read one measured profile; ``kind`` must be the document type."""
    _require(isinstance(source, (bytes, bytearray, memoryview)), 'expected document bytes')
    _require(memoryview(source).nbytes <= MAX_BYTES, 'document exceeds the profile size bound')
    data = bytes(source)
    _require(kind in PROFILES, 'unknown Print Companion document kind')
    description = _description(data)
    parsed_kind, face, fields, graphics, opaque, unsupported = PROFILES[kind](data)
    return PrintCompanionDocument(parsed_kind, len(data), sha256(data).hexdigest(), description,
                                  face, fields, graphics, opaque, unsupported)


def parse_file(path, kind=None):
    """Read a bounded Print Companion file, inferring the kind from its extension."""
    path = Path(path)
    if kind is None:
        kind = KINDS.get(path.suffix.lower().lstrip('.'))
        _require(kind is not None, f'unsupported Print Companion extension: {path.suffix}')
    with path.open('rb') as handle:
        return parse_bytes(handle.read(MAX_BYTES + 1), kind)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('--kind', choices=sorted(PROFILES))
    parser.add_argument('--list', action='store_true', help='print the recovered text fields')
    args = parser.parse_args(argv)
    try:
        document = parse_file(args.source, args.kind)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.list:
        print(f'description: {document.description}')
        print(f'face: {document.face_name}')
        for field in document.fields:
            print(f'{field.label:<10} @0x{field.offset:04x} {field.text!r}')
        for note in document.unsupported:
            print(f'unsupported: {note}')
    else:
        print(json.dumps(asdict(document), default=bytes.hex, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

# CI-OPT-006 qualification change; comment only, no behaviour change.
