"""Bind a reader's full-deck rubric and the adjacent-page review to the same export."""
import hashlib
from native import guard, need
import cut_review
import preferences
import review_evidence as evidence

CRITERIA = {
    **preferences.REVIEW,
    'cover': '首屏能否认出主题和看点，图源可用且不抢题，署名无误',
    'story': '预先确定的听众任务是否完成，各节有承接，突破、局限、挑战分得清',
    'evidence': '按原始出处逐项复核主张、读数、单位、边界和论证，避免把设想当结果',
    'navigation': '篇幅、目录、各章定位与实际正文是否符合本次要求，总结与致谢分开',
    'projection': '实际投影的裁切、图号、标尺、对齐、可读性及隐私',
    'notes': '每页讲稿只指向当前可见证据，资料可追溯，无提前泄题',
}
DIM = ('style', 'relevance', 'layout', 'charts')


def form(cuts, actual, brief, previous=None):
    need(brief, '提供本次需求和先于排版形成的科学计划')
    digest = hashlib.sha256(brief.encode('utf8')).hexdigest()
    packet=dict(format='ppt-review/3', brief=brief, brief_sha256=digest, cuts=cuts,
                defects=actual['defects'],
                checks={key:dict(question=question, verdict='', pages=[], finding='', repair='')
                        for key,question in CRITERIA.items()},
                pages=[dict(page=p['page'], title=p['title'], image='slide-%s.png'%p['page'],
                            observation='', scores=dict.fromkeys(DIM), repair='',change_evidence='',
                            fingerprint=evidence.fingerprint(p,cuts['render_sha256']['slide-%s.png'%p['page']]),
                            conclusions=[dict(x,role='',reason='') for x in p['candidates']]
                                        if actual.get('external') else [])
                       for p in actual['pages']])
    return evidence.mark(packet,previous)


