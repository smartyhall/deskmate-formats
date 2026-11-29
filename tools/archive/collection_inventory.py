"""Inventory deferred historical collections without extracting them into Git.

The inventory records exact file identity, container membership and a small,
bounded sample of member names for collections that were identified but not
processed. It reads the archive tree and a collection manifest; it never
writes into the source tree and extracts members only when a private working
directory is supplied.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

SCHEMA_VERSION = 1
TEXT_SUFFIXES = {'.txt', '.doc', '.nfo', '.asc', '.me', '.lst', '.ans'}


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha256_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def suffix_of(name):
    return PurePosixPath(name).suffix.lower() or '(none)'


def zip_members(path, hash_members=0):
    members = []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            member = {'name': info.filename, 'size': info.file_size,
                      'crc32': f'{info.CRC:08x}'}
            if len(members) < hash_members:
                member['sha256'] = hashlib.sha256(archive.read(info)).hexdigest()
            members.append(member)
    return members


def inventory_file(root, relative, hash_members=0, list_members=True):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f'collection path is missing or outside the source tree: {relative}')
    suffix = suffix_of(relative)
    record = {'path': relative, 'suffix': suffix, 'size': path.stat().st_size,
              'sha256': sha256_file(path)}
    if suffix == '.zip':
        members = zip_members(path, hash_members)
        extensions = Counter(suffix_of(member['name']) for member in members)
        record |= {
            'container': 'zip',
            'member_count': len(members),
            'member_suffixes': dict(sorted(extensions.items())),
        }
        if list_members:
            record['members'] = members
    else:
        record['container'] = 'plain-file'
        record['text_like'] = suffix in TEXT_SUFFIXES
    return record


def inventory(root, manifest):
    collections = []
    for entry in manifest['collections']:
        files = [inventory_file(Path(root), relative, manifest.get('hash_members', 0),
                                entry.get('members', True))
                 for relative in entry['paths']]
        suffixes = Counter()
        member_suffixes = Counter()
        for record in files:
            suffixes[record['suffix']] += 1
            member_suffixes.update(record.get('member_suffixes', {}))
        collections.append({
            'id': entry['id'],
            'title': entry['title'],
            'kind': entry['kind'],
            'rights': entry['rights'],
            'notes': entry.get('notes'),
            'files': len(files),
            'bytes': sum(record['size'] for record in files),
            'members': sum(record.get('member_count', 0) for record in files),
            'file_suffixes': dict(sorted(suffixes.items())),
            'member_suffixes': dict(sorted(member_suffixes.items())),
            'entries': files,
        })
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_utc': utc(),
        'source_root': manifest.get('source_root', 'originals'),
        'processed': False,
        'caution': 'Inventory only. Membership and hashes do not establish that a '
                   'collection was read, indexed or published.',
        'collections': collections,
    }


def extract_sample(root, record, workdir, limit):
    """Copy a bounded sample of a container's text members into a private directory."""
    path = root / record['path']
    workdir.mkdir(parents=True, exist_ok=True)
    written = []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir() or len(written) >= limit:
                continue
            if suffix_of(info.filename) not in TEXT_SUFFIXES:
                continue
            target = workdir / PurePosixPath(info.filename).name
            target.write_bytes(archive.read(info))
            written.append({'member': info.filename, 'file': target.name,
                            'sha256': sha256_file(target)})
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--sample', type=Path,
                        help='private directory for a bounded text-member sample')
    parser.add_argument('--sample-limit', type=int, default=8)
    parser.add_argument('--sample-collection', default=None)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    report = inventory(args.root, manifest)
    if args.sample:
        samples = {}
        for collection in report['collections']:
            if args.sample_collection and collection['id'] != args.sample_collection:
                continue
            for record in collection['entries']:
                if record['container'] != 'zip':
                    continue
                target = args.sample / collection['id'] / PurePosixPath(record['path']).name
                samples.setdefault(collection['id'], []).extend(
                    extract_sample(args.root, record, target, args.sample_limit))
        report['sample'] = samples
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + '\n', encoding='utf-8')
    summary = [{'id': collection['id'], 'files': collection['files'],
                'bytes': collection['bytes'], 'members': collection['members']}
               for collection in report['collections']]
    print(json.dumps({'collections': summary}, indent=2))


if __name__ == '__main__':
    main()
