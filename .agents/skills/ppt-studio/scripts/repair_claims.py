"""Surgical paragraph edits on a copy of a reviewed, unsigned third-party PPTX."""
from io import BytesIO
from zipfile import ZipFile
from xml.parsers import expat
from xml.etree import ElementTree as ET
import hashlib
import re
from native import guard
from ooxml import P,A,set_arrow_bullet
import audit
from slide_reader import NS,flaws,text,tag

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def paragraph_ranges(raw):
    # Locate the exact byte range of each text paragraph. Rewriting an entire slide
    # with ElementTree can lose namespace aliases in third-party extensions.
    parser=expat.ParserCreate(namespace_separator=' ')
    stack=[]
    inside=False
    found={}
    def start(name,attrs):
        nonlocal inside
        stack.append(name)
        if name==P+' sp':
            inside={'id':None,'n':0}
        elif inside and name==P+' cNvPr':
            inside['id']=attrs.get('id')
        elif inside and stack[-3:]==[P+' sp',P+' txBody',A+' p']:
            inside['n']+=1
            inside['start']=parser.CurrentByteIndex
    def end(name):
        nonlocal inside
        if name==P+' sp':
            inside=False
        if inside and stack[-3:]==[P+' sp',P+' txBody',A+' p']:
            pos=parser.CurrentByteIndex
            if raw[pos:pos+2]==b'</':
                found[inside['id'],inside['n']]=(inside['start'],raw.index(b'>',pos)+1)
        stack.pop()
    parser.StartElementHandler=start
    parser.EndElementHandler=end
    parser.Parse(raw,True)
    return found

def update(para):
    guard(all(n.tag.startswith('{'+A+'}') and tag(n) not in
              ('br','fld','extLst','hlinkClick','hlinkMouseOver') for n in para.iter()),
          '公式、软换行、链接或扩展格式需要在编辑器中核实，未修改文件')
    runs=[r for r in para.findall('a:r',NS) if text(r).strip()]
    guard(runs,'没有可安全修改的常规文本')
    # Remove only unambiguous ornamental prefixes, never delete an equation symbol.
    first=runs[0].find('a:t',NS)
    first.text=re.sub(r'^\s*[➤➢➣\uf0d8]\s*','',first.text,count=1)
    set_arrow_bullet(para)
    for run in runs:
        props=run.find('a:rPr',NS)
        if props is None:
            props=ET.Element('{'+A+'}rPr')
            run.insert(0,props)
        props.set('b','1')
        for child in list(props):
            if tag(child).endswith('Fill'):props.remove(child)
        fill=ET.Element('{'+A+'}solidFill')
        ET.SubElement(fill,'{'+A+'}srgbClr',val='000000')
        props.insert(int(len(props)>0 and tag(props[0])=='ln'),fill)
    para.tail=None
    return ET.tostring(para,encoding='utf-8')

def revise(payload,review):
    report=audit.inspect(payload)
    guard(not report['issues'],'请先核实来稿结构')
    guard(review.get('source')=='external' and review.get('deck_sha256')==sha(payload),
          '只接受对应原始文件的第三方逐页评审，请重新准备')
    guard(len(review['pages'])==report['count'],'缺少逐页评审')
    changes=[]
    edits={}
    with ZipFile(BytesIO(payload)) as z:
        guard(not any(f.lower().startswith('_xmlsignatures/') for f in z.namelist()),
              '带签名的文件需作者在原工具中另存')
        for page,rated in zip(report['pages'],review['pages']):
            rows=rated['conclusions']
            guard(rated['page']==page['page'] and len(rows)==len(page['candidates']),'评审缺项或页序改变')
            part=page['part']
            targets=[]
            for row,actual in zip(rows,page['candidates']):
                guard(all(row.get(k)==v for k,v in actual.items()),'原始段落与评审不符')
                guard(row.get('role') in ('claim','detail','pending'),'须先标注各段用途')
                if row['role']=='claim' and actual['problems']:
                    targets.append(actual)
            if not targets:
                continue
            raw=z.read(part)
            guard(b'\0' not in raw[:80],'仅自动修复常规 UTF-8 XML')
            ranges=paragraph_ranges(raw)
            root=ET.fromstring(raw)
            items={sh.find('p:nvSpPr/p:cNvPr',NS).get('id'):sh for sh in root.findall('.//p:sp',NS)}
            replacements=[]
            for item in targets:
                name,n=item['shape'],item['paragraph']
                ident=next(k for k,v in page['objects'].items() if v['name']==name)
                before=next(r for r in page['paragraphs'][name] if r['index']==n)
                para=items[ident].findall('p:txBody/a:p',NS)[n-1]
                start,end=ranges[ident,n]
                new=update(para)
                replacements.append((start,end,new))
                changes.append(dict(page=page['page'],part=part,shape=name,id=ident,paragraph=n,
                                    before=before,reason=item['problems'],before_sha256=sha(raw[start:end]),
                                    after_sha256=sha(new)))
            for start,end,new in sorted(replacements,reverse=True):
                raw=raw[:start]+new+raw[end:]
            edits[part]=raw
        if not edits:return payload,[]
        stream=BytesIO()
        with ZipFile(stream,'w')as dst:
            dst.comment=z.comment
            for info in z.infolist():
                dst.writestr(info,edits[info.filename] if info.filename in edits else z.read(info))
    result=stream.getvalue()
    after=audit.inspect(result)
    guard(not after['issues'] and after['count']==report['count'],'修改后文件结构异常')
    for entry in changes:
        row=next(r for r in after['pages'][entry['page']-1]['paragraphs'][entry['shape']]
                 if r['index']==entry['paragraph'])
        guard(not flaws(row),'箭头含义或样式待核，未另存。请在编辑器中核实该段落')
        entry['after']=row
    return result,changes
