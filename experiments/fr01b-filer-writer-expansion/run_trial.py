"""FR-01B native acceptance trials for the Filer writer.

Each trial clones a stopped parent, optionally copies a candidate database over
`QRECORD.FIL` from a virtual floppy, opens it in native Filer, checks
Records -> Count, closes with Escape and extracts the whole DOS tree.

The transport, launch, replay and extraction helpers are the qualified FR-01
campaign automation (`experiments/fr01-filer-lifecycle/run_trial.py`); this
module only adds this campaign's private roots, port and candidate actions.
Guest control remains the authenticated loopback socket.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'experimental'))
sys.path.insert(0, str(ROOT / 'experiments' / 'fr01-filer-lifecycle'))

import run_trial as fr01  # noqa: E402
import draw_floppy  # noqa: E402

from deskmate_formats import filer, filer_writer  # noqa: E402

PORT = 8791
PRIVATE = ROOT / 'local-results' / 'fr01b'
fr01.PORT = PORT
fr01.PRIVATE = PRIVATE
fr01.WORK_ROOT = fr01.MACHINES / 'fr01b-local'

FIXTURES = ROOT / 'tests' / 'fixtures' / 'application-generated' / 'filer'


def empty():
    return (FIXTURES / 'qrecord-empty.fil').read_bytes()


def one():
    return (FIXTURES / 'qrecord-one.fil').read_bytes()


def copy_and_open(name):
    """Overwrite the parent's QRECORD.FIL from A: and open it in Filer."""
    return [('step', 22000), ('type', 'VER\n'), ('step', 600), ('shot', 'dos'),
            ('floppy', 0, 'PENDING'), ('step', 600),
            (f'type', f'COPY A:\\{name} C:\\DESKMATE\\QRECORD.FIL\n'), ('step', 900),
            ('type', 'Y\n'), ('step', 1800), ('shot', 'copied'),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'DESK FILER\n'), ('step', 6000),
            ('type', 'QRECORD.FIL'), ('step', 300), ('tap', fr01.DOWN), ('step', 200),
            ('tap', fr01.ENTER), ('step', 1800), ('shot', 'opened'),
            ('tap', fr01.F4), ('step', 250)] + [('tap', fr01.DOWN)] * 10 + [
            ('step', 200), ('tap', fr01.ENTER), ('step', 1500), ('shot', 'count'),
            ('tap', fr01.ENTER), ('step', 800), ('tap', fr01.ESC), ('step', 1800),
            ('shot', 'saved')]


def open_and_close_only():
    """Negative control: open the parent's own one-record file, Count, close."""
    return [('step', 12000), ('type', 'VER\n'), ('step', 400),
            ('type', 'CD \\DESKMATE\n'), ('step', 300),
            ('type', 'DESK FILER\n'), ('step', 6000),
            ('type', 'QRECORD.FIL'), ('step', 300), ('tap', fr01.DOWN), ('step', 200),
            ('tap', fr01.ENTER), ('step', 1800), ('shot', 'opened'),
            ('tap', fr01.F4), ('step', 250)] + [('tap', fr01.DOWN)] * 10 + [
            ('step', 200), ('tap', fr01.ENTER), ('step', 1500), ('shot', 'count'),
            ('tap', fr01.ENTER), ('step', 800), ('tap', fr01.ESC), ('step', 1800),
            ('shot', 'saved')]


TRIALS = {
    # A0: negative control on the native one-record file, no candidate.
    'a0-control': {'parent': 'qrecord-one', 'actions': open_and_close_only()},
    # A1: writer appends a second record whose key sorts after the existing one.
    'a1-second-after': {'parent': 'qrecord-one', 'actions': copy_and_open('QSECOND.FIL')},
    # A2: writer appends a third record, built from the one-record native parent.
    'a2-third-after': {'parent': 'qrecord-one', 'actions': copy_and_open('QTHIRD.FIL')},
    # A3: writer inserts a tuple at position 0, shifting the existing tuple.
    'a3-first-before': {'parent': 'qrecord-one', 'actions': copy_and_open('QFIRST.FIL')},
    # A4: writer appends a record whose key equals the existing one.
    'a4-duplicate-key': {'parent': 'qrecord-one', 'actions': copy_and_open('QDUP.FIL')},
}


