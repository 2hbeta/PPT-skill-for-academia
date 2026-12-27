"""Portable checks of the serialized slides against the academic defaults.

A structural pass is never a scientific verdict. A repair can use an explicit
editorial choice, but cannot invent a conclusion, new slide or source.
"""
import copy
import re
import native
import slide_reader as reader

QUESTION = re.compile(
    r'[?？]|如何|为何|为什么|有何|何以|怎样|是否|能否|可否|怎么|哪[些个种一]|'
    r'什么|几种可能[呢吗]|[吗呢]\s*$|^(?:先看|请看)|'
    r'^(?:how|why|when|where|what|which|can|does|do|is|are)\b', re.I)
PREDICTION = re.compile(r'下一(?:屏|页).{0,8}(?:揭晓|公布|展示答案|再显示|再展示)|'
                        r'先.{0,8}预测.{0,8}再.{0,6}(?:揭晓|公布答案)|'
                        r'predict.{0,32}(?:next slide|before revealing)', re.I)
REVIEW = {
    'subject': '封面与致谢右下角实际是哪张研究对象图，和上方主视觉各起什么作用？',
    'titles': '逐页核实短主题或客观判断，问句和解释移至讲稿。记录具体页与标题。',
    'arrows': '逐页核实黑色加粗的主要结论，实际箭头可见。区分结论、图题与补充说明。',
}

def title_issue(t):
    if QUESTION.search(t.strip()):
        return '标题含设问或导读语，应改写为客观短语，问题移到备注'
    # Flag unusually long projected headings. A reviewer can justify a full term.
    if native.width_estimate(t.strip()) > 24:
        return '标题偏长，精简到一个主题或判断，必要专名需说明保留理由'
    return ''

def claim(row, index, summary=False):
    if isinstance(row, str):
        return summary or index == 0
    role = row.get('role')
    native.guard(role in (None,'claim','detail'), '要点 role 应为 claim 或 detail')
    return summary or role == 'claim' or (role is None and (index == 0 or row.get('bold') is True))

def exported(slide, strict=False):
    """Advisory checks for inspect, including native decks without a plan."""
    text = slide['text']
    warnings = []
    for name, value in text.items():
        if name==slide.get('title_shape') or name.startswith('chapter-'):
            problem = title_issue(value)
            if problem:
                warnings.append(problem + ' · ' + value)
        if (name==slide.get('title_shape') or name.startswith('caption:')) and any(
                row['native_arrow'] or row['typed'] for row in slide['paragraphs'].get(name,[])):
            warnings.append('标题或图题不应使用结论箭头 · ' + name)
    if not strict:
        for row in slide['candidates']:
            if row['basis']!='未分类文字' and row['problems']:
                warnings.append('待核结论 %s 第%d段 · %s · %s' % (row['shape'],row['paragraph'],
                                '、'.join(row['problems']),row['text'][:45]))
    if 'title' in text and ('panorama-solid' in slide['positions']
            or any(k.startswith('panorama:') for k in slide['pictures']) or 'series-caption' in text):
        if not any(k.startswith('figure:') for k in slide['pictures']):
            warnings.append('缺少独立的封面或致谢代表图')
    return warnings

def problems(book, report):
    issues=[]
    def add(code, pages, action):
        issues.append(dict(code=code,pages=pages,action=action))
    spec=book.s
    last=len(book.pages)
    key=spec.get('hero')
    if not key or key==spec.get('background') or spec['figures'][key].get('decorative'):
        add('subject',[1,last],'从本次资料选能认出研究对象的非装饰图，填 hero，封面和致谢均需展示')
    else:
        for i in (1,last):
            slide=report['pages'][i-1]
            pic=slide['pictures'].get('figure:'+key)
            if not pic or pic['box'][0]<native.emu(480) or pic['box'][1]<native.emu(270):
                add('subject',[i],'右下角代表图缺失或位置错误')
    if not spec.get('background') and not book.series:
        add('background',[1,last],'选用经核实的主题或单位主视觉，也可用本次真实数据制作 data_cover')
    if len(spec['sections'])>1 and spec.get('navigation')=='none' and not spec.get('navigation_reason','').strip():
        add('navigation',[1],'多章需目录定位，明确要求省略时须注明')
    for i,(plan,slide) in enumerate(zip(book.pages,report['pages']),1):
        if slide['hidden']:
            add('hidden',[i],'实际放映隐藏了本页，请复核')
        for name,value in slide['text'].items():
            if name in ('title','agenda-title') or name.startswith('chapter-'):
                message=title_issue(value)
                if message and not (not QUESTION.search(value) and
                        str(plan.get('title_reason') or '').strip() and name=='title'):
                    add('title',[i],message+' · '+value)
            if name.startswith(('caption:', 'title','agenda-title','chapter-')) and any(
                    row['native_arrow'] or row['typed'] for row in slide['paragraphs'].get(name,[])):
                add('arrow',[i],'标题、图题和章节名不用箭头')
        if plan['kind'] not in ('body','summary'):
            continue
        if plan.get('layout')=='custom':
            required=[z.get('name','element-'+str(n+1))for n,z in enumerate(plan['elements'])
                      if z['kind']=='text' and z.get('role')=='claim']
        else:
            required=['claim-'+str(n+1) for n,v in enumerate(plan['points'])
                      if claim(v,n,plan['kind']=='summary')]
        if not required and not str(plan.get('no_claim_reason') or '').strip():
            add('claim',[i],'标记主要结论 role=claim。纯说明页用 no_claim_reason 交代用途')
        for name in required:
            rows=slide['paragraphs'].get(name,[])
            if not rows:add('arrow',[i],name+' 未发现对应的结论文字')
            for row in rows:
                faults=reader.flaws(row)
                if faults:
                    add('arrow',[i],'%s 第%d段 · %s · %s' % (name,row['index'],'、'.join(faults),row['text'][:45]))
        ids=plan.get('figures',[])
        seq=plan.get('sequence',{})
        if len(ids)>1 or seq or plan.get('layout')=='stage':
            if not seq.get('decision'):
                add('choice',[i],'相关图组需 sequence 和 decision，说明目标、逐图读法及另一讲法的代价')
        if len(ids)>1 and (not seq or seq.get('mode')=='parallel') and PREDICTION.search(plan['notes']):
            add('order',[i],'讲稿要求下一屏揭晓，但本屏同时出图。检查是否应先保留 A，再加入 B')
    return issues

