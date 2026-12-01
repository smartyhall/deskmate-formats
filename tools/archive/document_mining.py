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

    verify  MANIFEST --root ROOT
    extract MANIFEST --root ROOT --output STORE.jsonl [--ocr] [--rasters DIR]
    index   MANIFEST --store STORE.jsonl --topics TOPICS.json --output INDEX.json
    status  STORE.jsonl

PyMuPDF is imported only for PDF documents, so text-only manifests and the
portable tests need no PDF dependency.
"""

from __future__ import annotations

import argparse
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

MANIFEST_SCHEMA = 'deskmate-document-mining-manifest/1'
STORE_SCHEMA = 'deskmate-document-text/1'
INDEX_SCHEMA = 'deskmate-document-evidence-index/1'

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


class ManifestError(ValueError):
    """The manifest is structurally unusable."""


class IdentityError(ValueError):
    """A container or member does not match its recorded identity."""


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


def extract_document(document, root, raster_root, ocr, pixels, language):
    _, data = read_container(document, root)
    if document.get('members'):
        pages = group_pages(document, data)
        return {
            'schema': STORE_SCHEMA,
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


def build_index(manifest, rows, topics, max_per_topic, include_excerpts=True):
    corpus_pages = sum(row['page_count'] for row in rows)
    with_text = sum(
        1 for row in rows for page in row['pages']
        if has_usable_text(page['text']))
    index = {
        'schema': INDEX_SCHEMA,
        'generated_utc': utc(),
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
                if include_excerpts and len(hits) < max_per_topic:
                    hit['match_excerpt'] = snippet
                hits.append(hit)
        index['topics'].append({
            'id': topic['id'],
            'title': topic['title'],
            'query': topic['query'],
            'require': topic['require'],
            'documents_with_hits': len(documents_hit),
            'hits_returned': min(len(hits), max_per_topic),
            'hits_total': len(hits),
            'hits': hits[:max_per_topic],
        })
    return index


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

    index_parser = commands.add_parser('index')
    index_parser.add_argument('manifest')
    index_parser.add_argument('--store', required=True)
    index_parser.add_argument('--topics', required=True)
    index_parser.add_argument('--output', required=True)
    index_parser.add_argument('--max-per-topic', type=int, default=40)
    index_parser.add_argument(
        '--public', action='store_true',
        help='omit matched text so the index carries locators only')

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
        raster_root = Path(args.rasters or
                           Path(tempfile.gettempdir()) / 'document-mining-rasters')
        rows = []
        for document in manifest['documents']:
            row = extract_document(document, args.root, raster_root,
                                   args.ocr, args.pixels, args.language)
            rows.append(row)
            print(f'{document["id"]}: {row["page_count"]} pages', file=sys.stderr)
        write_store(rows, args.output)
        return 0
    if args.command == 'index':
        manifest = load_manifest(args.manifest)
        rows = read_store(args.store)
        index = build_index(manifest, rows, load_topics(args.topics),
                            args.max_per_topic,
                            include_excerpts=not args.public)
        with open(args.output, 'w', encoding='utf-8') as handle:
            json.dump(index, handle, indent=1, ensure_ascii=False)
            handle.write('\n')
        return 0
    if args.command == 'status':
        json.dump(store_status(args.store), sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
