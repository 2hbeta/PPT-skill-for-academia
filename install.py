"""Check or copy only the offline ppt-studio skill. Default action is verification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent
SKILL = Path('.agents/skills/ppt-studio')
SOURCE = BASE / SKILL

def require(test, message):
    if not test:
        raise ValueError(message)

def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), 'st_file_attributes', 0)
                                    & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)
                                    and (getattr(path.lstat(), 'st_reparse_tag', 0) in
                                         (0xA0000003, 0xA000000C)))

def check_files(root, files):
    for rel, expected in files.items():
        parts = rel.split('/')
        require(all(p and p not in ('.','..') and not any(c in p for c in ':\\') for p in parts),
                '清单路径异常')
        path = root
        for name in parts:
            path = path / name
            require(path.exists() and not linked(path), '缺失或链接错误，请重新完整解压 ' + rel)
        require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected,
                '文件不一致，请从原包恢复 ' + rel)

def run(at, *options):
    tool = at / 'scripts' / 'studio.py'
    # The optional PDFium backend needs the interpreter's installed site packages.
    flags = [] if options == ('doctor',) else ['-S']
    job = subprocess.run([sys.executable, '-I', '-B', *flags, str(tool), *map(str, options)],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    require(job.returncode == 0, job.stderr.decode('utf-8','replace')[:700] or '自检失败')
    return json.loads(job.stdout)

def verified(root, expected):
    require(root.is_dir() and not linked(root), '技能位置不可用 ' + str(root))
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*')
              if p.is_file() and '__pycache__' not in p.parts and p.name not in ('.DS_Store','Thumbs.db')}
    require(actual == set(expected), '已有同名技能，目录不一致。请另选一个空项目，未覆盖。')
    check_files(root, expected)
    return run(root, 'check')

def install(folder, manifest):
    # No user config or project AGENTS.md is read or replaced.
    if folder is None:
        explicit = os.environ.get('CODEX_HOME','').strip()
        home = Path.home()
        standard = home / SKILL
        codex = Path(explicit).expanduser() if explicit else home / '.codex'
        require(codex.is_absolute(), 'CODEX_HOME 必须是绝对路径')
        local = codex / 'skills' / SKILL.name
        existing = [p for p in (local,standard) if os.path.lexists(p)]
        require(len(existing) <= 1 or local.resolve() == standard.resolve(),
                '两个用户目录均已有同名技能，未更改。可用独立项目测试。')
        winner = existing[0] if existing else (local if explicit or os.name=='nt' else standard)
        parent = winner.parent.parent
        parent.mkdir(parents=True, exist_ok=True)
        require(not linked(parent), '用户技能根目录是链接，请改用项目安装')
        parent = parent.resolve()
        folders = ('skills',)
    else:
        require(folder.is_dir(), '请指定已存在且可写的项目根目录')
        parent = folder.resolve()
        folders = SKILL.parts[:-1]
    for name in folders:
        child = parent / name
        require(not child.is_symlink(), '安装路径为链接，已停下')
        child.mkdir(exist_ok=True)
        require(not linked(child), '安装目录含链接，已停下')
        parent = child
    dest = parent / SKILL.name
    expected = {p[len(SKILL.as_posix())+1:]:d for p,d in manifest.items()
                if p.startswith(SKILL.as_posix()+'/')}
    # A standalone installation also gets the offline browser fallback.
    extras = {'templates/academic-request.txt': '学术PPT需求模板.txt',
              'templates/offline.html': '离线应急.html'}
    expected.update({key: manifest[name] for key, name in extras.items()})
    require('integrity.json' in expected and 'SKILL.md' in expected, '不存在完整技能清单')
    require(not dest.is_symlink(), '已有同名链接，未更改')
    if dest.exists():
        verified(dest, expected)
        print('已经是同一份技能，未更改',dest)
        return
    with tempfile.TemporaryDirectory(dir=parent.parent, prefix='.ppt-') as work:
        temporary = Path(work) / 'skill'
        for rel in expected:
            p = temporary / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(BASE / extras[rel] if rel in extras else SOURCE / rel, p)
        verified(temporary, expected)
        # A Windows file scanner may briefly retain a handle after verification.
        for attempt in range(7):
            require(not os.path.lexists(dest), '目标已被占用，未覆盖')
            try:
                temporary.rename(dest)
                break
            except PermissionError:
                if os.name != 'nt' or attempt == 6:
                    raise
                time.sleep(.08 * 2 ** attempt)
    print('已安装并验证',dest)
    print('请在目标项目新开 Codex 会话，输入 $ppt-studio 和本次需求。若没有显示，请重启 Codex。')

def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='校验 PPT-Codex，或只复制 ppt-studio 技能。不会安装依赖。')
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--check', action='store_true', help='验证原包和示例，默认操作')
    actions.add_argument('--doctor', action='store_true', help='验证原包并检查字体和预览工具，不启动 Office')
    actions.add_argument('--user', action='store_true', help='复制到当前用户的 Codex 技能目录')
    actions.add_argument('--project', type=Path, help='复制到指定项目的 .agents/skills')
    actions.add_argument('--demo', type=Path, help='在新文件路径重建示例 PPTX')
    a = parser.parse_args()
    try:
        require(sys.version_info >= (3,10), '请使用 Python 3.10 或以上版本')
        records = json.loads((BASE / 'manifest.json').read_bytes())['files']
        require('install.py' in records and (SKILL/'integrity.json').as_posix() in records,
                '请保留完整目录结构')
        check_files(BASE, records)
        result = run(SOURCE, 'check')
        print('V'+str(result['release']),'原包校验通过',len(records),'个文件，含',result['instructions'],'条风格规则。')
        print('风格版本',result['versions'],'· 复建样稿',result['demo']['pages'],
              '页，讲稿',result['demo']['seconds'],'秒。')
        print('课堂数据样稿',result['classroom']['pages'],'页，讲稿',result['classroom']['seconds'],'秒。')
        print('连续切页模板',result['sequences'])
        print('已拦截测试漏项',result['preference_tests'],'· 新稿仍须逐页放映复核')
        if a.doctor:
            info = run(SOURCE, 'doctor')
            fonts = info['fonts']
            print(info['os'], '· Python', info['python'], '·', info['standalone'])
            if 'macos' in info:
                mac = info['macos']
                print('macOS', mac['version'], '·', mac['hardware'], '·', mac['python'])
                print(mac['guidance'])
                if mac['package_url']:
                    print(mac['package_url'])
            print('新稿自动字体', fonts['latin'], '/', fonts['east_asian'], '· 项目符号', fonts['bullet'])
            for warning in fonts['warnings']:
                print(warning)
            print('预览顺序', ' → '.join(info['render_order']) or '手动核对')
            print('PDF 转图', ' → '.join(info['pdf_tools']) or '未检测到')
            print(info['next_action'])
            print('应急方案请打开同目录的《离线应急.html》。本次检查不安装软件，不启动 Office。')
        elif a.user or a.project:
            install(None if a.user else a.project.expanduser(),records)
        elif a.demo:
            print(run(SOURCE, 'demo', a.demo)['file'])
        else:
            print('原包可直接作为 Codex 工作目录使用。当前没有安装或修改其他项目。')
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print('未完成 ·',exc,file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':
    raise SystemExit(main())
