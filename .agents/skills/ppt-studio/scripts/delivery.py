"""Cross-check selected deliverables against an actual PPTX and its bound render."""
from pathlib import Path
import json

import audit
import cut_review
import native
import playback
from native import guard
from cut_review import digest


def options(cmd, edit=False):
    cmd.add_argument('--pdf',type=Path,help='实际交付的 PDF')
    cmd.add_argument('--preview',type=Path,help='实际交付的离线放映网页')
    cmd.add_argument('--peer',type=Path,help='双稿对照网页的第二份 PPTX')
    cmd.add_argument('--peer-renders',type=Path)
    cmd.add_argument('--peer-pdf',type=Path)
    if edit:
        cmd.add_argument('--write-preview',type=Path,help='用全部实页新建或修复网页，另存新文件')
        cmd.add_argument('--pairs',type=Path,help='可选的主题配对 JSON，未列的页自动补回')
        cmd.add_argument('--report',type=Path,help='另存逐项核验记录')
        cmd.add_argument('--repair-dir',type=Path,help='将有确切来源的 PDF 和网页修复到新目录并复验')


def requested(a):
    return [k for k in ('pdf','preview','peer','peer_renders','peer_pdf') if getattr(a,k,None)]


def checklist(book):
    """Make the pre-layout preferences actionable and the exceptions visible."""
    spec=book.s
    agenda=[dict(page=i,focus=p['topics'][p['section']-1] if p['section'] else '总目录')
            for i,p in enumerate(book.pages,1) if p['kind']=='agenda']
    body=[i for i,p in enumerate(book.pages,1) if p['kind'] in ('body','summary')]
    return dict(navigation=native.navigation(spec),agenda=agenda,exception=spec.get('navigation_reason',''),
                subject=[1,len(book.pages)],titles=body,arrows=body,
                background=spec.get('background') or ('data_cover' if spec.get('data_cover') else None),
                hero=spec.get('hero'),presenter=spec.get('presenter'),
                rule='首尾右下显示独立研究对象图，多作者标明报告人。正文短标题用陈述语气，逐条核对黑色加粗原生箭头。每组根据读图任务说明先后次序，分开复核目录和证据切换。',
                evidence_groups=[u['pages'] for u in cut_review.units(book)],
                handoff='检查 PPTX 实页与讲稿。附 PDF 或网页时逐页核对，默认放映路线须覆盖全部页面。')


def describe(deck, folder, pdf, need_images):
    guard(deck.suffix.lower()=='.pptx','交付核查须指定实际 PPTX')
    payload=deck.read_bytes()
    rep=audit.inspect(payload)
    guard(not rep['issues'],'PPTX 结构异常 '+str(rep['issues'][:3]))
    pages=rep['pages']
    receipt=cut_review.verified_render(folder,payload,len(pages))
    hidden=[p['page'] for p in pages if p['hidden']]
    row=dict(deck=deck.name,sha256=receipt['deck'],pages=len(pages),hidden=hidden,
             status='revise' if hidden else 'pass')
    if hidden:
        row['reason']='放映会跳过隐藏页，请核对原稿及交付范围'
    if pdf:
        import pdf_proof
        row['pdf']=pdf_proof.verify(folder,pdf,len(pages),receipt.get('pdf'))
        if not hidden:
            row['status']=row['pdf']['status']
    project=playback.project(deck,folder,receipt,pages) if need_images else None
    return row,project,[playback.page_label(p) for p in pages]


def recover_anchors(raw, decks):
    # A previous presentation can supply topic anchors only when the same pages
    # were embedded in the same order. Do not copy executable code or prompts.
    if raw is None:
        return []
    try:
        data=playback.read(raw)
        old=data['decks']
        if (len(old)==len(decks) and all(x['slides']==y['slides'] for x,y in zip(old,decks))
                and isinstance(data.get('groups'),list)):
            return data['groups']
    except (ValueError,TypeError,KeyError,RecursionError):
        pass
    return []


def recover_pdf(item,row,dest,save):
    """Restore only a verified sibling export. Never open the original in Office here."""
    import pdf_proof
    deck,folder,pdf=item
    if not pdf or row['pdf']['status']=='pass' or row['hidden']:
        return
    receipt=cut_review.verified_render(folder,deck.read_bytes(),row['pages'])
    for original in dict.fromkeys([folder/'presentation.pdf',folder/(deck.stem+'.pdf')]):
        if not original.is_file() or original.resolve()==pdf.resolve():
            continue
        proof=pdf_proof.verify(folder,original,row['pages'],receipt.get('pdf'))
        if proof['status']!='pass':
            continue
        blob=original.read_bytes()
        guard(digest(blob)==proof['sha256'],'PDF 来源已变化，重新渲染')
        path=save(dest,blob)
        check=pdf_proof.verify(folder,path,row['pages'],proof)
        row.update(status=check['status'],previous_pdf=row['pdf'],pdf=check,
                   restored_pdf=str(path),source_pdf=original.name)
        return


