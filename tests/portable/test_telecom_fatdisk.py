"""The FAT reader is the verification authority for transferred files.

Every image here is synthetic and built in the test at documented BPB offsets;
no preserved guest media is read or modified.  The malformed cases assert that
the reader raises instead of returning bytes that merely look valid.
"""
import struct
import tempfile
import unittest
from pathlib import Path

from deskmate_formats.telecom.fatdisk import FatError, FatVolume

SECTOR = 512
RESERVED = 1
NUM_FATS = 2
FAT_SECTORS = 20
ROOT_ENTRIES = 32
TOTAL_SECTORS = 20000
SPC = 4


class Layout:
    def __init__(self, path, base, root_sectors):
        self.path = path
        self.base = base
        self.root_sectors = root_sectors
        self.fat_start = base + RESERVED * SECTOR
        self.root_start = base + (RESERVED + NUM_FATS * FAT_SECTORS) * SECTOR
        self.data_start = base + (RESERVED + NUM_FATS * FAT_SECTORS + root_sectors) * SECTOR


def build_image(path, *, with_mbr=False, mbr_slot=0, root_entries=ROOT_ENTRIES,
                fat_sectors=FAT_SECTORS, total_sectors=TOTAL_SECTORS, spc=SPC,
                size=5, first_cluster=2, payload=b'HELLO', fat=None,
                entry=True, truncate_to=None, mbr_count=None):
    """Write a FAT16 image and return its layout for later mutation."""
    base = SECTOR if with_mbr else 0
    root_sectors = (root_entries * 32 + SECTOR - 1) // SECTOR
    length = base + total_sectors * SECTOR
    image = bytearray(length)
    if with_mbr:
        entry_bytes = bytearray(16)
        entry_bytes[4] = 0x06
        count = total_sectors if mbr_count is None else mbr_count
        struct.pack_into('<II', entry_bytes, 8, 1, count)
        image[446 + mbr_slot * 16:446 + (mbr_slot + 1) * 16] = entry_bytes
        image[510:512] = b'\x55\xaa'
    bpb = bytearray(SECTOR)
    bpb[0:3] = b'\xeb\x3c\x90'
    struct.pack_into('<H', bpb, 11, SECTOR)
    bpb[13] = spc
    struct.pack_into('<H', bpb, 14, RESERVED)
    bpb[16] = NUM_FATS
    struct.pack_into('<H', bpb, 17, root_entries)
    struct.pack_into('<H', bpb, 19, total_sectors)
    bpb[21] = 0xF8
    struct.pack_into('<H', bpb, 22, fat_sectors)
    struct.pack_into('<H', bpb, 24, 63)
    struct.pack_into('<H', bpb, 26, 255)
    image[base:base + SECTOR] = bpb
    for index in range(NUM_FATS):
        fat_base = base + (RESERVED + index * fat_sectors) * SECTOR
        struct.pack_into('<HH', image, fat_base, 0xFFF8, 0xFFFF)
        struct.pack_into('<H', image, fat_base + 4, 0xFFFF)
    for cluster, value in (fat or {}).items():
        for index in range(NUM_FATS):
            fat_base = base + (RESERVED + index * fat_sectors) * SECTOR
            struct.pack_into('<H', image, fat_base + cluster * 2, value)
    layout = Layout(path, base, root_sectors)
    if entry:
        record = bytearray(32)
        record[0:11] = b'HELLO   TXT'
        record[11] = 0x20
        struct.pack_into('<H', record, 26, first_cluster)
        struct.pack_into('<I', record, 28, size)
        image[layout.root_start:layout.root_start + 32] = record
    if payload and first_cluster:
        start = layout.data_start + (first_cluster - 2) * spc * SECTOR
        image[start:start + len(payload)] = payload
    Path(path).write_bytes(bytes(image))
    if truncate_to is not None:
        with open(path, 'r+b') as handle:
            handle.truncate(truncate_to)
    return layout


