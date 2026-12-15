#!/usr/bin/env python3
"""Bounded page-level mining for the historical documentation corpus.

The tool works from a manifest of *selected* documents. It verifies each
container and member against a recorded SHA-256, extracts text that is already
present (a PDF text layer, a plain-text file, an archive member), optionally
recognizes pages that carry no text with the laboratory's existing Windows OCR
worker, and builds a topic index in which every hit stays bound to a document
and a page (or line) locator.

It never writes to the archive, never executes archived content and never
sends material to an external service. Recognized text is evidence of what a
page appears to say, not a transcription: every page records how its text was
obtained so a reader can decide whether to check the original.

Subcommands:

    verify       MANIFEST --root ROOT
    extract      MANIFEST --root ROOT --output STORE.jsonl [--ocr] [--rasters DIR]
    index        MANIFEST --store STORE.jsonl --topics TOPICS.json --output INDEX.json
    verify-index INDEX.json --manifest MANIFEST [--store STORE.jsonl]
    status       STORE.jsonl

The index is built only from a store that has been bound back to the corpus
manifest: every record must name a manifest document, carry that document's
container digest, and present a page inventory that matches its kind. A store
record that is stale, duplicated, foreign or missing fails the run instead of
yielding a plausible index with wrong provenance. Index output is locator-only
by default; matched source text is emitted only with `--private-excerpts`, and
`verify-index` re-checks a published index against the manifest.

PyMuPDF is imported only for PDF documents, so text-only manifests and the
portable tests need no PDF dependency.
"""

from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import io
import json
import platform
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TOOL_NAME = 'document_mining.py'
TOOL_VERSION = '1.2.1'

MANIFEST_SCHEMA = 'deskmate-document-mining-manifest/1'
STORE_SCHEMA = 'deskmate-document-text/1'
INDEX_SCHEMA = 'deskmate-document-evidence-index/2'

PAGE_METHODS = ('source-text', 'embedded-text', 'ocr', 'empty')
STORED_KEYS = ('document_id', 'title', 'kind', 'container_path',
               'container_sha256', 'page_count', 'pages')

# Evidence classes, strongest first. A hit inherits the class of the page text
# that produced it; only a reviewed correction is exempt from page checking.
EVIDENCE_ORDER = ('reviewed-correction', 'source-text', 'embedded-text', 'ocr')

METHOD_EVIDENCE = {
    'source-text': 'source-text',
    'embedded-text': 'embedded-text',
    'ocr': 'ocr',
    'empty': 'empty',
}

REPLACEMENT = '\ufffd'

IDENTIFIER_PATTERNS = (
    ('version', re.compile(r'\b\d+\.\d{1,2}\b')),
    ('hexadecimal', re.compile(r'\b0[xX][0-9A-Fa-f]+\b')),
    ('filename', re.compile(
        r'\b[A-Z][A-Z0-9_]{1,7}\.(?:RES|DAT|PDM|ACC|R89|FF1|EXE|COM|HLP|LIB|'
        r'H|INC|ASM|C|MAP|DOC|INI|TXT|SND|FIG|WKS|CAL|ADB)\b')),
    ('catalog-number', re.compile(r'\b\d{2,3}-\d{3,4}\b')),
    ('command', re.compile(r'(?:^|\s)(?:F\d{1,2}|Alt\+|Ctrl\+)[A-Za-z0-9]?')),
)

# Technical content markers used to point later review at pages whose machine
# text or OCR needs checking. They are measurements of shape, never accuracy.
TECHNICAL_PATTERNS = (
    ('api-declaration', re.compile(
        r'(?m)^\s*(?:#\s*define\b|typedef\b|extern\b|'
        r'(?:int|void|unsigned|long|short|char|WORD|DWORD|LONG|INT|VOID)\s+'
        r'[A-Za-z_]\w*\s*\([^;\n]*\)\s*;)')),
    ('assembly-listing', re.compile(
        r'(?m)^\s*(?:[0-9A-F]{4,8}[: ]\s*)?'
        r'(?:MOV|ADD|SUB|XOR|CMP|TEST|PUSH|POP|CALL|JMP|INT|RET|LEA|INC|DEC|'
        r'AND|OR|NOP|JZ|JNZ|JE|JNE)\b')),
    ('table-likely', re.compile(r'(?m)^\S.{0,40}(?:\t|[ ]{4,})\S')),
)


class ManifestError(ValueError):
    """The manifest is structurally unusable."""


class IdentityError(ValueError):
    """A container or member does not match its recorded identity."""


class StoreError(ValueError):
    """The extraction store does not correspond to the corpus manifest."""


# ---------------------------------------------------------------------------
# Small helpers


def utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(
        microsecond=0).isoformat().replace('+00:00', 'Z')


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def digest_file(path):
    hasher = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def normalize_text(value):
    """Collapse layout whitespace while keeping identifiers and line breaks."""
    if not value:
        return ''
    text = value.replace('\r\n', '\n').replace('\r', '\n')
    lines = []
    for line in text.split('\n'):
        stripped = re.sub(r'[ \t\u00a0]+', ' ', line).strip()
        if stripped:
            lines.append(stripped)
    return '\n'.join(lines)


def has_usable_text(value):
    return bool(value and value.strip())


