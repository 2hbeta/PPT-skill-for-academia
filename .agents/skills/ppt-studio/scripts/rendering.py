"""Local renderer selection. Only complete, freshly exported pages get a receipt."""
import html
import os
import platform
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import cut_review
import pdf_tools
import typefaces
from native import guard, read_spec

HERE = Path(__file__).resolve().parent


def _which(name):
    # Some Windows configurations search the document directory before PATH.
    located = shutil.which(name)
    if located and Path(located).absolute().parent.resolve() != Path.cwd().resolve():
        return located


def office_app():
    def candidates():
        override = os.environ.get('PPT_STUDIO_SOFFICE', '').strip()
        if override and Path(override).expanduser().is_absolute():
            yield Path(override).expanduser()
        for name in ('soffice', 'libreoffice'):
            exe = _which(name)
            if exe:
                yield Path(exe)
        if os.name == 'nt':
            for key in ('ProgramFiles', 'ProgramW6432', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
                if os.environ.get(key):
                    for prefix in ('', 'Programs'):
                        yield Path(os.environ[key]) / prefix / 'LibreOffice/program/soffice.exe'
        elif platform.system() == 'Darwin':
            for apps in (Path('/Applications'), Path.home() / 'Applications'):
                yield apps / 'LibreOffice.app/Contents/MacOS/soffice'
        else:
            for directory in ('/usr/bin', '/usr/local/bin', '/usr/lib/libreoffice/program',
                              '/opt/libreoffice/program', '/snap/bin'):
                for name in ('soffice', 'libreoffice'):
                    yield Path(directory) / name
    for path in candidates():
        if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return None


def windows_office():
    if os.name != 'nt':
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r'PowerPoint.Application\CLSID'):
            return True
    except OSError:
        return False


def powershell():
    if os.name == 'nt':
        return _which('pwsh') or _which('powershell.exe')


def routes(registered, ps, lo):
    return (['powerpoint'] if registered and ps else []) + (['libreoffice'] if lo else [])


def mac_packages(lo, mac_office):
    """Match hardware, including when this process runs under Rosetta. Never install."""
    try:
        proc = subprocess.run(['/bin/sh', str(HERE / 'mac-check.sh'), '--facts'],
                              check=True, capture_output=True, timeout=8)
        facts = dict(line.split('=', 1) for line in proc.stdout.decode('ascii').splitlines())
    except (ValueError, OSError, subprocess.SubprocessError):
        facts = {}
    version = facts.get('version', 'unknown')
    hardware = facts.get('hardware', 'unknown')
    profile = dict(version=version, hardware=hardware, process=facts.get('process', 'unknown'),
                   translated=facts.get('translated', 'unknown'), python='复用当前 Python',
                   office_package=None, package_url=None)
    choices = {'arm64': 'macOS (Apple Silicon) · aarch64', 'x86_64': 'macOS (Intel) · x86_64'}
    if hardware not in choices or not version.split('.')[0].isdigit():
        hint = '芯片或系统版本待确认。需要安装软件时先查「关于本机」，不要猜测安装包。'
    elif lo:
        hint = '已找到 LibreOffice，先尝试现有版本。'
    elif int(version.split('.')[0]) < 11:
        hint = '先使用已有演示软件手动复核。不推荐直接安装当前版 LibreOffice。'
    else:
        profile.update(office_package=choices[hardware], package_url='https://www.libreoffice.org/download/')
        hint = ('可用已有 PowerPoint 手动导出 PDF。' if mac_office else '')
        hint += ('仅在需要自动预览时考虑 LibreOffice ' + choices[hardware] +
                 '。下载前核对该版本的最低 macOS 要求。')
    if profile['translated'] == '1':
        hint = '检测到 Rosetta，按 Apple 芯片选包。' + hint
    return dict(profile, guidance=hint)


