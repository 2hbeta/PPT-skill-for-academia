"""Editable academic PPTX export. Python 3.10+ stdlib. Never opens a network connection."""
from __future__ import annotations
import copy
import io
import json
import math
import re
import struct
import hashlib
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr
import ooxml as ox
from ooxml import P,A,R,PKG,NS,CT,GROUP,OVERRIDE

HERE=Path(__file__).resolve().parent.parent
THEME=dict(ink='101A2B',accent='254D89',background='FFFFFF')
EMU=12700
for pre,ns in [('p',P),('a',A),('r',R)]:
    ET.register_namespace(pre,ns)

def guard(ok, msg):
    if not ok:raise ValueError(msg)

def read_spec(file):
    return json.loads(Path(file).read_bytes(),parse_constant=lambda s:(_ for _ in ()).throw(ValueError('Invalid number '+s)))

def emu(n):
    return round(n*EMU)

def color(x):
    guard(isinstance(x,str) and re.fullmatch(r'[0-9A-Fa-f]{6}',x),'颜色请用六位十六进制')
    return x.upper()

def safe(x):
    guard(isinstance(x,str) and not re.search(r'[\0-\x08\x0b\x0c\x0e-\x1f]',x),'无效文本')
    return x

def need(s,where):
    s=safe(s).strip()
    guard(s,where+'缺失')
    return s

def dims(b):
    if b.startswith(b'\x89PNG\r\n\x1a\n') and b[12:16]==b'IHDR':
        return ('png',*struct.unpack('>II',b[16:24]))
    if b[:2]==b'\xff\xd8':
        i=2
        while i+9<len(b):
            if b[i]!=255:break
            j=b[i+1]
            if j==255:i+=1;continue
            if j in (192,193,194,195,197,198,199,201,202,203,205,206,207):
                h,w=struct.unpack('>HH',b[i+5:i+9])
                return 'jpg',w,h
            step=int.from_bytes(b[i+2:i+4],'big')
            if step<2:break
            i+=step+2
    raise ValueError('图片必须是有效 PNG 或 JPEG')

def inside(path,base):
    return path==base or base in path.parents

def resolve_file(base,name):
    name=need(name,'图片路径')
    if name.startswith('@assets/'):
        base=HERE/'assets'
        name=name[8:]
    # Reject UNC, drive names and traversal before any filesystem access.
    guard(':' not in name and not name.startswith(('/','\\','~')) and '..' not in re.split(r'[/\\]',name),'图片须在稿件目录内或使用 @assets/')
    p=(base/name).resolve()
    guard(inside(p,base.resolve()) and p.suffix.lower() in {'.png','.jpg','.jpeg'},'仅可引用目录内的 PNG/JPEG')
    return p

def rect(box,width=960,height=540):
    guard(isinstance(box,(tuple,list)) and len(box)==4 and all(type(t) in (int,float) and math.isfinite(t) for t in box),'矩形坐标应为 [x,y,w,h]')
    x,y,w,h=box
    guard(x>=0 and y>=0 and w>0 and h>0 and x+w<=width+0.0001 and y+h<=height+0.0001,'越界 '+str(box))
    return box

def width_estimate(s):
    return sum(.32 if c in ".,:;!|· ‚'’ilI" else .83 if c in 'ＭＷMW' else .57 if ord(c)<0x250 else 1.0 for c in s)

def best_pt(text,width,high,low=16):
    return max(low,min(high,math.floor(width/max(.1,width_estimate(text)*1.04))))