def run(a,save=None):
    output=getattr(a,'write_preview',None)
    pairs=getattr(a,'pairs',None)
    repair=getattr(a,'repair_dir',None)
    if repair:
        guard(not output and not repair.exists(),'使用空的新返修目录，不同时指定 --write-preview')
        guard(a.preview or a.pdf,'需要待修复的网页或 PDF')
    web=bool(a.preview or output)
    guard(bool(a.peer)==bool(a.peer_renders) and (a.peer or not a.peer_pdf),'双稿需同时提供 --peer 和 --peer-renders')
    guard(not a.peer or web,'请指定双稿网页')
    guard(not pairs or output,'--pairs 仅用于新建或修复网页')
    inputs=[(a.deck,a.renders,a.pdf)]
    if a.peer:
        inputs.append((a.peer,a.peer_renders,a.peer_pdf))
    rows,decks,labels=map(list,zip(*(describe(*item,web) for item in inputs)))
    if a.peer and web and decks[0]['name']==decks[1]['name']:
        for side,deck in zip(('甲','乙'),decks):
            deck['name']=side+' · '+deck['name']
    result=dict(decks=rows,scope='仅核对放映顺序、文件版本与实页一致性。科学内容仍需整稿评审。')
    raw=None
    if a.preview:
        if a.preview.is_file():
            raw=a.preview.read_bytes()
            result['preview']=playback.inspect(raw,decks)
        else:
            result['preview']=dict(status='revise',reason='放映网页缺失')
        if repair and result['preview']['status']!='pass':
            output=repair/'完整放映.html'
    if repair:
        for index,(item,row) in enumerate(zip(inputs,rows),1):
            recover_pdf(item,row,repair/f'{index}-原稿放映.pdf',save)
    if output:
        guard(output.suffix.lower()=='.html','请另存为新的 .html 文件')
        guard(not a.preview or output.resolve()!=a.preview.resolve(),'修复时保留原网页')
        guard(not any(r['hidden'] for r in rows),'存在隐藏页，不能自动将其发布到网页')
        anchors=native.read_spec(pairs) if pairs else recover_anchors(raw,decks)
        groups,changes=playback.complete(labels,anchors)
        if a.preview:
            result['before']=result.pop('preview')
        if raw and not anchors:
            changes.insert(0,dict(action='reset_route',reason='找不到同版定位点，按原稿页序重建'))
        data=dict(decks=decks,groups=groups,source=playback.SOURCE)
        blob=playback.encode(data)
        log=output.with_suffix('.html.repair.json')
        guard(not log.exists(),'日志已存在，请使用新文件名')
        path=save(output,blob)
        try:
            checked=playback.inspect(path.read_bytes(),decks)
            guard(checked['status']=='pass','网页重读核验失败')
            detail=dict(before=result.get('before'),after=checked,anchors=anchors,
                        decks=[r['sha256'] for r in rows],changes=changes,
                        rebuild=['播放器','按 PPTX 读取的标题与备注','已绑定的全部逐页画面'],
                        privacy='不从旧网页迁移任务提示、运行记录或脚本。')
            save(log,(json.dumps(detail,ensure_ascii=False,indent=2)+'\n').encode())
        except Exception:
            if path.is_file() and path.read_bytes()==blob:
                path.unlink()
            raise
        result.update(preview=checked,file=str(path),log=str(log),route_changes=len(changes))
    states={r['status'] for r in rows}
    if web:
        states.add(result['preview']['status'])
    result['status']='revise' if 'revise' in states else 'pending' if 'pending' in states else 'pass'
    if result['status']!='pass':
        result['next_action']='网页遗漏时用 --write-preview 另存并复查。PDF 异常时从同一 PPTX 重新 render，再核对全部文件。'
    if repair:
        save(repair/'返修核验.json',(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    if getattr(a,'report',None):
        guard(a.report.suffix.lower()=='.json','请另存为新的 .json 报告')
        save(a.report,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    return result


def gate(verdict, check):
    verdict['delivery']=check
    if check['status']!='pass':
        verdict['blockers'].append(dict(item='delivery',verdict=check['status'],
            finding='交付文件尚未全部通过复核',repair=check['next_action']))
        if verdict['review']=='pass':
            verdict['review']=check['status']
        verdict['next_action']=check['next_action']
    return verdict
