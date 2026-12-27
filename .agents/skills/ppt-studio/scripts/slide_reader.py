"""Read DrawingML independently of the authoring app's object names."""
import re
from ooxml import P, A

NS = {'p':P, 'a':A}
MANUAL = re.compile(r'^\s*[➤➢➣►▶→➔➜Ø\uf0d8]')
TITLES = ('title','ctrTitle')
META = ('dt','ftr','sldNum','hdr')
ARROWS = set('➢➤➣➜➔→▶►')

def text(node):
    return ''.join(k.text or '' for k in node.iter('{'+A+'}t'))

def find(node, path):
    return None if node is None else node.find(path, NS)

def first(seq):
    return next((x for x in seq if x is not None),None)

def tag(e):
    return e.tag.rsplit('}',1)[-1]

def placeholder(sh):
    return find(sh,'p:nvSpPr/p:nvPr/p:ph')

def parents(shape, layout, master):
    ph=placeholder(shape)
    if ph is None:
        return '',[],[]
    kind=ph.get('type')
    idx=ph.get('idx','0')
    chain=[]
    for source in (layout,master):
        if source is None:
            continue
        options=[]
        for sh in source.findall('.//p:sp',NS):
            ref=placeholder(sh)
            if ref is None:
                continue
            role=ref.get('type','obj')
            if source is layout:
                if ref.get('idx','0')!=idx:
                    continue
            elif (role!=kind and not (role in TITLES and kind in TITLES)
                  and not (kind in ('obj','subTitle','body') and role=='body')):
                continue
            options.append((role,sh))
        if options:
            role,sh=next((o for o in options if o[0]==kind),options[0])
            chain.append(sh)
            kind=kind or role
    kind=kind or 'obj'
    root='titleStyle' if kind in TITLES else ('otherStyle' if kind in META else 'bodyStyle')
    return kind,chain,[find(master,'p:txStyles/p:'+root)]

def transform(sh):
    xfrm=first([find(sh,'p:spPr/a:xfrm'),find(sh,'p:xfrm'),find(sh,'p:grpSpPr/a:xfrm')])
    off,ext=find(xfrm,'a:off'),find(xfrm,'a:ext')
    if off is None or ext is None:
        return None
    return tuple(int(e.get(k,'0')) for e,k in [(off,'x'),(off,'y'),(ext,'cx'),(ext,'cy')])

def objects(tree, layout, master, world=(0,0,1,1)):
    """Resolve group coordinates and layout placeholders in slide EMUs."""
    dx,dy,sx,sy=world
    for sh in tree:
        name=tag(sh)
        if name=='grpSp':
            frame=transform(sh)
            org=find(sh,'p:grpSpPr/a:xfrm/a:chOff')
            size=find(sh,'p:grpSpPr/a:xfrm/a:chExt')
            child=world
            if frame and org is not None and size is not None:
                x,y,w,h=frame
                rx=w/(int(size.get('cx')) or w or 1)
                ry=h/(int(size.get('cy')) or h or 1)
                child=(dx+sx*(x-rx*int(org.get('x'))),dy+sy*(y-ry*int(org.get('y'))),sx*rx,sy*ry)
            yield from objects(sh,layout,master,child)
            continue
        if name not in ('sp','pic','graphicFrame','cxnSp'):
            continue
        kind,chain,styles=parents(sh,layout,master)
        frame=first(transform(v) for v in [sh]+chain)
        if frame:
            x,y,w,h=frame
            frame=[round(dx+sx*x),round(dy+sy*y),round(sx*w),round(sy*h)]
        yield sh,frame,kind,[find(v,'p:txBody/a:lstStyle') for v in [sh]+chain]+styles

def palette(theme, master, layout, slide):
    scheme=find(theme,'a:themeElements/a:clrScheme')
    colors={}
    if scheme is not None:
        for item in scheme:
            if len(item):
                colors[tag(item)]=item[0].get('lastClr') or item[0].get('val')
    for obj in (master,layout,slide):
        mapping=first([find(obj,'p:clrMap'),find(obj,'p:clrMapOvr/a:overrideClrMapping')])
        if mapping is not None:
            colors.update({k:colors.get(v) for k,v in mapping.items()})
    return colors

def color(el,colors):
    if el is None or not len(el):
        return None
    c=el[0]
    if len(c):
        return None  # brightness and tint require looking at the actual projection
    if tag(c)=='schemeClr':
        return colors.get(c.get('val'))
    return c.get('lastClr') or c.get('val')

def bullets(pp):
    return [n for n in pp if tag(n) in ('buChar','buNone','buAutoNum','buBlip')]

