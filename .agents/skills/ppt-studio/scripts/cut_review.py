"""Bind a separate, evidence-based Codex review to the rendered slides.

This module validates decisions and review coverage. Only a reader of the actual
figures, talk brief and speaker notes can make the scientific judgment.
"""
import hashlib
import json
from native import guard, need

STRATEGIES = {
    'together': '一个容易读出的共同判断，两图同时看。检查同屏时刻度和重点是否清楚。',
    'focus': '两个重要的相关读图任务。先建立一个参照，再把注意力引到第二项。',
    'chain': '需要保留变量、区间或模型的物理对应。逐步换掉失效的参照，保留仍有用的一侧。',
    'separate': '独立的问题、不同的读法，或者细节太多。分开读，给每幅图足够的空间。'
}
DEFAULTS = dict(together='parallel', focus='add', chain='handoff', separate='split')
STRATEGY = {mode:k for k,mode in DEFAULTS.items()}
STRATEGY.update({key:'chain' for key in ('bridge','context','keep-left','keep-right')})

def decision(item, mode, count):
    """Older V49 sequences remain renderable. Do not invent their author's intent."""
    d=item.get('decision')
    if d is None:
        return {}
    guard(isinstance(d,dict) and d.get('strategy') in STRATEGIES, '请选择四种讲述策略之一')
    guard(STRATEGY.get(mode)==d['strategy'], '讲述策略与出场方式不符，需重看读图任务')
    need(d.get('goal',''),'听众要理解的科学判断')
    need(d.get('alternative',''),'另一种安排可能损失什么')
    reading=d.get('read')
    guard(isinstance(reading,list) and len(reading)==count and
          all(isinstance(x,str) and x.strip() for x in reading),'每幅图或公式都要写清读图任务')
    return d

def digest(data):
    return hashlib.sha256(data).hexdigest()

def images(folder, total):
    result={}
    for i in range(1,total+1):
        name='slide-'+str(i)+'.png'
        p=folder/name
        guard(p.is_file() and not p.is_symlink(), '缺少实际渲染 '+name)
        raw=p.read_bytes()
        guard(raw.startswith(b'\x89PNG\r\n\x1a\n'), '渲染文件无效 '+name)
        result[name]=digest(raw)
    return result