def build_candidate(fields, parent, *, index_position):
    source = parent()
    candidate = filer_writer.append_record(source, fields, index_position=index_position)
    return candidate


def candidate_set(name):
    """Return {DOS name: bytes} for the requested trial, plus its digest source."""
    if name == 'a1-second-after':
        return {'QSECOND.FIL': build_candidate(['M9K2'], one, index_position=1)}
    if name == 'a2-third-after':
        two = build_candidate(['M9K2'], one, index_position=1)
        return {'QTHIRD.FIL': build_candidate(['Z9Q5'], lambda: two, index_position=2)}
    if name == 'a3-first-before':
        return {'QFIRST.FIL': build_candidate(['A1B2'], one, index_position=0)}
    if name == 'a4-duplicate-key':
        return {'QDUP.FIL': build_candidate(['F7Q9'], one, index_position=1)}
    raise KeyError(name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args(argv)
    if args.list:
        for name, trial in TRIALS.items():
            print(f'{name:20} parent={trial["parent"]}')
        return 0
    trial = TRIALS[args.trial]
    PRIVATE.mkdir(parents=True, exist_ok=True)
    shots = PRIVATE / 'shots' / args.trial
    shots.mkdir(parents=True, exist_ok=True)
    machine = fr01.clone(trial['parent'], args.trial)
    candidates = {}
    if args.trial != 'a0-control':
        candidates = candidate_set(args.trial)
        image_dir = PRIVATE / 'candidates' / args.trial
        image_dir.mkdir(parents=True, exist_ok=True)
        for filename, data in candidates.items():
            (image_dir / filename).write_bytes(data)
        image = image_dir / 'candidate.img'
        image.write_bytes(draw_floppy.data_floppy(candidates))
        trial = dict(trial)
        trial['actions'] = [(a[0], a[1], str(image)) if a[0] == 'floppy' else a
                            for a in trial['actions']]
    receipt = {'trial': args.trial, 'parent': trial['parent'], 'port': PORT,
               'candidates': {name: {'size': len(data),
                                     'sha256': __import__('hashlib').sha256(data).hexdigest()}
                              for name, data in candidates.items()}}
    receipt['launch'] = fr01.launch(machine)
    receipt['replay'] = fr01.replay(machine, trial['actions'], shots)
    receipt['stopped'] = fr01.wait_stopped(machine)
    if not receipt['stopped']:
        raise RuntimeError('emulator did not stop; disk not copied')
    parent_root = PRIVATE / 'parents' / trial['parent'].replace(':', '-')
    if not (parent_root / 'manifest.json').exists():
        fr01.extract(fr01.parent_dir(trial['parent']) / fr01.IMG, parent_root)
        (parent_root / 'manifest.json').write_text(
            __import__('json').dumps(fr01.manifest(parent_root), indent=1), encoding='utf-8')
    trial_root = fr01.extract(machine / fr01.IMG, PRIVATE / 'extracts' / args.trial)
    receipt['database'] = fr01.database_changes(parent_root, trial_root)
    saved = trial_root / 'DESKMATE' / 'QRECORD.FIL'
    if saved.exists():
        data = saved.read_bytes()
        receipt['saved'] = {'size': len(data),
                            'sha256': __import__('hashlib').sha256(data).hexdigest()}
        if candidates:
            name, candidate = next(iter(candidates.items()))
            receipt['saved']['equals_candidate'] = data == candidate
            try:
                table = filer.parse_bytes(data).table('DATA')
                receipt['saved']['records'] = table.record_count
                receipt['saved']['ids'] = [entry.record_id for entry in table.entries]
                receipt['saved']['fields'] = [
                    [value.decode('ascii', 'replace') for value in row.fields]
                    for row in sorted(table.rows, key=lambda item: item.offset)]
            except Exception as exc:  # record the refusal rather than failing the trial
                receipt['saved']['parse_error'] = f'{type(exc).__name__}: {exc}'
    (PRIVATE / 'receipts').mkdir(exist_ok=True)
    out = PRIVATE / 'receipts' / f'{args.trial}.json'
    out.write_text(__import__('json').dumps(receipt, indent=1), encoding='utf-8')
    summary = {key: receipt[key] for key in ('trial', 'stopped', 'saved')}
    summary['changed'] = receipt['database']['changed']
    summary['receipt'] = str(out)
    print(__import__('json').dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