def paragraph(el, shape, styles, colors, index):
    para=find(el,'a:pPr')
    lvl=int(para.get('lvl','0')) if para is not None else 0
    pp=[para]
    for st in styles:
        pp.extend([find(st,'a:lvl%dpPr'%(lvl+1)),find(st,'a:defPPr')])
    pp=[x for x in pp if x is not None]
    bullet=next((bullets(p) for p in pp if bullets(p)),[])
    symbol=bullet[0].get('char','') if len(bullet)==1 else ''
    font=first(n for p in pp for n in p if tag(n) in ('buFont','buFontTx'))
    face=font.get('typeface','').strip() if font is not None else ''
    wing=face.lower()=='wingdings'
    valid=(wing and symbol in ('Ø','\uf0d8')) or (symbol in ARROWS and not wing)
    base=[find(p,'a:defRPr') for p in pp]
    props=[]
    for run in el:
        if tag(run) not in ('r','fld') or not text(run).strip():
            continue
        chain=[v for v in [find(run,'a:rPr')]+base if v is not None]
        def prop(attr):
            return first(v.get(attr) for v in chain)
        fill=first(n for v in chain for n in v if tag(n).endswith('Fill'))
        if fill is None:
            fill=find(shape,'p:style/a:fontRef')
        props.append((prop('b') in ('true','1','on'),color(fill,colors)=='000000',
                      int(prop('sz') or 0)))
    value=text(el).strip()
    return dict(index=index,text=value,bullet=symbol,bullet_font=face,
                native_arrow=valid,typed=bool(MANUAL.search(value)),
                listed=bool(bullet and tag(bullet[0])!='buNone'),
                bold=bool(props) and all(t[0] for t in props),
                black=bool(props) and all(t[1] for t in props),
                size=max([t[2] for t in props] or [0]))

def role_info(shape, ident, kind, styles, colors, frame):
    rows=[paragraph(el,shape,styles,colors,i)
          for i,el in enumerate(shape.findall('p:txBody/a:p',NS),1) if text(el).strip()]
    if rows:
        return dict(name=ident,placeholder=kind,box=frame,rows=rows)

def title_key(frames,w,h):
    eligible=[it for it in frames if it['placeholder'] not in META]
    if not eligible:
        return None
    def score(it):
        name,ph=it['name'],it['placeholder']
        row=it['rows'][0]
        x,y,width,height=it['box'] or (0,h,0,0)
        return (ph in TITLES, name in ('title','agenda-title'), y<h*.24,
                not row['listed'] and not row['typed'],row['size'], -y,width)
    return max(eligible,key=score)['name']

def flaws(row):
    defects=[]
    if not row['native_arrow']:
        defects.append('缺少原生箭头或符号与字体不匹配')
    if row['typed']:
        defects.append('正文带有手打箭头')
    if not row['bold']:
        defects.append('未确认整条加粗')
    if not row['black']:
        defects.append('未确认整条纯黑')
    return defects

def candidates(frames,heading,title):
    """Unauthored evidence is provisional. A reader confirms whether it is a claim."""
    out=[]
    summary=bool(re.search(r'总结|小结|结论|conclusions?|summary',title,re.I))
    for it in frames:
        name,ph=it['name'],it['placeholder']
        if name==heading or ph in TITLES+META+('subTitle',) or name.startswith(('caption:', 'chapter-')):
            continue
        for r in it['rows']:
            phrase=r['text']
            if re.match(r'^(?:图\s*\d|fig\.?\s*\d|来源|参考文献|doi:|https?://)',phrase,re.I):
                continue
            why=None
            if r['listed'] or r['typed']:
                why='项目符号'
            elif summary or ph in ('body','obj') or len(it['rows'])>1:
                why='结论区或正文列表'
            elif name.startswith('claim-') or r['bold'] and len(phrase)>=6 or phrase.endswith(('。','！','.')):
                why='正文陈述'
            out.append(dict(shape=name,paragraph=r['index'],text=phrase,basis=why or '未分类文字',
                            problems=flaws(r)))
    return out

def comparison(page):
    """Preserve duplicate objects. Ignore language-dependent names and shape IDs."""
    def txt(items):
        return sorted((repr(v),repr(page['positions'].get(k))) for k,v in items.items())
    return dict(text=sorted(page['text'].values()),pictures=txt(page['pictures']),
                positions=sorted((repr(v),page['text'].get(k,'')) for k,v in page['positions'].items()),
                paragraphs=txt(page['paragraphs']),**{key:page[key] for key in
                ('notes','tables','charts','hidden','timing')})
