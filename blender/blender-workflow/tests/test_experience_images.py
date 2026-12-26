"""Synthetic visual evidence only. No user files or persistent state."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import experience_images as images


def digest(data):
    return sha256(data).hexdigest()


def chunk(tag, body=b''):
    return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))


def png(extra=b'', color=2, hidden=b'', pixels=b'\0\xff\0\xff'):
    hdr = struct.pack('>IIBBBBB', 1, 1, 8, color, 0, 0, 0)
    return (images.PNG + chunk(b'IHDR', hdr) + extra
            + chunk(b'IDAT', zlib.compress(pixels) + hidden) + chunk(b'IEND'))


class Evidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.area = Path(self.tmp.name).resolve()
        self.root = self.area / 'local'
        self.ids = (self.root, 'Z21', 'i7')
        self.path = self.root / 'visual' / 'Z21'
        self.source = self.area / 'sample.png'

    def publish(self, data, crop=True):
        self.source.write_bytes(data)
        images.prepare(self.source, *self.ids, digest(data), crop=crop)

    def test_automatic_fingerprint_only_selected_files(self):
        self.source.write_bytes(png())
        self.assertEqual(images.source_digest(self.source), digest(png()))
        with patch.object(images, 'LIMIT', 8), self.assertRaises(ValueError):
            images.source_digest(self.source)
        with self.assertRaises(ValueError):
            images.source_digest(images.ROOT / 'AGENTS.md')
        images.os.link(self.source, self.area / 'extra.png')
        with self.assertRaises(ValueError):
            images.source_digest(self.source)

    def test_local_receipt_original_and_mixed(self):
        raw, crop = png(pixels=b'\0abc'), png(pixels=b'\0xyz')
        original = ('frame', False, raw)
        receipt = images.make_receipt([original]).decode()
        self.assertIn('仅本人查看', receipt)
        self.assertIn('原图　frame', receipt)
        self.assertIn("default-src 'none'", receipt)
        self.assertNotIn('<script', receipt)
        mixed = images.make_receipt(iter([original, ('private-tile', True, crop)]))
        self.assertEqual(mixed.count(b'<img '), 2)
        self.assertEqual(mixed.count(b'<figcaption>'), 1)
        self.assertNotIn(b'private-tile', mixed)
        for data in raw, crop:
            self.assertIn(b'data:image/png;base64,' + b64encode(data), mixed)
        self.assertFalse(self.root.exists())

    def test_only_crops_have_no_text(self):
        receipt = images.make_receipt([('private-tile', True, png())]).decode()
        self.assertNotIn('private-tile', receipt)
        self.assertIn('<body><main><figure><img alt=""', receipt)
        self.assertIn('"></figure></main></body>', receipt)
        self.assertNotIn('<figcaption>', receipt)

    def test_invalid_receipt_fails_as_a_unit(self):
        entry = ('a', False, png())
        for batch in [None, [], [entry, entry], [('a',)], [('<x>', False, png())],
                      [('a', 1, png())], [entry, ('b', True, b'bad')],
                      [('a', True, png(chunk(b'tEXt', b'private')))],
                      [(str(n), True, png()) for n in range(65)]]:
            with self.assertRaises(ValueError):
                images.make_receipt(batch)
        with patch.object(images, 'LIMIT', len(png())), self.assertRaises(ValueError):
            images.make_receipt([entry, ('b', True, png())])

    def test_separate_plain_and_cropped_view(self):
        full = png(chunk(b'tEXt', b'label\0note'))
        crop = png(chunk(b'pHYs', struct.pack('>IIB', 3000, 3000, 1)))
        self.publish(full, False)
        with self.assertRaises(ValueError):
            images.read_image(*self.ids, digest(full), crop=True)
        self.publish(crop)
        self.publish(crop)
        self.assertEqual(images.read_image(*self.ids, digest(crop), crop=True), crop)
        self.assertEqual(images.read_image(*self.ids, digest(full), crop=False), full)
        self.assertEqual(len(list(self.path.iterdir())), 2)

    def test_refuse_metadata_or_invalid_crop_before_writing(self):
        for data in (b'bad', png(chunk(b'tEXt', b'n\0text')), png(color=6),
                     png(hidden=b'notes'), png(pixels=b'\0'), png() + b'x', png()[:-1]):
            with self.assertRaises(ValueError):
                self.publish(data)
        self.assertFalse(self.root.exists())

    def test_replacement_ambiguous_and_no_overwrite(self):
        self.publish(png())
        target = self.path / 'i7.crop.png'
        with self.assertRaises(ValueError):
            self.publish(png(pixels=b'\0abc'))
        self.assertEqual(target.read_bytes(), png())
        target.write_bytes(png(pixels=b'\0abc'))
        with self.assertRaises(ValueError):
            images.read_image(*self.ids, digest(png()), crop=True)
        self.publish(png(), False)
        (self.path / 'i7.jpg').touch()
        with self.assertRaises(ValueError):
            images.read_image(*self.ids, digest(png()), crop=False)

    def test_bounds_and_codes(self):
        self.source.write_bytes(png())
        for root in (images.ROOT, self.area / '..' / 'local', self.area / '.git',
                     Path('relative'), Path('//remote/store')):
            with self.assertRaises(ValueError):
                images.prepare(self.source, root, 'A0', 'X0', digest(png()), crop=True)
        for key in ('../a', 'p:q', 'aux', 'Lpt1', 'x/y', 'A' * 41):
            with self.assertRaises(ValueError):
                images.prepare(self.source, self.root, key, 'Z3', digest(png()), crop=False)
        for code in ('', 'a'*63, digest(png()).upper(), 'a'*64):
            with self.assertRaises(ValueError):
                images.prepare(self.source, *self.ids, code, crop=True)
        self.assertFalse(self.root.exists())

    def test_repo_and_symlink(self):
        self.publish(png())
        git = self.root / '.git'
        git.touch()
        with self.assertRaises(ValueError):
            images.read_image(*self.ids, digest(png()), crop=True)
        git.unlink()
        try:
            (self.area / 'alias').symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest('Directory symlinks unavailable')
        with self.assertRaises(ValueError):
            images.read_image(self.area / 'alias', 'Z21', 'i7', digest(png()), crop=True)

    def test_interrupted_publication(self):
        with patch.object(images.os, 'link', side_effect=OSError):
            with self.assertRaises(ValueError):
                self.publish(png())
        self.assertFalse(list(self.path.iterdir()))

    def test_jpeg_header(self):
        # Synthetic marker stream, only the header reader is under test.
        self.source = self.area / 'sample.jpeg'
        data = bytes.fromhex('ffd8 ffc0 000b 08 0001 0001 01 01 11 00 ffda 0008 01 01 00 00 3f 00 00 ffd9')
        for invalid in (data[:-2], png(), data.replace(b'\x00\x01', b'\0\0')):
            with self.assertRaises(ValueError):
                self.publish(invalid, False)
        with self.assertRaises(ValueError):
            self.publish(data)
        self.publish(data, False)
        self.assertEqual(images.read_image(*self.ids, digest(data), crop=False), data)
        self.assertIn(b'data:image/jpeg;base64,' + b64encode(data),
                      images.make_receipt([('frame', False, data)]))
        self.assertTrue((self.path / 'i7.jpg').is_file())


if __name__ == '__main__':
    unittest.main()
