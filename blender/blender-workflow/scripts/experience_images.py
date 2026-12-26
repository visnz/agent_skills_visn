"""Local picture I/O only. The caller must authorize each use before entering."""
from base64 import b64encode
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[3]
LIMIT = 64 * 1024 * 1024
PNG = b'\x89PNG\r\n\x1a\n'


def _check(ok):
    if not ok:
        raise ValueError('图像或私库路径未通过核对，停止读写')


def check_local(path: Path) -> Path:
    """Check existing components before resolve, including Windows reparse points."""
    path = Path(path)
    _check(path.is_absolute() and not str(path).startswith(('//', '\\\\'))
           and '..' not in path.parts and ROOT not in (path, *path.parents)
           and not any(k.lower() == '.git' or ':' in k for k in path.parts[1:]))
    try:
        for item in (*reversed(path.parents), path):
            try:
                info = item.lstat()
            except FileNotFoundError:
                break
            _check(not stat.S_ISLNK(info.st_mode) and not (
                getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))
            if stat.S_ISDIR(info.st_mode):
                try:
                    (item / '.git').lstat()
                except FileNotFoundError:
                    continue
                _check(False)
        _check(path.resolve() == path)
    except OSError:
        raise ValueError('无法核对私库位置') from None
    return path


def _paths(root, project, asset, digest, crop):
    _check(type(crop) is bool and isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest))
    for key in (project, asset):
        _check(isinstance(key, str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,39}', key)
               and not re.fullmatch(r'(?i)con|prn|aux|nul|com[0-9]|lpt[0-9]', key))
    folder = Path(root) / 'visual' / project
    suffixes = ('.crop.png',) if crop else ('.png', '.jpg')
    return [check_local(folder / (asset + ext)) for ext in suffixes]


def _png(data, crop):
    _check(data.startswith(PNG))
    pos, seen = 8, set()
    while pos + 12 <= len(data):
        n, tag = struct.unpack_from('>I4s', data, pos)
        end = pos + 8 + n
        _check(end + 4 <= len(data))
        _check(zlib.crc32(data[pos+4:end]) == int.from_bytes(data[end:end+4], 'big'))
        body = data[pos+8:end]
        pos = end + 4
        if not seen:
            _check(tag == b'IHDR' and n == 13)
            w, h = struct.unpack_from('>II', body)
            _check(0 < w * h <= 100_000_000)
            if crop:
                _check(body[8:] == b'\x08\x02\x00\x00\x00')
                pixels = zlib.decompressobj()
                remaining = h * (1 + w * 3)
        elif tag == b'IEND':
            _check(n == 0 and pos == len(data) and b'IDAT' in seen)
            if crop:
                _check(pixels.eof and remaining == 0)
            return
        elif crop:
            if tag == b'IDAT':
                # Bound decompression and reject hidden data beyond the pixel stream.
                while body:
                    remaining -= len(pixels.decompress(body, min(remaining + 1, 65536)))
                    _check(remaining >= 0 and not pixels.unused_data)
                    body = pixels.unconsumed_tail
            else:
                _check(tag == b'pHYs' and n == 9 and tag not in seen and b'IDAT' not in seen)
        seen.add(tag)
    _check(False)


def _jpeg(data):
    _check(data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'))
    pos = 2
    while pos + 9 <= len(data) and data[pos] == 255:
        marker = data[pos+1]
        n = int.from_bytes(data[pos+2:pos+4], 'big')
        _check(n >= 2 and pos + 2 + n <= len(data))
        if marker in (192, 193, 194):
            h, w = struct.unpack_from('>HH', data, pos + 5)
            _check(n >= 11 and 0 < h * w <= 100_000_000 and b'\xff\xda' in data[pos+2+n:])
            return
        pos += 2 + n
    _check(False)


def _bytes(path):
    try:
        info = path.lstat()
        _check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= LIMIT)
        with path.open('rb') as src:
            data = src.read(LIMIT + 1)
        _check(len(data) <= LIMIT)
        return data
    except OSError:
        raise ValueError('图像读取失败') from None


