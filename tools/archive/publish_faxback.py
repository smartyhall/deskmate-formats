# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage reviewed Tandy Faxback originals and derivatives for the public site.

The private catalog decides eligibility. This tool copies verified original
bytes, writes a separate UTF-8 source-text derivative for digital documents,
renders page images for scans, and records exact hashes in the site manifest.
It never rewrites the private originals and never publishes unreviewed OCR as
a corrected transcription.
"""

import argparse
import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path, PurePosixPath

from document_catalog import normalize_text

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'website' / 'src' / 'assets' / 'faxback'
MANIFEST = ROOT / 'website' / 'faxback-documents.json'
THIRD_PARTY = 'LicenseRef-Third-Party-Tandy-Faxback'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sidecar(path, source_url, sha256, note):
    text = (
        f'SPDX-FileCopyrightText: Tandy Corporation / Radio Shack\n'
        f'SPDX-License-Identifier: {THIRD_PARTY}\n\n'
        f'Historical Tandy Faxback document reproduced from {source_url}\n'
        f'Original source SHA-256: {sha256}\n'
        f'{note}\n'
        'This third-party material is not licensed under the project\'s GPL or\n'
        'Creative Commons offers. Publisher rights are retained.\n'
    )
    path.with_name(path.name + '.license').write_text(text, encoding='utf-8')


def verify_source(catalog_row, originals):
    source = (originals / catalog_row['archive_path']).resolve()
    if not source.is_relative_to(originals.resolve()) or not source.is_file():
        raise ValueError(f'source is missing for {catalog_row["id"]}')
    data = source.read_bytes()
    if len(data) != catalog_row['size'] or digest(data) != catalog_row['sha256']:
        raise ValueError(f'source bytes differ from the catalog for {catalog_row["id"]}')
    return source, data


def prepare_txt(directory, row, data):
    text = data.decode('cp437', errors='replace')
    normalized = normalize_text(text)
    original = directory / f'{row["number"]:05d}.txt'
    original.write_bytes(data)
    source_text = directory / 'source.txt'
    source_text.write_text(normalized, encoding='utf-8', newline='\n')
    pages = text.split('\f')
    return [
        {'role': 'original', 'path': f'{row["number"]:05d}.txt', 'sha256': digest(data),
         'size': len(data), 'media_type': 'text/plain; charset=cp437'},
        {'role': 'source-text', 'path': 'source.txt',
         'sha256': digest(source_text.read_bytes()),
         'size': source_text.stat().st_size, 'media_type': 'text/plain; charset=utf-8',
         'pages': max(1, len(pages)), 'text_quality': 'original-digital-text'},
    ]


def prepare_pdf(directory, row, data, dpi):
    import pymupdf
    pdf_path = directory / f'{row["number"]:05d}.pdf'
    pdf_path.write_bytes(data)
    assets = [{'role': 'original', 'path': pdf_path.name, 'sha256': digest(data),
               'size': len(data), 'media_type': 'application/pdf'}]
    pdf = pymupdf.open(pdf_path)
    try:
        for index, page in enumerate(pdf, start=1):
            image = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
            name = f'page-{index:03d}.png'
            image.save(directory / name)
            payload = (directory / name).read_bytes()
            assets.append({
                'role': 'page-image', 'path': name, 'page': index,
                'sha256': digest(payload), 'size': len(payload),
                'width': image.width, 'height': image.height,
                'media_type': 'image/png',
            })
        assets[0]['pages'] = pdf.page_count
    finally:
        pdf.close()
    return assets


def prepare(catalog, originals, manifest_path, numbers, dpi):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('schema_version') != 1:
        raise ValueError('unsupported Faxback manifest schema')
    with closing(sqlite3.connect(catalog)) as db:
        columns = [column[0] for column in db.execute('SELECT * FROM document LIMIT 0').description]
        for entry in manifest['documents']:
            number = entry['number']
            if numbers and number not in numbers:
                continue
            if entry.get('text_status') not in ('original-digital-text', 'unavailable'):
                raise ValueError(f'Faxback {number} has unsupported unreviewed text status')
            catalog_row = db.execute('SELECT * FROM document WHERE number=? AND format=?',
                                     (number, entry['source_format'])).fetchone()
            if not catalog_row:
                raise ValueError(f'Faxback {number} is not in the private catalog')
            row = dict(zip(columns, catalog_row))
            if row['publication_state'] != 'eligible':
                raise ValueError(f'Faxback {number} is not marked eligible')
            if entry.get('source_sha256') and entry['source_sha256'] != row['sha256']:
                raise ValueError(f'Faxback {number} source identity changed')
            source, data = verify_source(row, originals)
            directory = ASSETS / entry['id']
            directory.mkdir(parents=True, exist_ok=True)
            if entry['source_format'] == 'txt':
                assets = prepare_txt(directory, row, data)
            else:
                assets = prepare_pdf(directory, row, data, dpi)
            for asset in assets:
                sidecar(directory / asset['path'], row['source_url'], row['sha256'],
                        'Prepared for documentary reference; do not relabel as project-licensed.')
            entry['source_sha256'] = row['sha256']
            entry['source_size'] = row['size']
            entry['source_url'] = row['source_url']
            entry['assets'] = assets
            entry['page_count'] = max((asset.get('pages', 0) for asset in assets), default=1)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')
    return {'documents': len(manifest['documents']), 'assets_root': ASSETS.as_posix()}


def relative_asset(entry, path):
    """Validate that a manifest path stays inside this document's asset set."""
    pure = PurePosixPath(path)
    return pure.name == path and '..' not in pure.parts and (ASSETS / entry['id'] / path).is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--originals', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--numbers', type=int, nargs='*', default=[])
    parser.add_argument('--dpi', type=int, default=150)
    args = parser.parse_args()
    if not 100 <= args.dpi <= 300:
        parser.error('dpi must be between 100 and 300')
    print(json.dumps(prepare(args.catalog, args.originals, args.manifest,
                             set(args.numbers), args.dpi), indent=2))


if __name__ == '__main__':
    main()
