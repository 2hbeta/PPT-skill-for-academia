"""Local font choices for a single studio invocation. No downloads or embedding."""
from functools import lru_cache
import os
from pathlib import Path
import platform
import shutil
import subprocess
from typing import NamedTuple


class Faces(NamedTuple):
    latin: str
    east_asian: str
    bullet: str = '→'
    bullet_font: str = ''  # buFontTx follows the paragraph's font


_FIXED = {
    'office': Faces('Aptos', 'Microsoft YaHei', 'Ø', 'Wingdings'),
    'portable': Faces('Noto Sans', 'Noto Sans CJK SC'),
    'mac': Faces('Helvetica Neue', 'PingFang SC'),
}
_CJK = ('Noto Sans CJK SC', 'Source Han Sans SC', 'Noto Sans SC', 'Source Han Sans CN',
        'Microsoft YaHei', 'PingFang SC', 'WenQuanYi Zen Hei', 'WenQuanYi Micro Hei',
        'SimHei', 'SimSun', 'Noto Sans CJK TC', 'Noto Sans CJK JP', 'Noto Sans CJK KR')
_LATIN = ('Noto Sans', 'Liberation Sans', 'DejaVu Sans', 'Arial', 'Helvetica Neue', 'Aptos')


@lru_cache(maxsize=1)
def _available(system):
    """Best-effort family detection. A missing tool or unreadable folder is harmless."""
    names = set()
    if system == 'Windows':
        # Font libraries need not use the default drive or an English user name.
        roots = [Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'Fonts']
        if os.environ.get('LOCALAPPDATA'):
            roots.append(Path(os.environ['LOCALAPPDATA']) / 'Microsoft/Windows/Fonts')
        known = {'msyh.ttc': 'Microsoft YaHei', 'msyh.ttf': 'Microsoft YaHei',
                 'arial.ttf': 'Arial', 'aptos.ttf': 'Aptos', 'wingding.ttf': 'Wingdings',
                 'simhei.ttf': 'SimHei', 'simsun.ttc': 'SimSun', 'notosanssc-vf.ttf': 'Noto Sans SC',
                 'notosanscjk-regular.ttc': 'Noto Sans CJK SC', 'notosanscjksc-regular.otf': 'Noto Sans CJK SC',
                 'sourcehansanssc-regular.otf': 'Source Han Sans SC', 'notosans-regular.ttf': 'Noto Sans'}
        for root in roots:
            try:
                for path in root.iterdir():
                    face = known.get(path.name.lower())
                    if face:
                        names.add(face)
            except OSError:
                continue
        return names
    if system == 'Darwin':
        for filename, family in [('PingFang.ttc', 'PingFang SC'), ('HelveticaNeue.ttc', 'Helvetica Neue'),
                                 ('Supplemental/Arial.ttf', 'Arial')]:
            if (Path('/System/Library/Fonts') / filename).is_file():
                names.add(family)
    # fontconfig also covers fonts installed per user, including on some Macs.
    tool = shutil.which('fc-list')
    if tool:
        try:
            path = Path(tool).resolve()
            if path.parent == Path.cwd().resolve():
                return names
            output = subprocess.run([str(path), '--format=%{family}\\n'], cwd=path.parent, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, timeout=3, check=True).stdout
            names.update(f.strip() for line in output.decode('utf-8', 'replace').splitlines()
                         for f in line.split(','))
        except (OSError, subprocess.SubprocessError):
            pass
    return names


def _select(profile):
    if profile in _FIXED:
        return _FIXED[profile]
    if profile != 'auto':
        raise ValueError('字体选项应为 auto、office、portable 或 mac')
    system = platform.system()
    installed = _available(system)
    default = _FIXED[{'Windows': 'office', 'Darwin': 'mac'}.get(system, 'portable')]
    latin = next((f for f in (default.latin, *_LATIN) if f in installed), default.latin)
    east = next((f for f in (default.east_asian, *_CJK) if f in installed), default.east_asian)
    # Even an author with Wingdings installed may present on a different machine.
    return Faces(latin, east)


# Keep the unconfigured demo/check byte-for-byte reproducible across platforms.
_profile = None
_faces = _FIXED['office']


def current():
    return _faces


def describe():
    """Preview auto before a build, or report the explicit choice without changing it."""
    faces = _faces if _profile else _select('auto')
    installed = _available(platform.system())
    missing = [f for f in (faces.latin, faces.east_asian, faces.bullet_font) if f and f not in installed]
    warnings = []
    if missing:
        advice = '可改用 auto。' if _profile in _FIXED else ''
        warnings.append('本机未确认安装 ' + '、'.join(missing) + '。' + advice +
                        '建议在制稿和放映设备安装相同字体，逐页核对中文、箭头和换行。')
    return dict(profile=_profile or 'auto', **faces._asdict(), warnings=warnings)


def configure(profile):
    global _profile, _faces
    _faces = _select(profile)
    _profile = profile
    return describe()