def page_flags(text):
    """Measured properties of a page's text, not a judgement about accuracy."""
    flags = []
    if not has_usable_text(text):
        flags.append('empty-text')
        return flags
    if REPLACEMENT in text:
        flags.append('replacement-characters')
    for name, pattern in IDENTIFIER_PATTERNS:
        if pattern.search(text):
            flags.append('identifier:' + name)
    lines = [line for line in text.split('\n') if line.strip()]
    numeric = [line for line in lines if re.fullmatch(r'[\d\s.,%$/+-]+', line)]
    if len(lines) >= 8 and len(numeric) * 2 >= len(lines):
        flags.append('dense-numeric-lines')
    if len(lines) >= 5 and sum(len(line) for line in lines) / len(lines) < 12:
        flags.append('fragmented-lines')
    if len(text) < 40:
        flags.append('short-text')
    for name, pattern in TECHNICAL_PATTERNS:
        if pattern.search(text):
            flags.append('technical:' + name)
    return flags


# ---------------------------------------------------------------------------
# Manifest and identity


def load_manifest(path):
    with open(path, encoding='utf-8') as handle:
        manifest = json.load(handle)
    if manifest.get('schema') != MANIFEST_SCHEMA:
        raise ManifestError(
            f'unsupported manifest schema: {manifest.get("schema")!r}')
    documents = manifest.get('documents')
    if not isinstance(documents, list) or not documents:
        raise ManifestError('manifest has no documents')
    seen = set()
    for document in documents:
        for key in ('id', 'title', 'kind', 'container', 'source_url'):
            if not document.get(key):
                raise ManifestError(f'document missing {key!r}: {document!r}')
        if document['kind'] not in ('pdf', 'text'):
            raise ManifestError(f'unsupported kind: {document["kind"]!r}')
        if document['id'] in seen:
            raise ManifestError(f'duplicate document id: {document["id"]!r}')
        seen.add(document['id'])
        container = document['container']
        for key in ('path', 'sha256', 'bytes'):
            if container.get(key) in (None, ''):
                raise ManifestError(
                    f'container of {document["id"]!r} missing {key!r}')
    return manifest


def container_path(document, root):
    """Resolve a container inside the archive root; refuse to escape it."""
    candidate = (Path(root) / document['container']['path']).resolve()
    root_path = Path(root).resolve()
    if root_path != candidate and root_path not in candidate.parents:
        raise IdentityError(
            f'container outside the archive root: {document["container"]["path"]!r}')
    return candidate


def read_container(document, root):
    path = container_path(document, root)
    if not path.is_file():
        raise IdentityError(f'missing container: {path}')
    data = path.read_bytes()
    expected = document['container']['sha256']
    if len(data) != int(document['container']['bytes']):
        raise IdentityError(
            f'size mismatch for {document["id"]!r}: {len(data)} != '
            f'{document["container"]["bytes"]}')
    actual = digest_bytes(data)
    if actual != expected:
        raise IdentityError(
            f'SHA-256 mismatch for {document["id"]!r}: {actual} != {expected}')
    return path, data


def member_bytes(document, data, member):
    """Return one member's bytes from the container."""
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise IdentityError(
            f'{document["id"]!r} declares a member but its container is not a ZIP')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        try:
            return archive.read(member)
        except KeyError:
            raise IdentityError(
                f'member not found in {document["id"]!r}: {member!r}') from None


def read_member(document, data):
    """Return (name, bytes) for a single-body document."""
    member = document.get('member')
    if not member:
        return None, data
    return member, member_bytes(document, data, member)


def verify(manifest, root):
    rows = []
    for document in manifest['documents']:
        row = {'document_id': document['id'], 'title': document['title']}
        try:
            path, data = read_container(document, root)
            members = document.get('members')
            if members:
                # A coherent document group: every member must be readable.
                digests = {name: digest_bytes(member_bytes(document, data, name))
                           for name in members}
                row.update({
                    'status': 'ok',
                    'container_sha256': digest_bytes(data),
                    'members': digests,
                    'body_bytes': sum(
                        len(member_bytes(document, data, name))
                        for name in members),
                })
            else:
                name, body = read_member(document, data)
                row.update({
                    'status': 'ok',
                    'container_sha256': digest_bytes(data),
                    'body_bytes': len(body),
                    'body_sha256': digest_bytes(body),
                    'member': name,
                })
        except (IdentityError, OSError) as error:
            row.update({'status': 'failed', 'error': str(error)})
        rows.append(row)
    return rows


def manifest_identity(manifest):
    """Digest of the document identities a store has to match.

    Only identity fields take part, so editing a note or a source URL does not
    change it, while adding a document, replacing a container, or changing a
    member list does.
    """
    canonical = []
    for document in sorted(manifest['documents'], key=lambda item: item['id']):
        entry = {
            'id': document['id'],
            'kind': document['kind'],
            'container': {
                'path': document['container']['path'],
                'bytes': int(document['container']['bytes']),
                'sha256': document['container']['sha256'],
            },
            'member': document.get('member'),
            'members': list(document.get('members') or []),
        }
        digests = document.get('member_digests')
        if digests:
            entry['member_digests'] = dict(sorted(digests.items()))
        canonical.append(entry)
    payload = json.dumps(
        {'schema': MANIFEST_SCHEMA, 'documents': canonical},
        sort_keys=True, separators=(',', ':')).encode('utf-8')
    return digest_bytes(payload)


def _require(condition, message):
    if not condition:
        raise StoreError(message)


