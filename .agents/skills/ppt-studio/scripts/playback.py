"""Ordered, offline slide playback. Treat topical comparisons as anchors, never as a filter."""
import base64
import json
import re
from pathlib import Path

from native import guard
from cut_review import digest

TEMPLATE = Path(__file__).resolve().parents[1]/'templates/playback.html'
TAG = '<script type="application/json" id="data">'
SOURCE = '根据 PPTX 的放映顺序逐页核对画面和备注。'


def page_label(page):
    # Structural names improve the labels for native decks. Never infer page
    # identity from a title: adjacent highlights can have exactly the same title.
    on = [s for k,s in page['text'].items() if re.fullmatch('chapter-[0-9]+-on', k)]
    if len(on)>1:
        return '总目录'
    if on:
        return '章节 · '+on[0]
    return page['title'] or '第 %d 页'%page['page']


def project(deck, folder, receipt, pages):
    slides = []
    for page in pages:
        name = 'slide-%d.png'%page['page']
        image = (folder/name).read_bytes()
        guard(digest(image)==receipt['images'][name], '渲染在打包中变化 '+name)
        slides.append(dict(title=page['title'],notes=page['note_lines'],
                           src='data:image/png;base64,'+base64.b64encode(image).decode('ascii')))
    return dict(name=deck.stem,sha256=receipt['deck'],slides=slides)


def row_ok(row, counts):
    return (isinstance(row,list) and len(row)==1+len(counts)
            and isinstance(row[0],str) and bool(row[0].strip())
            and all(type(p) is int and 1<=p<=n for p,n in zip(row[1:],counts)))


def coverage(groups, counts):
    """A held pane is allowed. Backtracking, empty steps or skipped pages are not."""
    guard(isinstance(groups,list), '放映路线应为数组')
    paths = [[] for _ in counts]
    issues = []
    for k,row in enumerate(groups,1):
        if not row_ok(row,counts):
            issues.append(dict(group=k,reason='页码越界或组格式错误'))
            continue
        if all(path and path[-1]==p for path,p in zip(paths,row[1:])):
            issues.append(dict(group=k,reason='整组重复'))
        for j,(path,p) in enumerate(zip(paths,row[1:]),1):
            if path and path[-1]==p:
                continue
            expected = path[-1]+1 if path else 1
            if p!=expected:
                issues.append(dict(group=k,deck=j,expected=expected,actual=p,reason='跳页或错序'))
            path.append(p)
    missing = [sorted(set(range(1,n+1))-set(path)) for path,n in zip(paths,counts)]
    return dict(status='revise' if issues or any(missing) else 'pass',
                paths=paths,missing=missing,issues=issues)


def complete(labels, anchors):
    """Preserve valid topical anchors. Before each anchor fill holes on either side."""
    counts = list(map(len,labels))
    guard(len(counts) in (1,2) and min(counts)>0, '需要一份或两份非空原稿')
    guard(isinstance(anchors,list), '请提供按放映顺序排列的对照组')
    groups,changes = [],[]
    pos = [1]*len(counts)
    def insert(target):
        fresh = [labels[j][p-1] for j,p in enumerate(target) if not groups or pos[j]!=p]
        row = [' / '.join(dict.fromkeys(fresh)),*target]
        groups.append(row)
        changes.append(dict(action='insert',group=len(groups),after=row))
        pos[:] = target
    for k,row in enumerate(anchors,1):
        if not row_ok(row,counts) or any(p<old for old,p in zip(pos,row[1:])) or (groups and row[1:]==pos):
            changes.append(dict(action='drop_anchor',original_group=k,before=row,
                                reason='无效、重复或逆序的对照点，恢复原稿次序'))
            continue
        target = row[1:]
        if not groups and target!=pos:
            insert(pos.copy())
        while any(p>old+1 for old,p in zip(pos,target)):
            insert([old+int(p>old+1) for old,p in zip(pos,target)])
        groups.append(row)
        pos[:] = target
    if not groups:
        insert(pos.copy())
    while pos!=counts:
        insert([min(old+1,n) for old,n in zip(pos,counts)])
    guard(coverage(groups,counts)['status']=='pass','不能形成完整的放映顺序')
    return groups,changes


def read(raw):
    # Never open an unverified page as executable HTML to extract its data.
    src = raw.decode('utf-8-sig')
    guard(src.count(TAG)==1,'无法识别放映数据，请从已绑定实页重建网页')
    payload,sep,_ = src.partition(TAG)[2].partition('</script>')
    guard(sep and '<' not in payload,'放映数据不完整或含有未转义标签')
    result = json.loads(payload)
    guard(isinstance(result,dict),'网页缺少实页记录')
    return result


def encode(data):
    value = json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    return TEMPLATE.read_text(encoding='utf8').replace('__DATA__',value).encode('utf8')


def inspect(raw, expected):
    """Check real embedded screen and notes, exact route and the player that consumes it."""
    result = dict(status='revise',sha256=digest(raw))
    try:
        data = read(raw)
        actual = data.get('decks')
        guard(isinstance(actual,list) and len(actual)==len(expected),'网页与提供的原稿数量不符')
        route = coverage(data.get('groups'),[len(d['slides']) for d in expected])
        faults = []
        for j,(original,shown) in enumerate(zip(expected,actual),1):
            slides = shown.get('slides') if isinstance(shown,dict) else None
            guard(isinstance(slides,list),'缺少嵌入画面')
            if len(slides)!=len(original['slides']):
                faults.append(dict(deck=j,reason='嵌入页数与原稿不一致'))
            if shown.get('sha256')!=original['sha256']:
                faults.append(dict(deck=j,reason='未绑定原稿或原稿已变化'))
            for i,(ref,got) in enumerate(zip(original['slides'],slides),1):
                bad = [k for k in ('title','src','notes') if not isinstance(got,dict) or ref[k]!=got.get(k)]
                if bad:
                    faults.append(dict(deck=j,page=i,fields=bad,reason='标题、画面或备注不一致'))
        if raw!=encode(dict(decks=expected,groups=data['groups'],source=SOURCE)):
            faults.append(dict(reason='播放器、文件名或嵌入内容不匹配，需用本版模板重建'))
        if not faults and route['status']=='pass':
            result['status']='pass'
        result.update(route=route,issues=faults,groups=len(data['groups']))
    except (ValueError,TypeError,RecursionError) as e:
        result['reason']=str(e)
    return result


def regression():
    labels = [['封面','总目录','一','结果','二','结果','谢谢'],['封面','结果','谢谢']]
    anchors = [['封面',1,1],['结果',4,2],['谢谢',7,3]]
    guard(coverage(anchors,[7,3])['missing']==[[2,3,5,6],[]], '未拦截快捷入口漏页')
    repaired,_ = complete(labels,anchors)
    guard(coverage(repaired,[7,3])['status']=='pass','双稿顺序修复失败')
    guard(coverage([['a',1],['c',3],['b',2]],[3])['status']=='revise','未拦截页序错误')
    deck = dict(name='样稿',sha256='sample',slides=[dict(title='</script>',notes='',src='test')])
    raw = encode(dict(decks=[deck],groups=[['封面',1]],source=SOURCE))
    guard(inspect(raw,[deck])['status']=='pass' and inspect(raw+b' ',[deck])['status']=='revise',
          '网页内容绑定失败')
    return ['完整顺序','双稿补页','错序拦截','播放器核验']
