"""Bounded, read-only comparison of the measured Home Organizer databases.

The Home Organizer applications keep their records in one shared container
grammar, not in one shared schema:

* one 1 KiB header page with a MSB-first packed-12 page map at ``0x20``;
* one directory page whose entries are ``T 01 name 01 data 01 cols 01
  count 01 deleted 01 nextid 01 index [01 sort-ordinal ...] 01 02``;
* one DBCOLS self-schema table with six columns and the fixed widths
  ``80/80/4/4/1/1``;
* table rows framed ``80 id | field 01 ... field 01 02`` with the record ID
  equal to ``16 + physical position``;
* retired rows framed ``44 id ...``, which stay in the chain and are counted
  in the directory's deleted token and the next-ID token;
* a per-table index page with a 40-byte header and four 246-byte groups.

The Information Center parser in :mod:`deskmate_formats.database` validates one
exact directory profile. This module deliberately does *not* validate or write:
it reports the raw directory tokens, schemas, tails and counters so that
differences between applications stay visible instead of being normalised away.
Unknown bytes are retained and never interpreted.

Measured 2026-11-29 on the qualified RSX OEM DeskMate 03.04.04 installation;
see ``docs/research/home-organizer-container-20261129.md``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

PAGE = 1024
SELF_SCHEMA = (('cname', 80, 'C'), ('owner', 80, 'C'), ('pos', 4, 'N'),
               ('len', 4, 'N'), ('type', 1, 'C'), ('uniq', 1, 'N'))
ROW_LIVE, ROW_RETIRED = 0x80, 0x44
BASE_ID = 16


class ContainerError(ValueError):
    """Not a snapshot this bounded inspector accepts."""


def page_link(data, page):
    """MSB-first packed 12-bit page-map entry (shared DMDB framing)."""
    at = 0x20 + page + page // 2
    word = int.from_bytes(data[at:at + 2], 'big')
    return word & 0xFFF if page % 2 else word >> 4


def chain(data, start):
    pages, page = [], start
    while True:
        if not 2 <= page < len(data) // PAGE:
            raise ContainerError(f'page {page} outside the file')
        if page in pages:
            raise ContainerError('cyclic page chain')
        pages.append(page)
        link = page_link(data, page)
        if link == 0xFF8:
            return pages
        page = link


def directory(data):
    """Raw descriptors plus the bytes between the terminator and page 2."""
    cursor, entries = PAGE, []
    while cursor < 2 * PAGE and data[cursor] != 3:
        end = data.find(b'\x01\x02', cursor, 2 * PAGE)
        if end < 0:
            raise ContainerError('unterminated table descriptor')
        entries.append((cursor, tuple(data[cursor:end].split(b'\x01'))))
        cursor = end + 2
    if not entries or cursor >= 2 * PAGE:
        raise ContainerError('missing directory terminator')
    return entries, cursor, data[cursor + 1:2 * PAGE].rstrip(b'\0')


def framed_rows(data, pages, columns):
    """Walk framed rows in chain order, classifying live and retired rows."""
    live, retired = [], []
    for page in pages:
        offset, limit = page * PAGE, (page + 1) * PAGE
        while offset < limit and data[offset] != 3:
            prefix = data[offset]
            if prefix != ROW_RETIRED and not prefix & ROW_LIVE:
                raise ContainerError(f'unknown row prefix at 0x{offset:04X}')
            end = data.find(b'\x01\x02', offset + 2, limit)
            if end < 0:
                raise ContainerError(f'unterminated row at 0x{offset:04X}')
            values = tuple(data[offset + 2:end].split(b'\x01'))
            # The record ID is a big-endian 16-bit field: the writer stores
            # (id >> 8) | 0x80 and (id & 0xFF), so IDs above 255 appear as
            # 0x81 0x10 = 272. Retired rows use a 0x44 high byte.
            ident = int.from_bytes(data[offset:offset + 2], 'big')
            ident -= 0x4400 if prefix == ROW_RETIRED else 0x8000
            record = {'offset': offset, 'id': ident, 'field_count': len(values),
                      'values': values}
            (retired if prefix == ROW_RETIRED else live).append(record)
            offset = end + 2
    return live, retired


def schema_rows(data, descriptors):
    """DBCOLS rows in physical order: (name, owner, pos, width, type, uniq)."""
    for _, tokens in descriptors:
        if len(tokens) > 7 and tokens[1] == b'DBCOLS':
            pages = chain(data, int(tokens[2]))
            live, retired = framed_rows(data, pages, 6)
            return [{'offset': r['offset'], 'id': r['id'],
                     'columns': tuple(v.decode('ascii', 'replace') for v in r['values'])}
                    for r in live + retired], retired
    raise ContainerError('no DBCOLS descriptor')


def _self_schema_ok(rows):
    """The six DBCOLS rows describing DBCOLS itself, by position."""
    own = sorted((r['columns'] for r in rows if r['columns'][1] == 'DBCOLS'),
                 key=lambda columns: int(columns[2]) if columns[2].isdigit() else 0)
    return tuple((c[0], int(c[3]), c[4]) for c in own[:6]) == SELF_SCHEMA


def summarize(data):
    """Report one snapshot without normalising unknown bytes."""
    if len(data) % PAGE or len(data) < 6 * PAGE:
        raise ContainerError('not a whole number of at least six pages')
    if data[:4] not in (b'\x03FIL', b'\x03\x00\x00\x00'):
        raise ContainerError('unexpected header magic')
    descriptors, marker, tail = directory(data)
    rows, retired_schema = schema_rows(data, descriptors)
    owners = {}
    for row in rows:
        name, owner, pos = row['columns'][:3]
        owners.setdefault(owner, {})[int(pos) if pos.isdigit() else pos] = row['columns']
    tables = []
    for offset, tokens in descriptors:
        name = tokens[1].decode('ascii', 'replace')
        table = {'name': name, 'descriptor': offset, 'raw_tokens': list(tokens)}
        if len(tokens) < 8:
            tables.append(table)
            continue
        data_page, columns, count, deleted, next_id, index = (
            int(tokens[i]) for i in (2, 3, 4, 5, 6, 7))
        pages = chain(data, data_page)
        live, retired = framed_rows(data, pages, columns)
        schema = [owners.get(name, {})[n] for n in sorted(owners.get(name, {}))]
        table.update({
            'data_pages': pages, 'index_page': index, 'columns': columns,
            'count_token': count, 'deleted_token': deleted, 'next_id_token': next_id,
            'sort_ordinals': list(tokens[8:]),
            'live_rows': len(live), 'retired_rows': len(retired),
            'full_row_widths': all(r['field_count'] == columns for r in live),
            'schema': [(s[0], int(s[3]), s[4]) for s in schema],
            'row_offsets': [r['offset'] for r in live][:8],
            'ids': [r['id'] for r in live][:8],
            'contiguous': [r['id'] for r in live] == list(range(BASE_ID, BASE_ID + len(live))),
            'max_id': max((r['id'] for r in live), default=None),
        })
        if live:
            table['next_id_rule'] = '16+live+retired' if (
                next_id == BASE_ID + len(live) + len(retired)) else 'differs'
        tables.append(table)
    return {
        'sha256': hashlib.sha256(data).hexdigest(),
        'bytes': len(data),
        'pages': len(data) // PAGE,
        'magic': data[:4].hex(),
        'header_words': data[0x04:0x20].hex(),
        'directory_marker': marker,
        'directory_tail': tail.hex(),
        'schema_rows': len(rows),
        'retired_schema_rows': len(retired_schema),
        'self_schema_ok': _self_schema_ok(rows),
        'tables': tables,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('snapshots', nargs='+', type=Path)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    results = {}
    for path in args.snapshots:
        try:
            results[path.name] = summarize(path.read_bytes())
        except ContainerError as exc:
            results[path.name] = {'error': str(exc)}
    if args.json:
        print(json.dumps(results, indent=1))
        return
    for name, result in results.items():
        if 'error' in result:
            print(f'{name}: rejected: {result["error"]}')
            continue
        print(f'{name}: {result["bytes"]} bytes, {result["pages"]} pages, '
              f'magic {result["magic"]}, marker 0x{result["directory_marker"]:04X}, '
              f'tail {result["directory_tail"] or "<empty>"}')
        for table in result['tables']:
            if 'count_token' not in table:
                print(f'  {table["name"]}: descriptor only {table["raw_tokens"]}')
                continue
            print(f'  {table["name"]}: {table["live_rows"]}+{table["retired_rows"]} rows, '
                  f'next-ID {table["next_id_token"]} {table["next_id_rule"]}, '
                  f'pages {table["data_pages"]}, sort {table["sort_ordinals"]}')
            print(f'    schema {table["schema"]}')


if __name__ == '__main__':
    main()