def _validate_record(document, row):
    """Refuse any record whose identity or page inventory disagrees."""
    document_id = document['id']
    for key in STORED_KEYS:
        _require(key in row, f'{document_id}: store record is missing {key!r}')
    _require(row['title'] == document['title'],
             f'{document_id}: title differs from the manifest')
    _require(row['kind'] == document['kind'],
             f'{document_id}: kind {row["kind"]!r} is not the manifest '
             f'kind {document["kind"]!r}')
    _require(row['container_path'] == document['container']['path'],
             f'{document_id}: container path {row["container_path"]!r} is not '
             f'the manifest path {document["container"]["path"]!r}')
    _require(row['container_sha256'] == document['container']['sha256'],
             f'{document_id}: container SHA-256 {row["container_sha256"]!r} '
             'does not match the manifest')

    members = list(document.get('members') or [])
    digests = dict(document.get('member_digests') or {})
    if members:
        _require(list(row.get('members') or []) == members,
                 f'{document_id}: store members {row.get("members")!r} do not '
                 f'match the manifest members {members!r}')
        _require(not row.get('member'),
                 f'{document_id}: a grouped record must not name one member')
    else:
        if document.get('member'):
            _require(row.get('member') == document['member'],
                     f'{document_id}: member {row.get("member")!r} is not the '
                     f'manifest member {document["member"]!r}')
        body = document.get('body') or {}
        if body.get('sha256'):
            _require(row.get('body_sha256') == body['sha256'],
                     f'{document_id}: body SHA-256 does not match the manifest')
        if body.get('bytes') is not None:
            _require(row.get('body_bytes') == int(body['bytes']),
                     f'{document_id}: body size does not match the manifest')

    pages = row['pages']
    _require(isinstance(pages, list) and pages,
             f'{document_id}: store record has no pages')
    _require(row['page_count'] == len(pages),
             f'{document_id}: page_count {row["page_count"]!r} does not match '
             f'{len(pages)} page records')
    numbers = [page.get('page') for page in pages]
    _require(numbers == list(range(1, len(pages) + 1)),
             f'{document_id}: page numbers are not 1..{len(pages)} without '
             f'gaps: {numbers[:12]}')
    locators = [page.get('locator') for page in pages]
    _require(all(locators), f'{document_id}: a page has no locator')
    _require(len(set(locators)) == len(locators),
             f'{document_id}: page locators are not unique')
    for index, page in enumerate(pages):
        method = page.get('method')
        _require(method in PAGE_METHODS,
                 f'{document_id} page {index + 1}: unknown text method '
                 f'{method!r}')
        if document['kind'] == 'pdf':
            _require(method != 'source-text',
                     f'{document_id} page {index + 1}: a PDF page cannot be '
                     'plain source text')
            _require(page['locator'] == f'page {index + 1}',
                     f'{document_id} page {index + 1}: locator '
                     f'{page["locator"]!r} does not describe its page')
        elif members:
            _require(page.get('member') == members[index],
                     f'{document_id} page {index + 1}: member '
                     f'{page.get("member")!r} is not {members[index]!r}; the '
                     'store and the manifest are out of order')
            expected = digests.get(members[index])
            if expected:
                _require(page.get('member_sha256') == expected,
                         f'{document_id} page {index + 1}: member SHA-256 does '
                         f'not match the manifest for {members[index]!r}')
            _require(method not in ('embedded-text', 'ocr'),
                     f'{document_id} page {index + 1}: a plain-text member is '
                     f'recorded as {method!r}')
        else:
            _require(len(pages) == 1,
                     f'{document_id}: a single-body text document must have '
                     'exactly one page')
            _require(str(page['locator']).startswith('lines 1-'),
                     f'{document_id}: locator {page["locator"]!r} does not '
                     'describe the single text page')


def validate_store(manifest, rows):
    """Bind every store record to exactly one manifest document and back.

    Returns the records in manifest order, so nothing downstream depends on how
    the store happened to be written. Any duplicate, foreign, missing,
    mismatched or stale record raises StoreError before a hit is collected.
    """
    _require(rows, 'extraction store has no records')
    digest = manifest_identity(manifest)
    by_id = {}
    for row in rows:
        schema = row.get('schema')
        _require(schema == STORE_SCHEMA,
                 f'store record has schema {schema!r}, not {STORE_SCHEMA!r}; '
                 're-extract instead of indexing it')
        document_id = row.get('document_id')
        _require(document_id, 'store record has no document_id')
        _require(document_id not in by_id,
                 f'duplicate store record for {document_id!r}')
        by_id[document_id] = row
    known = {document['id'] for document in manifest['documents']}
    foreign = [document_id for document_id in by_id if document_id not in known]
    _require(not foreign,
             'store records are not in the manifest: ' + ', '.join(sorted(foreign)))
    missing = [document['id'] for document in manifest['documents']
               if document['id'] not in by_id]
    _require(not missing,
             'manifest documents have no store record: ' + ', '.join(missing))
    ordered = []
    for document in manifest['documents']:
        row = by_id[document['id']]
        bound = row.get('manifest_sha256')
        _require(bound in (None, digest),
                 f'{document["id"]}: record was extracted under manifest '
                 f'{bound!r}, which is not this manifest ({digest!r}); it is '
                 'stale')
        _validate_record(document, row)
        ordered.append(row)
    return ordered


# ---------------------------------------------------------------------------
# Text extraction


def decode_text_bytes(data):
    """CP437 with replacement, matching the catalogue's TXT convention."""
    return data.decode('cp437', errors='replace')


def text_pages(data):
    text = normalize_text(decode_text_bytes(data))
    lines = text.count('\n') + 1 if text else 0
    return [{
        'page': 1,
        'locator': 'lines 1-%d' % max(lines, 1),
        'method': 'source-text' if has_usable_text(text) else 'empty',
        'chars': len(text),
        'lines': lines,
        'text': text,
        'flags': page_flags(text),
    }]


def pdf_pages(data):
    import pymupdf

    document = pymupdf.open(stream=data, filetype='pdf')
    pages = []
    for index in range(document.page_count):
        raw = document.load_page(index).get_text()
        text = normalize_text(raw)
        pages.append({
            'page': index + 1,
            'locator': 'page %d' % (index + 1),
            'method': 'embedded-text' if has_usable_text(text) else 'empty',
            'chars': len(text),
            'text': text,
            'flags': page_flags(text),
        })
    return pages, document


