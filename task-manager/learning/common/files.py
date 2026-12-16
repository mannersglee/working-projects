"""Read and atomically update Markdown without overwriting newer edits."""
import hashlib
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile


class EditConflict(ValueError):
    pass


def revision(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def read_source(path):
    raw = path.read_bytes()
    return raw, raw.decode('utf-8-sig')


def write_checked(path, text, original):
    """Preserve BOM and permissions; publish only the fully validated replacement."""
    body = text.encode('utf-8')
    if original.startswith(b'\xef\xbb\xbf'):
        body = b'\xef\xbb\xbf' + body
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, mode='wb', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
        if path.read_bytes() != original:
            raise EditConflict('文件已被其他窗口或编辑器修改，请重新生成后再编辑。未覆盖现有文件。')
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def check_revision(text, expected):
    if not isinstance(expected, str) or revision(text) != expected:
        raise EditConflict('文件已变化，请重新生成后再编辑。未覆盖现有文件。')


def single_line(value, label):
    if not isinstance(value, str) or not value.strip() or any(ord(char) < 32 for char in value):
        raise ValueError(f'{label}不能为空，也不能包含换行或控制字符。')
    return value.strip()
