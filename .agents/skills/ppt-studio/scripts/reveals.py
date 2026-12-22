"""Compile teaching decisions into real, editable slides. No animation dependencies."""
from native import guard, need
import cut_review

# Indices into the supplied evidence list, in visible left-to-right, top-to-bottom order.
# Each occurrence is one physical page, with its own claims, narrative and time.
PATTERNS = {
    'add':         [('stage', (0,)), ('pair', (0, 1))],
    'keep-left':   [('pair', (0, 1)), ('pair', (0, 2))],
    'keep-right':  [('pair', (0, 1)), ('pair', (2, 1))],
    'handoff':     [('stage', (0,)), ('pair', (0, 1)), ('pair', (2, 1))],
    'bridge':      [('pair', (0, 1)), ('pair', (2, 1)), ('pair', (2, 3))],
    'context':     [('pair', (0, 1)), ('stack', (0, 2, 3))],
    'parallel':    [('pair', (0, 1))],
    'split':       [('single', (0,)), ('single', (1,))],
}
GUIDE = {
    'add': '先建立基准，再保留左图合看。两屏即可。',
    'keep-left': '左侧是共同装置或概念，右侧依次更换结果。',
    'keep-right': '右侧全程观测不动，左侧从测量方式切到局部解释。',
    'handoff': '先展示 A，再用 A 读懂 B，保留 B 后把 A 换成新图 C 或可编辑公式。中间对应不可省略时使用。',
    'bridge': '装置与全程观测 → 局部证据与原观测 → 同一局部证据与模型。先保留右侧，再保留新左侧。只有跨图对应需要解释时才增加中间页。',
    'context': '概念保留在左侧，右侧由前人结果切为本研究的两项紧密关联的小图。上、下位置随讲述次序。',
    'parallel': '一个判断的简单趋势同时看，避免多翻一页。',
    'split': '读法不同、参照已失效或图太密时，独立放大各自讲。',
}
TEMPLATES = {'defense':9, 'agenda':15, 'sample':19, 'fields':15, 'decisions':11, 'inference':8, 'milestones':7, 'boundary':16, 'portfolio':6}

def frames(section):
    for item in section['pages']:
        if item.get('layout') != 'sequence':
            yield item
            continue
        intent=item.get('decision') or {}
        guard(isinstance(intent,dict),'decision 应写明读图目的')
        mode = item.get('mode') or cut_review.DEFAULTS.get(intent.get('strategy'))
        guard(mode in PATTERNS, '未知切页方式，请按读图任务选取 '+', '.join(GUIDE))
        expected = PATTERNS[mode]
        ids = item.get('figures')
        steps = item.get('steps')
        why = need(item.get('why',''), '说明这组图切换或并排的理由')
        count = max(max(order) for _,order in expected)+1
        choice = cut_review.decision(item,mode,count)
        eq = item.get('left_formula')
        if eq is not None:
            guard(mode=='handoff' and isinstance(eq,dict),'左侧公式只用于接续第三屏')
            for field in ('text','caption','source'):
                need(eq.get(field,''),'左侧公式 '+field)
            count=2
            expected=expected[:2]+[('formula-left',(1,))]
        guard(isinstance(ids, list) and len(ids)==count and all(isinstance(k,str) for k in ids)
              and len(set(ids))==count, mode+' 需要 '+str(count)+' 个独立图键')
        guard(isinstance(steps,list) and len(steps)==len(expected),
              mode+' 需要 '+str(len(expected))+' 屏，各屏单写讲稿和当时成立的结论')
        previous = []
        for i,((layout,indexes),step) in enumerate(zip(expected,steps)):
            guard(isinstance(step,dict) and not set(step).intersection({'figures','layout','hold','elements','sequence'}),
                  '切页顺序由 mode 和 figures 决定，不能单屏覆盖')
            visible = [ids[j] for j in indexes]
            kept = [k for k in previous if k in visible]
            title = step.get('title',item.get('title'))
            if mode in ('add','handoff') and i==1:
                guard(title==steps[0].get('title',item.get('title')), '先左后合时标题保持原位')
            if i:
                guard(step.get('notes')!=steps[i-1].get('notes'), '逐屏写新讲稿，交代新证据与上一屏的关系')
            guard('left_formula' not in step, '把 left_formula 放到证据组，避免公式提前出现')
            yield dict(step,title=title,layout=layout,figures=visible,hold=kept,
                       sequence=dict(mode=mode,step=i+1,why=why,decision=choice),
                       **({'left_formula':eq} if layout=='formula-left' else {}))
            previous = visible

