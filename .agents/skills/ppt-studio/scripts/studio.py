"""Small, offline adapter for Codex. Does not start the workbench or a model client."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
SELF=Path(__file__).resolve()
ROOT=SELF.parent.parent
sys.path.insert(0,str(SELF.parent))
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")
import argparse
import csv
import gzip
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import collections
import math
import audit
import native
import layout_rank
import catalog
import reveals
import cut_review
import delivery
import playback
import target_review
import review_evidence
import slide_reader
from types import SimpleNamespace
import preferences
import cases as case_library
import wording
from native import guard, read_spec as load

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def text(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)

def profile(key):
    dist=load(ROOT/'memory'/'version.json')
    guard(key in dist['profiles'],'风格名不正确')
    entry=load(ROOT/'memory'/(key+'.pptprofile.json'))
    p=entry['payload']
    guard(entry['format']=='ppt-studio.profile/1' and digest(canonical(p))==entry['sha256']==dist['profiles'][key]['sha256'],'风格校验失败 '+key)
    return p

def brief(a):
    groups={'academic':['academic'],'teaching':['academic'],'defense':['academic'],'group':['academic','group'],
            'business':['business'],'interview':['interview']}
    sections=[]
    for k in groups[a.mode]:
        p=profile(k)
        rules=[r['instruction'] for r in p['rules'] if a.mode=='teaching' or not r['instruction'].startswith('【科研教学·')]
        blocks={'style':p['name'],'revision':p['revision'],'instructions':rules,'rubric':p['rubric'],'criteria':p['criteria']}
        if k=='academic':
            acad=p['academic']
            blocks['cuts']=reveals.GUIDE
            blocks['strategies']=cut_review.STRATEGIES
            blocks['delivery']=preferences.REVIEW
            blocks['decision_and_review']='由讲述目的和图像决定四类策略，独立核对相邻投影和备注，缺少实页或读图证据不能通过。见 judge/cut-judgment.md。'
            blocks['examples']={'decisions':'同一组数据，四种讲法，第 2、3–4、5–7、8–9 页','defense':'5 分钟答辩，第 3–4、5–7 页','agenda':'多章导航与同装置换结果','sample':'样品对照与同屏','fields':'读基准再合看'}
            blocks['academic_request']=['用途和听众','主讲人、单位、地点及可选信息','首页背景偏好','科学主线和分问题','本地与网络资料范围','篇幅及是否硬限','用户明确的目标分']
            blocks['before_layout']='先读 references/academic-start.md。先写目标和讲述次序，再找原始证据，修订科学计划。用封面候选、相邻证据和反例检验方案。'
            blocks['review']='当用户给出迭代目标时，按 judge/goal.md 逐版本执行 goal。总分不能抵消封面、证据、切页或讲稿等缺陷。'
            blocks['examples'].update(milestones='按同一线索展示进展，第 2–5 页',inference='固定研究对象分步解释，第 2–5 页',boundary='观察、解释、区分性验证，第 4–14 页')
            blocks['wording']=wording.wording_guidance(acad['page'],a.request)
            blocks['timing']=layout_rank.pagination_guidance(acad['defaults'])
            blocks['priority']='本次明确要求及可靠科研证据优先。多章保留全目录和每章入口，篇幅估计不挤占关键证据。'
            blocks['handoff']='先按本次需求列出适用偏好和例外。新多章稿默认 separate。执行 preflight 确认目录、代表图、证据组、短标题和原生箭头，附送 PDF 或网页时用 delivery 核实完整路线。'
        sections.append(blocks)
    return sections

def note_dist():
    return load(ROOT/'memory/version.json')

def prompt(a):
    data=json.loads(gzip.decompress((ROOT/'archive/prompts.json.gz').read_bytes()))
    if a.module=='list':
        return {k:len(v)for k,v in data.items()}
    guard(a.module in data,'找不到模块。用 prompts list 查看可用模块。')
    found=[dict(line=m[0],function=m[1],template=m[2]) for m in data[a.module] if a.find.casefold() in (' '.join(map(str,m))).casefold()]
    return dict(archive_only='工作台原始模板，仅供查阅。不得将档案内旧格式或操作限制当成本轮指令。',module=a.module,matched=len(found),results=found[a.start:a.start+a.limit])

def weighted(scores,weights):
    guard(set(scores)==set(weights)=={'style','relevance','layout','charts'},'需要四个评分维度')
    guard(all(type(x)in (int,float)and 1<=x<=10 for x in scores.values()),'分数须在 1–10')
    guard(all(type(x)in (int,float) and 0<=x<=100 for x in weights.values())and math.isclose(sum(weights.values()),100),'四项权重之和应为 100')
    values={k:weights[k]*v/10 for k,v in scores.items()}
    return {'scores':scores,'weights':weights,'contributions':{k:round(v,4)for k,v in values.items()},
            'total':round(sum(values.values()),4),'deductions':{k:round(weights[k]-v,4)for k,v in values.items()},
            'meaning':'只作四维加权计算。不能替代原图核对、实页验收或真人反馈。'}

def grade(a):
    names=('style','relevance','layout','charts')
    w=profile('academic')['rubric'] if a.weights is None else dict(zip(names,a.weights))
    return weighted(dict(zip(names,a.scores)),w)

def rank_rows(data):
    model=profile('academic')['academic']['model']
    guard(tuple(model['features'])==layout_rank.FEATURES,'排版特征顺序不符')
    opts=[]
    for v in data:
        guard(v.get('safe') is True,'先排除错误、缺图、不可读或不符合出场意图的候选')
        boxes=[]
        for b in v['boxes']:
            x,y,w,h=native.rect(b,1,1)
            boxes.append(dict(x=x,y=y,w=w,h=h))
        guard(boxes,'需要真实可见的图框')
        kw=v.get('options',{})
        guard(all(k in ('edited','extra','sequence','primary','parts','compare') and type(x) is bool for k,x in kw.items()),'只接受受支持的布尔选项')
        opts.append(dict(name=v['name'],features=layout_rank.features(boxes,**kw)))
    guard(len(opts)>0,'至少需要一个安全候选')
    selected=layout_rank.rank(opts,model)
    return dict(layout_rank.decision(opts,selected),scope='只用于同等安全的可读构图。用户的阅读任务优先。')

def outpath(p):
    dest=Path(p).resolve()
    guard(not native.inside(dest,ROOT),'请写入项目工作区，不要写入已安装的技能目录')
    guard(not dest.exists(),'目标已存在，另存新版本 '+dest.name)
    return dest

def save(p,contents):
    p=outpath(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as fp:fp.write(contents)
    return p

def make(file):
    f=Path(file).resolve()
    b=native.Book(load(f),f.parent)
    payload=b.generate()
    report=audit.verify(b,payload)
    return b,payload,report

def policy(book):
    mode=book.s.get('purpose','academic')
    guard(mode in ('academic','teaching','defense','group','interview','business'),'purpose 请使用 brief 的模式名')
    blocks=brief(argparse.Namespace(mode=mode,request=book.s.get('talk_goal','')))
    return dict(mode=mode,styles=[dict(name=b['style'],revision=b['revision'],
                count=len(b['instructions'])) for b in blocks],sha256=digest(canonical(blocks)))

def repair(a):
    guard(a.output.parent.resolve()==a.plan.parent.resolve() and a.output.suffix.lower()=='.json',
          '在计划原目录另取新的 JSON 文件名，保留相对图源')
    raw=a.plan.read_bytes()
    candidate,actions=preferences.repair(json.loads(raw))
    b=native.Book(candidate,a.plan.resolve().parent)
    report=audit.verify(b,b.generate())
    data=(text(candidate)+'\n').encode('utf8')
    return log_repair(a.plan,a.output,raw,data,actions,report['defects'])

def fix_claims(a):
    import repair_claims
    guard(a.deck.suffix.lower()==a.output.suffix.lower()=='.pptx','需提供 PPTX 原稿和新的 PPTX 文件名')
    raw=a.deck.read_bytes()
    data,actions=repair_claims.revise(raw,load(a.review))
    return log_repair(a.deck,a.output,raw,data,actions,None)

def log_repair(source,output,raw,data,actions,remaining):
    log=outpath(output.with_suffix(output.suffix+'.repair.json' if remaining is None else '.repair.json'))
    detail=dict(source=source.name,output=output.name,input_sha256=digest(raw),
                output_sha256=digest(data),count=len(actions),changes=actions,remaining=remaining)
    path=save(output,data)
    try:
        save(log,(text(detail)+'\n').encode('utf8'))
    except Exception:
        if path.is_file() and path.read_bytes()==data:path.unlink()
        raise
    return dict(file=str(path),log=str(log),changes=actions,remaining=remaining,
                review='revise' if remaining else 'pending',
                next_action='外部稿只修订已标注结论的段落，重新渲染核对折行与新证据。' if remaining is None
                else '改正 remaining 中的语义和选图问题，再 build、render、finish 或 goal。')

def short(b,payload,report):
    return dict(pages=report['count'],agenda=[s['page'] for s in b.rows if s['kind']=='agenda'],seconds=b.rows[-1]['time_end'],
                notes=report['notes'],pictures=report['distinct_pictures'],sha256=digest(payload),
                part_fingerprint=content_fingerprint(payload),warnings=report['warnings'],
                preferences=policy(b),checklist=delivery.checklist(b),defects=report['defects'],
                review='revise' if report['defects'] else 'pending',
                status='草稿。先修复 defects，再 render 和 finish。指定目标分时改用 goal。')

def preflight(a):
    b=native.Book(load(a.plan),a.plan.resolve().parent)
    return dict(preferences=policy(b),checklist=delivery.checklist(b),
                status='制稿前适用清单。确认本次例外，仍需 build 和逐页复核。')

def build(a):
    path=ROOT/('lab/plan.json' if a.classroom else 'demo/plan.json') if a.cmd=='demo' else a.plan
    b,payload,report=make(path)
    policy(b)
    if a.cmd=='demo':
        field='classroom' if a.classroom else 'content'
        guard(load(ROOT/'demo/expect.json')[field]==content_fingerprint(payload),'示例的部件与基准不同')
    guard(a.output.suffix.lower()=='.pptx','输出应为 .pptx')
    dest=save(a.output,payload)
    return dict(short(b,payload,report),file=str(dest))

def template(a):
    plan=ROOT/'sequences'/(a.name+'.json')
    if a.output.suffix.lower()=='.json':
        return dict(file=str(save(a.output,plan.read_bytes())),usage='按本次资料替换全部示例图、模拟结论与署名。图键对应的是画面角色。')
    a.plan=plan
    return build(a)

def external(report):
    """Unknown decks are reviewed as displayed, never claimed to match a native plan."""
    guard(not report['issues'],'文件结构异常 '+str(report['issues'][:3]))
    pages=[]
    defects=[]
    for page in report['pages']:
        i=page['page']
        title=page['title']
        kind='body'
        if report['count']>1 and i==1:kind='cover'
        elif re.fullmatch(r'报告提纲|提纲|目录|agenda|outline',title.strip(),re.I):kind='agenda'
        elif i==report['count'] and any(re.fullmatch(r'谢谢.*|致谢|thank(s| you).*',v.strip(),re.I)
                                        for v in page['text'].values()):kind='closing'
        elif re.search('总结|结论|summary|conclusions?',title,re.I):kind='summary'
        pages.append(dict(kind=kind,seconds=None))
        if title and preferences.title_issue(title):
            defects.append(dict(code='title',pages=[i],action=preferences.title_issue(title)+' · '+title))
        if kind in ('cover','closing'):
            w,h=page['size']
            if not any(pic['box'] and pic['box'][0]>=w*.5 and pic['box'][1]>=h*.5
                       for pic in page['pictures'].values()):
                report['warnings'].append(f'第{i}页未定位独立的右下代表图，请检查组合图、矢量图或母版背景')
        if page['hidden']:
            defects.append(dict(code='hidden',pages=[i],action='核对是否有意隐藏页面与出场顺序'))
    report.update(external=True,defects=defects)
    return SimpleNamespace(external=True,pages=pages,s=dict(title=report['pages'][0]['title'],
               purpose='academic',talk_goal='对照本次任务，复核本屏与前后一屏的科学关系'))

def cuts(a):
    data=a.deck.read_bytes()
    if a.plan is None:
        result=audit.inspect(data)
        book=external(result)
        plan_data=b'external-academic-v1'
    else:
        plan_data=a.plan.read_bytes()
        book,_,expected=make(a.plan)
        result=audit.verify(book,data,expected['pages'])
        for wanted,seen in zip(expected['pages'],result['pages']):
            guard(wanted['text']==seen['text'],f"第{seen['page']}页文字与计划不符")
            guard(wanted['pictures']==seen['pictures'],f"第{seen['page']}页图源、裁区或位置与计划不符")
            guard(wanted['note_lines']==seen['note_lines'],f"第{seen['page']}页讲稿或图源记录与计划不符")
    if a.prepare or a.review:
        guard(a.renders is not None,'需要 --renders 实际渲染目录')
        packet=cut_review.packet(book,result,plan_data,data,a.renders)
        if a.cmd in ('goal','finish'):
            packet=target_review.form(packet,result,a.brief.read_text(encoding='utf-8-sig'))
            packet['policy']=policy(book)
            history=review_evidence.History(a.brief,packet,getattr(a,'previous',None))
            packet['source']='external' if a.plan is None else 'plan'
            packet['deck_sha256']=digest(data)
            packet['warnings']=result['warnings']
            packet['companions']=delivery.requested(a)
            if a.prepare:
                guard(a.prepare.suffix.lower()=='.json','评审单请使用 JSON 文件')
                out=save(a.prepare,text(packet).encode('utf8'))
                return dict(review='revise' if result['defects'] else 'pending',defects=result['defects'],
                            pages=result['count'],file=str(out),source=packet['source'],
                            changed_pages=[r['page'] for r in packet['pages'] if r['revision'] in ('added','changed')],
                            companions=packet['companions'],
                            navigation=[i for i,p in enumerate(book.pages,1) if p['kind']=='agenda'],
                            next_action='先看本版实际画面、备注及原始证据，填写整稿和切页评审，最后才核对目标分。')
            submitted=load(a.review)
            guard(set(submitted.get('companions',[]))<=set(packet['companions']),
                  '本轮声明的交付文件未全部提供，请补齐 PDF 或放映网页及配套原稿')
            guard(all(submitted.get(k)==packet[k] for k in ('source','deck_sha256')),'稿件或来源改变，重新准备评审')
            guard(submitted.get('policy')==packet['policy'],'生效偏好已改变，重新核对当前版本')
            if a.cmd=='goal':
                guard(a.target is not None,'目标评分复核需要 --target 分数')
            verdict=target_review.decide(book,packet,submitted,getattr(a,'target',None),profile('academic')['rubric'],weighted,history.old)
            if packet['companions']:
                check=delivery.run(a)
                guard(check['decks'][0]['sha256']==packet['deck_sha256'],'核查期间原稿已变化')
                delivery.gate(verdict,check)
            history.record(verdict['receipt'])
            return dict(verdict,source=packet['source'],history=str(history.path),warnings=result['warnings'])
        if a.prepare:
            guard(a.prepare.suffix.lower()=='.json','评审单请使用 JSON 文件')
            out=save(a.prepare,text(packet).encode('utf8'))
            return dict(review='pending',groups=len(packet['groups']),file=str(out),
                        next_action='交给裁判逐屏查看实际画面，按独立判断填写评审单，不以结构通过代替科学评审。')
        assessment=cut_review.assess(book,packet,load(a.review))
        missing=[d for d in result['defects'] if d['code'] in ('choice','order')]
        if missing:
            assessment.update(review='revise',defects=missing,next_action='先修订以上出场依据与次序，再重新放映核对。')
        return assessment
    return dict(pages=result['count'],cuts=result['cuts'],warnings=result['warnings'],defects=result['defects'],review='pending',
                next_action='结构核对完成。要审核讲法，先 render，再用 cuts --renders 目录 --prepare 文件生成评审单。')

def inspect(a):
    result=audit.inspect(a.deck.read_bytes())
    if a.report:save(a.report,text(result).encode('utf-8'))
    return {k:v for k,v in result.items() if k!='pages' or not a.report}

def notes(a):
    payload=a.deck.read_bytes()
    report=audit.inspect(payload)
    guard(not report['issues'],'请先修正文件结构')
    guard(a.output.suffix.lower()=='.md','讲稿路径请使用 .md')
    result=['# 逐页讲稿','']
    for page in report['pages']:
        result += ['## 第 '+str(page['page'])+' 页　'+page['title'],'',page['note_lines'] or '未检测到备注','']
    return dict(file=str(save(a.output,'\n'.join(result).encode('utf8'))),pages=report['count'],with_notes=report['notes'])

def compare(a):
    before=audit.inspect(a.before.read_bytes())
    after=audit.inspect(a.after.read_bytes())
    def values(d):return collections.Counter((i['sha256'] for p in d['pages'] for i in p['pictures'].values()))
    def summary(d):return dict(pages=d['count'],notes=d['notes'],tables=sum(p['tables']for p in d['pages']),charts=sum(p['charts']for p in d['pages']))
    diff=[]
    for i,(p,q)in enumerate(zip(before['pages'],after['pages']),1):
        old,new=slide_reader.comparison(p),slide_reader.comparison(q)
        fields=[k for k in old if old[k]!=new[k]]
        if fields:diff.append(dict(page=i,changed=fields))
    return dict(before=summary(before),after=summary(after),graphics_to_verify=dict(values(before)-values(after)),position_based_diff=diff,
                caution='按实页顺序、段落和图像摘要核对，忽略对象命名。重编码、拆并页会改变结果。另查公式、动画和实际投影。')

def content_fingerprint(payload):
    return digest(canonical({name:digest(blob) for name,blob in audit.files(payload).items()}))

def selfcheck(a=None):
    info=note_dist()
    manifest=load(ROOT/'integrity.json')
    expected=set(manifest['files'])
    present={p.relative_to(ROOT).as_posix()for p in ROOT.rglob('*')if p.is_file() and '__pycache__' not in p.parts and p.name not in ('integrity.json','.DS_Store','Thumbs.db')}
    # Installers copy the single root request form into standalone skills only.
    installed = 'templates/academic-request.txt'
    if installed in present:
        request = ROOT / installed
        present.remove(installed)
    else:
        request = ROOT.parents[2] / '学术PPT需求模板.txt'
    guard(request.is_file() and not request.is_symlink() and digest(request.read_bytes())==manifest['request_sha256'],'七项需求模板缺失或不一致')
    guard(expected==present,'技能目录不完整或有未登记内容 '+str(sorted(expected^present)[:6]))
    for rel,h in manifest['files'].items():
        f=ROOT/rel
        guard(native.inside(f.resolve(),ROOT) and not f.is_symlink() and digest(f.read_bytes())==h,'文件被改动或丢失 '+rel)
    profiles={k:profile(k) for k in info['profiles']}
    catalog.verify(profiles, info)
    ac=profiles['academic']['academic']
    actual=(ROOT/'archive/original-skill.md').read_text('utf-8')
    guard(actual.split('---',2)[2].strip()==ac['contract']['skill'],'工作台内置技能与导出契约不符')
    guard(wording.enabled({'single_page':ac['page']}) and wording.wording_guidance(ac['page']) in (ROOT/'memory/academic.md').read_text('utf-8'),'个性化措辞层未生效')
    d=load(ROOT/'demo/expect.json')
    guard(rank_rows(d['layouts'])==d['ranked'],'排版决策偏差')
    b,payload,report=make(ROOT/'demo/plan.json')
    guard(content_fingerprint(payload)==d['content'],'示例重建不一致')
    guard(report['count']==12 and report['notes']==12 and b.rows[-1]['time_end']==300,'示例缺页、缺备注或超时')
    lab,labfile,labreport=make(ROOT/'lab/plan.json')
    guard(content_fingerprint(labfile)==d['classroom'],'数据案例部件不同')
    lp=labreport['pages']
    guard(len(lp)==7 and labreport['notes']==7 and lab.rows[-1]['time_end']==180,'数据案例页数、备注或时长错误')
    guard(lp[2]['pictures']['figure:A']==lp[4]['pictures']['figure:A'] and
          lp[2]['positions']['caption:A']==lp[4]['positions']['caption:A'],'跨章节共享图位置改变')
    arc=json.loads(gzip.decompress((ROOT/'archive/prompts.json.gz').read_bytes()))
    guard(len(arc)==info['prompt_archive']['modules'] and sum(map(len,arc.values()))==info['prompt_archive']['items'],'模板词库不完整')
    examples={}
    guard(set(reveals.PATTERNS)==set(cut_review.STRATEGY)==set(reveals.GUIDE),'未覆盖所有出场方式')
    for name,count in reveals.TEMPLATES.items():
        bk,body,review=make(ROOT/'sequences'/(name+'.json'))
        guard(not review['defects'], name+' 范例偏好回归 '+str(review['defects']))
        guard(review['count']==review['notes']==count,'切页模板页数与备注不符 '+name)
        if name=='decisions':
            cases=cut_review.units(bk)
            guard([g['strategy'] for g in cases]==['together','focus','chain','separate'] and
                  all(g['goal'] and g['alternative'] for g in cases),'四种讲法或依据缺失')
        examples[name]=count
    guard(examples==info['sequence_examples'],'版本登记与实际可重建模板不一致')
    guard(not report['defects'] and not labreport['defects'],'随包计划未通过偏好检查')
    checks=preferences.regression(ROOT/'sequences',audit)+playback.regression()
    return dict(integrity='通过',release=info['portable_release'],case_index=case_library.validate(),sequences=examples,files=len(expected),workbench=info['workbench'],versions={k:p['revision']for k,p in profiles.items()},
                instructions=sum(len(p['rules'])for p in profiles.values()),academic_criteria=len(profiles['academic']['criteria']),
                policy=info['rules'],preference_tests=checks,demo=short(b,payload,report),classroom=short(lab,labfile,labreport),
                note='合格仅指离线迁移与结构复现，未调用外部模型、搜索或本机渲染。')

def office_app():
    candidates=[shutil.which('soffice'),shutil.which('libreoffice'),'/Applications/LibreOffice.app/Contents/MacOS/soffice']
    if os.name=='nt':
        candidates.append(str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'LibreOffice/program/soffice.exe'))
    return next((p for p in candidates if p and Path(p).is_file()),None)

def windows_office():
    if os.name!='nt':return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,'PowerPoint.Application\\CLSID'):return True
    except OSError:return False

def doctor(a=None):
    return {'python':platform.python_version(),'os':platform.system(),'standalone':'no third-party library needed',
            'windows_powerpoint_registered':windows_office(),'libreoffice':bool(office_app()),
            'pdftoppm':bool(shutil.which('pdftoppm')),'mac_powerpoint':Path('/Applications/Microsoft PowerPoint.app').is_dir(),
            'scope':'本地查找不会启动办公软件。检索、看图与文件权限取决于当前 Codex 会话。'}

def render(a):
    src=a.deck.resolve()
    guard(src.is_file() and src.suffix.lower()=='.pptx','请提供本次可编辑的 PPTX')
    payload=src.read_bytes()
    other=getattr(a,'external',False)
    rep=audit.inspect(payload,strict=not other)
    if other:
        parts=audit.files(payload)
        guard(not any(name.lower().endswith(('.bin','.exe','.ps1','.vba','.dll','.com','.js'))
                      or name.lower().startswith(('ppt/activex/','ppt/embeddings/')) for name in parts
                      if not re.fullmatch(r'ppt/printerSettings/printerSettings[0-9]+\.bin',name)),
              '含活动或嵌入对象，请用受信的阅读器核实，当前只做静态检查')
        guard(not any('外部引用' in msg for msg in rep['warnings']),'含外部引用，先确认链接并提供自包含副本。')
        guard(b'macroenabled' not in parts['[Content_Types].xml'].lower(),'不自动渲染带宏文件')
    guard(not rep['issues'],'仅自动渲染可信的新生成文件。其他文件请用已授权的阅读器检查。'+' / '.join(rep['issues'][:3]))
    dest=outpath(a.directory)
    native.guard(dest.suffix.lower()!='.pptx','目标应为新的预览目录')
    backend=a.backend
    if backend=='auto':backend='powerpoint' if windows_office() else 'libreoffice'
    if backend=='powerpoint':
        ps=shutil.which('pwsh') or shutil.which('powershell.exe')
        guard(ps and os.name=='nt','此适配器需要 Windows 桌面 PowerPoint。macOS 可从 PowerPoint 手动导出 PDF。')
        dest.mkdir(parents=True)
        subprocess.run([ps,'-NoLogo','-NoProfile','-NonInteractive','-File',str(SELF.parent/'office_render.ps1'),'-Source',str(src),'-Destination',str(dest),'-Lecture'],check=True,timeout=600)
        guard(all((dest/f'slide-{i}.png').is_file()for i in range(1,rep['count']+1)),'PowerPoint 未导出全部页面')
        rows=load(dest/'text-bounds.json')
        if isinstance(rows,dict):rows=[rows]
        width,height=[value/12700 for value in rep['size']]
        check=[{'page':r['page'],'shape':r['id']}for r in rows if r['x']<-.5 or r['y']<-.5 or r['x']+r['w']>width+1 or r['y']+r['h']>min(height,r['end'])+1]
        guard(src.read_bytes()==payload,'渲染过程中成稿已变化，请重新导出')
        proof=cut_review.bind(dest,payload,rep['count'],dest/'presentation.pdf')
        return dict(renderer='PowerPoint',pages=rep['count'],text_to_verify=check,preview=str(dest),pdf_proof=proof,reminder='逐页看图并连续核对相邻画面。')
    soffice=office_app()
    guard(soffice,'未找到可用的渲染器。请用本机 PowerPoint 导出 PDF 或 PNG 核查。')
    dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory()as d:
        subprocess.run([soffice,'-env:UserInstallation='+Path(d).resolve().as_uri(),'--headless','--convert-to','pdf','--outdir',str(dest),str(src)],check=True,timeout=300)
    pdf=dest/(src.stem+'.pdf')
    guard(pdf.is_file(),'兼容渲染器未生成 PDF。')
    proof=None
    if shutil.which('pdftoppm'):
        subprocess.run([shutil.which('pdftoppm'),'-scale-to','1440','-png',str(pdf),str(dest/'slide')],check=True,timeout=300)
        guard(len(list(dest.glob('slide-*.png')))==rep['count'],'PDF 转出的画面数和 PPTX 不符')
        guard(src.read_bytes()==payload,'渲染过程中成稿已变化，请重新导出')
        for file in list(dest.glob('slide-*.png')):
            n=int(file.stem.split('-')[-1])
            target=dest/f'slide-{n}.png'
            if file!=target:file.rename(target)
        proof=cut_review.bind(dest,payload,rep['count'],pdf)
    return dict(renderer='LibreOffice',pdf=str(pdf),pdf_proof=proof,images=len(list(dest.glob('slide-*.png'))),reminder='这是兼容渲染结果。检查替代字体、公式、箭头与换行。')

def main():
    cli=argparse.ArgumentParser(description='Codex PPT 工作室迁移工具，仅作本地文件处理，不代替模型或科学审核。')
    subs=cli.add_subparsers(dest='cmd',required=True)
    def sub(name,func):
        p=subs.add_parser(name)
        p.set_defaults(action=func)
        return p
    sub('check',selfcheck)
    sub('doctor',doctor)
    q=sub('preflight',preflight)
    q.add_argument('plan',type=Path)
    q=sub('delivery',lambda a:delivery.run(a,save))
    q.add_argument('deck',type=Path)
    q.add_argument('--renders',type=Path,required=True)
    delivery.options(q,edit=True)
    case_library.commands(sub)
    q=sub('brief',brief)
    q.add_argument('mode',choices=['academic','teaching','defense','group','business','interview'])
    q.add_argument('--request',default='')
    q=sub('prompts',prompt)
    q.add_argument('module')
    q.add_argument('--find',default='')
    q.add_argument('--start',type=int,default=0)
    q.add_argument('--limit',type=int,default=5)
    q=sub('demo',build)
    q.add_argument('output',type=Path)
    q.add_argument('--classroom',action='store_true')
    q=sub('template',template)
    q.add_argument('name',choices=sorted(reveals.TEMPLATES))
    q.add_argument('output',type=Path)
    q=sub('cuts',cuts)
    q.add_argument('plan',type=Path)
    q.add_argument('deck',type=Path)
    q.add_argument('--renders',type=Path)
    action=q.add_mutually_exclusive_group()
    action.add_argument('--prepare',type=Path)
    action.add_argument('--review',type=Path)
    for cmd in ('finish','goal'):
        q=sub(cmd,cuts)
        q.add_argument('plan',type=Path,nargs='?',help='本包生成的稿件提供原计划，第三方 PPTX 可省略')
        q.add_argument('deck',type=Path)
        q.add_argument('--previous',type=Path,help='跨目录复核时提供上一轮完整评审单或复核结果')
        q.add_argument('--brief',required=True,type=Path)
        q.add_argument('--renders',required=True,type=Path)
        delivery.options(q)
        if cmd=='goal':
            q.add_argument('--target',type=float,help='用户指定的百分制目标，复评时必填')
        action=q.add_mutually_exclusive_group(required=True)
        action.add_argument('--prepare',type=Path)
        action.add_argument('--review',type=Path)
    q=sub('repair',repair)
    q.add_argument('plan',type=Path)
    q.add_argument('output',type=Path)
    q=sub('repair-claims',fix_claims)
    q.add_argument('deck',type=Path)
    q.add_argument('output',type=Path)
    q.add_argument('--review',type=Path,required=True)
    q=sub('build',build)
    q.add_argument('plan',type=Path)
    q.add_argument('output',type=Path)
    q=sub('inspect',inspect)
    q.add_argument('deck',type=Path)
    q.add_argument('--report',type=Path)
    q=sub('notes',notes)
    q.add_argument('deck',type=Path)
    q.add_argument('output',type=Path)
    q=sub('compare',compare)
    q.add_argument('before',type=Path)
    q.add_argument('after',type=Path)
    q=sub('render',render)
    q.add_argument('deck',type=Path)
    q.add_argument('directory',type=Path)
    q.add_argument('--external',action='store_true',help='已核实来源的第三方、自包含 PPTX')
    q.add_argument('--backend',default='auto',choices=['auto','powerpoint','libreoffice'])
    q=sub('rank',lambda a:rank_rows(load(a.candidates)))
    q.add_argument('candidates',type=Path)
    q=sub('grade',grade)
    q.add_argument('scores',nargs=4,type=float,metavar='SCORE')
    q.add_argument('--weights',nargs=4,type=float,metavar='WEIGHT')
    a=cli.parse_args()
    try:
        result=a.action(a)
        print(text(result))
        if isinstance(result,dict) and result.get('issues'):return 1
        if a.cmd=='delivery' and result['status']!='pass':return 1
        if a.cmd in ('finish','goal') and a.review and result.get('review')!='pass':return 1
        return 0
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,csv.Error,OSError,subprocess.SubprocessError,audit.ET.ParseError,audit.zipfile.BadZipFile) as e:
        print('未完成 · '+str(e),file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
