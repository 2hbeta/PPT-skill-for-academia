"""Read the written OPC package rather than trusting the planning JSON. No macros or external I/O."""
import collections
import hashlib
import io
import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET
import native
import preferences
import slide_reader as reader
from ooxml import P,A,R
ns={'p':P,'a':A,'r':R}
def relfile(part):
    return posixpath.join(posixpath.dirname(part),'_rels',posixpath.basename(part)+'.rels')
def extract_text(node):
    return ''.join(t.text or '' for t in node.iter('{'+A+'}t'))

def files(content):
    with zipfile.ZipFile(io.BytesIO(content))as z:
        names=z.namelist()
        native.guard(len(names)==len(set(names)),'Duplicate OPC parts')
        native.guard(sum(r.file_size for r in z.infolist())<=1024**3,'解压后超出轻量核验器的处理能力。请按页或用 Office 核查。')
        parts={f:z.read(f)for f in names}
    return parts

def inspect(content,strict=False,expected=None):
    parts=files(content)
    problems=[]
    warns=[]
    references={}
    xml={}
    def check(ok,msg):
        if not ok:problems.append(msg)
    for f,data in parts.items():
        if not f.endswith(('.rels','.xml')):continue
        native.guard(not re.search(b'<!DOCTYPE|<!ENTITY',data,re.I),'不解析带文档类型或自定义实体的 XML')
        el=ET.fromstring(data)
        xml[f]=el
        if f.endswith('.rels'):
            rels={}
            for rel in el:
                key=rel.get('Id')
                check(key not in rels,f+' 关系 ID 重复')
                if rel.get('TargetMode')=='External':
                    warns.append(f+' 有外部引用，未访问')
                    continue
                path=unquote(rel.get('Target','').split('#')[0])
                target=posixpath.normpath(posixpath.join(posixpath.dirname(posixpath.dirname(f)),path)).lstrip('/')
                check(target in parts,'缺少关系目标 '+target)
                rels[key]=(rel.get('Type','').split('/')[-1],target)
            references[f]=rels
    def rels(part):return references.get(relfile(part),{})
    def refs(part,kind):return [v[1] for v in rels(part).values()if v[0]==kind]
    def link(part,kind):return next(iter(refs(part,kind)),None) if part else None
    pr='ppt/presentation.xml'
    sw=xml[pr].find('p:sldSz',ns)
    W,H=int(sw.get('cx')),int(sw.get('cy'))
    page_order=[rels(pr)[node.get('{'+R+'}id')][1]for node in xml[pr].find('p:sldIdLst',ns)]
    check(page_order and len(page_order)==len(set(page_order)),'空文件或重复幻灯片关系')
    if strict:
        check((W,H)==(12192000,6858000),'页面尺寸异常')
        check(not warns,'独立导出稿不应有外部引用')
        sm=refs(pr,'slideMaster')
        nm=refs(pr,'notesMaster')
        st={p for m in sm for p in refs(m,'theme')}
        nt={p for m in nm for p in refs(m,'theme')}
        check(st and nt and st.isdisjoint(nt),'备注母版需要单独的主题文件')
        check(all(not f.lower().endswith(('.bin','.exe','.ps1')) for f in parts),'非预期二进制部件')
    results=[]
    all_pics=set()
    for idx,f in enumerate(page_order,1):
        styled=[]
        prefix=f'第{idx}页 '
        page=xml[f]
        shapes=page.find('p:cSld/p:spTree',ns)
        ids=[t.get('id')for t in shapes.iter('{'+P+'}cNvPr')]
        check(len(ids)==len(set(ids)),prefix+'形状编号重复')
        notes_files=refs(f,'notesSlide')
        note=''
        note_lines=''
        if notes_files:
            check(len(notes_files)==1,prefix+'备注页重复')
            note=extract_text(xml[notes_files[0]])
            note_lines='\n'.join(extract_text(t)for t in xml[notes_files[0]].findall('.//a:p',ns))
            if strict:check(refs(notes_files[0],'slide')==[f],prefix+'备注关联到错误页面')
        if strict:check(note.strip(),prefix+'缺备注')
        layout=link(f,'slideLayout')
        master=link(layout,'slideMaster')
        colors=reader.palette(xml.get(link(master,'theme')),xml.get(master),xml.get(layout),page)
        text={};positions={};pictures={};underline=[];frames=[]
        arrows=[];masks=[];names=set();labels={}
        original=expected[idx-1]['objects'] if expected and idx<=len(expected) else {}
        for sp,frame,ph,styles in reader.objects(shapes,xml.get(layout),xml.get(master)):
            iv=sp.find('.//p:cNvPr',ns)
            name=iv.get('name','') or iv.get('id','')
            # A renamed shape is still the same object if its id, type and content match.
            obj=dict(name=name,kind=reader.tag(sp),text=extract_text(sp))
            prior=original.get(iv.get('id'))
            if prior and all(prior[k]==obj[k] for k in ('kind','text')):
                name=prior['name']
            if name in names:name+=' #'+iv.get('id','')
            while name in names:name+='#'
            names.add(name)
            labels[iv.get('id')]=dict(obj,name=name)
            if frame is not None:
                x,y,w,h=frame
                positions[name]=[x,y,w,h]
                ok=x>=-1 and y>=-1 and x+w<=W+1 and y+h<=H+1 and w>=0 and h>=0
                if not ok:(problems if strict else warns).append(prefix+name+' 图形越界')
            val=extract_text(sp)
            if val:text[name]=val
            if name=='authors':
                for run in sp.findall('.//a:r',ns):
                    props=run.find('a:rPr',ns)
                    if props is not None and props.get('u')=='sng':underline.append(extract_text(run))
            if name.startswith('mask:'):
                masks.append(name)
                if strict:check(sp.find('p:spPr/a:solidFill/a:srgbClr',ns).get('val')=='FFFFFF' and sp.find('p:spPr/a:ln/a:noFill',ns) is not None,prefix+'编号遮罩不是无边框纯白形状')
            info=reader.role_info(sp,name,ph,styles,colors,frame)
            if info:
                if strict and name.startswith('chapter-'):preferences.chapter_style(sp,info,colors)
                frames.append(info)
                if all(row['native_arrow'] for row in info['rows']):arrows.append(name)
                if all(not reader.flaws(row) for row in info['rows']):styled.append(name)
            blip=sp.find('p:blipFill/a:blip',ns)
            if blip is None and not strict:blip=sp.find('p:spPr/a:blipFill/a:blip',ns)
            if blip is not None:
                item=rels(f).get(blip.get('{'+R+'}embed'))
                if not item or item[0]!='image':
                    check(not strict,prefix+name+' 未嵌入图片')
                    continue
                img=parts[item[1]]
                sha=hashlib.sha256(img).hexdigest()
                all_pics.add(sha)
                crop=sp.find('.//a:srcRect',ns)
                def percent(v):
                    return round(float(v[:-1])*1000) if v.endswith('%') else int(v)
                region={d:percent(crop.get(d,'0')) if crop is not None else 0 for d in 'ltrb'}
                if strict:
                    check(0<=min(region.values()) and region['l']+region['r']<100000 and region['t']+region['b']<100000,prefix+'错误裁区 '+name)
                    _,w,h=native.dims(img)
                    aspect=w*(100000-region['l']-region['r'])/(h*(100000-region['t']-region['b']))
                    box=positions[name]
                    check(abs(box[2]/box[3]/aspect-1)<.003,prefix+'图片变形 '+name)
                pictures[name]={'sha256':sha,'crop':region,'box':positions.get(name),'alt':iv.get('descr','')}
        heading=reader.title_key(frames,W,H)
        title=text.get(heading,'')
        results.append(dict(page=idx,part=f,title=title,title_shape=heading,text=text,positions=positions,
                            objects=labels,paragraphs={it['name']:it['rows'] for it in frames},
                            candidates=reader.candidates(frames,heading,title),size=[W,H],
                            underlined=underline,notes=note,note_lines=note_lines,arrows=arrows,styled_claims=styled,masks=masks,pictures=pictures,
                            hidden=page.get('show','1').lower() in ('false','0','off'),tables=len(page.findall('.//a:tbl',ns)),charts=len(refs(f,'chart')),timing=page.find('p:timing',ns) is not None))
        warns.extend(prefix+t for t in preferences.exported(results[-1],strict=strict))
    return dict(count=len(results),size=[W,H],distinct_pictures=len(all_pics),notes=sum(bool(t['notes']) for t in results),issues=problems,warnings=warns,
                visual_review='需查看真实渲染',scientific_review='需核对原始证据',pages=results)

