"""Inspect measured DeskMate 3.05 Filer databases without modifying the source."""
import argparse
from dataclasses import asdict
import json
import sys

from . import database, filer_graphics


def parse_bytes(source):
    """Return the common database snapshot, including any retained 0x44 rows.

    The bounded Filer profile reads chained index pages, the structurally
    supported 15-bit live row ID range 16-32767 (``id_limit=0x8000``), and the
    bounded native directory residue left when Sort Order is cleared. Native
    Filer 3.05 saved 240 live records using every one-byte identifier from 16
    through 255 in FR-01F, then accepted a 241st record with 0x0110 (272) in
    FR-01G using the same two-byte live row header. Retired rows use only the
    measured ``0x44`` one-byte header: their accepted identifiers are 16-255,
    and ``id_limit`` does not widen that range. Extended retired-row framing
    above 255 is unresolved and rejected; no native trial observed it.
    """
    return _filer(database.parse_bytes(source, allow_retired=True,
                                       allow_legacy_filer_schema=True,
                                       allow_chained_indexes=True,
                                       allow_stale_directory_tail=True,
                                       id_limit=0x8000))


def parse_file(path):
    """Read a bounded Filer snapshot from disk."""
    return _filer(database.parse_file(path, allow_retired=True,
                                      allow_legacy_filer_schema=True,
                                      allow_chained_indexes=True,
                                      allow_stale_directory_tail=True,
                                      id_limit=0x8000))


def _filer(snapshot):
    names = {table.name for table in snapshot.tables}
    required = {'DBCOLS', 'LAYOUTS', 'DATA'}
    database.require(snapshot.data[:4] == b'\x03FIL' and required <= names <= required | {'GRAPHICS'},
                     'unsupported_schema', 'expected Filer DBCOLS, LAYOUTS and DATA')
    return snapshot


def _display_row(row):
    return {
        'offset': row.offset,
        'record_id': row.record_id,
        'index_offset': row.index_offset,
        'fields': [value.decode('ascii') if all(32 <= byte <= 126 for byte in value)
                   else None for value in row.fields],
        'fields_hex': [value.hex() for value in row.fields],
    }


def inspect_file(path, *, include_graphics=False):
    """Return JSON-compatible table definitions and Filer DATA in index order."""
    snapshot = parse_file(path)
    data = snapshot.table('DATA')
    result = {
        'sha256': snapshot.sha256,
        'size': len(snapshot.data),
        'tables': [
            {
                'name': table.name,
                'record_count': table.record_count,
                'data_pages': table.data_pages,
                'index_page': table.index_page,
                'index_pages': table.index_pages,
                'next_id_candidate': table.next_id_candidate,
                'columns': [
                    {'name': col.name, 'width': col.width, 'kind': col.kind}
                    for col in table.columns
                ],
            }
            for table in snapshot.tables
        ],
        'data_index': [asdict(entry) for entry in data.entries],
        'data_rows': [_display_row(row) for row in data.rows],
        'retired_data_rows': [_display_row(row) for row in data.retired_rows],
    }
    if include_graphics:
        result['graphics'] = [asdict(section) for section in filer_graphics.decode(snapshot)]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('--graphics', action='store_true', help='decode measured GRAPHICS sections')
    args = parser.parse_args(argv)
    try:
        result = inspect_file(args.source, include_graphics=args.graphics)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, default=bytes.hex, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