class FatVolumeTests(unittest.TestCase):
    def image(self, **options):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'disk.img'
        layout = build_image(path, **options)
        return path, layout

    def test_reads_a_file_and_reports_its_offset(self):
        path, layout = self.image()
        volume = FatVolume(path)
        self.assertEqual(volume.read('HELLO.TXT'), b'HELLO')
        self.assertEqual(volume.file_offset('HELLO.TXT'), layout.data_start)

    def test_root_directory_listing_names_the_entry(self):
        path, _ = self.image()
        names = [entry.name for entry in FatVolume(path).listdir('')]
        self.assertEqual(names, ['HELLO.TXT'])

    def test_mbr_partition_is_detected(self):
        path, layout = self.image(with_mbr=True)
        volume = FatVolume(path)
        self.assertEqual(volume.partition_offset, SECTOR)
        self.assertEqual(volume.read('HELLO.TXT'), b'HELLO')

    def test_unpartitioned_signed_boot_sector_is_not_read_as_an_mbr(self):
        path, _ = self.image()
        self.assertEqual(FatVolume(path).partition_offset, 0)

    def test_partition_slot_can_be_selected(self):
        path, _ = self.image(with_mbr=True, mbr_slot=1)
        self.assertEqual(FatVolume(path, partition=1).read('HELLO.TXT'), b'HELLO')
        with self.assertRaises(FatError):
            FatVolume(path, partition=0)
        with self.assertRaises(FatError):
            FatVolume(path, partition=4)

    def test_partition_beyond_the_image_is_refused(self):
        path, _ = self.image(with_mbr=True, mbr_count=TOTAL_SECTORS + 1000)
        with self.assertRaises(FatError):
            FatVolume(path)

    def test_partition_without_a_boot_sector_is_refused(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'disk.img'
        image = bytearray(4096)
        entry = bytearray(16)
        entry[4] = 0x06
        struct.pack_into('<II', entry, 8, 1, 7)
        image[446:462] = entry
        image[510:512] = b'\x55\xaa'
        path.write_bytes(bytes(image))
        with self.assertRaises(FatError):
            FatVolume(path)

    def test_root_directory_allocation_is_sector_rounded(self):
        path, layout = self.image(root_entries=17)
        self.assertEqual(layout.root_sectors, 2)
        volume = FatVolume(path)
        self.assertEqual(volume.root_bytes, 2 * SECTOR)
        self.assertEqual(volume.data_start, layout.data_start)
        self.assertEqual(volume.read('HELLO.TXT'), b'HELLO')

    def test_fat_too_small_for_the_volume_is_refused(self):
        path, _ = self.image(fat_sectors=1)
        with self.assertRaises(FatError):
            FatVolume(path)

    def test_cluster_outside_the_volume_is_refused(self):
        path, _ = self.image(first_cluster=60000)
        with self.assertRaises(FatError):
            FatVolume(path).read('HELLO.TXT')

    def test_free_cluster_in_a_chain_is_refused(self):
        path, _ = self.image(fat={2: 0})
        with self.assertRaises(FatError):
            FatVolume(path).read('HELLO.TXT')

    def test_bad_cluster_in_a_chain_is_refused(self):
        path, _ = self.image(fat={2: 0xFFF7})
        with self.assertRaises(FatError):
            FatVolume(path).read('HELLO.TXT')

    def test_cyclic_chain_is_refused(self):
        path, _ = self.image(fat={2: 2})
        with self.assertRaises(FatError):
            FatVolume(path).read('HELLO.TXT')

    def test_chain_short_of_the_recorded_length_is_refused(self):
        path, _ = self.image(spc=1, size=600)
        with self.assertRaises(FatError):
            FatVolume(path).read('HELLO.TXT')

    def test_length_is_exact_even_when_the_cluster_has_slack(self):
        path, _ = self.image(size=5, payload=b'HELLO' + b'\xa5' * 100)
        self.assertEqual(FatVolume(path).read('HELLO.TXT'), b'HELLO')

    def test_empty_file_reads_empty_and_has_no_offset(self):
        path, _ = self.image(size=0, first_cluster=0, payload=b'')
        volume = FatVolume(path)
        self.assertEqual(volume.read('HELLO.TXT'), b'')
        with self.assertRaises(FatError):
            volume.file_offset('HELLO.TXT')

    def test_truncated_image_is_refused_inside_a_cluster(self):
        path, layout = self.image()
        with open(path, 'r+b') as handle:
            handle.truncate(layout.data_start + 100)
        with self.assertRaises(FatError):
            FatVolume(path).read('HELLO.TXT')

    def test_fat32_boot_sector_is_refused(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'disk.img'
        image = bytearray(SECTOR * 100)
        bpb = bytearray(SECTOR)
        struct.pack_into('<H', bpb, 11, SECTOR)
        bpb[13] = 1
        struct.pack_into('<H', bpb, 14, 32)
        bpb[16] = 2
        struct.pack_into('<H', bpb, 17, 0)
        struct.pack_into('<H', bpb, 19, 100)
        struct.pack_into('<I', bpb, 36, 4)
        struct.pack_into('<I', bpb, 44, 2)
        bpb[510:512] = b'\x55\xaa'
        image[0:SECTOR] = bpb
        path.write_bytes(bytes(image))
        with self.assertRaises(FatError):
            FatVolume(path)

    def test_image_shorter_than_a_sector_is_refused(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'disk.img'
        path.write_bytes(b'\x00' * 100)
        with self.assertRaises(FatError):
            FatVolume(path)

    def test_chain_capacity_reports_the_allocated_space(self):
        path, _ = self.image()
        capacity = FatVolume(path).chain_capacity('HELLO.TXT')
        self.assertEqual(capacity, {'clusters': 1, 'capacity': SPC * SECTOR})

    def test_subdirectory_with_zero_recorded_size_is_read_through_its_chain(self):
        path, layout = self.image()
        with open(path, 'r+b') as handle:
            directory = bytearray(32)
            directory[0:11] = b'SUB        '
            directory[11] = 0x10
            struct.pack_into('<H', directory, 26, 3)
            handle.seek(layout.root_start + 32)
            handle.write(directory)
            inner = bytearray(32)
            inner[0:11] = b'INNER   TXT'
            inner[11] = 0x20
            struct.pack_into('<H', inner, 26, 4)
            struct.pack_into('<I', inner, 28, 3)
            handle.seek(layout.data_start + (3 - 2) * SPC * SECTOR)
            handle.write(inner)
            handle.seek(layout.data_start + (4 - 2) * SPC * SECTOR)
            handle.write(b'ABC')
            for index in range(NUM_FATS):
                fat_base = layout.base + (RESERVED + index * FAT_SECTORS) * SECTOR
                handle.seek(fat_base + 3 * 2)
                handle.write(struct.pack('<H', 0xFFFF))
                handle.seek(fat_base + 4 * 2)
                handle.write(struct.pack('<H', 0xFFFF))
        volume = FatVolume(path)
        self.assertEqual([entry.name for entry in volume.listdir('SUB')], ['INNER.TXT'])
        self.assertEqual(volume.read('SUB/INNER.TXT'), b'ABC')

    def test_missing_path_raises(self):
        path, _ = self.image()
        with self.assertRaises(FatError):
            FatVolume(path).read('ABSENT.TXT')


if __name__ == '__main__':
    unittest.main()