def verify(book,payload,expected=None):
    report=inspect(payload,strict=True,expected=expected)
    issues=report['issues']
    p=report['pages']
    def check(ok,msg):
        if not ok:issues.append(msg)
    check(len(p)==len(book.pages),'实页数量与计划不同')
    for i,(slide,plan,meta) in enumerate(zip(p,book.pages,book.rows)):
        no=str(i+1)
        names=['figure:'+k for k in meta['figures'] if k!=book.s.get('background')]
        check([k for k in slide['pictures'] if k.startswith('figure:')]==names,no+' 实图和登记不符')
        check(slide['title']==plan['title'].replace('\n',''),no+' 标题不一致')
        start=book.rows[i-1]['time_end'] if i else 0
        check(slide['notes'].startswith(native.stamp(start)+'–'+native.stamp(meta['time_end'])),no+' 备注计时不连续')
        check(plan['notes'].replace('\n','') in slide['notes'],no+' 未写入讲稿')
        for k in meta['figures']:
            fig=book.s['figures'][k]
            if 'figure:'+k in slide['pictures']:
                intended=fig.get('alt',fig.get('caption','') or k).strip()
                check(slide['pictures']['figure:'+k].get('alt')==intended,no+' 图片替代文字不符 '+k)
            check(fig['source'].replace('\n','') in slide['notes'],no+' 缺少来源 '+k)
            check(len([m for m in slide['masks']if m.startswith('mask:'+k+':')])==len(fig.get('masks',[])),no+' 遮罩数量不符')
            if plan['kind']=='body' and plan.get('layout')!='custom':
                check(slide['text'].get('caption:'+k)==fig['caption'].strip().replace('\n',''),no+' 缺图题 '+k)
        if book.series and plan['kind'] in ('agenda','cover','closing'):
            check(slide['text'].get('series-caption')==book.series['caption'],no+' 题图说明不符')
            check(book.series['credit'] in slide['notes'],no+' 题图来源缺失')
            for j,(x,y,label,val,_) in enumerate(book.series['pts']):
                check(slide['text'].get(f'series-x-{j}')==label and slide['text'].get(f'series-y-{j}')==val,no+' 题图数值缺失')
                dot=slide['positions'].get(f'series-{j}-ring-3')
                check(dot and abs(dot[0]+dot[2]/2-native.emu(x))<2 and abs(dot[1]+dot[3]/2-native.emu(y))<2,no+' 题图坐标不符')
        if plan['kind']=='agenda':
            expected={f"chapter-{j}-on"for j in range(1,len(book.s['sections'])+1) if j==plan['section'] or plan['section']==0}
            check({k for k in slide['text'] if k.endswith('-on')}==expected,no+' 章节高亮不符')
        if plan['kind'] in ('cover','closing'):
            if len(book.s.get('authors',[]))>1:check(slide['underlined']==[book.s['presenter']],no+' 报告人下划线有误')
            for k in ('affiliation','email'):
                if book.s.get(k):check(slide['text'].get(k)==book.s[k],no+' 署名不符')
        if plan['kind'] in ('body','summary'):
            check('Academic header' in slide['positions'],no+' 缺少标题分割线')
        for key in meta['hold']:
            name='figure:'+key
            check(p[i-1]['pictures'].get(name)==slide['pictures'].get(name),no+' 保留图发生变化')
            cap='caption:'+key
            check(p[i-1]['positions'].get(cap)==slide['positions'].get(cap),no+' 保留图题跳动')
        if 'formula' in plan:
            check(slide['text'].get('equation')==plan['formula'],no+' 公式与本页计划不符')
        if plan.get('layout')=='pair':
            check(len({b[1] for k,b in slide['positions'].items() if k.startswith('caption:')})==1,no+' 双图图题基线不齐')
    check('thanks' in p[-1]['text'] and 'thanks' not in p[-2]['text'],'总结与致谢应分开')
    check(p[0]['pictures']==p[-1]['pictures'],'封面和致谢的取景不同')
    import reveals
    report['cuts']=reveals.verify(book,report)
    native.guard(not issues,' / '.join(issues))
    report['defects']=preferences.problems(book,report)
    return report
