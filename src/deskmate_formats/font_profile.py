"""Compare a candidate font resource with a measured application profile.

This module answers one narrow question: is a candidate file structurally
acceptable to a stated consumer, and which parts of acceptance can only be
decided natively?  It never modifies the candidate and never claims that a
consumer rendered anything.

Four separations are deliberate:

* a *structural* pass says the measured reader's preconditions hold, including
  that every glyph payload decodes through the outline parser;
* ``stages`` names the other gates — registration, native loading, glyph
  rendering and measured interoperability — and leaves each unmeasured unless
  this module was given that evidence;
* ``structural`` summarises ``checks`` only.  Even its strongest value,
  ``pass-with-unmeasured-preconditions``, is not an interoperability claim;
* a foreign container is identified, not decoded.  The First Publisher FNT
  glyph grammar remains opaque.

A candidate need not be a valid FF1 resource.  Callers pass raw bytes, so an
FNT library, a damaged FF1 file or an unrelated container produces a report
rather than an exception.
"""
from dataclasses import asdict, dataclass
from hashlib import sha256
from struct import error as StructError, unpack_from

from .font_resources import (
    DIRECTORY_OFFSET, MAX_SIZE, RECORD_SIZE, FontResourceError, parse_bytes,
    parse_glyph_index, parse_glyph_outline,
)
from .ff1 import NATIVE_DIRECTORY_OFFSET

BASE_OUTER = b'\xbd\x7a\x00\x01\x01'
BASE_INNER = b'\x1e\xf3\x01\x01'
EXTENDED_OUTER = b'\xbd\x7a\x01\x01\x01'
EXTENDED_INNER = b'\x1e\xf3\x00\x01'
PROFILE_NAMES = {BASE_OUTER: 'base', EXTENDED_OUTER: 'extended'}

# Measured signatures of the observed consumers.
TARGETS = {
    'draw-3.05': {
        'label': 'DeskMate Draw 03.05.00',
        'kind': 'ff1',
        'outer': (BASE_OUTER, EXTENDED_OUTER),
        'profile_evidence': {'base': 'measured: generated resource installed and rendered',
                             'extended': 'unverified: the second profile is observed only in '
                                         'Express Publisher faces'},
        'first_code': 32,
        'code_count': 224,
        'units_per_em': 1000,
        'restrictions': ['Draw scans the DeskMate directory for *.FF1 at start-up',
                         'the directory record is located by header +30 (offset) and +32 (stride)',
                         'a second face needs an unused base ID and a distinct DOS filename'],
    },
    'text-3.05': {
        'label': 'DeskMate Text 03.05.00',
        'kind': 'ff1',
        'outer': (BASE_OUTER,),
        'profile_evidence': {'base': 'measured: generated resource rendered in a Text picture'},
        'first_code': 32,
        'code_count': 224,
        'units_per_em': 1000,
        'restrictions': ['the same runtime font module serves Text pictures and Filer text'],
    },
    'express-publisher-1.00': {
        'label': 'Express Publisher 1.00 (bundled runtime 03.05.00)',
        'kind': 'ff1',
        'outer': (BASE_OUTER, EXTENDED_OUTER),
        'profile_evidence': {'base': 'measured: installed faces Cobb, Dixon and Marin use it',
                             'extended': 'measured: installed faces Dingbat2 and Springer use it'},
        'first_code': 32,
        'code_count': 224,
        'units_per_em': 1000,
        'restrictions': [
            'FONTINST.PDM scans fontDir1\\*.FF1 and needs COBB.FF1, DIXON.FF1 and MARIN.FF1',
            'a scanned face is not selectable until Font Install registers it in slvefont.dat',
            'the installer addresses a face by the ID word at variant +0 and the name at +12',
            'the installer reports "Unsupported fonts were found and ignored."'],
        'requires_files': ('COBB.FF1', 'DIXON.FF1', 'MARIN.FF1'),
        'registration': 'the file must be copied into the font directory and registered by '
                        'Font Install (slvefont.dat) before it is selectable',
    },
    'first-publisher-2.01': {
        'label': 'PFS: First Publisher 2.01 (bundled runtime 03.02.00)',
        'kind': 'fnt',
        'container': 'macintosh-resource-map',
        'restrictions': ['the shipped FNT libraries are big-endian resource maps with FONT type',
                         'the FNT glyph payload grammar is opaque',
                         'the distribution contains no FF1 resource (measured)'],
    },
}


@dataclass(frozen=True)
class Check:
    check: str
    state: str
    detail: str


def _check(check, state, detail):
    return Check(check, state, detail)