def ocr_profile(pixels, language, worker):
    return {
        'engine': 'Windows.Media.Ocr',
        'engine_version': None,
        'windows_build': platform.version(),
        'language': language,
        'renderer': 'pymupdf',
        'pixels': pixels,
        'grayscale': True,
        'worker_sha256': digest_file(worker),
        'confidence': None,
    }


def render_page(document, page_number, output, pixels):
    import pymupdf
    page = document.load_page(page_number - 1)
    long_edge = max(page.rect.width, page.rect.height) or 1
    zoom = pixels / long_edge
    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY, alpha=False)
    pixmap.save(output)


def run_windows_ocr(directory, worker, language):
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive',
         '-ExecutionPolicy', 'RemoteSigned', '-File', str(worker),
         '-Directory', str(directory), '-Language', language],
        capture_output=True, encoding='utf-8', errors='replace',
        timeout=180, check=False)
    if result.returncode and not result.stdout.strip():
        raise RuntimeError(
            f'Windows OCR worker failed before producing a page '
            f'({result.returncode})')
    rows = []
    for line in result.stdout.splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def ocr_pages(document, pages, raster_root, pixels, language):
    """Recognize pages that carry no text. One worker at a time."""
    worker = Path(__file__).with_name('faxback_winocr.ps1').resolve()
    if not worker.is_file():
        raise RuntimeError(f'OCR worker not found: {worker}')
    pending = [page for page in pages if page['method'] == 'empty']
    if not pending:
        return []
    profile = ocr_profile(pixels, language, worker)
    raster_root.mkdir(parents=True, exist_ok=True)
    attempts = []
    with tempfile.TemporaryDirectory(dir=str(raster_root)) as directory:
        batch_dir = Path(directory)
        for page in pending:
            render_page(document, page['page'], batch_dir / f'{page["page"]}.png',
                        pixels)
        for row in run_windows_ocr(batch_dir, worker, language):
            number = int(row['name'])
            text = normalize_text('\n'.join(row.get('lines') or []))
            attempts.append({
                'page': number,
                'text': text,
                'profile': profile,
                'usable': has_usable_text(text),
            })
    return attempts


def luma_stats(samples):
    """Mean luma and fraction below near-white, for measuring empty scans."""
    if not samples:
        return {'mean': 0.0, 'nonwhite': 0.0}
    return {
        'mean': round(sum(samples) / len(samples), 1),
        'nonwhite': round(sum(1 for value in samples if value < 240) / len(samples), 3),
    }


def otsu_threshold(samples):
    """Return a simple global threshold for a grayscale byte buffer."""
    if not samples:
        return 128
    histogram = [0] * 256
    for value in samples:
        histogram[value] += 1
    total = len(samples)
    sum_all = sum(index * count for index, count in enumerate(histogram))
    sum_background = 0.0
    weight_background = 0
    best_variance, best_threshold = 0.0, 128
    for threshold in range(256):
        weight_background += histogram[threshold]
        if weight_background == 0:
            continue
        weight_foreground = total - weight_background
        if weight_foreground == 0:
            break
        sum_background += threshold * histogram[threshold]
        mean_background = sum_background / weight_background
        mean_foreground = (sum_all - sum_background) / weight_foreground
        variance = weight_background * weight_foreground * (mean_background - mean_foreground) ** 2
        if variance > best_variance:
            best_variance, best_threshold = variance, threshold
    return best_threshold


def stretch_grayscale(samples):
    """Stretch the 2nd-98th percentile range to 0-255."""
    if not samples:
        return samples
    ordered = sorted(samples)
    low = ordered[int(len(ordered) * 0.02)]
    high = ordered[int(len(ordered) * 0.98)]
    if high <= low:
        return samples
    scale = 255.0 / (high - low)
    table = bytes(0 if value <= low else min(255, int((value - low) * scale))
                  for value in range(256))
    return samples.translate(table)


def binarize_grayscale(samples, threshold):
    """Map grayscale bytes to black and white at a threshold.

    The Otsu threshold is the darkest intensity of the lighter class boundary:
    values equal to the threshold belong to the darker class and map to black.
    """
    table = bytes(0 if value <= threshold else 255 for value in range(256))
    return samples.translate(table)


def recovery_usable(text):
    """Strict quality gate for OCR recovered from a page with no text layer.

    A handful of characters picked up from a photo or border is not recovery;
    require at least 20 characters and three alphabetic tokens.
    """
    return (has_usable_text(text) and len(text) >= 20
            and len(re.findall(r'[A-Za-z]{2,}', text)) >= 3)


def select_recovered_text(variants):
    """Return the usable variant with the most text, preferring plain."""
    usable = [(name, text) for name, text in variants.items()
              if recovery_usable(text)]
    if not usable:
        return None, None
    preference = {'plain': 0, 'stretch': 1, 'binary': 2,
                  'r90': 3, 'r180': 4, 'r270': 5}
    usable.sort(key=lambda item: (-len(item[1]), preference.get(item[0], 9), item[0]))
    return usable[0]


def recovery_profile(pixels, language, worker, variant):
    preprocess = 'plain'
    rotation = 0
    if variant.startswith('stretch'):
        preprocess = 'stretch'
    elif variant.startswith('binary'):
        preprocess = 'binary'
    elif variant.startswith('r'):
        match = re.match(r'r(\d+)', variant)
        rotation = int(match[1]) if match else 0
    base = {'engine': 'Windows.Media.Ocr', 'engine_version': None,
            'windows_build': platform.version(), 'language': language,
            'renderer': 'pymupdf', 'pixels': pixels, 'grayscale': True,
            'worker_sha256': digest_file(worker), 'confidence': None}
    if preprocess == 'plain' and not rotation:
        return base
    return base | {'preprocess': preprocess, 'rotation': rotation, 'variant': variant}


