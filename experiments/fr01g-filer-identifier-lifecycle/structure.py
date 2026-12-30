"""FR-01G structural summary for Filer identifier-lifecycle evidence.

Uses the shared bounded Filer reader and reports the directory tokens, index
pages/groups, live and retired rows, and index order. It also reads the raw
directory descriptor tokens so an out-of-profile save can still be described.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import database, filer  # noqa: E402


def raw_descriptors(data):
    cursor, limit, found = database.PAGE_SIZE, 2 * database.PAGE_SIZE, []
    while cursor < limit and data[cursor] != 0x03:
        end = data.find(b'\x01\x02', cursor, limit)
        if end < 0:
            break
        tokens = [token.decode('ascii', 'replace')
                  for token in data[cursor:end].split(b'\x01')]
        if tokens and tokens[0] == 'T':
            found.append({'name': tokens[1] if len(tokens) > 1 else '',
                          'offset': cursor, 'tokens': tokens})
        cursor = end + 2
    return found


def _decode(values):
    return [value.decode('ascii', 'replace') for value in values]


def summary(data):
    result = {
        'size': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'raw_descriptors': raw_descriptors(data),
    }
    try:
        snapshot = filer.parse_bytes(data)
    except Exception as error:
        result['strict_error'] = f'{type(error).__name__}: {error}'
        return result
    table = snapshot.table('DATA')
    descriptors = {item['name']: item for item in result['raw_descriptors']}
    data_descriptor = descriptors.get('DATA', {})
    groups = []
    for position, group in enumerate(table.index_groups):
        page_ordinal, group_index = divmod(position, 4)
        entries = group.entries
        keys = [_decode(row.fields) for row in
                (snapshot.table('DATA').rows_by_address.get(entry.address, None)
                 for entry in ()) if row is not None]
        keys = []
        rows_by_address = {row.offset: row for row in table.rows}
        for entry in entries:
            row = rows_by_address.get(entry.address)
            keys.append(_decode(row.fields) if row is not None else None)
        groups.append({
            'page_ordinal': page_ordinal,
            'group': group_index,
            'tuples': len(entries),
            'routing_hex': group.routing_key.hex(),
            'sentinel': group.routing_key.hex() == 'ff' * 9 + '00',
            'first_key': keys[0] if keys else None,
            'last_key': keys[-1] if keys else None,
            'first_id': entries[0].record_id if entries else None,
            'last_id': entries[-1].record_id if entries else None,
        })
    result.update({
        'data_tokens': data_descriptor.get('tokens'),
        'record_count': table.record_count,
        'data_sort_ordinals': [int(token) for token in table.tokens[8:]],
        'next_id_token': int(table.tokens[6]),
        'data_pages': list(table.data_pages),
        'index_pages': list(table.index_pages),
        'groups': groups,
        'group_occupancy': [group['tuples'] for group in groups],
        'physical_row_count': len(table.rows),
        'physical_ids': [row.record_id for row in table.rows],
        'physical_keys_sample': {
            'first': _decode(table.rows[0].fields) if table.rows else None,
            'last': _decode(table.rows[-1].fields) if table.rows else None,
        },
        'retired_row_count': len(table.retired_rows),
        'retired_rows': [
            {'id': row.record_id, 'offset': row.offset,
             'fields': _decode(row.fields)}
            for row in table.retired_rows
        ],
        'index_order_ids': [entry.record_id for entry in table.entries],
        'index_order_keys': [
            _decode(rows_by_address[entry.address].fields)
            if entry.address in rows_by_address else None
            for entry in table.entries
        ],
    })
    ids = result['index_order_ids']
    if len(ids) > 40:
        result['index_order_ids_sample'] = {'first': ids[:8], 'last': ids[-8:]}
        result['index_order_keys_sample'] = {
            'first': result['index_order_keys'][:5],
            'last': result['index_order_keys'][-5:],
        }
    return result
