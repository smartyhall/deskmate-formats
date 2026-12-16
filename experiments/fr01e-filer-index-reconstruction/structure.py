"""FR-01E structural summary over the shared Filer reader and FR-01D helper.

FR-01D's tolerant reader handled unsorted and sorted saves but did not expect
native 0x44 retired rows left by a deletion. This helper keeps FR-01D's
summary for files its reader handles (including the native stale directory tail
after Sort Order was cleared) and falls back to the shared bounded Filer
reader for native saves with retired rows.
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import database, filer  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'fr01e_fr01d_structure',
    Path(__file__).resolve().parents[1] / 'fr01d-filer-index-allocation' / 'structure.py')
_fr01d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fr01d)

PAGE = database.PAGE_SIZE
SENTINEL = database.INDEX_SENTINEL


def _decode(values):
    return [value.decode('ascii', 'replace') for value in values]


def _from_shared(data):
    snapshot = filer.parse_bytes(data)
    table = snapshot.table('DATA')
    descriptors = _fr01d.descriptors(data)
    data_table = next(item for item in descriptors if item['name'] == 'DATA')
    rows_by_address = {row.offset: row for row in table.rows}
    physical = [{'offset': row.offset, 'id': row.record_id,
                 'fields': _decode(row.fields), 'retired': True}
                for row in table.retired_rows]
    physical += [{'offset': row.offset, 'id': row.record_id,
                  'fields': _decode(row.fields), 'retired': False}
                 for row in table.rows]
    physical.sort(key=lambda item: item['offset'])
    tuples = []
    ranges = {}
    expected = {}
    ordinals = data_table['sort_ordinals']
    for position, group in enumerate(table.index_groups):
        page_ordinal, group_index = divmod(position, 4)
        key = f'p{page_ordinal}g{group_index}'
        entries = []
        for entry in group.entries:
            row = rows_by_address[entry.address]
            fields = _decode(row.fields)
            entries.append({'page_ordinal': page_ordinal, 'group': group_index,
                            'tuple_at': entry.index_offset, 'address': entry.address,
                            'id': entry.record_id, 'fields': fields, 'row_found': True})
        tuples.extend(entries)
        ranges[key] = {
            'tuples': len(entries),
            'routing_hex': group.routing_key.hex(),
            'sentinel': group.routing_key == SENTINEL,
            'first_key': entries[0]['fields'] if entries else None,
            'last_key': entries[-1]['fields'] if entries else None,
            'first_id': entries[0]['id'] if entries else None,
            'last_id': entries[-1]['id'] if entries else None,
        }
        if entries and group.routing_key != SENTINEL and ordinals:
            last_row = rows_by_address[group.entries[-1].address]
            expected[key] = database.index_prefix(last_row.fields, ordinals).hex()
    page_totals = {}
    for item in tuples:
        page_totals[str(table.index_pages[item['page_ordinal']])] = (
            page_totals.get(str(table.index_pages[item['page_ordinal']]), 0) + 1)
    keys = [list(_decode(row.fields)) for row in table.rows]
    ids = [entry.record_id for entry in table.entries]
    return {
        'size': len(data),
        'pages': len(data) // PAGE,
        'sha256': hashlib.sha256(data).hexdigest(),
        'descriptors': descriptors,
        'data_table': data_table,
        'data_pages': list(table.data_pages),
        'index_pages': list(table.index_pages),
        'index_page_count': len(table.index_pages),
        'page_roles': {},
        'header_links': {},
        'physical_rows': physical,
        'physical_row_count': len(physical),
        'retired_row_count': len(table.retired_rows),
        'tuples': tuples,
        'tuple_count': len(tuples),
        'count_token': table.record_count,
        'next_id_token': int(table.tokens[6]),
        'group_ranges': ranges,
        'routing_expected': expected,
        'page_tuple_totals': page_totals,
        'duplicate_targets': [],
        'index_order_ids': ids,
        'index_order_keys': keys,
        'index_ids_sorted': all(a < b for a, b in zip(ids, ids[1:])),
        'groups_full_at_20': all(
            value['tuples'] in (0, 20) for value in ranges.values()
            if not value['sentinel']),
    }


def summary(data):
    try:
        return _fr01d.summary(data)
    except ValueError:
        return _from_shared(data)