def render_pixmap(document, page_number, pixels):
    import pymupdf
    page = document.load_page(page_number - 1)
    long_edge = max(page.rect.width, page.rect.height) or 1
    zoom = pixels / long_edge
    return page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom),
                           colorspace=pymupdf.csGRAY, alpha=False)


def recover_empty_pages(manifest, rows, root, raster_root, pixels=3000,
                        language='en-US'):
    """Retry empty PDF pages with bounded render and preprocessing variants.

    Every attempt is retained in the private store with its profile and text;
    a blank scan is recorded as a measured state, not as recovered text. No
    page that already carries text is reprocessed.
    """
    import pymupdf
    worker = Path(__file__).with_name('faxback_winocr.ps1').resolve()
    if not worker.is_file():
        raise RuntimeError(f'OCR worker not found: {worker}')
    ordered = validate_store(manifest, rows)
    by_id = {document['id']: document for document in manifest['documents']}
    raster_root = Path(raster_root)
    raster_root.mkdir(parents=True, exist_ok=True)
    counts = {'pages_considered': 0, 'pages_recovered': 0,
              'pages_blank_scan': 0, 'pages_no_usable_text': 0,
              'variants_attempted': 0, 'failures': 0}
    planned = []
    with tempfile.TemporaryDirectory(prefix='recovery-', dir=str(raster_root)) as temp:
        directory = Path(temp)
        for row in ordered:
            document = by_id[row['document_id']]
            if document['kind'] != 'pdf':
                continue
            empty = [page for page in row['pages'] if page['method'] == 'empty']
            if not empty:
                continue
            try:
                _, data = read_container(document, root)
                _, body = read_member(document, data)
                pdf = pymupdf.open(stream=body, filetype='pdf')
            except Exception as error:  # noqa: BLE001 - recorded per document
                counts['failures'] += 1
                for page in empty:
                    page['recovery'] = {'state': 'source-failed', 'detail': str(error)}
                continue
            try:
                for page in empty:
                    counts['pages_considered'] += 1
                    number = page['page']
                    try:
                        base = render_pixmap(pdf, number, pixels)
                    except Exception as error:  # noqa: BLE001
                        counts['failures'] += 1
                        page['recovery'] = {'state': 'render-failed', 'detail': str(error)}
                        continue
                    stats = luma_stats(base.samples)
                    variants = {}
                    if stats['mean'] > 254.5 and stats['nonwhite'] < 0.005:
                        page['recovery'] = {
                            'state': 'blank-scan', 'pixels': pixels,
                            'mean': stats['mean'], 'nonwhite': stats['nonwhite'],
                        }
                        counts['pages_blank_scan'] += 1
                        continue
                    variants['plain'] = base
                    variants['stretch'] = pymupdf.Pixmap(
                        pymupdf.csGRAY, base.width, base.height,
                        stretch_grayscale(base.samples), False)
                    variants['binary'] = pymupdf.Pixmap(
                        pymupdf.csGRAY, base.width, base.height,
                        binarize_grayscale(base.samples, otsu_threshold(base.samples)), False)
                    if stats['mean'] < 250:
                        variants['r90'] = base.flip_rotate(pymupdf.Pixmap.ROTATE_90)
                        variants['r180'] = base.flip_rotate(pymupdf.Pixmap.ROTATE_180)
                        variants['r270'] = base.flip_rotate(pymupdf.Pixmap.ROTATE_270)
                    keys = {}
                    for name, pix in variants.items():
                        key = f'{len(planned):04d}_{name}'
                        pix.save(directory / (key + '.png'))
                        keys[name] = key
                        counts['variants_attempted'] += 1
                    planned.append((row, page, keys, stats))
            finally:
                pdf.close()
        recognized = {}
        failed = []
        for start in range(0, len(planned), 3):
            chunk = planned[start:start + 3]
            chunk_dir = directory / f'chunk-{start:04d}'
            chunk_dir.mkdir()
            for _, _, keys, _ in chunk:
                for key in keys.values():
                    (directory / (key + '.png')).replace(chunk_dir / (key + '.png'))
            try:
                rows_out = run_windows_ocr(chunk_dir, worker, language)
                for item in rows_out:
                    recognized[item['name']] = '\n'.join(item.get('lines') or [])
            except Exception as error:  # noqa: BLE001 - recorded per chunk
                counts['failures'] += 1
                for _, page, _, _ in chunk:
                    page['recovery'] = {'state': 'worker-failed', 'detail': str(error)}
                failed.extend(chunk)
        planned = [item for item in planned if item not in failed]
    for row, page, keys, stats in planned:
        texts = {}
        page_attempts = []
        for name, key in keys.items():
            text = normalize_text(recognized.get(key, ''))
            texts[name] = text
            page_attempts.append({
                'page': page['page'], 'variant': name, 'text': text,
                'usable': recovery_usable(text),
                'profile': recovery_profile(pixels, language, worker, name),
                'flags': page_flags(text) if recovery_usable(text) else ['empty-text'],
                'source': 'enhanced-recovery',
            })
        row.setdefault('ocr_attempts', []).extend(page_attempts)
        best_name, best_text = select_recovered_text(texts)
        summary = [{'variant': name, 'chars': len(text),
                    'usable': recovery_usable(text)} for name, text in texts.items()]
        if best_name is not None:
            page.update({
                'method': 'ocr', 'text': best_text, 'chars': len(best_text),
                'flags': page_flags(best_text),
                'ocr_profile': recovery_profile(pixels, language, worker, best_name),
                'recovery': {
                    'state': 'recovered', 'pixels': pixels,
                    'best_variant': best_name, 'variants': summary,
                    'mean': stats['mean'], 'nonwhite': stats['nonwhite'],
                },
            })
            counts['pages_recovered'] += 1
        else:
            page['recovery'] = {
                'state': 'no-usable-text', 'pixels': pixels,
                'best_variant': None, 'variants': summary,
                'mean': stats['mean'], 'nonwhite': stats['nonwhite'],
            }
            counts['pages_no_usable_text'] += 1
    return ordered, counts