def change_log(old,new,path=''):
    """One reversible record per changed JSON field. New fields have no old value."""
    if isinstance(old,dict) and isinstance(new,dict):
        for key in sorted(old.keys()|new.keys()):
            ptr=path+'/'+key.replace('~','~0').replace('/','~1')
            if key not in old:yield dict(op='add',path=ptr,value=new[key])
            elif key not in new:yield dict(op='remove',path=ptr,before=old[key])
            else:yield from change_log(old[key],new[key],ptr)
    elif isinstance(old,list) and isinstance(new,list) and len(old)==len(new):
        for i,(x,y) in enumerate(zip(old,new)):yield from change_log(x,y,path+'/'+str(i))
    elif old!=new or type(old)!=type(new):
        yield dict(op='replace',path=path,before=old,value=new)

def repair(raw):
    """Return a new spec only. Use the writer's grounded alternatives, never truncate."""
    obj=copy.deepcopy(raw)
    if not obj.get('hero'):
        candidates=[key for key,fig in obj.get('figures',{}).items()
                    if fig.get('representative') is True and fig.get('source')
                    and key!=obj.get('background') and not fig.get('decorative')]
        if len(candidates)==1:
            obj['hero']=candidates[0]
    def heading(item):
        old=item.get('title','')
        alt=item.get('short_title')
        if alt and title_issue(old) and not title_issue(alt):
            item['title']=alt
    def page(item,summary=False):
        heading(item)
        for n,x in enumerate(item.get('points',[])):
            if not claim(x,n,summary):
                continue
            row={'text':x} if isinstance(x,str) else x
            bold=row.get('bold',summary or row.get('role')=='claim' or n==0)
            if bold is not True or row.get('arrow',bold and obj.get('arrows',True)) is not True:
                row.update(arrow=True,bold=True)
                item['points'][n]=row
        for z in item.get('elements',[]):
            if z.get('kind')=='text' and z.get('role')=='claim':
                if z.get('bold') is not True:z['bold']=True
                if z.get('arrow') is not True:z['arrow']=True
                if z.get('color','000000')!='000000':z['color']='000000'
    heading(obj)
    page(obj['summary'],True)
    for sec in obj['sections']:
        heading(sec)
        for item in sec['pages']:
            if item.get('layout')=='sequence':
                heading(item)
                for step in item['steps']:
                    page(step)
            else:
                page(item)
    actions=list(change_log(raw,obj))
    for row in actions:
        key=row['path'].split('/')[-1]
        row['reason']={'hero':'采用已确认代表图','title':'采用已提供短标题',
                       'bold':'恢复加粗','arrow':'恢复原生箭头','color':'恢复纯黑'}.get(key,'恢复结论样式')
    return obj,actions

def regression(folder,audit):
    """A faulty plan must remain a draft even when OPC and the plan match."""
    spec=native.read_spec(folder/'decisions.json')
    selected=spec.pop('hero')
    spec['figures'][selected]['representative']=True
    spec['arrows']=False
    seq=spec['sections'][0]['pages'][1]
    first=seq['steps'][0]
    bad=dict(first,figures=seq['figures'],layout='pair',
             short_title=first['title'])
    bad['title']='两路的输出有何差异'
    bad['notes']+='先预测偏差，下一屏再揭晓。'
    spec['sections'][0]['pages']=[bad]
    def problems_in(plan):
        book=native.Book(plan,folder)
        return {e['code'] for e in audit.verify(book,book.generate())['defects']}
    before=problems_in(spec)
    native.guard({'choice','order','subject','title','arrow'}<=before,'漏项未拦截')
    fixed,_=repair(spec)
    native.guard(problems_in(fixed)=={'choice','order'},'自动修复错误或越过切页审核')
    native.guard(spec['arrows'] is False and 'hero' not in spec,'修订不能改原稿')
    fixed['sections'][0]['pages']=[seq]
    corrected,_=repair(fixed)
    native.guard(not problems_in(corrected),'恢复逐屏读法后仍有缺陷')
    native.guard(title_issue('为什么两路输出不同？') and title_issue('过长标题'*10)
                 and not title_issue('两路输出的差异'),'标题筛查异常')
    return sorted(before)
