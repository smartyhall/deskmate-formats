"""Read-only analysis of the committed native Filer specimens.

Phase C of FR-01B: how the two index pages of the 175-record native specimen are
routed, where the split falls and which directory/chain entries change. Nothing
here writes; the strict parser refuses the multi-page state on purpose, so the
paged structure is read with the same tolerant helpers the specimen tests use.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import database  # noqa: E402

FIXTURES = ROOT / 'tests' / 'fixtures' / 'example-derived' / 'filer'
PAGE = database.PAGE_SIZE
GROWTH = 'carmaint-growth-175-records-20261129.fil'
THREE = 'carmaint-three-row-20261129.fil'


def descriptor(data, name='DATA'):
    cursor = PAGE
    while data[cursor] != 3:
        end = data.find(b'\x01\x02', cursor, 2 * PAGE)
        tokens = data[cursor:end].split(b'\x01')
        if tokens[1] == name.encode():
            return [token.decode('ascii') for token in tokens], end
        cursor = end + 2
    raise AssertionError(f'{name} descriptor missing')


def chain(data, page):
    pages = [page]
    while True:
        link = database.page_link(data, page)
        if link >= len(data) // PAGE:
            return pages
        pages.append(link)
        page = link


def physical_rows(data, pages):
    found = []
    for number, page in enumerate(pages):
        cursor, limit = page * PAGE, (page + 1) * PAGE
        while cursor < limit:
            if data[cursor] == 0x03:
                break
            assert data[cursor] == 0x80, hex(data[cursor])
            end = data.find(b'\x01\x02', cursor + 2, limit)
            assert end > 0
            found.append({'offset': cursor, 'id': data[cursor + 1],
                          'fields': tuple(data[cursor + 2:end].split(b'\x01'))})
            cursor = end + 2
    return found


def index_groups(data, pages):
    groups = []
    for page_number, page in enumerate(pages):
        for group in range(4):
            routing_at = page * PAGE + 10 * group
            routing = data[routing_at:routing_at + 10]
            base = page * PAGE + database.INDEX_HEADER_SIZE + database.INDEX_GROUP_BYTES * group
            entries = []
            for slot in range(database.INDEX_GROUP_CAPACITY):
                at = base + 6 * slot
                target, offset, ident = (int.from_bytes(data[at + i:at + i + 2], 'little')
                                         for i in (0, 2, 4))
                if (target, offset, ident) == (0, 0, 0):
                    break
                entries.append({'tuple_at': at, 'page': target, 'offset': offset, 'id': ident})
            groups.append({'page_ordinal': page_number, 'page': page, 'group': group,
                           'routing_at': routing_at, 'routing': routing, 'entries': entries})
    return groups


def main():
    data = (FIXTURES / GROWTH).read_bytes()
    tokens, end = descriptor(data)
    data_pages = chain(data, int(tokens[2]))
    index_pages = chain(data, int(tokens[7]))
    rows = {row['offset']: row for row in physical_rows(data, data_pages)}
    groups = index_groups(data, index_pages)
    print('DATA tokens:', tokens)
    print('data pages', data_pages, 'index pages', index_pages)
    print('header links', {hex(0x20 + page + page // 2): hex(database.page_link(data, page))
                           for page in [0, 1, *index_pages]})
    total = 0
    for spec in groups:
        entries = spec['entries']
        total += len(entries)
        first = rows[entries[0]['page'] * PAGE + entries[0]['offset']]['fields'] if entries else None
        last = rows[entries[-1]['page'] * PAGE + entries[-1]['offset']]['fields'] if entries else None
        print(f"index{spec['page_ordinal']} group{spec['group']} routing={spec['routing']!r} "
              f"n={len(entries)} first={first} last={last}")
        if entries:
            print('   ids', entries[0]['id'], '..', entries[-1]['id'],
                  'sorted_ids', all(a['id'] < b['id'] for a, b in zip(entries, entries[1:])))
    print('total tuples', total)

    # Where does each page's key span start and end, and is any record duplicated?
    ids_per_page = [[rowid for spec in groups if spec['page_ordinal'] == number
                     for rowid in (entry['id'] for entry in spec['entries'])]
                    for number in range(len(index_pages))]
    for number, ids in enumerate(ids_per_page):
        print('page', index_pages[number], 'ids', min(ids), '..', max(ids), 'count', len(ids))
    overlap = set(ids_per_page[0]) & set(ids_per_page[1])
    print('duplicated ids across pages', sorted(overlap))

    # Directory token deltas against the three-row control.
    three = (FIXTURES / THREE).read_bytes()
    three_tokens, _ = descriptor(three)
    print('three-row DATA tokens:', three_tokens)
    three_pages = chain(three, int(three_tokens[7]))
    print('three-row index pages', three_pages,
          'group sizes', [len(spec['entries']) for spec in index_groups(three, three_pages)])

    # Chains: compare header link words and directory counts.
    print('growth count/next', tokens[4], tokens[6])
    print('three  count/next', three_tokens[4], three_tokens[6])
    print(json.dumps({'slice': 'phase-c'}))


if __name__ == '__main__':
    main()
