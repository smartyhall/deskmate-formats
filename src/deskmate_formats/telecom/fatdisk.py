"""Minimal read-only FAT12/FAT16 volume reader for guest hard-disk images.

Its purpose in this campaign is narrow and evidence-oriented: inventory the
communications applications on preserved images, and verify the bytes that a
native transfer actually wrote, without mounting the image or running anything
from it.  FAT32, long file names and writes are out of scope.
"""
import struct
from dataclasses import dataclass
from pathlib import Path

FAT12 = 12
FAT16 = 16
ATTR_DIRECTORY = 0x10
ATTR_LONG_NAME = 0x0F
ATTR_VOLUME_ID = 0x08


class FatError(ValueError):
    """The image is not a readable FAT12/FAT16 volume."""


@dataclass(frozen=True)
class Entry:
    name: str
    size: int
    attributes: int
    first_cluster: int
    path: str

    @property
    def is_directory(self):
        return bool(self.attributes & ATTR_DIRECTORY)


def _decode_name(raw):
    base, ext = raw[:8], raw[8:11]
    text = base.decode('cp437').rstrip()
    if text[:1] == '\x05':
        text = '\xe5' + text[1:]
    extension = ext.decode('cp437').rstrip()
    return text + ('.' + extension if extension else '')


class FatVolume:
    """A FAT12/FAT16 filesystem, optionally inside an MBR partition."""

    def __init__(self, path, partition=None):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.partition_offset = self._find_partition(partition)
        self._parse_bpb()

    # ---- layout ---------------------------------------------------------
    def _find_partition(self, partition):
        if len(self.data) < 512:
            raise FatError('image is shorter than one sector')
        if self.data[510:512] != b'\x55\xaa':
            return 0
        # A signed sector 0 is a partition table only when it is not itself a
        # boot sector; a plain BPB also ends in 0x55AA and must not be skipped.
        sector_bytes = struct.unpack_from('<H', self.data, 11)[0]
        if sector_bytes in (512, 1024, 2048, 4096) and self.data[13]:
            return 0
        entries = []
        for index in range(4):
            raw = self.data[446 + index * 16:446 + (index + 1) * 16]
            kind = raw[4]
            start = struct.unpack_from('<I', raw, 8)[0]
            count = struct.unpack_from('<I', raw, 12)[0]
            if kind and start and count:
                entries.append({'index': index, 'type': kind, 'start': start, 'sectors': count})
        for candidate in ({0, None} if partition is None else {partition}):
            if candidate is None:
                continue
            if candidate < len(entries):
                return entries[candidate]['start'] * 512
        if partition is None and entries:
            return entries[0]['start'] * 512
        raise FatError('no usable partition in the image')

    def _parse_bpb(self):
        base = self.partition_offset
        bpb = self.data[base:base + 512]
        if len(bpb) < 512:
            raise FatError('truncated boot sector')
        self.bytes_per_sector = struct.unpack_from('<H', bpb, 11)[0]
        self.sectors_per_cluster = bpb[13]
        self.reserved_sectors = struct.unpack_from('<H', bpb, 14)[0]
        self.fat_count = bpb[16]
        self.root_entries = struct.unpack_from('<H', bpb, 17)[0]
        total16 = struct.unpack_from('<H', bpb, 19)[0]
        fat16 = struct.unpack_from('<H', bpb, 22)[0]
        total32 = struct.unpack_from('<I', bpb, 32)[0]
        fat32 = struct.unpack_from('<I', bpb, 36)[0]
        if self.bytes_per_sector not in (512, 1024, 2048, 4096) or not self.sectors_per_cluster:
            raise FatError('implausible BPB geometry')
        if fat16:
            self.fat_sectors, self.fat_bits = fat16, FAT12
        elif fat32:
            self.fat_sectors, self.fat_bits = fat32, FAT16
        else:
            raise FatError('no FAT size in the BPB')
        self.total_sectors = total16 or total32
        if not self.total_sectors:
            raise FatError('no sector count in the BPB')
        self.fat_start = base + self.reserved_sectors * self.bytes_per_sector
        self.root_start = self.fat_start + self.fat_count * self.fat_sectors * self.bytes_per_sector
        self.root_bytes = self.root_entries * 32
        self.data_start = self.root_start + self.root_bytes
        self.cluster_bytes = self.sectors_per_cluster * self.bytes_per_sector
        data_sectors = self.total_sectors - (self.data_start - base) // self.bytes_per_sector
        self.cluster_count = max(0, data_sectors // self.sectors_per_cluster)
        inferred = FAT12 if self.cluster_count < 4085 else FAT16
        if self.fat_bits == FAT12 and inferred == FAT16 and fat16:
            # A FAT16-size volume whose BPB only carries a 16-bit FAT size is
            # ambiguous; the cluster count decides, as on real DOS.
            self.fat_bits = FAT16
        if self.fat_bits == FAT16 and self.cluster_count < 4085:
            self.fat_bits = FAT12

    # ---- FAT ------------------------------------------------------------
    def _fat_entry(self, cluster):
        if self.fat_bits == FAT12:
            offset = cluster + cluster // 2
            raw = struct.unpack_from('<H', self.data, self.fat_start + offset)[0]
            return (raw >> 4) & 0x0FFF if cluster & 1 else raw & 0x0FFF
        offset = cluster * 2
        return struct.unpack_from('<H', self.data, self.fat_start + offset)[0]

    def _chain(self, cluster):
        seen = set()
        while 2 <= cluster < 0xFFF8:
            if cluster in seen:
                raise FatError('cluster chain loops')
            seen.add(cluster)
            yield cluster
            following = self._fat_entry(cluster)
            if following >= (0xFF8 if self.fat_bits == FAT12 else 0xFFF8):
                return
            if following < 2:
                raise FatError('cluster chain hits a free entry')
            cluster = following

    def _read_cluster(self, cluster):
        start = self.data_start + (cluster - 2) * self.cluster_bytes
        return self.data[start:start + self.cluster_bytes]

    def _entries(self, start, length, parent):
        found = []
        for offset in range(0, length, 32):
            raw = self.data[start + offset:start + offset + 32]
            if len(raw) < 32 or raw[0] == 0x00:
                break
            if raw[0] == 0xE5 or raw[11] == ATTR_LONG_NAME or raw[11] & ATTR_VOLUME_ID:
                continue
            name = _decode_name(raw[:11])
            if name in ('.', '..'):
                continue
            first = struct.unpack_from('<H', raw, 26)[0]
            size = struct.unpack_from('<I', raw, 28)[0]
            path = f'{parent}/{name}' if parent else name
            found.append(Entry(name, size, raw[11], first, path))
        return found

    def listdir(self, path=''):
        path = path.strip('/')
        if not path:
            return self._entries(self.root_start, self.root_bytes, '')
        entry = self.stat(path)
        if not entry.is_directory:
            raise FatError(f'{path} is not a directory')
        return self._entries_from_bytes(self._read_clusters(entry), path)

    def _entries_from_bytes(self, data, parent):
        found = []
        for offset in range(0, len(data), 32):
            raw = data[offset:offset + 32]
            if len(raw) < 32 or raw[0] == 0x00:
                break
            if raw[0] == 0xE5 or raw[11] == ATTR_LONG_NAME or raw[11] & ATTR_VOLUME_ID:
                continue
            name = _decode_name(raw[:11])
            if name in ('.', '..'):
                continue
            found.append(Entry(name, struct.unpack_from('<I', raw, 28)[0], raw[11],
                               struct.unpack_from('<H', raw, 26)[0],
                               f'{parent}/{name}' if parent else name))
        return found

    def stat(self, path):
        parts = path.strip('/').split('/')
        directory = ''
        entry = None
        for part in parts:
            matched = [item for item in self.listdir(directory) if item.name.upper() == part.upper()]
            if not matched:
                raise FatError(f'{path} not found')
            entry = matched[0]
            directory = entry.path
        return entry

    def _read_clusters(self, entry):
        chunks = [self._read_cluster(cluster) for cluster in self._chain(entry.first_cluster)]
        return b''.join(chunks)

    def file_offset(self, path):
        """Physical offset of a file's first cluster in the image.

        Read-only callers use this to report where inspected bytes live; the
        campaign's same-size patch helper uses it instead of trusting a
        signature search, which can also match stale freed clusters.
        """
        entry = self.stat(path)
        if entry.is_directory:
            raise FatError(f'{path} is a directory')
        return self.data_start + (entry.first_cluster - 2) * self.cluster_bytes

    def read(self, path):
        entry = self.stat(path)
        if entry.is_directory:
            raise FatError(f'{path} is a directory')
        return self._read_clusters(entry)[:entry.size]

    def walk(self, path=''):
        for entry in self.listdir(path):
            yield entry
            if entry.is_directory:
                yield from self.walk(entry.path)
