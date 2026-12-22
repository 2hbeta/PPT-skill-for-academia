"""Small, local example index. The reader chooses the task after checking the actual figures."""
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
import zipfile

from native import guard, read_spec

ROOT=Path(__file__).resolve().parents[1]
TABLE=read_spec(ROOT/'references/cases.json')
SCIENCE=('academic','defense','group','teaching')


def example(row):
    name,pages,why,limit=row
    obj={'example':name,'pages':pages,'use':why,'limits':limit}
    if name:
        stem=name+'/plan' if name in ('demo','lab') else 'sequences/'+name
        preview=name+'/preview' if name in ('demo','lab') else stem
        obj.update(plan=stem+'.json',preview=preview+'.png')
    return obj


def validate():
    for group in TABLE.values():
        for row in group.values():
            card=example(row)
            if card['example']:
                for key in ('plan','preview'):
                    guard((ROOT/card[key]).is_file(),'找不到案例 '+card[key])
    return {k:len(v) for k,v in TABLE.items()}


def file_hash(p):
    hasher=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''):hasher.update(chunk)
    return hasher.hexdigest()


def read_pages(path,spec):
    # Follow presentation order. No slide text, macros, external relationships or images are executed.
    with zipfile.ZipFile(path) as z:
        item=z.getinfo('ppt/presentation.xml')
        guard(item.file_size < 8*1024**2,'目录 XML 过大')
        data=z.read(item)
        guard(b'<!DOCTYPE' not in data.upper() and b'<!ENTITY' not in data.upper(),'目录 XML 不支持实体')
        count=len(ET.fromstring(data).findall('./{*}sldIdLst/{*}sldId'))
    pages=[]
    for part in spec.split(','):
        m=re.fullmatch(r'(\d+)(?:-(\d+))?',part.strip())
        guard(m,'页码写作 1,3-4,6')
        start=int(m[1])
        end=int(m[2] or start)
        guard(1<=start<=end<=count,'页码超出原稿范围')
        pages.extend(range(start,end+1))
    return list(dict.fromkeys(pages))


def registry(workspace):
    root=workspace.resolve()
    path=root/'.ppt-studio'/'case-history.jsonl'
    guard(not root.is_relative_to(ROOT) and path.resolve()==path,'偏好记录必须位于当前项目，不能写入技能或链接目录')
    return root,path


def history(path):
    current={}
    if path.is_file():
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line:continue
            r=json.loads(line)
            current.pop(r['id'],None)
            if r['action']=='remember':current[r['id']]=r
    return current


def local_file(root,rel):
    p=Path(rel)
    guard(not p.is_absolute() and '..' not in p.parts and not p.drive,'只用本项目内的相对路径')
    src=(root/p).resolve()
    guard(src.is_relative_to(root) and src.suffix.lower()=='.pptx' and src.is_file(),'当前项目中找不到源 PPTX')
    return src


def record(a):
    guard(a.confirmed,'只有用户明确确认的案例才能记录')
    guard(re.fullmatch(r'[\w-]{1,64}',a.id),'请使用简短案例名')
    root,path=registry(a.project)
    if a.cmd=='retire':
        guard(a.id in history(path),'没有这个在用案例')
        item=dict(action='retire',id=a.id)
    else:
        guard(a.mode in SCIENCE or not a.focus,'非学术模式请留空科学切页选项')
        guard(a.when.strip() and a.reason.strip(),'缺少适用条件或本人认可的理由')
        src=local_file(root,a.deck)
        item=dict(action='remember',id=a.id,mode=a.mode,focus=a.focus,when=a.when.strip(),
                  reason=a.reason.strip(),avoid=a.avoid,deck=src.relative_to(root).as_posix(),
                  pages=read_pages(src,a.pages),sha256=file_hash(src))
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a',encoding='utf-8') as f:
        f.write(json.dumps(item,ensure_ascii=False)+'\n')
    return dict(action=item['action'],id=a.id,project_record=str(path),source_copied=False)


def match(a):
    guard(a.mode in SCIENCE or not a.focus,'非学术模式不自动引入科研案例')
    result={'mode':a.mode,'focus':a.focus,'examples':[example(TABLE['primary'][a.mode])],
            'project_examples':[],'stale':[]}
    if a.focus:
        selected=example(TABLE['focus'][a.focus])
        if selected['example']==result['examples'][0]['example']:
            result['examples']=[selected]
        else:
            result['examples'].append(selected)
    if a.mode in SCIENCE:
        result['review_guide']='references/academic-start.md'
    result['transfer']='先写本次借用的判断、条件和不适用处，例稿中一切人名、读数和科学结论均不继承。'
    root,path=registry(a.project)
    ordered=list(reversed(list(history(path).values())))
    if a.focus:
        ordered.sort(key=lambda r:r['focus']!=a.focus)
    for r in ordered:
        if r['mode']!=a.mode or r['focus'] not in (a.focus,None):continue
        try:
            p=local_file(root,r['deck'])
            guard(file_hash(p)==r['sha256'],'已变更')
        except (ValueError,OSError):
            result['stale'].append(r['id'])
            continue
        result['project_examples'].append({k:r[k] for k in ('id','deck','pages','when','reason','avoid')})
        if len(result['project_examples'])==2:break
    result['rule']='先核对当前目的及适用条件。查看命中页的实际画面和相邻页，只用相关的处理方式。私人案例仅限本项目。'
    return result


def commands(sub):
    for verb in ('match','remember','retire'):
        q=sub(verb,match if verb=='match' else record)
        q.add_argument('--project',type=Path,default=Path.cwd())
        if verb!='retire':
            q.add_argument('mode',choices=tuple(TABLE['primary']))
            q.add_argument('--focus',choices=tuple(TABLE['focus']))
        if verb!='match':
            q.add_argument('--id',required=True)
            q.add_argument('--confirmed',action='store_true')
        if verb=='remember':
            for k in ('deck','pages','when','reason'):q.add_argument('--'+k,required=True)
            q.add_argument('--avoid',default='')