def _finalise(report, target):
    """Summarise the checks and keep the unmeasured gates distinct."""
    report['checks'] = [asdict(item) if isinstance(item, Check) else item
                        for item in report['checks']]
    states = {item['state'] for item in report['checks']}
    structural = ('fail' if 'fail' in states else
                  'pass-with-unmeasured-preconditions' if 'unknown' in states else
                  'pass')
    report['structural'] = structural
    report['stages'] = {
        'structural': structural,
        'registration': 'unmeasured' if 'registration' in target else 'not-applicable',
        'native_loading': 'unmeasured',
        'glyph_rendering': 'unmeasured',
        'measured_interoperability': 'unmeasured',
    }
    if structural != 'fail':
        report['limitations'].append(
            'a structural result covers only the measured reader preconditions; '
            'registration, native loading, glyph rendering and measured '
            'interoperability are separate gates and are left unmeasured here')
    return report


def describe_container(data):
    """Identify the outer container without decoding any glyph grammar."""
    try:
        resource = parse_bytes(data)
        return {'container': 'ff1',
                'profile': PROFILE_NAMES.get(data[:5], 'unmeasured'),
                'family': resource.variants[0].name,
                'variants': len(resource.variants)}
    except FontResourceError:
        pass
    if len(data) >= 16:
        try:
            data_at, map_at, data_size, map_size = unpack_from('>IIII', data)
        except StructError:
            data_at = None
        if (data_at is not None and 16 <= data_at <= len(data)
                and data_at + data_size == map_at and map_at + map_size == len(data)):
            listed = []
            pointer_at = map_at + 24
            relative = unpack_from('>HH', data, pointer_at) if pointer_at + 4 <= len(data) else (0, 0)
            types_at = map_at + relative[0]
            if types_at + 2 <= len(data):
                types = unpack_from('>H', data, types_at)[0] + 1
                for index in range(min(types, 32)):
                    entry = types_at + 2 + 8 * index
                    if entry + 8 > len(data):
                        break
                    code, count = unpack_from('>4sH', data, entry)
                    listed.append({'type': code.decode('latin-1'),
                                   'resources': count + 1})
            return {'container': 'macintosh-resource-map', 'byte_order': 'big-endian',
                    'data_offset': data_at, 'map_offset': map_at, 'types': listed}
    return {'container': 'unknown'}


def _ff1_checks(data, target):
    checks = []
    name = target['label']
    checks.append(_check('snapshot_size', 'pass' if DIRECTORY_OFFSET <= len(data) <= MAX_SIZE else 'fail',
                         f'{len(data)} bytes; the measured profile is 66..{MAX_SIZE}'))
    outer_ok = data[:5] in target['outer']
    checks.append(_check('outer_signature',
                         'pass' if outer_ok else 'fail',
                         f'{data[:5].hex()} '
                         f'({PROFILE_NAMES.get(data[:5], "unmeasured")}); '
                         f'{name} accepts {", ".join(item.hex() for item in target["outer"])}'))
    marker_ok = data[32:34] == b'\x2e\x00'
    checks.append(_check('directory_marker', 'pass' if marker_ok else 'fail',
                         f'header[32:34] = {data[32:34].hex()}; measured 2e00'))
    try:
        resource = parse_bytes(data)
        error = None
    except FontResourceError as problem:
        resource, error = None, str(problem)
    checks.append(_check('directory_extent', 'fail' if error else 'pass',
                         error or f'{len(resource.variants)} variant record(s) at '
                                  f'{DIRECTORY_OFFSET:#04x}, stride {RECORD_SIZE}'))
    if resource is None:
        return checks, None, None
    offset, stride = unpack_from('<HH', data, 30)
    geometry_ok = (offset, stride) == (NATIVE_DIRECTORY_OFFSET, RECORD_SIZE)
    checks.append(_check('directory_geometry', 'pass' if geometry_ok else 'fail',
                         f'header +30 = {offset}, +32 = {stride}; measured '
                         f'{NATIVE_DIRECTORY_OFFSET}, {RECORD_SIZE}'))
    ids = [unpack_from('<H', record)[0] for record in
           (data[item.offset - 12:item.offset + 34] for item in resource.variants)]
    unique = len(ids) == len(set(ids))
    checks.append(_check('variant_ids_unique', 'pass' if unique else 'fail',
                         'IDs ' + ', '.join(str(value) for value in ids)))
    longest = max(len(item.name) for item in resource.variants)
    checks.append(_check('variant_name_length', 'pass' if longest <= 31 else 'fail',
                         f'longest name {longest} characters; the record holds 32 bytes'))
    coverage = (resource.first_code_word, resource.code_count_word) == (
        target['first_code'], target['code_count'])
    checks.append(_check('code_range', 'pass' if coverage else 'fail',
                         f'first {resource.first_code_word}, count {resource.code_count_word}; '
                         f'target {target["first_code"]}/{target["code_count"]}'))
    try:
        index = parse_glyph_index(data)
        glyph_error = None
    except FontResourceError as problem:
        index, glyph_error = None, str(problem)
    checks.append(_check('glyph_index', 'fail' if glyph_error else 'pass',
                         glyph_error or f'{len(index.entries)} ordered glyph extents'))
    if index is not None:
        units_ok = index.units_per_em_word == target['units_per_em']
        checks.append(_check('units_per_em', 'pass' if units_ok else 'fail',
                             f'{index.units_per_em_word}; target {target["units_per_em"]}'))
        try:
            for entry in index.entries:
                parse_glyph_outline(data, entry)
            outline_error = None
        except FontResourceError as problem:
            outline_error = str(problem)
        checks.append(_check('glyph_outlines', 'fail' if outline_error else 'pass',
                             outline_error or f'{len(index.entries)} glyph payload(s) '
                                              'decoded by the outline parser'))
    return checks, resource, index