def verify(book,report):
    pages=report['pages']
    issues=report['issues']
    ledger=[]
    for i,(slide,p) in enumerate(zip(pages,book.pages)):
        if p['kind']!='body':
            continue
        keys=p.get('figures',[])
        meta=p.get('sequence',{})
        current=slide['pictures']
        previous=pages[i-1] if i and book.pages[i-1]['kind']=='body' else {}
        old=previous.get('pictures',{})
        visible={k[7:]:v for k,v in current.items() if k.startswith('figure:')}
        before={k[7:]:v for k,v in old.items() if k.startswith('figure:')}
        held=[k for k,v in visible.items() if before.get(k)==v]
        new=[k for k in visible if k not in held]
        dropped=[k for k in before if k not in held]
        label='第'+str(i+1)+'页 '
        if meta:
            formula=p.get('left_formula')
            if formula:
                if (slide['text'].get('equation-left')!=formula['text'].replace('\n','')
                        or slide['text'].get('formula-title')!=formula['caption']
                        or formula['source'].replace('\n','') not in slide['notes']):
                    issues.append(label+'左侧公式、图题或来源不符')
                cap=slide['positions'].get('formula-title')
                ref=slide['positions'].get('caption:'+keys[0])
                if not cap or not ref or cap[1]!=ref[1] or cap[0]+cap[2]>ref[0]:
                    issues.append(label+'左侧公式与保留图的图题未对齐')
                new.append('formula:left')
            elif 'equation-left' in slide['text']:
                issues.append(label+'左侧公式提前出现')
            # Check exported pixels/viewport and bounds, not just the planned IDs.
            if len(visible)!=len(keys) or list(visible)!=keys or len(current)!=len(keys):
                issues.append(label+'出现未计划的图或图数不符')
            fp=lambda v:(v['sha256'],tuple(v['crop'].items()))
            if len({fp(v) for v in visible.values()})!=len(visible):
                issues.append(label+'同一裁区不能充当两项证据')
            if meta['step']>1 and (set(held)!=set(p['hold']) or not new):
                issues.append(label+'原位保留的参照或新增证据不符')
            if meta['step']>1 and any(fp(visible[k])==fp(before[j]) for k in new if k in visible for j in dropped):
                issues.append(label+'仅更改图名，实际显示的证据没有更换')
            if meta['step']>1 and before:
                for k in held:
                    for prefix in ('mask:'+k+':','caption:'+k):
                        def marks(row):
                            return {name:(pos,row['text'].get(name)) for name,pos in row['positions'].items()
                                    if name==prefix or (prefix.startswith('mask:') and name.startswith(prefix))}
                        if marks(slide)!=marks(previous):
                            issues.append(label+'保留图题或遮罩移位 '+k)
            if set(k[8:] for k in slide['text'] if k.startswith('caption:'))!=set(keys):
                issues.append(label+'存在提前出现或缺失的图题')
            if slide['timing'] or slide.get('hidden'):
                issues.append(label+'证据切页要求每屏可独立放映')
            expected_claims=[(v if isinstance(v,str) else v['text']).strip().replace('\n','') for v in p['points']]
            if [v for k,v in slide['text'].items() if k.startswith('claim-')]!=expected_claims:
                issues.append(label+'实际结论与本屏计划不符')
            if len(keys)>1:
                a,b=(visible.get(k,{}).get('box') for k in keys[:2])
                if not a or not b or a[0]+a[2]>b[0]:
                    issues.append(label+'左右参照次序不符')
                if len(keys)==3:
                    c=visible.get(keys[2],{}).get('box')
                    if not b or not c or b[1]+b[3]>c[1]:
                        issues.append(label+'上下两项证据顺序不符')
        ledger.append(dict(page=i+1,mode=meta.get('mode',p['layout']),step=meta.get('step',1),
                           strategy=cut_review.STRATEGY.get(meta.get('mode')),
                           retain=held,enter=new,exit=dropped,why=meta.get('why','')))
    return ledger