def pack(parts):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for k in sorted(parts):
            info=zipfile.ZipInfo(k,date_time=(2025,1,1,0,0,0))
            info.external_attr=0o644<<16
            z.writestr(info,parts[k],compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    return buf.getvalue()

def navigation(spec):
    return spec.get('navigation','separate' if len(spec['sections'])>1 else 'combined')

def expand(spec):
    """Make the TOC and section boundary explicit, never enforcing an approximate count."""
    title=need(spec['title'],'题名')
    authors=spec.get('authors',[])
    guard(isinstance(authors,list) and all(isinstance(x,(dict,str)) for x in authors),'authors 应为数组')
    names=[need(x if isinstance(x,str) else x['name'],'作者名') for x in authors]
    if len(names)>1:
        guard(names.count(spec.get('presenter'))==1,'多作者需要唯一、已确认的 presenter，不自动猜测')
    if names and spec.get('presenter'):
        guard(spec['presenter'] in names,'作者列表与报告人不匹配。文献报告可不填 authors，把文献作者留在来源中。')
    sections=spec['sections']
    guard(isinstance(sections,list) and sections,'需要至少一章正文')
    topics=[need(c['title'],'章名') for c in sections]
    nav=navigation(spec)
    guard(nav in ('combined','separate','none'),'navigation 取 combined/separate/none')
    if nav=='none' and len(sections)>1:guard(spec.get('navigation_reason'),'多章默认保留目录。省略时记录明确要求。')
    pages=[dict(title=title,**{k:v for k,v in spec.get('cover',{}).items() if k in ('notes','seconds','source')},kind='cover')]
    def agenda(i):
        return dict(kind='agenda',title=spec.get('contents_title','报告提纲'),section=i,topics=topics,
                    notes=('今天依次讨论'+'、'.join(topics)+'。' if i==0 else '这一节讨论'+topics[i-1]+'。'),
                    seconds=spec.get('overview_seconds',10) if i==0 or (i==1 and nav=='combined') else 1)
    if nav=='separate':pages.append(agenda(0))
    for n,section in enumerate(sections,1):
        guard(section['pages'],'空章节 '+topics[n-1])
        if nav!='none':
            a=agenda(n)
            if section.get('transition'):a['notes']=section['transition']
            pages.append(a)
        from reveals import frames
        for s in frames(section):
            p=copy.deepcopy(s)
            need(p['title'],'正文标题')
            p['kind']='body'
            p['section']=n
            ids=p.get('figures',[])
            guard(isinstance(ids,list) and all(isinstance(i,str) and i in spec.get('figures',{}) for i in ids),'引用了未登记的图片')
            layout=p.get('layout',{0:'text',1:'single',2:'pair'}.get(len(ids)))
            guard(layout in ('pair','stage','single','wide','text','custom','stack','formula-left'),'指定可用版式或拆分此页')
            if layout!='custom':guard(len(ids)=={'pair':2,'stack':3,'formula-left':1,'stage':1,'single':1,'wide':1,'text':0}[layout],'版式与图数不符')
            if layout=='formula-left':
                guard(p.get('sequence',{}).get('mode')=='handoff' and p.get('left_formula'),
                      '左侧公式需与上一屏的右图对应')
                eq=p['left_formula']
                lines=eq['text'].splitlines()
                guard(1<=len(lines)<=3 and all(x.strip() and width_estimate(x)*17<=384 for x in lines)
                      and '\n' not in eq['caption'] and width_estimate(eq['caption'])*16<400,
                      '公式或图题过长，长推导请独立讲解')
            if 'formula' in p:
                guard(layout=='pair' and ids[1] not in p.get('hold',[]),
                      '公式要放在本屏新出现的右图下面，不得挤动原位参照')
                expression=need(p['formula'],'右图公式')
                guard('\n' not in expression and width_estimate(expression)*16 < 408,'公式过长，需独立公式页')
            p['layout']=layout
            pages.append(p)
    for i,p in enumerate(pages):
        if p.get('layout')=='stage':
            nxt=pages[i+1] if i+1<len(pages) else {}
            guard(nxt.get('layout')=='pair' and nxt['title']==p['title'] and nxt['figures'][0]==p['figures'][0],
                  f"第{i+1}页先左后合需要下一页保留标题和左图。独立图请用 single。")
    summary=dict(spec['summary'],kind='summary')
    need(summary['title'],'总结标题')
    guard(bool(summary.get('points')),'缺少有依据的总结')
    pages.append(summary)
    pages.append(dict(title=title,**{k:v for k,v in spec.get('closing',{}).items() if k in ('notes','seconds','source')},kind='closing'))
    for i,p in enumerate(pages,1):
        need(p.get('notes',''),f'第{i}页讲者备注')
        t=p.get('seconds',0)
        guard(type(t) is int and t>0,f'第{i}页 seconds 应为正整数')
        if p['kind'] in ('body','summary'):
            guard(p.get('points') or p.get('layout')=='custom',f'第{i}页没有阐明证据的正文')
            guard(isinstance(p.get('points',[]),list),f'第{i}页 points 应为数组')
            if not p.get('figures'):
                need(p.get('source',''),f'第{i}页结论的出处 ')
        if p.get('hold'):
            guard(i>1 and set(p['hold']).issubset(set(p.get('figures',[])) & set(pages[i-2].get('figures',[]))),f'第{i}页保留图未实际出现在前后页')
    if 'exact_pages' in spec:guard(len(pages)==spec['exact_pages'],f"明确硬限 {spec['exact_pages']} 页，当前 {len(pages)} 页。先调整次要案例和重复内容。")
    if 'seconds' in spec:guard(sum(p['seconds']for p in pages)==spec['seconds'],'逐页时间与指定总时长不一致')
    return pages

class Page:
    def __init__(self,book,no,p):
        self.book=book
        self.s=book.s
        self.no=no
        self.p=p
        self.shapes=[]
        self.links=[]
        self.used={}
        self.credits=[]
        self.seq=100

    def next_id(self):
        self.seq+=1
        return self.seq

    def text(self,role,s,frame,pt,bold=False,align='left',ink='000000',arrow=False,runs=None,anchor='ctr'):
        if not s:return
        safe(s)
        x,y,w,h=rect(frame)
        guard(align in ('left','right','center') and 8<=pt<=72 and anchor in ('t','b','ctr'),'文字格式不合法')
        guard(isinstance(role,str) and role.strip(),'需要形状名')
        ident=self.next_id()
        raw=ox.box(ident,s,emu(x),emu(y),emu(w),emu(h),round(pt*100),color(ink),bold,align,arrow=arrow)
        node=ET.fromstring(f'<p:spTree {NS}>{raw}</p:spTree>')[0]
        node.find(f'.//{{{P}}}cNvPr').set('name',role)
        body=node.find(f'.//{{{A}}}bodyPr')
        body.set('anchor',anchor)
        body.set('wrap','square')
        body.set('horzOverflow','clip')
        body.set('vertOverflow','overflow')
        for t in list(body):body.remove(t)
        ET.SubElement(body,'{'+A+'}noAutofit')
        para=node.find(f'.//{{{A}}}p')
        if not arrow:ox.set_arrow_bullet(para,enabled=False,indent=0)
        r=para.find(f'{{{A}}}r')
        para.remove(r)
        for j,(ss,u,sup) in enumerate(runs or [(s,False,False)]):
            for k,value in enumerate(safe(ss).split('\n')):
                if k:ET.SubElement(para,'{'+A+'}br')
                run=copy.deepcopy(r)
                attrs=run.find(f'{{{A}}}rPr')
                if u:attrs.set('u','sng')
                if sup:
                    attrs.set('baseline','31000')
                    attrs.set('sz',str(round(pt*67)))
                if self.s.get('font'):
                    attrs.find(f'{{{A}}}ea').set('typeface',need(self.s['font'],'字体'))
                run.find(f'{{{A}}}t').text=value
                para.append(run)
        self.shapes.append(ET.tostring(node,encoding='unicode'))

    def shape(self,role,box,fill='FFFFFF',alpha=100000,typ='rect',line=None):
        x,y,w,h=rect(box)
        guard(typ in ('rect','roundRect','ellipse','rightArrow','leftArrow','upArrow','downArrow','triangle','diamond'),'不支持的原生形状')
        guard(type(alpha) is int and 0<=alpha<=100000,'填充透明度无效')
        border=f'<a:solidFill><a:srgbClr val="{color(line)}"/></a:solidFill>' if line else '<a:noFill/>'
        self.shapes.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.next_id()}" name={quoteattr(safe(role))}/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
              f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
              f'<a:prstGeom prst="{typ}"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{color(fill)}"><a:alpha val="{alpha}"/></a:srgbClr></a:solidFill>'
              f'<a:ln w="19050">{border}</a:ln></p:spPr></p:sp>')

    def fig(self,key,frame,decor=False):
        f=self.s['figures'][key]
        guard(key not in self.used,'同页同一图片需用不同的登记名')
        path=resolve_file(self.book.base,f['file'])
        blob=path.read_bytes()
        ext,W,H=dims(blob)
        guard(W and H,'图像为空')
        sha=hashlib.sha256(blob).hexdigest()
        if f.get('sha256'):guard(sha==f['sha256'],'登记后的图像被改动 '+key)
        rect_f=rect(f.get('crop',[0,0,W,H]),W,H)
        fx,fy,fw,fh=rect_f
        x,y,w,h=rect(frame)
        if decor:
            guard(f.get('decorative') is True,'背景会被裁切。仅可使用明确标作 decorative 的装饰素材。数据图请改作 hero。')
            if fw/fh>w/h:
                new=fh*w/h
                fx+=(fw-new)/2;fw=new
            else:
                new=fw*h/w
                fy+=(fh-new)/2;fh=new
        else:
            k=min(w/fw,h/fh)
            x+=(w-fw*k)/2;y+=(h-fh*k)/2
            w=fw*k;h=fh*k
        l,t,r,b=[max(0,min(100000,round(v*100000))) for v in (fx/W,fy/H,1-(fx+fw)/W,1-(fy+fh)/H)]
        guard(l+r<100000 and t+b<100000,'裁区过小')
        media=f'ppt/media/{sha}.{ext}'
        self.book.assets[media]=blob
        self.links.append(('image','../media/'+media.split('/')[-1]))
        role=('panorama:' if decor else 'figure:')+key
        caption=safe(f.get('caption',''))
        alt=need(f.get('alt',caption or key),'图像说明')
        self.shapes.append(f'<p:pic><p:nvPicPr><p:cNvPr id="{self.next_id()}" name={quoteattr(role)} descr={quoteattr(alt)}/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
           f'<p:blipFill><a:blip r:embed="rId{1+len(self.links)}"/><a:srcRect l="{l}" t="{t}" r="{r}" b="{b}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
           f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
           f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:ln><a:noFill/></a:ln></p:spPr></p:pic>')
        mark=[]
        for num,mask in enumerate(f.get('masks',[]),1):
            guard(not decor,'背景不支持遮罩')
            mx,my,mw,mh=rect(mask,W,H)
            rect((mx-fx,my-fy,mw,mh),fw,fh)
            # PowerPoint rounds cropped images and shapes independently. Bleed by
            # one point only OUTSIDE a shared edge, never across additional data.
            x0,y0=x+(mx-fx)*w/fw,y+(my-fy)*h/fh
            x1,y1=x0+mw*w/fw,y0+mh*h/fh
            if mx==fx:x0=max(0,x0-1)
            if my==fy:y0=max(0,y0-1)
            if mx+mw==fx+fw:x1=min(960,x1+1)
            if my+mh==fy+fh:y1=min(540,y1+1)
            self.shape(f'mask:{key}:{num}',(x0,y0,x1-x0,y1-y0))
            mark.append(mask)
        self.used[key]=(tuple(map(emu,(x,y,w,h))),sha,(l,t,r,b),mark)
        desc=need(f['source'],'图源 '+key)
        if decor:desc+='（装饰性背景，居中取景）'
        elif 'crop' in f:desc+='（原图像素裁区 '+str(rect_f)+'）'
        if mark:desc+='（可移除白色编号遮罩 '+str(mark)+'）'
        self.credits.append(desc)
        return (x,y,w,h)

    def spread(self):
        s,p=self.s,self.p
        k=p['kind']
        if self.book.series:
            from data_cover import paint
            paint(self,self.book.series)
        elif s.get('background'):
            self.fig(s['background'],(0,0,960,329.4),True)
            if s.get('shade',0):
                self.shape('panorama-shade',(0,0,960,329.4),'071D40',s['shade'])
        else:
            self.shape('panorama-solid',(0,0,960,329.4),'103456')
        self.shapes.append((HERE/'assets'/'wave.xml').read_text('utf-8'))
        if k=='agenda':
            topics=p['topics']
            title=p['title']
            self.text('agenda-title',title,(60,328,840,43),best_pt(title,830,27),True,'center','102946')
            n=len(topics)
            dy=min(43,150/n)
            start=375+(150-dy*n)*.32
            guard(dy>=19,'单列目录不易读。请按一级章节组织，或用自定义排版。')
            for j,row in enumerate(topics,1):
                hot=p['section']==0 or j==p['section']
                self.text('chapter-'+str(j)+('-on' if hot else '-off'),row,(50,start+(j-1)*dy,860,dy),
                          best_pt(row,840,min(22,int(dy*.73)),14),hot,'center','101F34' if hot else '889AAE')
            return
        x=26 if s.get('hero') else 75
        w=552 if s.get('hero') else 810
        if k=='closing':
            self.text('thanks',s.get('thanks','谢谢'),(0,10 if self.book.series else 31,960,67),33,True,'center','FFFFFF')
        else:
            line='   ·   '.join(s[n] for n in ['date','place'] if s.get(n))
            self.text('event',line,(36,11,888,42),best_pt(line,880,21),True,'center','FFFFFF')
        if s.get('hero'):self.fig(s['hero'],(598,331,331,189))
        title=s['title']
        subtitle=s.get('subtitle')
        by=s.get('authors',[]) or ([s['presenter']] if s.get('presenter') else [])
        runs=[]
        for i,row in enumerate(by):
            who=row if isinstance(row,str) else row['name']
            if i:runs.append(('   ',False,False))
            runs.append((who,len(by)>1 and who==s.get('presenter'),False))
            if isinstance(row,dict) and row.get('marker'):runs.append((row['marker'],False,True))
        names=''.join(q[0] for q in runs)
        fields=[('authors',names,21,True,'000000'),('affiliation',s.get('affiliation'),17,False,'182D49'),
                ('email',s.get('email'),16,False,'235C92')]
        fields=[r for r in fields if r[1]]
        fontsize=best_pt(title,w,30,19)
        title_h=58 if fontsize*width_estimate(title)>w or '\n'in title else 47
        self.text('title',title,(x,325,w,title_h),fontsize,True,'center')
        if subtitle:self.text('subtitle',subtitle,(x,326+title_h,w,31),best_pt(subtitle,w,18,14),False,'center','132C44')
        first=330+title_h+(34 if subtitle else 0)
        step=min((522-first)/max(1,len(fields)),42)
        start=first+max(0,522-first-step*len(fields))*.36
        for j,(role,row,pt,bold,ink) in enumerate(fields):
            self.text(role,row,(x,start+j*step,w,step),best_pt(row,w,pt,14),bold,'center',ink,
                      runs=runs if role=='authors' else None)

    def heading(self):
        title=self.p['title']
        self.shapes.append(ox._academic_shapes(dict(line=True,cover=False,gradient=True,section=0)))
        self.text('title',title,(46,10,871,52),best_pt(title,862,30,21),True)
        self.text('page',str(self.no),(880,506,47,22),10,False,'right','254D89')

    def statements(self,frame,items,pt=21,each=False):
        x,y,w,h=frame
        guard(items,'正文缺少要点')
        props=[]
        for j,point in enumerate(items):
            row={'text':point} if isinstance(point,str) else point
            text=need(row['text'],'要点')
            bold=row.get('bold',each or row.get('role')=='claim' or (j==0 and row.get('role')!='detail'))
            arrow=row.get('arrow',bold and self.s.get('arrows',True))
            sz=row.get('size',pt if bold else pt-1)
            usable=w-(24 if arrow else 0)
            lines=sum(max(1,math.ceil(width_estimate(l)*sz*1.045/usable))for l in text.split('\n'))
            height=(lines*1.31+.26)*sz
            props.append((height,text,sz,bold,arrow))
        space=h-sum(r[0] for r in props)
        gap=min(32,max(8,space/max(1,len(items)-1)*.56))
        if each and len(items)>1:gap=max(8,space/(len(items)-.48))
        gap=0 if len(items)==1 else gap
        used=h-space+(len(items)-1)*gap
        guard(used<=h+3,f'第 {self.no} 页文字可能放不下。请把解释放备注、拆分证据或改版式。')
        top=y+max(0,h-used)/2
        for j,(height,text,sz,bold,arrow) in enumerate(props):
            self.text('claim-'+str(j+1),text,(x,top,w,height),sz,bold,arrow=arrow)
            top+=height+gap

    def scientific(self):
        self.heading()
        p=self.p
        items=p.get('points',[])
        if p['kind']=='summary':
            self.statements((82,98,806,386),items,24,True)
            return
        layout,keys=p['layout'],p.get('figures',[])
        if layout=='text':
            self.statements((82,99,806,380),items,23)
            return
        if layout=='custom':
            for j,z in enumerate(p['elements']):
                kind=z['kind'];frame=z['frame']
                role=z.get('name','element-'+str(j+1))
                if kind=='figure':self.fig(z['key'],frame)
                elif kind=='text':self.text(role,need(z['text'],'文字'),frame,z.get('size',20),z.get('bold',False),z.get('align','left'),z.get('color','000000'),z.get('arrow',False))
                elif kind=='shape':self.shape(role,frame,z.get('fill','EDF5FE'),z.get('alpha',100000),z.get('type','rect'),z.get('line'))
                else:raise ValueError('自定元素须为 figure、text 或 shape')
            guard(list(self.used)==keys,'自定页的 figures 与实际放图顺序不符')
            return
        if layout=='stack':
            # The large concept diagram is identical to its preceding pair slot.
            for j,(key,slot,cap_y) in enumerate(zip(keys,[(43,96,422,262),(495,83,422,145),(495,263,422,142)],[362,229,406])):
                self.fig(key,slot)
                caption=need(self.s['figures'][key].get('caption',''),key+' 图题')
                self.text('caption:'+key,caption,(slot[0],cap_y,slot[2],34 if not j else 29),
                          best_pt(caption,slot[2],20 if not j else 17,15),False,'center','101B29')
            self.statements((60,439,840,64),items,p.get('point_size',19))
            return
        dual=layout in ('stage','pair','formula-left')
        if dual:
            # Deliberately identical coordinates on first and second pages.
            slots=[(43,96,422,262),(495,96,422,262)]
            cap_y=362
            if p.get('formula'):
                slots[1]=(495,98,422,177)
                text=p['formula']
                self.text('equation',text,(490,282,432,62),best_pt(text,417,23,16),False,'center','102946')
            points=(506,104,393,276) if layout=='stage' else (60,403,840,97)
            if layout=='formula-left':
                eq=p['left_formula']
                widest=max(eq['text'].splitlines(),key=width_estimate)
                self.text('equation-left',eq['text'],(46,105,416,244),
                          best_pt(widest,392,26,16),False,'center','102946')
                self.text('formula-title',eq['caption'],(43,362,422,34),
                          best_pt(eq['caption'],422,20,16),False,'center','101B29')
                self.credits.append(eq['source'])
                slots=slots[1:]
        elif layout=='single':
            slots=[(42,98,480,333)]
            cap_y=439
            points=(559,108,355,330)
        else:
            slots=[(55,91,850,255)]
            cap_y=350
            points=(68,395,824,107)
        for i,key in enumerate(keys):
            x,y,w,h=self.fig(key,slots[i])
            left,_,width,_=slots[i]
            name=need(self.s['figures'][key].get('caption',''),key+' 图题')
            top=min(cap_y,y+h+6) if not dual else cap_y
            cap_pt=best_pt(name,width,20,16)
            self.text('caption:'+key,name,(left,top,width,34),cap_pt,False,'center','101B29')
        self.statements(points,items,p.get('point_size',21 if layout!='pair' else 20))

    def build(self):
        if self.p['kind'] in ('cover','agenda','closing'):self.spread()
        else:self.scientific()
        return f'<p:sld {NS}><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>{GROUP}'+''.join(self.shapes)+f'</p:spTree></p:cSld>{OVERRIDE}</p:sld>'

def paragraphs(text):
    return ''.join('<a:p><a:r><a:rPr lang="zh-CN" sz="1200"/><a:t>'+escape(s)+'</a:t></a:r></a:p>' for s in safe(text).split('\n'))

def notes(text):
    return (f'<p:notes {NS}><p:cSld><p:spTree>{GROUP}'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide"/><p:cNvSpPr/><p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
        '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Speaker notes"/><p:cNvSpPr txBox="1"/><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
        f'<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>{paragraphs(text)}</p:txBody></p:sp></p:spTree></p:cSld>{OVERRIDE}</p:notes>')

def stamp(t):
    return f'{t//60:02d}:{t%60:02d}'

def master():
    def shape(i,typ,y,h):
        idx=' idx="1"' if i==3 else ''
        return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{typ}"/><p:cNvSpPr/><p:nvPr><p:ph type="{typ}"{idx}/></p:nvPr></p:nvSpPr>'
                f'<p:spPr><a:xfrm><a:off x="457200" y="{y}"/><a:ext cx="5943600" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:sp>')
    return f'<p:notesMaster {NS}><p:cSld><p:spTree>{GROUP}'+shape(2,'sldImg',457200,3343275)+shape(3,'body',4000500,4572000)+f'</p:spTree></p:cSld>{ox.MAP}</p:notesMaster>'