def group_pages(document, data):
    """One page per archive member, keeping the member as the locator."""
    pages = []
    for index, member in enumerate(document['members'], start=1):
        body = member_bytes(document, data, member)
        text = normalize_text(decode_text_bytes(body))
        lines = text.count('\n') + 1 if text else 0
        pages.append({
            'page': index,
            'locator': '%s (lines 1-%d)' % (member, max(lines, 1)),
            'member': member,
            'member_sha256': digest_bytes(body),
            'method': 'source-text' if has_usable_text(text) else 'empty',
            'chars': len(text),
            'lines': lines,
            'text': text,
            'flags': page_flags(text),
        })
    return pages


def extract_document(document, root, raster_root, ocr, pixels, language,
                     *, manifest_sha256=None):
    _, data = read_container(document, root)
    if document.get('members'):
        pages = group_pages(document, data)
        return {
            'schema': STORE_SCHEMA,
            'manifest_sha256': manifest_sha256,
            'document_id': document['id'],
            'title': document['title'],
            'kind': 'text',
            'container_path': document['container']['path'],
            'container_sha256': digest_bytes(data),
            'members': list(document['members']),
            'page_count': len(pages),
            'pages': pages,
            'ocr_attempts': [],
        }
    name, body = read_member(document, data)
    if document['kind'] == 'pdf':
        pages, pdf = pdf_pages(body)
        attempts = []
        if ocr and any(page['method'] == 'empty' for page in pages):
            attempts = ocr_pages(pdf, pages, raster_root, pixels, language)
            by_page = {item['page']: item for item in attempts}
            for page in pages:
                attempt = by_page.get(page['page'])
                if attempt and attempt['usable']:
                    page.update({
                        'method': 'ocr',
                        'text': attempt['text'],
                        'chars': len(attempt['text']),
                        'flags': page_flags(attempt['text']),
                        'ocr_profile': attempt['profile'],
                    })
        pdf.close()
    else:
        pages = text_pages(body)
        attempts = []
    row = {
        'schema': STORE_SCHEMA,
        'manifest_sha256': manifest_sha256,
        'document_id': document['id'],
        'title': document['title'],
        'kind': document['kind'],
        'container_path': document['container']['path'],
        'container_sha256': digest_bytes(data),
        'member': name,
        'body_sha256': digest_bytes(body),
        'body_bytes': len(body),
        'page_count': len(pages),
        'pages': pages,
        'ocr_attempts': attempts,
    }
    return row


def row_matches_document(document, row):
    """True when a store row describes the same content as a manifest entry."""
    if row.get('kind') != document['kind']:
        return False
    if row.get('container_sha256') != document['container']['sha256']:
        return False
    members = list(document.get('members') or [])
    if members:
        if list(row.get('members') or []) != members:
            return False
        return len(row.get('pages') or []) == len(members)
    if row.get('member') != document.get('member'):
        return False
    body = document.get('body') or {}
    if body.get('sha256') and row.get('body_sha256') != body['sha256']:
        return False
    if body.get('bytes') is not None and row.get('body_bytes') != int(body['bytes']):
        return False
    return True


def find_reusable_row(document, rows):
    """Match a previous store row by content identity, not its old manifest.

    A matching row still has to pass validate_store under the new manifest; this
    only avoids re-extracting PDFs and re-running OCR for unchanged bytes.
    """
    for row in rows:
        if not row_matches_document(document, row):
            continue
        reused = copy.deepcopy(row)
        reused['document_id'] = document['id']
        reused['title'] = document['title']
        reused['container_path'] = document['container']['path']
        reused.pop('manifest_sha256', None)
        return reused
    return None


