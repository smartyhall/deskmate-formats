"""Minimal read-only FAT12/FAT16 volume reader for guest hard-disk images.

Its purpose in this campaign is narrow and evidence-oriented: inventory the
communications applications on preserved images, and verify the bytes that a
native transfer actually wrote, without mounting the image or running anything
from it.  FAT32, long file names and writes are out of scope.

Because this reader is the verification authority for transferred files, it
fails closed.  A malformed, truncated or cyclic image raises :class:`FatError`
instead of returning bytes that merely look plausible: volume bounds, FAT
bounds, cluster ranges, reserved and bad entries, chain length and the exact
file length in the directory entry are all checked.  The reader never writes to
an image.
"""
import struct
from dataclasses import dataclass
from pathlib import Path

FAT12 = 12
FAT16 = 16
ATTR_DIRECTORY = 0x10
ATTR_LONG_NAME = 0x0F
ATTR_VOLUME_ID = 0x08
SECTOR_SIZES = (512, 1024, 2048, 4096)
MAX_FAT16_CLUSTERS = 65524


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


def _u16(data, offset):
    return struct.unpack_from('<H', data, offset)[0]


def _u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


class FatVolume:
    """A FAT12/FAT16 filesystem, optionally inside an MBR partition."""

    def __init__(self, path, partition=None):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        if partition is not None and (type(partition) is not int or not 0 <= partition <= 3):
            raise FatError('partition must be a slot index in 0..3 or None')
        self.partition_offset = self._find_partition(partition)
        self._parse_bpb()

    # ---- layout ---------------------------------------------------------
    def _plausible_bpb(self, offset):
        """Whether a sector looks like a FAT12/16 BPB, without raising."""
        if offset < 0 or offset + 512 > len(self.data):
            return False
        bps = _u16(self.data, offset + 11)
        spc = self.data[offset + 13]
        reserved = _u16(self.data, offset + 14)
        fats = self.data[offset + 16]
        root_entries = _u16(self.data, offset + 17)
        total = _u16(self.data, offset + 19) or _u32(self.data, offset + 32)
        fat_sectors = _u16(self.data, offset + 22) or _u32(self.data, offset + 36)
        if bps not in SECTOR_SIZES:
            return False
        if spc == 0 or spc & (spc - 1) or spc > 128:
            return False
        if reserved < 1 or fats not in (1, 2) or not fat_sectors or not total:
            return False
        if not root_entries:
            return False
        return True

    def _fat32_bpb(self, offset):
        """Whether a sector is a FAT32 BPB, which this reader refuses."""
        if offset + 512 > len(self.data):
            return False
        bps = _u16(self.data, offset + 11)
        spc = self.data[offset + 13]
        fats = self.data[offset + 16]
        root_entries = _u16(self.data, offset + 17)
        total = _u16(self.data, offset + 19) or _u32(self.data, offset + 32)
        fat16 = _u16(self.data, offset + 22)
        fat32 = _u32(self.data, offset + 36)
        root_cluster = _u32(self.data, offset + 44)
        return bool(bps in SECTOR_SIZES and spc and fats in (1, 2)
                    and not root_entries and not fat16 and fat32 and total
                    and root_cluster)

    def _find_partition(self, partition):
        if len(self.data) < 512:
            raise FatError('image is shorter than one sector')
        if self.data[510:512] != b'\x55\xaa':
            if partition is not None:
                raise FatError('image has no partition table to select from')
            return 0
        # A signed sector 0 is a partition table only when it is not itself a
        # boot sector; a plain BPB also ends in 0x55AA and must not be skipped.
        if self._plausible_bpb(0):
            if partition is not None:
                raise FatError('image is unpartitioned; it has no partition slots')
            return 0
        if self._fat32_bpb(0):
            raise FatError('FAT32 is not supported')
        slots = []
        for index in range(4):
            raw = self.data[446 + index * 16:446 + (index + 1) * 16]
            kind = raw[4]
            start = _u32(raw, 8)
            count = _u32(raw, 12)
            if not kind or not count:
                slots.append(None)
                continue
            start_byte = start * 512
            end_byte = start_byte + count * 512
            slots.append({'index': index, 'type': kind, 'start': start,
                          'sectors': count, 'start_byte': start_byte,
                          'end_byte': end_byte})
        if not any(slots):
            raise FatError('no usable partition in the image')
        if partition is None:
            chosen = next(entry for entry in slots if entry)
        else:
            chosen = slots[partition]
            if chosen is None:
                raise FatError(f'partition {partition} is not present in the image')
        if chosen['start'] < 1:
            raise FatError(f'partition {chosen["index"]} starts at sector {chosen["start"]}')
        if chosen['end_byte'] > len(self.data):
            raise FatError(
                f'partition {chosen["index"]} extends past the end of the image '
                f'({chosen["end_byte"]} > {len(self.data)})')
        if not self._plausible_bpb(chosen['start_byte']):
            raise FatError(
                f'partition {chosen["index"]} does not begin with a FAT12/FAT16 boot sector')
        return chosen['start_byte']

    def _parse_bpb(self):
        base = self.partition_offset
        bpb = self.data[base:base + 512]
        if len(bpb) < 512:
            raise FatError('truncated boot sector')
        self.bytes_per_sector = _u16(bpb, 11)
        self.sectors_per_cluster = bpb[13]
        self.reserved_sectors = _u16(bpb, 14)
        self.fat_count = bpb[16]
        self.root_entries = _u16(bpb, 17)
        total16 = _u16(bpb, 19)
        fat16 = _u16(bpb, 22)
        total32 = _u32(bpb, 32)
        fat32 = _u32(bpb, 36)
        root_cluster = _u32(bpb, 44)
        if self.bytes_per_sector not in SECTOR_SIZES or not self.sectors_per_cluster:
            raise FatError('implausible BPB geometry')
        if self.sectors_per_cluster & (self.sectors_per_cluster - 1):
            raise FatError('sectors per cluster is not a power of two')
        if self.reserved_sectors < 1 or self.fat_count not in (1, 2):
            raise FatError('implausible BPB reserved-sector or FAT count')
        if not self.root_entries:
            if root_cluster:
                raise FatError('FAT32 is not supported')
            raise FatError('no root-directory entries in the BPB')
        if not fat16 and not fat32:
            raise FatError('no FAT size in the BPB')
        self.fat_sectors = fat16 or fat32
        self.total_sectors = total16 or total32
        if not self.total_sectors:
            raise FatError('no sector count in the BPB')
        if self.fat_sectors >= self.total_sectors:
            raise FatError('FAT is larger than the volume')
        volume_bytes = self.total_sectors * self.bytes_per_sector
        if base + volume_bytes > len(self.data):
            raise FatError(
                f'volume extends past the end of the image '
                f'({base + volume_bytes} > {len(self.data)})')
        self.volume_bytes = volume_bytes
        self.volume_end = base + volume_bytes

        root_bytes_raw = self.root_entries * 32
        # The root directory occupies whole sectors, not just the bytes named by
        # its entry count; using the raw length shifts every data cluster.
        root_sectors = (root_bytes_raw + self.bytes_per_sector - 1) // self.bytes_per_sector
        reserved_sectors = self.reserved_sectors
        fat_total = self.fat_count * self.fat_sectors
        data_start_sector = reserved_sectors + fat_total + root_sectors
        if data_start_sector >= self.total_sectors:
            raise FatError('BPB leaves no data region')
        data_sectors = self.total_sectors - data_start_sector
        self.cluster_bytes = self.sectors_per_cluster * self.bytes_per_sector
        self.cluster_count = data_sectors // self.sectors_per_cluster
        if self.cluster_count <= 0:
            raise FatError('BPB leaves no clusters')
        if self.cluster_count > MAX_FAT16_CLUSTERS:
            raise FatError('cluster count needs FAT32, which is not supported')
        self.max_cluster = self.cluster_count + 1

        self.fat_bits = FAT12 if self.cluster_count < 4085 else FAT16
        fat_bytes = self.fat_sectors * self.bytes_per_sector
        needed = ((self.cluster_count + 2) * 3 + 1) // 2 if self.fat_bits == FAT12 \
            else (self.cluster_count + 2) * 2
        if needed > fat_bytes:
            raise FatError(
                f'{self.fat_bits}-bit FAT holds {fat_bytes} bytes but the volume '
                f'needs {needed}')

        self.fat_start = base + reserved_sectors * self.bytes_per_sector
        self.fat_bytes = fat_bytes
        self.root_start = self.fat_start + fat_total * self.bytes_per_sector
        self.root_bytes = root_sectors * self.bytes_per_sector
        self.data_start = base + data_start_sector * self.bytes_per_sector

    # ---- FAT ------------------------------------------------------------
    def _fat_entry(self, cluster):
        if not 2 <= cluster <= self.max_cluster:
            raise FatError(f'cluster {cluster} is outside the volume')
        if self.fat_bits == FAT12:
            offset = cluster + cluster // 2
            if offset + 2 > self.fat_bytes:
                raise FatError(f'FAT12 entry for cluster {cluster} lies outside the FAT')
            raw = _u16(self.data, self.fat_start + offset)
            return (raw >> 4) & 0x0FFF if cluster & 1 else raw & 0x0FFF
        offset = cluster * 2
        if offset + 2 > self.fat_bytes:
            raise FatError(f'FAT16 entry for cluster {cluster} lies outside the FAT')
        return _u16(self.data, self.fat_start + offset)

    def _chain(self, first):
        """Yield the clusters of one chain, refusing every malformed shape."""
        if not first:
            return
        end_of_chain = 0xFF8 if self.fat_bits == FAT12 else 0xFFF8
        bad = 0xFF7
        reserved_low = 0xFF0 if self.fat_bits == FAT12 else 0xFFF0
        cluster = first
        seen = set()
        while True:
            if cluster == bad:
                raise FatError('cluster chain starts at a bad cluster')
            if cluster < 2:
                raise FatError(f'cluster chain enters reserved cluster {cluster}')
            if cluster > self.max_cluster:
                raise FatError(f'cluster {cluster} lies outside the volume')
            if cluster in seen:
                raise FatError('cluster chain loops')
            seen.add(cluster)
            if len(seen) > self.cluster_count:
                raise FatError('cluster chain is longer than the volume')
            yield cluster
            following = self._fat_entry(cluster)
            if following >= end_of_chain:
                return
            if following == bad:
                raise FatError('cluster chain reaches a bad cluster')
            if reserved_low <= following < bad:
                raise FatError(f'cluster chain reaches reserved entry {following:#06x}')
            if following < 2:
                raise FatError('cluster chain reaches a free entry')
            cluster = following

    def _read_cluster(self, cluster):
        start = self.data_start + (cluster - 2) * self.cluster_bytes
        end = start + self.cluster_bytes
        if end > self.volume_end:
            raise FatError(f'cluster {cluster} extends past the volume')
        if end > len(self.data):
            raise FatError(f'image is truncated inside cluster {cluster}')
        return self.data[start:end]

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
            first = _u16(raw, 26)
            size = _u32(raw, 28)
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
        # A directory entry records size 0; its data is still a cluster chain.
        return self._entries_from_bytes(self._read_chain(entry), path)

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
            found.append(Entry(name, _u32(raw, 28), raw[11], _u16(raw, 26),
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
        if entry is None:
            raise FatError('an empty path has no directory entry')
        return entry

    def _read_chain(self, entry):
        if not entry.first_cluster:
            raise FatError(f'{entry.path} has no first cluster')
        return b''.join(self._read_cluster(cluster) for cluster in self._chain(entry.first_cluster))

    def _read_clusters(self, entry, size):
        if size == 0:
            return b''
        if not entry.first_cluster:
            raise FatError(f'{entry.path} has a non-zero size but no first cluster')
        return self._read_chain(entry)

    def file_offset(self, path):
        """Physical offset of a file's first cluster in the image.

        Read-only callers use this to report where inspected bytes live; the
        campaign's same-size patch helper uses it instead of trusting a
        signature search, which can also match stale freed clusters.  An empty
        file has no cluster and therefore no offset.
        """
        entry = self.stat(path)
        if entry.is_directory:
            raise FatError(f'{path} is a directory')
        if entry.size == 0 or not entry.first_cluster:
            raise FatError(f'{path} is empty and has no data cluster')
        if not 2 <= entry.first_cluster <= self.max_cluster:
            raise FatError(f'{path} starts outside the volume')
        return self.data_start + (entry.first_cluster - 2) * self.cluster_bytes

    def read(self, path):
        """Read exactly the directory entry's length, or raise."""
        entry = self.stat(path)
        if entry.is_directory:
            raise FatError(f'{path} is a directory')
        if entry.size == 0:
            return b''
        raw = self._read_clusters(entry, entry.size)
        if len(raw) < entry.size:
            raise FatError(
                f'{path} chain holds {len(raw)} bytes but its entry records {entry.size}')
        return raw[:entry.size]

    def chain_capacity(self, path):
        """Clusters allocated to a file and the bytes they can hold."""
        entry = self.stat(path)
        if entry.size == 0 or not entry.first_cluster:
            return {'clusters': 0, 'capacity': 0}
        clusters = list(self._chain(entry.first_cluster))
        return {'clusters': len(clusters), 'capacity': len(clusters) * self.cluster_bytes}

    def walk(self, path=''):
        for entry in self.listdir(path):
            yield entry
            if entry.is_directory:
                yield from self.walk(entry.path)