class Book:
    def __init__(self,s,base):
        self.s=s
        self.pages=expand(s)
        self.base=Path(base).resolve()
        self.series=None
        if 'data_cover' in s:
            from data_cover import load_data
            guard(not s.get('background'),'数据题图与满幅背景各选其一')
            self.series=load_data(s['data_cover'], self.base)
        self.assets={}
        self.rows=[]

    def generate(self):
        generated=[]
        prev={}
        elapsed=0
        self.rows=[]
        for n,p in enumerate(self.pages,1):
            item=Page(self,n,p)
            try:
                xml=item.build()
                ET.fromstring(xml)
            except (KeyError,TypeError,ValueError) as e:
                raise ValueError(f"页 {n}「{p['title']}」 {e}") from e
            holds=list(p.get('hold',[]))
            if n>1 and self.pages[n-2].get('layout')=='stage':
                holds.append(p['figures'][0])
            for key in holds:
                guard(prev[key]==item.used[key],f'第{n}页共享图的内容、裁切或位置发生变化 '+key)
            prev=item.used
            credits=list(dict.fromkeys(v for v in [p.get('source'),*item.credits] if v))
            note=stamp(elapsed)+'–'+stamp(elapsed+p['seconds'])+'\n'+p['notes']
            if credits:note+='\n\n来源与图示\n'+'\n'.join(credits)
            elapsed+=p['seconds']
            self.rows.append({'page':n,'kind':p['kind'],'title':p['title'],'time_end':elapsed,
                              'figures':list(item.used),'hold':list(dict.fromkeys(holds))})
            generated.append(dict(xml=xml,theme=THEME,notes=note,links=item.links))
        with zipfile.ZipFile(io.BytesIO(ox.export(generated))) as z:
            parts={name:z.read(name)for name in z.namelist()}
        parts.update(self.assets)
        parts['ppt/notesMasters/notesMaster1.xml']=master()
        # Mirror the workbench's separate notes theme, required by PowerPoint.
        parts['ppt/theme/notesTheme.xml']=parts['ppt/theme/theme1.xml']
        parts['ppt/notesMasters/_rels/notesMaster1.xml.rels']=ox.relationships(('theme','../theme/notesTheme.xml'))
        types=''.join(f'<Default Extension="{ext}" ContentType="image/{mime}"/>' for ext,mime in [('png','png'),('jpg','jpeg')])
        types+='<Override PartName="/ppt/theme/notesTheme.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        types+=f'<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="{CT}notesMaster+xml"/>'
        links=[('slideMaster','slideMasters/slideMaster1.xml')]
        for n,row in enumerate(generated,1):
            links.append(('slide',f'slides/slide{n}.xml'))
            parts[f'ppt/slides/_rels/slide{n}.xml.rels']=ox.relationships(('slideLayout','../slideLayouts/slideLayout1.xml'),*row['links'],('notesSlide',f'../notesSlides/notesSlide{n}.xml'))
            parts[f'ppt/notesSlides/notesSlide{n}.xml']=notes(row['notes'])
            parts[f'ppt/notesSlides/_rels/notesSlide{n}.xml.rels']=ox.relationships(('notesMaster','../notesMasters/notesMaster1.xml'),('slide',f'../slides/slide{n}.xml'))
            types+=f'<Override PartName="/ppt/notesSlides/notesSlide{n}.xml" ContentType="{CT}notesSlide+xml"/>'
        links.append(('notesMaster','notesMasters/notesMaster1.xml'))
        parts['ppt/_rels/presentation.xml.rels']=ox.relationships(*links)
        parts['ppt/presentation.xml']=parts['ppt/presentation.xml'].decode().replace('<p:sldIdLst>',f'<p:notesMasterIdLst><p:notesMasterId r:id="rId{len(links)}"/></p:notesMasterIdLst><p:sldIdLst>')
        parts['[Content_Types].xml']=parts['[Content_Types].xml'].decode().replace('</Types>',types+'</Types>')
        return pack(parts)
