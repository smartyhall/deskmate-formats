"""Tolerant raw structural dump for measured Filer specimens.

The strict shared parser rejects real native variants it has not been taught,
for example the shorter sort descriptor that leaves stale bytes after the new
directory marker. This reader is deliberately separate from
`deskmate_formats.database`: it reports directory descriptors, index
subdivisions and DATA row spans without judging whether the file is acceptable,
so a rejected native specimen can still be described byte-exactly.

Output can contain guest bytes. Redirect it to a private receipt.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import struct

PAGE = 1024
INDEX_HEADER_SIZE = 40
GROUP = 246
ROW_MARKER = 0x80
#: A row ends at `0x01 0x02`; the `0x03` after the last row ends the row list.
ROW_TERMINATOR = b'\x01\x02'
ROW_LIST_END = 0x03


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def directory(data):
    """Return raw table descriptors: token list, byte range and terminator."""
    cursor, limit, out = PAGE, 2 * PAGE, []
    while cursor < limit and data[cursor] != 3:
        end = data.find(b'\x01\x02', cursor, limit)
        if end < 0:
            out.append({'offset': cursor, 'error': 'no terminator before 0x0800'})
            return out, None
        tokens = data[cursor:end].split(b'\x01')
        entry = {'offset': cursor, 'end': end, 'tokens': [t.decode('ascii', 'replace')
                                                          for t in tokens],
                 'raw_hex': data[cursor:end + 2].hex()}
        out.append(entry)
        cursor = end + 2
    marker = cursor if cursor < limit else None
    return out, marker


def index_page(data, page):
    """Every six-byte entry in the four subdivisions, with its group index."""
    entries, groups = [], []
    for group in range(4):
        base = page * PAGE + INDEX_HEADER_SIZE + GROUP * group
        live, cursor = [], base
        while cursor < base + GROUP:
            target_page, offset, ident = struct.unpack_from('<HHH', data, cursor)
            if (target_page, offset, ident) == (0, 0, 0):
                break
            live.append({'index_offset': cursor, 'page': target_page,
                         'in_page_offset': offset, 'record_id': ident})
            cursor += 6
        groups.append({'group': group, 'base': base, 'entries': len(live),
                       'tail_nonzero': any(data[cursor:base + GROUP])})
        entries.extend(live)
    return groups, entries


def rows(data, page, count):
    """Walk the packed row framing from the first record of a DATA page.

    A row ends at `0x01 0x02`, the measured row terminator, and the `0x03`
    after the last row ends the row list. They are different delimiters: a
    reader that searched for `0x01 0x03` would skip every row terminator and
    report the list end as a missing terminator.

    Returns the rows and a description of the byte that ends the row list.
    """
    out, cursor = [], page * PAGE
    for _ in range(count):
        if cursor + 2 > len(data) or data[cursor] != ROW_MARKER:
            out.append({'offset': cursor, 'error': 'row marker missing'})
            return out, {'offset': cursor, 'byte': None, 'terminator': False}
        end = data.find(ROW_TERMINATOR, cursor + 2)
        if end < 0:
            out.append({'offset': cursor, 'error': 'row terminator missing'})
            return out, {'offset': cursor, 'byte': None, 'terminator': False}
        end += 2
        fields = data[cursor + 2:end - 2].split(b'\x01')
        out.append({'offset': cursor, 'length': end - cursor,
                    'raw_hex': data[cursor:end].hex(),
                    'fields': [f.decode('ascii', 'replace') for f in fields]})
        cursor = end
    if cursor >= len(data):
        return out, {'offset': cursor, 'byte': None, 'terminator': False}
    return out, {'offset': cursor, 'byte': f'0x{data[cursor]:02x}',
                 'terminator': data[cursor] == ROW_LIST_END}


def report(data):
    tables, marker = directory(data)
    result = {'sha256': sha256(data), 'size': len(data),
              'directory': tables, 'marker_offset': marker,
              'marker_tail_nonzero_to': None}
    if marker is not None:
        tail = data[marker + 1:2 * PAGE]
        if any(tail):
            last = max(i for i, byte in enumerate(tail) if byte)
            result['marker_tail_nonzero_to'] = marker + 2 + last
            result['marker_tail_hex'] = tail[:96].hex()
    data_table = next((t for t in tables if len(t['tokens']) > 2 and t['tokens'][1] == 'DATA'), None)
    if data_table:
        tokens = data_table['tokens']
        data_page, index_page_number, count = int(tokens[2]), int(tokens[7]), int(tokens[4])
        groups, entries = index_page(data, index_page_number)
        row_list, row_list_end = rows(data, data_page, count)
        result.update({'data_page': data_page, 'index_page': index_page_number,
                       'record_count': count, 'groups': groups, 'entries': entries,
                       'rows': row_list, 'row_list_end': row_list_end})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    args = parser.parse_args(argv)
    import json
    print(json.dumps(report(Path(args.source).read_bytes()), indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