def bind(folder, payload, total, pdf=None):
    """Called by the renderer right after a successful export."""
    rows=images(folder,total)
    receipt=dict(deck=digest(payload),images=rows)
    if pdf is not None and pdf.is_file():
        import pdf_proof
        receipt['pdf']=pdf_proof.make_proof(folder,pdf,total)
    (folder/'render.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    return receipt.get('pdf')

def verified_render(folder, deck_data, total):
    fp=folder/'render.json'
    guard(fp.is_file(),'未绑定实际画面，先用 render 导出本稿。切页语义仍待核。')
    receipt=json.loads(fp.read_bytes())
    guard(isinstance(receipt,dict) and receipt.get('deck')==digest(deck_data)
          and receipt.get('images')==images(folder,total),'成稿或渲染已变，请重新 render 再复核')
    return receipt

def units(book):
    # Include undecorated, adjacent body pages from older plans. Navigation
    # never fulfils an evidence step. Each ungrouped page is reviewed in context.
    result=[]
    for n,p in enumerate(book.pages,1):
        if p['kind']!='body':
            continue
        if getattr(book,'external',False):
            result.append(dict(pages=[n],strategy=None,goal=book.s['talk_goal'],
                               author_reason='',alternative=''))
            continue
        m=p.get('sequence',{})
        if m.get('step',1)>1:
            result[-1]['pages'].append(n)
            continue
        if not m and n>1 and book.pages[n-2].get('layout')=='stage':
            result[-1]['pages'].append(n)
            continue
        if not p.get('figures') and p.get('layout')!='custom':
            continue
        strategy=STRATEGY.get(m.get('mode')) if m else {'pair':'together','stage':'focus',
            'single':'separate','wide':'separate','stack':'chain'}.get(p.get('layout'))
        result.append(dict(pages=[n],strategy=strategy,goal=m.get('decision',{}).get('goal',''),
                           author_reason=m.get('why',''),alternative=m.get('decision',{}).get('alternative','')))
    return result

def packet(book, actual, plan_data, deck_data, folder):
    receipt=verified_render(folder,deck_data,actual['count'])
    # Optional companion files are checked separately at handoff. They must
    # not invalidate prior evidence about unchanged slides and speaker notes.
    identity={k:receipt[k] for k in ('deck','images')}
    bundle=digest(plan_data+b'\0'+json.dumps(identity,sort_keys=True).encode())
    prompts=[]
    for group in units(book):
        ids=group['pages']
        # Do not tell the judge the writer's strategy, comparison or reasoning.
        prompts.append(dict(pages=ids,goal=group['goal'],neighbors=[x for x in [ids[0]-1,ids[-1]+1]
                         if 1<=x<=actual['count'] and book.pages[x-1]['kind']=='body'],
            screens=[dict(page=i,image='slide-'+str(i)+'.png',notes=actual['pages'][i-1]['note_lines'],
                          seconds=book.pages[i-1]['seconds'],observation='') for i in ids],
            recommended='',counterfactual='',readable=None,order_ok=None,science_ok=None,
            verdict='',reason='',repair=''))
    guard(prompts or getattr(book,'external',False),'无可评的证据组。纯文本稿请另行审读，不能报告切页通过。')
    context=[dict(page=i,kind=p['kind'],image='slide-'+str(i)+'.png')
             for i,p in enumerate(book.pages,1) if p['kind'] in ('cover','agenda')]
    return dict(bundle=bundle,render_sha256=receipt['images'],topic=book.s['title'],audience=book.s.get('audience',''),
        context=context,context_observation='',
        brief=book.s.get('talk_goal',''),strategies=STRATEGIES,
        instruction='先看封面、目录及前置页，在 context_observation 说明是否提前揭示需要学生预测的结论。'
                    '逐屏对照 PNG、相邻页、原始资料和备注，核实模拟与实测。先独立选推荐讲法，再评价现稿。'
                    '前页泄题要在受影响组的 order_ok 记为 false，返修覆盖相关页面。'
                    '在 observation 写本屏可见的对象、读数或结构。counterfactual 写具体合页、分步或删页后果。'
                    '依次判断可读性、出场顺序、科学关系。无法核实用 null 和 pending。'
                    'verdict 取 pass、revise 或 pending。未通过写清受影响的页码与 repair 动作。',
        groups=prompts)

def assess(book, expected, submitted):
    guard(isinstance(submitted,dict) and submitted.get('bundle')==expected['bundle'],
          '评审与当前计划、成稿或渲染版本不符，重新生成评审单')
    guard(submitted.get('context')==expected['context'],'封面或章节入口记录已变化')
    guard(submitted.get('render_sha256')==expected['render_sha256'],'逐屏渲染记录已变化')
    context_note=need(submitted.get('context_observation',''),'说明前置页面是否抢先透露后面的答案，未核时注明原因')
    rows=submitted.get('groups')
    guard(isinstance(rows,list) and len(rows)==len(expected['groups']), '评审没有覆盖全部证据组')
    outcome='pass' if rows else 'not_applicable'
    reviews=[]
    for group,prompt,answer in zip(units(book),expected['groups'],rows):
        ids=group['pages']
        label='第'+'、'.join(map(str,ids))+'页'
        guard(isinstance(answer,dict) and answer.get('pages')==ids, label+' 评审组缺失或顺序错误')
        screens=answer.get('screens')
        guard(isinstance(screens,list) and len(screens)==len(ids),label+' 未逐屏复核')
        for scene,ref in zip(screens,prompt['screens']):
            guard(isinstance(scene,dict) and all(scene.get(k)==ref[k] for k in ('page','image','notes','seconds')),
                  label+' 画面或备注被替换')
        guard(all(answer.get(k)==prompt[k] for k in ('goal','neighbors')) and
              all(submitted.get(k)==expected[k] for k in ('topic','audience','brief')),label+' 任务目的有变动')
        verdict=answer.get('verdict')
        guard(verdict in ('pass','revise','pending'), label+' 缺少独立裁判结论')
        choice=answer.get('recommended')
        if verdict!='pending':
            guard(choice in STRATEGIES,label+' 需要独立选择推荐讲法')
            for scene in screens:
                need(scene.get('observation',''),label+' 逐屏可见证据')
            need(answer.get('counterfactual',''),label+' 改成另一种讲法会怎样')
        why=need(answer.get('reason',''),label+' 具体裁判依据')
        flags=[answer.get(k) for k in ('readable','order_ok','science_ok')]
        guard(all(v is None or type(v) is bool for v in flags),label+' 检查项应为 true、false 或 null')
        if verdict=='pass':
            guard(all(v is True for v in flags),label+' 可读性、顺序或科学依据未通过，须返修或待核')
            guard(not group['strategy'] or choice==group['strategy'],label+' 推荐讲法与当前选择冲突，须返修或待核')
        else:
            need(answer.get('repair',''),label+' 写明应改哪一屏、保留和撤下什么或缺少什么证据')
            if outcome!='revise':outcome=verdict
        reviews.append(dict(**group,recommended=choice,verdict=verdict,reason=why,
                       counterfactual=answer.get('counterfactual'),repair=answer.get('repair')))
    return dict(review=outcome,bundle=expected['bundle'],context_observation=context_note,groups=reviews,
                next_action={'revise':'只修问题组，重渲染并复核两端','pending':'补齐图证后再判',
                             'pass':'切页评审已记录。仍需另查全稿证据及四维要求。'}[outcome])