def doctor(a=None):
    registered, ps, lo = windows_office(), powershell(), office_app()
    engines = routes(registered, ps, lo)
    raster = pdf_tools.available()
    mac = platform.system() == 'Darwin' and any((p / 'Microsoft PowerPoint.app').is_dir()
          for p in (Path('/Applications'), Path.home() / 'Applications'))
    if 'powerpoint' in engines:
        next_step = '自动预览先试 PowerPoint。' + ('导出失败会改试 LibreOffice。' if lo else '')
    elif lo and raster:
        next_step = '用 LibreOffice 转 PDF 并导出逐页图片，检查字体与换行。'
    elif lo:
        next_step = '可尝试用 LibreOffice 导出 PDF。没有转图工具时，逐页预览和自动验收待核。'
    else:
        next_step = '可先生成 PPTX 和讲稿。用本机演示软件打开，或换到有渲染工具的电脑核对实页。'
    info = dict(python=platform.python_version(), os=platform.system(),
                standalone='制作可编辑 PPTX 和导出讲稿只需 Python 3.10+ 标准库',
                windows_powerpoint_registered=registered, powershell=bool(ps),
                libreoffice=bool(lo), mac_powerpoint=mac, pdftoppm='pdftoppm' in raster,
                render_order=engines, pdf_tools=raster, fonts=typefaces.describe(),
                next_action=next_step, scope='只探测工具，不启动 Office。可用性以实际导出为准。')
    if platform.system() == 'Darwin':
        info['macos'] = mac_packages(lo, mac)
    return info


def _powerpoint(src, folder, rep):
    ps = powershell()
    guard(ps, '需要 Windows 桌面 PowerPoint 和 PowerShell')
    subprocess.run([ps, '-NoLogo', '-NoProfile', '-NonInteractive', '-File',
                    str(HERE / 'office_render.ps1'), '-Source', str(src),
                    '-Destination', str(folder), '-Lecture'],
                   check=True, timeout=600, capture_output=True)
    rows = read_spec(folder / 'text-bounds.json')
    if isinstance(rows, dict):
        rows = [rows]
    width, height = (value / 12700 for value in rep['size'])
    checks = [dict(page=r['page'], shape=r['id']) for r in rows
              if r['x'] < -.5 or r['y'] < -.5 or r['x'] + r['w'] > width + 1
              or r['y'] + r['h'] > min(height, r['end']) + 1]
    return dict(renderer='PowerPoint', text_to_verify=checks,
                reminder='逐页看图，连续检查相邻画面。'), folder / 'presentation.pdf'


def _libreoffice(src, folder, rep):
    lo = office_app()
    guard(lo, '未找到可执行的 LibreOffice')
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([lo, '-env:UserInstallation=' + Path(profile).resolve().as_uri(),
                        '--headless', '--convert-to', 'pdf', '--outdir', str(folder), str(src)],
                       check=True, timeout=300, capture_output=True)
    pdf = folder / (src.stem + '.pdf')
    guard(pdf.is_file() and not pdf.is_symlink(), 'LibreOffice 未生成 PDF')
    with pdf.open('rb') as f:
        guard(f.read(5) == b'%PDF-', '导出文件不是有效的 PDF')
    result = dict(renderer='LibreOffice', reminder='兼容渲染需复核替代字体、公式、箭头与换行。')
    try:
        result['rasterizer'] = pdf_tools.to_png(pdf, folder, rep['count'])
    except pdf_tools.PageCountError as exc:
        result.update(status='revise', reason=str(exc))
    except pdf_tools.RenderError as exc:
        result.update(status='pending', reason=str(exc))
    return result, pdf


def _reading(rep, folder):
    # Text only. Do not make cropped image regions or private speaker notes visible.
    parts = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'">',
             '<title>逐页文字草稿</title><style>body{margin:2em auto;padding:0 5%;max-width:46em;'
             'font:18px/1.65 system-ui,sans-serif;color:#163042;background:#f4f7f9}'
             'article{padding:1.6em 0;border-top:1px solid #96b5c7;break-inside:avoid}'
             'p,h2{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#076763}</style>',
             '<h1>逐页文字草稿</h1><p>仅列出文字。图片、公式、位置及放映效果请在原稿中核对。</p>']
    for p in rep['pages']:
        parts.append(f'<article><small>第 {p["page"]} 页 / 共 {rep["count"]} 页</small>')
        parts.append('<h2>' + html.escape(p['title']) + '</h2>')
        for key, value in p['text'].items():
            if key != p['title_shape']:
                parts.append('<p>' + html.escape(value) + '</p>')
        parts.append('</article>')
    (folder / 'reading.html').write_text('\n'.join(parts) + '</html>', encoding='utf-8')