def decide(book, expected, result, target, weights, weighted, previous=None):
    guard(target is None or (type(target) in (float,int) and 0 < target <= 100), '目标分按百分制填写，须在 0 至 100 之间且大于零')
    guard(isinstance(result,dict) and all(result.get(k)==expected[k] for k in
          ('format','brief','brief_sha256')), '本次任务或讲述计划已变，请重新生成评审单')
    cuts = cut_review.assess(book, expected['cuts'], result['cuts'])
    blocks = [dict(item='cuts', pages=g['pages'], verdict=g['verdict'], finding=g['reason'],
                   repair=g['repair']) for g in cuts['groups'] if g['verdict']!='pass']
    checks = result.get('checks')
    for issue in expected['defects']:
        blocks.append(dict(item=issue['code'],pages=issue['pages'],verdict='revise',
                           finding=issue['action'],repair=issue['action']))
    rows = result.get('pages')
    n = len(expected['pages'])
    guard(isinstance(rows,list) and len(rows)==n and n>0, '须逐页给出四维评价，包含封面、导航及尾页')
    evidence.validate(expected,result,previous)
    guard(isinstance(checks,dict) and set(checks)==set(CRITERIA), '整稿检查项目缺失或改变')
    for name, question in CRITERIA.items():
        item = checks[name]
        guard(isinstance(item,dict) and item.get('question')==question, name+' 核查条件改变')
        pages = item.get('pages')
        guard(isinstance(pages,list) and pages and all(type(p) is int and 1<=p<=n for p in pages),
              name+' 要有可定位的依据页码')
        if name=='cover':
            guard(1 in pages, '封面必须核对第 1 页')
        if name=='navigation':
            missing=[i for i,p in enumerate(book.pages,1) if p['kind']=='agenda' and i not in pages]
            guard(not missing,'目录复核未逐页覆盖全目录与各章定位页 '+str(missing))
        if name=='subject':
            guard({1,n}<=set(pages),'代表图要核对首尾两页')
        if name in ('titles','arrows'):
            required={i for i,p in enumerate(book.pages,1) if p['kind'] in ('body','summary')}
            guard(required<=set(pages),name+' 需覆盖每张正文与总结页，包括没有主要结论的页')
        verdict = item.get('verdict')
        guard(verdict in ('pass','revise','pending'), name+' 需判为 pass、revise 或 pending')
        finding = need(item.get('finding',''), name+' 需写明可见依据或未核原因')
        if verdict!='pass':
            blocks.append(dict(item=name,pages=pages,verdict=verdict,finding=finding,
                               repair=need(item.get('repair',''),name+' 需要具体修复动作')))

    actions = []
    sums = dict.fromkeys(DIM,0)
    for row, ref in zip(rows, expected['pages']):
        guard(isinstance(row,dict) and type(row.get('page')) is int and
              all(row.get(k)==ref[k] for k in ('page','title','image')), '页码、标题或实页引用有缺失或错位')
        label='第 %d 页'%row['page']
        items=row.get('conclusions')
        guard(isinstance(items,list) and len(items)==len(ref['conclusions']),label+' 未逐条核对候选结论')
        for item,source in zip(items,ref['conclusions']):
            guard(isinstance(item,dict) and all(item.get(k)==v for k,v in source.items()
                  if k not in ('role','reason')),label+' 结论位置、内容或样式被改写')
            role=item.get('role')
            at=label+' '+source['shape']+' 第%d段'%source['paragraph']
            guard(role in ('claim','detail','pending'),at+' 需标为结论、说明或待核')
            if role!='claim':need(item.get('reason',''),at+' 请说明依据')
            if role=='pending' or (role=='claim' and source['problems']):
                blocks.append(dict(item='arrow',pages=[row['page']],
                    verdict='pending' if role=='pending' else 'revise',
                    finding=at+' · '+('、'.join(source['problems']) if role=='claim' else item['reason']),
                    repair='核对该段，主要结论使用黑色粗体和原生箭头'))
        need(row.get('observation',''),label+' 需要画面依据和失分影响')
        scores = row.get('scores')
        guard(isinstance(scores,dict) and set(scores)==set(DIM),label+' 缺少四维分')
        weighted(scores,weights)
        for key in DIM:
            sums[key]+=scores[key]
        if row.get('repair','').strip():
            actions.append(dict(page=row['page'],repair=row['repair'],finding=row['observation'],
                                loss=round(100-weighted(scores,weights)['total'],4)))
    report = weighted({k:total/n for k,total in sums.items()},weights)
    # Compare at full precision, without using the rounded display score.
    from decimal import Decimal
    exact=sum(Decimal(str(row['scores'][k]))*Decimal(str(weights[k]))
              for k in DIM for row in rows) / (10*n)
    hit = target is None or exact >= Decimal(str(target))
    if not hit and not blocks:
        guard(actions, '分数未达标，至少定位一项可操作的逐页返修及其依据')
    pending = any(b['verdict']=='pending' for b in blocks)
    verdict = 'pending' if pending else 'revise' if blocks or not hit else 'pass'
    return dict(review=verdict, target=target, score_met=hit if target is not None else None, rubric=report,
                bundle=cuts['bundle'], brief_sha256=expected['brief_sha256'], checked_pages=n,
                receipt=evidence.receipt(result),
                changed_pages=[r['page'] for r in expected['pages'] if r['revision'] in ('added','changed')],
                checks=checks, cut_review=cuts['review'], blockers=blocks,
                improvements=sorted(actions,key=lambda x:-x['loss']),
                next_action={'pending':'先补缺失资料或实际检查。未核完不得宣称达标。',
                             'revise':'先改阻碍交付的问题，再按影响修订具体页，另存并重新渲染、复评。',
                             'pass':'此版符合已填实页评审和本次验收条件。说明核查范围，等待用户验收。'}[verdict],
                scope='按已填评审单计算，不能证明模型真的看懂科学内容，也不代表用户打分。')
