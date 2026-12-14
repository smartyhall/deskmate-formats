"""Tolerant structural reader for Filer index pages, groups and page allocation.

The strict reader in ``deskmate_formats.database`` refuses a chained index on
purpose: its supported profile is one index page per table. This campaign has
to describe what native Filer actually wrote at the 80/81 tuple boundary, so it
reads the same bytes without that one-policy assumption and reports the layout
as data.

Nothing here writes and nothing here decides collation. Every observation is
reported with its byte offset so a receipt can be checked against the file.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]

# Importing this module must not change where ``deskmate_formats`` comes from: a
# portable test loads it by path, and the run's own origin must answer. A direct
# script run still resolves the checkout source.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import database  # noqa: E402

PAGE = database.PAGE_SIZE
SENTINEL = database.INDEX_SENTINEL


def descriptors(data):
    """Read the directory descriptors without requiring a known table set."""
    cursor, limit, found = PAGE, 2 * PAGE, []
    while cursor < limit and data[cursor] != 0x03:
        end = data.find(b'\x01\x02', cursor, limit)
        if end < 0:
            raise ValueError(f'missing descriptor terminator at {cursor}')
        tokens = tuple(data[cursor:end].split(b'\x01'))
        found.append({'name': tokens[1].decode('ascii'),
                      'offset': cursor,
                      'tokens': [token.decode('ascii', 'replace') for token in tokens],
                      'data_page': int(tokens[2]),
                      'columns': int(tokens[3]),
                      'count': int(tokens[4]),
                      'next_id': int(tokens[6]),
                      'index_page': int(tokens[7]),
                      'sort_ordinals': [int(token) for token in tokens[8:]]})
        cursor = end + 2
    return found


def chain(data, start):
    """Follow a packed-12 page chain to its terminator."""
    pages, page = [], start
    while True:
        if page in pages:
            raise ValueError(f'cyclic chain at page {page}')
        pages.append(page)
        link = database.page_link(data, page)
        if link == 0xFF8:
            return pages
        page = link


def header_links(data):
    """Every packed-12 link word in the header page, by page ordinal."""
    return {page: database.page_link(data, page) for page in range(len(data) // PAGE + 1)}


def groups(data, index_pages):
    """Per page and subdivision: routing key bytes and tuple list."""
    result = []
    for ordinal, page in enumerate(index_pages):
        for group in range(4):
            routing_at = page * PAGE + 10 * group
            base = page * PAGE + database.INDEX_HEADER_SIZE + database.INDEX_GROUP_BYTES * group
            entries = []
            for slot in range(database.INDEX_GROUP_CAPACITY):
                at = base + 6 * slot
                target, offset, ident = (int.from_bytes(data[at + i:at + i + 2], 'little')
                                         for i in (0, 2, 4))
                if (target, offset, ident) == (0, 0, 0):
                    break
                entries.append({'tuple_at': at, 'page': target, 'offset': offset,
                                'id': ident})
            result.append({'page_ordinal': ordinal, 'page': page, 'group': group,
                           'routing_at': routing_at,
                           'routing': data[routing_at:routing_at + 10],
                           'sentinel': data[routing_at:routing_at + 10] == SENTINEL,
                           'entries': entries})
    return result


def physical_rows(data, data_pages):
    """The DATA stream as written, in page and byte order."""
    found = []
    for page in data_pages:
        cursor, limit = page * PAGE, (page + 1) * PAGE
        while cursor < limit:
            marker = data[cursor]
            if marker == 0x03:
                break
            if marker != 0x80:
                raise ValueError(f'unknown row marker 0x{marker:02x} at {cursor}')
            end = data.find(b'\x01\x02', cursor + 2, limit)
            if end < 0:
                raise ValueError(f'row without terminator at {cursor}')
            body = data[cursor + 2:end]
            found.append({'offset': cursor, 'id': data[cursor + 1],
                          'fields': tuple(body.split(b'\x01')) if body else (),
                          'raw_sha256': __import__('hashlib').sha256(
                              data[cursor:end + 2]).hexdigest()})
            cursor = end + 2
    return found


def roles(data, tables):
    """Name every page by the chain that owns it, so unexplained pages are visible."""
    names = {}
    for table in tables:
        for page in chain(data, table['data_page']):
            names.setdefault(page, f"{table['name']}.data")
        for page in chain(data, table['index_page']):
            names.setdefault(page, f"{table['name']}.index")
    names.setdefault(0, 'header')
    names.setdefault(1, 'directory')
    return {page: names.get(page, 'unreferenced')
            for page in range(len(data) // PAGE)}


def summary(data):
    """Everything this campaign claims to have measured, from one byte string."""
    tables = descriptors(data)
    data_table = next((table for table in tables if table['name'] == 'DATA'), None)
    if data_table is None:
        raise ValueError('no DATA descriptor')
    data_pages = chain(data, data_table['data_page'])
    index_pages = chain(data, data_table['index_page'])
    rows = physical_rows(data, data_pages)
    by_address = {row['offset']: row for row in rows}
    group_list = groups(data, index_pages)
    tuples = []
    for spec in group_list:
        for entry in spec['entries']:
            address = entry['page'] * PAGE + entry['offset']
            row = by_address.get(address)
            tuples.append({'page_ordinal': spec['page_ordinal'], 'group': spec['group'],
                           'tuple_at': entry['tuple_at'], 'address': address,
                           'id': entry['id'],
                           'fields': [value.decode('ascii', 'replace')
                                      for value in row['fields']] if row else None,
                           'row_found': row is not None})
    ordinals = data_table['sort_ordinals']
    ranges = {}
    for spec in group_list:
        key = (spec['page_ordinal'], spec['group'])
        entries = [entry for entry in tuples if (entry['page_ordinal'], entry['group']) == key]
        ranges[f'p{key[0]}g{key[1]}'] = {
            'tuples': len(entries),
            'routing_hex': spec['routing'].hex(),
            'sentinel': spec['sentinel'],
            'first_key': entries[0]['fields'] if entries else None,
            'last_key': entries[-1]['fields'] if entries else None,
            'first_id': entries[0]['id'] if entries else None,
            'last_id': entries[-1]['id'] if entries else None,
        }
    expected_routes = {}
    for spec in group_list:
        if spec['sentinel'] or not spec['entries']:
            continue
        last = by_address.get(spec['entries'][-1]['page'] * PAGE
                              + spec['entries'][-1]['offset'])
        expected_routes[f'p{spec["page_ordinal"]}g{spec["group"]}'] = (
            database.index_prefix(last['fields'], ordinals).hex() if last and ordinals else None)
    page_totals = {}
    for spec in group_list:
        page_totals[str(spec['page'])] = page_totals.get(str(spec['page']), 0) + len(spec['entries'])
    ids_by_page = {}
    for entry in tuples:
        ids_by_page.setdefault(str(entry['page_ordinal']), set()).add(entry['id'])
    duplicates = []
    seen = {}
    for entry in tuples:
        if entry['address'] in seen:
            duplicates.append(entry['address'])
        seen[entry['address']] = entry
    return {
        'size': len(data),
        'pages': len(data) // PAGE,
        'sha256': __import__('hashlib').sha256(data).hexdigest(),
        'descriptors': tables,
        'data_table': data_table,
        'data_pages': data_pages,
        'index_pages': index_pages,
        'index_page_count': len(index_pages),
        'page_roles': roles(data, tables),
        'header_links': {str(key): hex(value) for key, value in header_links(data).items()},
        'physical_rows': [{'offset': row['offset'], 'id': row['id'],
                          'fields': [value.decode('ascii', 'replace')
                                     for value in row['fields']]}
                         for row in rows],
        'physical_row_count': len(rows),
        'tuples': tuples,
        'tuple_count': len(tuples),
        'count_token': data_table['count'],
        'next_id_token': data_table['next_id'],
        'group_ranges': ranges,
        'routing_expected': expected_routes,
        'page_tuple_totals': page_totals,
        'duplicate_targets': duplicates,
        'index_order_ids': [entry['id'] for entry in tuples],
        'index_order_keys': [entry['fields'] for entry in tuples],
        'index_ids_sorted': all(a['id'] < b['id'] for a, b in zip(tuples, tuples[1:])),
        'groups_full_at_20': all(ranges[key]['tuples'] in (0, 20)
                                 for key in ranges
                                 if not ranges[key]['sentinel'] and ranges[key]['tuples']),
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print('usage: structure.py <file.fil> [more.fil]', file=sys.stderr)
        return 2
    for name in argv:
        data = Path(name).read_bytes()
        print(json.dumps({'file': name, 'summary': summary(data)}, default=str, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