def _measurements(data, resource, index):
    if resource is None or index is None:
        return {}
    advances = [entry.advance_word for entry in index.entries]
    overhang = auxiliary = 0
    for entry in index.entries:
        try:
            _, left, _, right, _, _, aux = unpack_from('<H4h2H', data, entry.offset)
        except StructError:
            continue
        auxiliary += bool(aux)
        overhang += right > entry.advance_word
    return {
        'size': len(data),
        'sha256': sha256(data).hexdigest(),
        'variants': len(resource.variants),
        'first_code': resource.first_code_word,
        'code_count': resource.code_count_word,
        'units_per_em': index.units_per_em_word,
        'advance_min': min(advances),
        'advance_max': max(advances),
        'glyphs_with_ink_beyond_advance': overhang,
        'glyphs_with_auxiliary_rows': auxiliary,
        'trailing_bytes': len(data) - (index.entries[-1].offset + index.entries[-1].size),
        'optional_tail_pointer': unpack_from('<I', data, 38)[0],
    }


def compare_face(data, target_name):
    """Report which structural preconditions of a measured consumer hold.

    The candidate is raw bytes of any container.  Malformed FF1 structures,
    malformed glyph payloads and foreign containers are reported as failed
    structural checks, not raised as parsing errors.
    """
    if target_name not in TARGETS:
        raise FontResourceError(f'unknown target: {target_name}')
    target = TARGETS[target_name]
    container = describe_container(data)
    report = {
        'target': target_name,
        'target_label': target['label'],
        'candidate_sha256': sha256(data).hexdigest(),
        'candidate_size': len(data),
        'container': container,
        'checks': [],
        'stages': {},
        'structural': None,
        'native_acceptance': 'unverified',
        'limitations': ['structural comparison only; this report does not claim '
                        'registration, loading or rendering'],
    }
    if target['kind'] == 'fnt':
        recognised = (container.get('container') == target['container']
                      and any(item['type'] == 'FONT' for item in container.get('types', ())))
        report['checks'] = [
            _check('fnt_resource_map', 'pass' if recognised else 'fail',
                   'big-endian resource map with FONT type' if recognised
                   else f'candidate is {container.get("container", "unknown")}; '
                        'First Publisher FNT is a big-endian resource map with FONT type')]
        report['limitations'].append('the FNT glyph payload grammar is not decoded')
        return _finalise(report, target)
    if container.get('container') != 'ff1' and data[:5] not in target['outer']:
        report['checks'] = [_check('outer_signature', 'fail',
                                   f'candidate is {container.get("container", "unknown")}, '
                                   'not an FF1 resource')]
        return _finalise(report, target)
    checks, resource, index = _ff1_checks(data, target)
    report['checks'] = checks
    report['measurements'] = _measurements(data, resource, index)
    profile = PROFILE_NAMES.get(data[:5], 'unmeasured')
    report['profile'] = profile
    report['profile_evidence'] = target.get('profile_evidence', {}).get(profile, 'unmeasured')
    if profile != 'base':
        report['checks'].append(_check(
            'base_profile', 'unknown',
            f'the candidate uses the {profile} profile; native acceptance of that profile '
            f'by {target["label"]} is {report["profile_evidence"]}'))
    if 'requires_files' in target:
        report['checks'].append(_check(
            'required_companion_fonts', 'unknown',
            'the installer also requires ' + ', '.join(target['requires_files'])
            + ' in the same directory; not a property of this file'))
    if 'registration' in target:
        report['checks'].append(_check('registration', 'unknown', target['registration']))
    report['restrictions'] = list(target['restrictions'])
    return _finalise(report, target)