def write_store(rows, output):
    with open(output, 'w', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')


def read_store(path):
    rows = []
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


# ---------------------------------------------------------------------------
# Index


def load_topics(path):
    with open(path, encoding='utf-8') as handle:
        topics = json.load(handle)
    if not isinstance(topics, list) or not topics:
        raise ManifestError('topics file has no topics')
    for topic in topics:
        for key in ('id', 'title', 'query', 'require'):
            if not topic.get(key):
                raise ManifestError(f'topic missing {key!r}: {topic!r}')
    return topics


def first_line(text, match_start):
    return text.count('\n', 0, match_start) + 1


def index_provenance(manifest, rows, manifest_digest, store_digest):
    """Everything an index depends on, in a form a reader can re-check."""
    documents = []
    for document, row in zip(manifest['documents'], rows):
        entry = {
            'document_id': document['id'],
            'container_path': document['container']['path'],
            'container_bytes': int(document['container']['bytes']),
            'container_sha256': document['container']['sha256'],
            'page_count': len(row['pages']),
        }
        members = list(document.get('members') or [])
        if members:
            entry['members'] = members
        elif document.get('member'):
            entry['member'] = document['member']
        documents.append(entry)
    bound = all(row.get('manifest_sha256') for row in rows)
    return {
        'tool': {
            'name': TOOL_NAME,
            'version': TOOL_VERSION,
            'manifest_schema': MANIFEST_SCHEMA,
            'store_schema': STORE_SCHEMA,
        },
        'manifest': {
            'schema': MANIFEST_SCHEMA,
            'digest': manifest_digest,
            'documents': len(documents),
            'campaign': manifest.get('campaign'),
            'archive_root': manifest.get('archive_root'),
        },
        'store': {
            'schema': STORE_SCHEMA,
            'digest': store_digest,
            'records': len(rows),
            'manifest_binding': (
                'manifest-digest' if bound else 'content-identities'),
        },
        'documents': documents,
    }


def build_index(manifest, rows, topics, max_per_topic, *,
                include_excerpts=False, store_digest=None):
    """Build the topic index, but only from a store bound to the manifest.

    Locator-only output is the default. Matched source text is emitted only
    when the caller asks for it, so a published index cannot carry recognised
    or transcribed material by accident.
    """
    rows = validate_store(manifest, rows)
    manifest_digest = manifest_identity(manifest)
    corpus_pages = sum(len(row['pages']) for row in rows)
    with_text = sum(
        1 for row in rows for page in row['pages']
        if has_usable_text(page['text']))
    index = {
        'schema': INDEX_SCHEMA,
        'generated_utc': utc(),
        'locators_only': not include_excerpts,
        'corpus': {
            'documents': len(rows),
            'pages': corpus_pages,
            'pages_with_text': with_text,
            'pages_without_text': corpus_pages - with_text,
        },
        'evidence_order': list(EVIDENCE_ORDER),
        'caution': (
            'A hit records where a topic term appears and how that text was '
            'obtained. It is not a technical claim. Embedded PDF text and OCR '
            'are machine-derived and must be read on the original page before '
            'any identifier, procedure or value is repeated.'),
        'provenance': index_provenance(
            manifest, rows, manifest_digest, store_digest),
        'topics': [],
    }
    for topic in topics:
        query = re.compile(topic['query'], re.IGNORECASE)
        require = re.compile(topic['require'], re.IGNORECASE)
        hits = []
        documents_hit = set()
        for row in rows:
            for page in row['pages']:
                text = page['text']
                if not text:
                    continue
                match = query.search(text)
                if not match or not require.search(text):
                    continue
                documents_hit.add(row['document_id'])
                snippet = text[match.start():match.start() + 200]
                hit = {
                    'document_id': row['document_id'],
                    'title': row['title'],
                    'page': page['page'],
                    'locator': page['locator'],
                    'line': first_line(text, match.start()),
                    'evidence': METHOD_EVIDENCE.get(page['method'], 'ocr'),
                    'verification_required': page['method'] != 'reviewed-correction',
                    'flags': page['flags'],
                }
                if page['method'] == 'ocr':
                    hit['ocr_profile'] = page.get('ocr_profile')
                hits.append((hit, snippet))
        retained = hits[:max_per_topic]
        if include_excerpts:
            for hit, snippet in retained:
                hit['match_excerpt'] = snippet
        index['topics'].append({
            'id': topic['id'],
            'title': topic['title'],
            'query': topic['query'],
            'require': topic['require'],
            'documents_with_hits': len(documents_hit),
            'hits_returned': len(retained),
            'hits_total': len(hits),
            'hits': [hit for hit, _ in retained],
        })
    return index


def excerpt_paths(value, prefix=''):
    """Locate every field that would carry matched source text."""
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('match_excerpt', 'text'):
                found.append(f'{prefix}.{key}'.lstrip('.'))
            found.extend(excerpt_paths(item, f'{prefix}.{key}'))
    elif isinstance(value, list):
        for position, item in enumerate(value):
            found.extend(excerpt_paths(item, f'{prefix}[{position}]'))
    return found


def verify_index(index, manifest, store_digest=None, store_rows=None, *,
                 allow_excerpts=False):
    """Re-check a published index against the manifest that should make it.

    Returns human-readable problems; an empty list means the index names the
    same documents, the same container digests and the same page inventory as
    the manifest, and carries no matched text unless that was allowed.
    """
    problems = []
    if index.get('schema') != INDEX_SCHEMA:
        problems.append(
            f'index schema {index.get("schema")!r} is not {INDEX_SCHEMA!r}')
    provenance = index.get('provenance') or {}
    digest = manifest_identity(manifest)
    recorded = (provenance.get('manifest') or {}).get('digest')
    if recorded != digest:
        problems.append(
            f'manifest digest {recorded!r} is not the digest of the supplied '
            f'manifest ({digest!r})')
    listed = provenance.get('documents') or []
    expected = manifest['documents']
    if len(listed) != len(expected):
        problems.append(
            f'index lists {len(listed)} documents, the manifest has '
            f'{len(expected)}')
    for document, entry in zip(expected, listed):
        document_id = document['id']
        if entry.get('document_id') != document_id:
            problems.append(
                f'expected {document_id!r} in the index, found '
                f'{entry.get("document_id")!r}')
            continue
        if entry.get('container_path') != document['container']['path']:
            problems.append(f'{document_id}: container path differs')
        if entry.get('container_sha256') != document['container']['sha256']:
            problems.append(f'{document_id}: container digest differs')
        members = list(document.get('members') or [])
        if members and list(entry.get('members') or []) != members:
            problems.append(f'{document_id}: member list differs')
    corpus = index.get('corpus') or {}
    if listed and corpus.get('pages') != sum(
            int(entry.get('page_count') or 0) for entry in listed):
        problems.append(
            'the corpus page count is not the sum of the document page counts')
    if store_digest is not None:
        stored = (provenance.get('store') or {}).get('digest')
        if stored != store_digest:
            problems.append(
                f'index was built from store {stored!r}, not the supplied '
                f'store ({store_digest!r})')
    if store_rows is not None:
        rows = validate_store(manifest, store_rows)
        for entry, row in zip(listed, rows):
            if entry.get('page_count') != len(row['pages']):
                problems.append(
                    f'{row["document_id"]}: index page count does not match '
                    'the store')
    if not allow_excerpts:
        if index.get('locators_only') is not True:
            problems.append(
                'index does not declare locator-only output; public output '
                'must carry locators only')
        found = excerpt_paths(index)
        if found:
            problems.append(
                f'index carries {len(found)} matched-text field(s), first at '
                f'{found[0]}')
    return problems


def store_status(path):
    rows = read_store(path)
    pages = [page for row in rows for page in row['pages']]
    methods = {}
    for page in pages:
        methods[page['method']] = methods.get(page['method'], 0) + 1
    return {
        'documents': len(rows),
        'pages': len(pages),
        'methods': methods,
        'pages_with_text': sum(1 for page in pages if has_usable_text(page['text'])),
        'ocr_attempts': sum(len(row.get('ocr_attempts') or []) for row in rows),
        'ocr_usable': sum(
            1 for row in rows for attempt in (row.get('ocr_attempts') or [])
            if attempt['usable']),
        'flagged_pages': sum(
            1 for page in pages
            if page['flags'] and page['flags'] != ['empty-text']),
    }


# ---------------------------------------------------------------------------
# CLI


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)

    verify_parser = commands.add_parser('verify')
    verify_parser.add_argument('manifest')
    verify_parser.add_argument('--root', required=True)

    extract_parser = commands.add_parser('extract')
    extract_parser.add_argument('manifest')
    extract_parser.add_argument('--root', required=True)
    extract_parser.add_argument('--output', required=True)
    extract_parser.add_argument('--ocr', action='store_true')
    extract_parser.add_argument('--rasters')
    extract_parser.add_argument('--pixels', type=int, default=2000)
    extract_parser.add_argument('--language', default='en-US')
    extract_parser.add_argument(
        '--reuse-store',
        help='reuse rows from a previous store when content identity matches')

    recover_parser = commands.add_parser('recover')
    recover_parser.add_argument('manifest')
    recover_parser.add_argument('--root', required=True)
    recover_parser.add_argument('--store', required=True)
    recover_parser.add_argument('--output', required=True)
    recover_parser.add_argument('--rasters', required=True)
    recover_parser.add_argument('--pixels', type=int, default=3000)
    recover_parser.add_argument('--language', default='en-US')

    index_parser = commands.add_parser('index')
    index_parser.add_argument('manifest')
    index_parser.add_argument('--store', required=True)
    index_parser.add_argument('--topics', required=True)
    index_parser.add_argument('--output', required=True)
    index_parser.add_argument('--max-per-topic', type=int, default=40)
    index_parser.add_argument(
        '--private-excerpts', action='store_true',
        help='emit matched source text; output is locator-only by default')
    index_parser.add_argument(
        '--public', action='store_true',
        help='deprecated: locator-only output is now the default')

    verify_index_parser = commands.add_parser('verify-index')
    verify_index_parser.add_argument('index')
    verify_index_parser.add_argument('--manifest', required=True)
    verify_index_parser.add_argument('--store')
    verify_index_parser.add_argument('--allow-excerpts', action='store_true')

    status_parser = commands.add_parser('status')
    status_parser.add_argument('store')

    args = parser.parse_args(argv)
    if args.command == 'verify':
        rows = verify(load_manifest(args.manifest), args.root)
        json.dump({'documents': rows}, sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0 if all(row['status'] == 'ok' for row in rows) else 1
    if args.command == 'extract':
        manifest = load_manifest(args.manifest)
        digest = manifest_identity(manifest)
        raster_root = Path(args.rasters or
                           Path(tempfile.gettempdir()) / 'document-mining-rasters')
        previous = read_store(args.reuse_store) if args.reuse_store else []
        rows = []
        for document in manifest['documents']:
            row = find_reusable_row(document, previous) if previous else None
            if row is None:
                row = extract_document(document, args.root, raster_root,
                                       args.ocr, args.pixels, args.language,
                                       manifest_sha256=digest)
                state = 'extracted'
            else:
                state = 'reused'
            rows.append(row)
            print(f'{document["id"]}: {row["page_count"]} pages ({state})',
                  file=sys.stderr)
        write_store(rows, args.output)
        return 0
    if args.command == 'recover':
        manifest = load_manifest(args.manifest)
        rows = read_store(args.store)
        ordered, counts = recover_empty_pages(
            manifest, rows, args.root, args.rasters,
            pixels=args.pixels, language=args.language)
        write_store(ordered, args.output)
        json.dump(counts, sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0 if not counts['failures'] else 1
    if args.command == 'index':
        if args.private_excerpts and args.public:
            parser.error('--public and --private-excerpts are mutually '
                         'exclusive')
        manifest = load_manifest(args.manifest)
        rows = read_store(args.store)
        index = build_index(manifest, rows, load_topics(args.topics),
                            args.max_per_topic,
                            include_excerpts=args.private_excerpts,
                            store_digest=digest_file(args.store))
        with open(args.output, 'w', encoding='utf-8') as handle:
            json.dump(index, handle, indent=1, ensure_ascii=False)
            handle.write('\n')
        if args.private_excerpts:
            print('private excerpts written; keep this file out of Git',
                  file=sys.stderr)
        return 0
    if args.command == 'verify-index':
        manifest = load_manifest(args.manifest)
        with open(args.index, encoding='utf-8') as handle:
            index = json.load(handle)
        problems = verify_index(
            index, manifest,
            store_digest=digest_file(args.store) if args.store else None,
            store_rows=read_store(args.store) if args.store else None,
            allow_excerpts=args.allow_excerpts)
        json.dump({'verified': not problems, 'problems': problems},
                  sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0 if not problems else 1
    if args.command == 'status':
        json.dump(store_status(args.store), sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