def _publish(folder, dest, src, payload):
    # Sync clients and indexers on Windows can briefly hold new files open.
    for attempt in range(5):
        guard(src.read_bytes() == payload, '渲染过程中成稿已变化，请重新导出')
        guard(not os.path.lexists(dest), '目标已存在，请另用新目录')
        try:
            folder.rename(dest)
            return
        except PermissionError:
            if os.name != 'nt' or attempt == 4:
                raise
            time.sleep(.08 * 2 ** attempt)


def _check_frames(folder, total):
    wanted = {f'slide-{i}.png' for i in range(1, total + 1)}
    guard({p.name for p in folder.glob('slide-*.png')} == wanted, '渲染页数或编号与原稿不符')
    for name in wanted:
        path = folder / name
        guard(path.is_file() and not path.is_symlink(), '无效实页 ' + name)
        with path.open('rb') as f:
            guard(f.read(16) == b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR', '实页文件头异常 ' + name)
            f.seek(-12, 2)
            guard(f.read() == b'\0\0\0\0IEND\xaeB\x60\x82', '实页不完整 ' + name)


def export(src, dest, payload, rep, backend, external):
    order = routes(windows_office(), powershell(), office_app()) if backend == 'auto' else [backend]
    failures = []
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Isolate partial exports. Never reuse a different renderer's slides or PDF.
    with tempfile.TemporaryDirectory(prefix='.ppt-', dir=dest.parent) as tmp:
        for engine in order:
            folder = Path(tmp) / engine
            folder.mkdir()
            guard(src.read_bytes() == payload, '原稿有变化，请重新检查')
            try:
                run = _powerpoint if engine == 'powerpoint' else _libreoffice
                result, pdf = run(src, folder, rep)
                if 'status' not in result:
                    _check_frames(folder, rep['count'])
                    proof = cut_review.bind(folder, payload, rep['count'], pdf)
                    result.update(status='rendered', images=rep['count'], pdf_proof=proof)
                else:
                    result.update(images=0, pdf_proof=None, next_action='请打开 PDF 检查页数与顺序。确认转图工具后用新目录重试。')
                if pdf.is_file():
                    result['pdf'] = str(dest / pdf.name)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
                reason = str(exc)
                if isinstance(exc, subprocess.CalledProcessError):
                    reason = f'导出进程退出码 {exc.returncode}'
                elif isinstance(exc, subprocess.TimeoutExpired):
                    reason = '导出超时'
                failures.append(dict(renderer=engine, reason=reason[:300]))
                continue
            _publish(folder, dest, src, payload)
            return dict(result, preview=str(dest), pages=rep['count'], review='pending', failures=failures)
        result = dict(status='pending', review='pending', renderer=None, pages=rep['count'],
                      failures=failures, images=0, pdf_proof=None,
                      reason='本机没有可用的自动渲染器' if not order else '所选渲染器未能完整导出',
                      next_action='保留 PPTX。用受信的演示软件检查实页，或换机后用新目录重新 render。')
        if backend == 'auto' and not external:
            folder = Path(tmp) / 'text'
            folder.mkdir()
            _reading(rep, folder)
            _publish(folder, dest, src, payload)
            result['reading'] = str(dest / 'reading.html')
        return result


def preview_pdf(src, dest, total):
    """Manual exports may be inspected but never stand in for a render receipt."""
    guard(src.is_file() and src.suffix.lower() == '.pdf' and total > 0, '需提供本地 PDF 和正确页数')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ppt-', dir=dest.parent) as tmp:
        folder = Path(tmp) / 'pages'
        folder.mkdir()
        payload = src.read_bytes()
        engine = pdf_tools.to_png(src, folder, total)
        _publish(folder, dest, src, payload)
    return dict(review='pending', preview=str(dest), pages=total, rasterizer=engine,
                reminder='手动 PDF 只供看图，无法凭页数确认与原稿一致，不生成 render.json。')
