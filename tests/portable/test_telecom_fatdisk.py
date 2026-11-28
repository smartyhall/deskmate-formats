"""The FAT reader is used to verify transferred guest files, so it is tested here.

The image is built in the test: a small FAT16 volume with 512-byte clusters, a
root-directory file and a one-cluster payload.  No preserved guest media is
read, and the geometry is chosen to sit inside the FAT16 cluster range so the
reader's own plausibility checks are exercised rather than bypassed.
"""
import struct
import tempfile
import unittest
from pathlib import Path

from deskmate_formats.telecom.fatdisk import FatError, FatVolume

SECTOR = 512
RESERVED = 1
NUM_FATS = 2
SECTORS_PER_CLUSTER = 4
ROOT_ENTRIES = 32
TOTAL_SECTORS = 20000
FAT_SECTORS = 20


def build_image(path, with_mbr=False):
    root_bytes = ROOT_ENTRIES * 32
    root_sectors = (root_bytes + SECTOR - 1) // SECTOR
    first_data = RESERVED + NUM_FATS * FAT_SECTORS + root_sectors
    image = bytearray(TOTAL_SECTORS * SECTOR)
    base = 0
    if with_mbr:
        base = SECTOR
        entry = bytearray(16)
        entry[4] = 0x06
        struct.pack_into('<II', entry, 8, 1, TOTAL_SECTORS - 1)
        image[446:462] = entry
        image[510:512] = b'\x55\xaa'
    bpb = bytearray(SECTOR)
    bpb[0:3] = b'\xeb\x3c\x90'
    # Fields are written at their documented BPB offsets, not as one packed run.
    struct.pack_into('<H', bpb, 11, SECTOR)
    bpb[13] = SECTORS_PER_CLUSTER
    struct.pack_into('<H', bpb, 14, RESERVED)
    bpb[16] = NUM_FATS
    struct.pack_into('<H', bpb, 17, ROOT_ENTRIES)
    struct.pack_into('<H', bpb, 19, TOTAL_SECTORS)
    bpb[21] = 0xF8
    struct.pack_into('<H', bpb, 22, FAT_SECTORS)
    struct.pack_into('<H', bpb, 24, 63)
    struct.pack_into('<H', bpb, 26, 255)
    struct.pack_into('<I', bpb, 28, 0)
    struct.pack_into('<I', bpb, 32, 0)
    image[base:base + SECTOR] = bpb
    for index in range(NUM_FATS):
        fat = base + (RESERVED + index * FAT_SECTORS) * SECTOR
        struct.pack_into('<HH', image, fat, 0xFFF8, 0xFFFF)
        struct.pack_into('<HH', image, fat + 4, 0xFFFF, 0x0000)  # cluster 2 is end of chain
    root = base + (RESERVED + NUM_FATS * FAT_SECTORS) * SECTOR
    record = bytearray(32)
    record[0:11] = b'HELLO   TXT'
    record[11] = 0x20
    struct.pack_into('<H', record, 26, 2)
    struct.pack_into('<I', record, 28, 5)
    image[root:root + 32] = record
    data = base + first_data * SECTOR
    image[data:data + 5] = b'HELLO'
    Path(path).write_bytes(bytes(image))
    return first_data


class FatVolumeTests(unittest.TestCase):
    def test_reads_a_file_and_reports_its_offset(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'disk.img'
            first_data = build_image(image)
            volume = FatVolume(image)
            self.assertEqual(volume.read('HELLO.TXT'), b'HELLO')
            self.assertEqual(volume.file_offset('HELLO.TXT'), first_data * SECTOR)

    def test_root_directory_listing_names_the_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'disk.img'
            build_image(image)
            names = [entry.name for entry in FatVolume(image).listdir('')]
            self.assertEqual(names, ['HELLO.TXT'])

    def test_mbr_partition_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'disk.img'
            build_image(image, with_mbr=True)
            volume = FatVolume(image)
            self.assertEqual(volume.partition_offset, SECTOR)
            self.assertEqual(volume.read('HELLO.TXT'), b'HELLO')

    def test_missing_path_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'disk.img'
            build_image(image)
            with self.assertRaises((FatError, KeyError, FileNotFoundError)):
                FatVolume(image).read('ABSENT.TXT')


if __name__ == '__main__':
    unittest.main()