def source_digest(path: Path) -> str:
    """Fingerprint one selected local original. The copy rechecks its bytes."""
    return sha256(_bytes(check_local(path))).hexdigest()


def _validate(data, suffix, crop):
    try:
        if suffix == '.png':
            _png(data, crop)
        else:
            _check(not crop and suffix in ('.jpg', '.jpeg'))
            _jpeg(data)
    except zlib.error:
        raise ValueError('图像不可用，请重新批阅') from None


def _load(path, digest, crop):
    data = _bytes(path)
    _check(sha256(data).hexdigest() == digest)
    _validate(data, path.suffix.lower(), crop)
    return data


def make_receipt(pictures) -> bytes:
    """Render only authorized entries. The private HTML contains the actual image bytes."""
    if not isinstance(pictures, (list, tuple)) and not hasattr(pictures, '__next__'):
        raise ValueError('需要本批图片')
    cards, seen, total, originals = [], set(), 0, False
    for row in pictures:
        _check(isinstance(row, (tuple, list)) and len(row) == 3)
        item, crop, data = row
        _check(isinstance(item, str) and re.fullmatch('[a-z0-9][a-z0-9_-]{0,39}', item)
               and item not in seen and type(crop) is bool and isinstance(data, bytes))
        seen.add(item)
        total += len(data)
        if len(seen) > 64 or total > LIMIT:
            raise ValueError('单批至多 64 张、合计 64 MiB，请分批呈报')
        kind = 'png' if data.startswith(PNG) else 'jpeg'
        _validate(data, '.' + kind, crop)
        caption = '' if crop else f'<figcaption>原图　{item}</figcaption>'
        originals |= not crop
        cards.append(f'<figure><img alt="" src="data:image/{kind};base64,'.encode()
                     + b64encode(data) + f'">{caption}</figure>'.encode())
    _check(cards)
    heading = '<header>本次图片入库 <small>仅本人查看 · 内含原图</small></header>' if originals else ''
    head = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{max-width:1100px;margin:3vw auto;padding:12px;font:15px/1.5 system-ui,sans-serif;color:#193a36;background:#f4f5f0}
header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:18px;font-size:22px;font-weight:650}
small{font-size:13px;background:#e2eee7;color:#116153;padding:5px 12px;border-radius:8px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:16px}
figure{margin:0;padding:12px;border:1px solid #d6e1dc;border-radius:14px;background:white}
img{display:block;width:100%;height:clamp(200px,28vw,340px);object-fit:contain;border-radius:7px}
figure:only-child img{height:auto;max-height:80vh}figcaption{padding:10px 4px 0;overflow-wrap:anywhere}
</style><body>"""
    return (head + heading + '<main>').encode() + b''.join(cards) + b'</main></body></html>'


def read_image(root: Path, project: str, asset: str, digest: str, *, crop: bool) -> bytes:
    paths = _paths(root, project, asset, digest, crop)
    files = [p for p in paths if p.exists()]
    _check(len(files) == 1)
    return _load(files[0], digest, crop)


def prepare(source: Path, root: Path, project: str, asset: str, digest: str, *, crop: bool) -> None:
    """Publish one verified file without ever replacing an existing destination."""
    paths = _paths(root, project, asset, digest, crop)
    source = check_local(source)
    data = _load(source, digest, crop)
    if any(p.exists() for p in paths):
        _check(read_image(root, project, asset, digest, crop=crop) == data)
        return
    target = paths[0] if source.suffix.lower() == '.png' else paths[-1]
    try:
        target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        check_local(target)
        tmp = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
        try:
            with tmp:
                tmp.write(data)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.link(tmp.name, target)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    except OSError:
        raise ValueError('未能安全保存本地图像，请核对目标与文件系统') from None
