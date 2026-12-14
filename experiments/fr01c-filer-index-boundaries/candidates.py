"""Build writer candidates that reproduce the FR-01C native growth trials.

Each candidate starts from the same one-record fixture the native base carries
and applies the writer once per inserted record, with the same values in the
same insertion order as the native session. If the writer reproduces the
measured behaviour, the candidate is byte-identical to the file native Filer
saved; the comparison is printed and, where the bytes differ, the first
differing offsets are reported.

    python candidates.py            # compare every measured trial
    python candidates.py n-t165     # one trial
    python candidates.py --write <directory>
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Loading this module must not change where ``deskmate_formats`` comes from: a
# portable test imports it by path, and in CI the installed wheel is the intended
# origin. A direct script run still resolves the checkout source.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'src'))

from deskmate_formats import filer_writer  # noqa: E402

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'
NATIVE = ROOT / 'local-results' / 'fr01c' / 'native' / 'saved'


def values(total, *, width=4, order='ascending'):
    """The same keys the native growth action list typed, in insertion order."""
    def key(index):
        if width == 4:
            return f'R{index + 16:03d}'
        if width == 6:
            return f'R{index + 16:03d}AA'
        raise ValueError(f'unsupported key width {width}')

    keys = [key(index) for index in range(total - 1)]
    return keys[::-1] if order == 'descending' else keys


def build(total, *, width=4, order='ascending', base=None):
    """Apply the writer once per record until the table holds `total` records."""
    data = (FIXTURES / 'qrecord-one.fil').read_bytes() if base is None else base
    count = 1
    for value in values(total, width=width, order=order):
        data = filer_writer.append_record(data, [value], index_position=count)
        count += 1
    return data


#: Native trial -> how its candidate is built. The name is the campaign's own.
TRIALS = {
    'n-t002': {},
    'n-t019': {},
    'n-t020': {},
    'n-t021': {},
    'n-t040': {},
    'n-t041': {},
    'n-t042': {},
    'n-t042-desc': {'order': 'descending'},
    'n-t079': {},
    'n-t080': {},
    'n-t081': {},
    'n-t082': {},
    'n-t164': {},
    'n-t165': {},
    'n-t165-w6': {'width': 6},
}


def records(name):
    return int(name.rsplit('-t', 1)[1].split('-')[0].lstrip('t').split('-')[0])


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = None
    if '--write' in argv:
        index = argv.index('--write')
        out = Path(argv[index + 1])
        del argv[index:index + 2]
        out.mkdir(parents=True, exist_ok=True)
    names = argv or list(TRIALS)
    report = {}
    for name in names:
        saved = NATIVE / name / 'QRECORD.FIL'
        if not saved.is_file():
            report[name] = {'status': 'no native save'}
            print(f'{name}: no native save')
            continue
        options = TRIALS[name]
        total = int(name.split('-t')[1].split('-')[0])
        candidate = build(total, **options)
        native = saved.read_bytes()
        entry = {'total': total, 'candidate_sha256': hashlib.sha256(candidate).hexdigest(),
                 'native_sha256': hashlib.sha256(native).hexdigest(),
                 'size': len(candidate), 'equals': candidate == native}
        if candidate != native:
            entry['first_differences'] = [
                offset for offset in range(min(len(candidate), len(native)))
                if candidate[offset] != native[offset]][:16]
        report[name] = entry
        print(json.dumps({name: entry}))
        if out is not None:
            (out / f'{name}.fil').write_bytes(candidate)
    print(json.dumps({'all_equal': all(entry.get('equals') for entry in report.values()),
                      'trials': len(report)}))
    return 0 if all(entry.get('equals') for entry in report.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
