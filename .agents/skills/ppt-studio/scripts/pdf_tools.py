"""Local PDF rasterizers. Keep partial attempts out of the delivery directory."""
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile


class RenderError(ValueError):
    """None of the installed rasterizers could produce usable pages."""


class PageCountError(ValueError):
    def __init__(self, expected, actual):
        self.pages = actual
        qualifier = '至少 ' if actual > expected else ''
        super().__init__(f'PDF 需要 {expected} 页，实测 {qualifier}{actual} 页')


def _python():
    # Never load modules from the project, PYTHONPATH or the user site.
    return [sys.executable, '-I', '-B']


def _backends():
    for name in ('pdftoppm', 'pdftocairo'):
        binary = shutil.which(name)
        if not binary:
            continue
        path = Path(binary).resolve()
        if path.parent == Path.cwd().resolve():
            continue  # Windows may search the current document directory first.
        try:
            subprocess.run([str(path), '-v'], cwd=path.parent, check=True,
                           timeout=8, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            continue
        yield name, str(path)
    if not sys.flags.no_site and sys.executable:
        try:
            subprocess.run(_python() + ['-c', 'import pypdfium2; from PIL import Image'],
                           timeout=15, check=True, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            return
        yield 'pypdfium2', None


def available():
    return [name for name, _ in _backends()]


def _pdfium(pdf, limit, size, ext):
    # Only run in the isolated child. A broken native library cannot abort studio.
    import pypdfium2
    doc = pypdfium2.PdfDocument(pdf)
    try:
        for i in range(min(limit, len(doc))):
            page = doc[i]
            try:
                bitmap = page.render(scale=size / max(page.get_size()))
                try:
                    with open(f'page-{i+1}.{ext}', 'xb') as target:
                        bitmap.to_pil().convert('RGB').save(target, format=ext.upper())
                finally:
                    bitmap.close()
            finally:
                page.close()
    finally:
        doc.close()


def _ordered(work, ext, count):
    files = {}
    for page in work.glob(f'page-*.{ext}'):
        match = re.fullmatch(r'page-([0-9]+)', page.stem)
        if not match or page.is_symlink() or not page.is_file():
            raise RenderError('PDF 实页文件无效')
        index = int(match[1])
        if index in files:
            raise RenderError('PDF 实页编号重复')
        with page.open('rb') as stream:
            head = stream.read(33)
            if ext == 'png':
                if (len(head) != 33 or head[:16] != b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR'
                        or min(struct.unpack('>II', head[16:24])) < 1 or head[24:29] != b'\x08\x02\0\0\0'):
                    raise RenderError('PDF 未生成 RGB 实页 PNG')
                stream.seek(-12, 2)
                if stream.read() != b'\0\0\0\0IEND\xaeB\x60\x82':
                    raise RenderError('PDF 实页 PNG 不完整')
            else:
                header = re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\r?\n', head)
                if not header or page.stat().st_size != header.end() + 3 * int(header[1]) * int(header[2]):
                    raise RenderError('PDF 实页格式异常')
        files[index] = page
    if not files or sorted(files) != list(range(1, len(files) + 1)):
        raise RenderError('PDF 实页缺失或编号不连续')
    if len(files) != count:
        raise PageCountError(count, len(files))
    return [files[i] for i in range(1, count + 1)]


def render_pages(pdf: Path, tmp: Path, count: int, *, proof=False):
    """Rasterize into caller-owned scratch space, including one extra page if present."""
    if not pdf.is_file() or pdf.is_symlink() or count < 1:
        raise ValueError('PDF 路径或预期页数无效')
    failed = []
    for name, binary in _backends():
        work = tmp / name
        work.mkdir()
        size = 800 if proof else 1440
        ext = 'ppm' if proof and name != 'pdftocairo' else 'png'
        options = dict(cwd=work, check=True, timeout=180 if proof else 300, capture_output=True)
        try:
            if binary:
                args = [binary, '-l', str(count + 1), '-scale-to', str(size)]
                if ext == 'png':
                    args.append('-png')
                # stdin avoids locale-dependent decoding of user filenames by Poppler.
                with pdf.open('rb') as source:
                    subprocess.run(args + ['-', 'page'], stdin=source, **options)
            else:
                subprocess.run(_python() + [str(Path(__file__).resolve()), str(pdf.resolve()),
                               str(count + 1), str(size), ext], **options)
            return name, _ordered(work, ext, count)
        except (OSError, subprocess.SubprocessError, RenderError):
            failed.append(name)
    if failed:
        raise RenderError('PDF 转图失败（' + '、'.join(failed) + '）')
    raise RenderError('未找到可用的 pdftoppm、pdftocairo 或 pypdfium2 + Pillow')


def to_png(pdf: Path, dest: Path, count: int) -> str:
    """Publish a complete, numerically ordered set without replacing old frames."""
    if not dest.is_dir() or dest.is_symlink():
        raise ValueError('请提供已创建的实页目录')
    if any(re.fullmatch(r'slide-[0-9]+\.png', f.name, re.I) for f in dest.iterdir()):
        raise ValueError('目录中已有实页，请另选新目录')
    with tempfile.TemporaryDirectory() as tmp:
        name, pages = render_pages(pdf, Path(tmp), count)
        created = []
        try:
            for index, page in enumerate(pages, 1):
                output = dest / f'slide-{index}.png'
                with page.open('rb') as source, output.open('xb') as target:
                    created.append(output)
                    shutil.copyfileobj(source, target)
        except OSError:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        return name


if __name__ == '__main__':
    _pdfium(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
