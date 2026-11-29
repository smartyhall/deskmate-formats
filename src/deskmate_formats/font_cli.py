"""Inspect, build and interchange measured DeskMate FF1 outlines.

``compare`` is deliberately different from the other commands: it reads a
bounded candidate of any container, because deciding whether a file is
structurally compatible with a consumer must also work for files that are not
valid FF1 resources at all.  Every other command still requires a strictly
parsed FF1 resource.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from .ff1 import dixon_slot, parse_resource, serialize_resource
from .ff1_geometric import geometric_face
from .ff1_marker import marker_face
from .font_profile import TARGETS, compare_face
from .font_resources import MAX_SIZE, FontResourceError, OutlineFace, parse_bytes, parse_glyph_index


COMPARE_LIMIT = 32 * 1024 * 1024


def read_resource(path):
    with path.open('rb') as handle:
        return handle.read(MAX_SIZE + 1)


def read_candidate(path):
    """Read a bounded candidate of any container, not only an FF1 snapshot."""
    with path.open('rb') as handle:
        data = handle.read(COMPARE_LIMIT + 1)
    if len(data) > COMPARE_LIMIT:
        raise FontResourceError(f'candidate exceeds the {COMPARE_LIMIT // (1024 * 1024)} MiB '
                                'comparison limit')
    return data


def inspect(data):
    resource = parse_resource(data)
    directory = parse_bytes(data)
    return {
        'sha256': directory.sha256, 'size': directory.size, 'family': resource.family,
        'variants': [
            {'name': v.name, 'native_id': unpack_from('<H', record)[0],
             'prefix_hex': record[:12].hex(), 'trailer_hex': record[44:].hex()}
            for v, record in zip(directory.variants, resource.descriptors)
        ],
        'outline_bank_descriptor_hex': resource.bank_descriptor.hex(),
        'first_code': resource.first_code, 'glyph_count': len(resource.glyphs),
        'units_per_em': resource.units_per_em,
        'contour_count': sum(len(g.outline.contours) for g in resource.glyphs),
        'glyphs_with_auxiliary_data': sum(bool(g.outline.auxiliary) for g in resource.glyphs),
        'trailing_bytes': len(resource.trailing), 'section_pointer_38': unpack_from('<I', data, 38)[0],
        'native_acceptance': 'requires a native trial with this exact resource',
    }


def build(args, source, resource):
    """Run one command that produces or checks a strictly parsed FF1 resource."""
    if args.command in ('inspect', 'validate'):
        result = inspect(source)
        if args.command == 'validate':
            result['exact_roundtrip'] = serialize_resource(resource) == source
            if not result['exact_roundtrip']:
                raise FontResourceError('reconstruction differs from source bytes')
        return result
    if args.command == 'create':
        resource = geometric_face(args.family, face_id=args.face_id)
        output = serialize_resource(dixon_slot(resource) if args.dixon_slot else resource)
    elif args.command == 'marker':
        resource = marker_face(args.family, face_id=args.face_id, profile=args.profile)
        output = serialize_resource(dixon_slot(resource) if args.dixon_slot else resource)
    elif args.command == 'import':
        from .ff1_interchange import import_outline
        with args.source.open('rb') as handle:
            source = handle.read(COMPARE_LIMIT + 1)
        if len(source) > COMPARE_LIMIT:
            raise FontResourceError('modern font exceeds the 32 MiB input limit')
        resource, report = import_outline(source, args.family, face_id=args.face_id,
                                          native_text_map=args.native_text_map)
        output = serialize_resource(dixon_slot(resource) if args.dixon_slot else resource)
    elif args.command == 'export':
        from .ff1_interchange import export_cff
        output = export_cff(resource, native_text_map=args.native_text_map)
    elif args.command == 'specimen':
        from .draw_writer import new_outline_drawing
        face = OutlineFace(resource.family, sha256(source).hexdigest(), parse_glyph_index(source), source)
        output = new_outline_drawing(face, args.text, (450, 1200), point_size=args.point_size,
                                     width_percent=args.width)
    else:
        output = serialize_resource(resource)
        if output != source:
            raise FontResourceError('reconstruction differs from source bytes')
    with args.output.open('xb') as target:
        target.write(output)
    result = {'size': len(output), 'sha256': sha256(output).hexdigest()}
    if args.command == 'import':
        result.update(report)
    if args.command == 'export':
        result['limits'] = ['base outlines and nominal advances only', 'bounds-derived vertical metrics',
                            'native metadata and auxiliary data omitted']
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest='command', required=True)
    for command in ('inspect', 'validate', 'roundtrip', 'create', 'import', 'export', 'specimen',
                    'marker', 'compare'):
        sub = subcommands.add_parser(command)
        if command not in ('create', 'marker'):
            sub.add_argument('source', type=Path)
        if command not in ('inspect', 'validate', 'compare'):
            sub.add_argument('--output', required=True, type=Path)
        if command in ('create', 'import', 'marker'):
            sub.add_argument('--family', required=command == 'import', default='Lab Grid')
            sub.add_argument('--face-id', type=int, default=2)
            sub.add_argument('--dixon-slot', action='store_true',
                             help='emit the measured ten-descriptor Dixon replacement profile')
        if command == 'marker':
            sub.add_argument('--profile', choices=('base', 'extended'), default='base',
                             help='emit the base or the observed extended signature profile')
        if command == 'compare':
            sub.add_argument('--target', required=True, choices=tuple(TARGETS))
            sub.description = ('identify a candidate resource and its structural preconditions; '
                               'the candidate need not be valid FF1, and the report never claims '
                               'registration, native loading, rendering or interoperability')
        if command in ('import', 'export'):
            sub.add_argument('--native-text-map', action='store_true',
                             help='translate CP437 through the measured Draw base-outline slot map')
        if command == 'specimen':
            sub.add_argument('--text', default='H I E L O A V')
            sub.add_argument('--point-size', type=int, default=36)
            sub.add_argument('--width', type=int, default=100)
    args = parser.parse_args(argv)
    source = resource = None
    try:
        if args.command == 'compare':
            result = compare_face(read_candidate(args.source), args.target)
        else:
            if args.command in ('inspect', 'validate', 'roundtrip', 'export', 'specimen'):
                source = read_resource(args.source)
                resource = parse_resource(source)
            result = build(args, source, resource)
    except ImportError:
        parser.exit(2, 'outline interchange requires deskmate-formats[fonts]\n')
    except (OSError, ValueError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
