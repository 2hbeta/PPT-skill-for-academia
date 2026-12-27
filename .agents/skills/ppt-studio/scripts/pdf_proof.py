"""Check a PDF against the ordered, already-bound slide PNGs. No model calls."""
import hashlib
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib


def _sha(file):
    digest=hashlib.sha256()
    with file.open('rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''):
            digest.update(part)
    return digest.hexdigest()


def _frames(folder,count):
    images=[_sha(folder/f'slide-{i}.png') for i in range(1,count+1)]
    return hashlib.sha256(''.join(images).encode('ascii')).hexdigest()


def _rgb_png(file):
    """Decode the 8-bit, non-interlaced RGB and palette PNGs from the renderers."""
    raw=file.read_bytes()
    if not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('实页不是 PNG')
    w,h,depth,kind,c,f,interlaced=struct.unpack('>IIBBBBB',raw[16:29])
    if not (depth==8 and kind in (2,3) and not (c or f or interlaced)
            and w>=80 and h>=45 and w*h<=16000000):
        raise ValueError('需要常规 RGB 或调色板实页 PNG')
    palette=b''
    stream=bytearray()
    i=8
    while i<len(raw):
        length,tag=struct.unpack('>I4s',raw[i:i+8])
        part=raw[i+8:i+8+length]
        if tag==b'IDAT': stream.extend(part)
        if tag==b'PLTE': palette=part
        if tag==b'tRNS': raise ValueError('带透明通道的实页需单独核对')
        i+=length+12
    step=3 if kind==2 else 1
    width=w*step
    size=h*(1+width)
    reader=zlib.decompressobj()
    scan=reader.decompress(stream,size+1)
    if len(scan)!=size or not reader.eof:
        raise ValueError('PNG 行数据异常')
    above=bytes(width)
    rows=[]
    for i in range(0,size,width+1):
        code=scan[i]
        row=scan[i+1:i+width+1]
        if code:
            if code>4: raise ValueError('PNG 过滤方式无效')
            row=bytearray(row)
            for x,val in enumerate(row):
                a=row[x-step] if x>=step else 0
                b=above[x]
                if code==1: pred=a
                elif code==2: pred=b
                elif code==3: pred=(a+b)//2
                else:
                    c=above[x-step] if x>=step else 0
                    da,db,dc=abs(b-c),abs(a-c),abs(a+b-2*c)
                    pred=a if da<=db and da<=dc else b if db<=dc else c
                row[x]=(val+pred)&255
        rows.append(row)
        above=row
    pixels=b''.join(rows)
    if kind==3:
        if len(palette)<3*(1+max(pixels)): raise ValueError('PNG 调色板异常')
        return w,h,[pixels.translate(palette[k::3].ljust(256,b'\0')) for k in range(3)]
    return w,h,[pixels[k::3] for k in range(3)]


def _signature(w,h,channels):
    # Block means reduce the effects of antialiasing and tiny font offsets.
    xs=[round(x*w/80) for x in range(81)]
    ys=[round(y*h/45) for y in range(46)]
    values=[]
    for ch in channels:
        for top,bottom in zip(ys,ys[1:]):
            sums=list(map(sum,zip(*(ch[i*w:i*w+w] for i in range(top,bottom)))))
            values.extend(sum(sums[x:r])/((r-x)*(bottom-top)) for x,r in zip(xs,xs[1:]))
    return values


def _pdf_page(file):
    data=file.read_bytes()
    head=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\r?\n',data)
    if not head: raise ValueError('无法读取 PDF 实页')
    w,h=map(int,head.groups())
    pixels=data[head.end():]
    if len(pixels)!=3*w*h or w<80 or h<45: raise ValueError('PDF 实页尺寸异常')
    return w,h,[pixels[k::3] for k in range(3)]


def _visual(folder,pdf,count):
    renderer=shutil.which('pdftoppm')
    if not renderer: return dict(status='pending',reason='缺少 pdftoppm，PDF 逐页画面待核')
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([renderer,'-l',str(count+1),'-scale-to','800',str(pdf.resolve()),'page'],
                       cwd=tmp,check=True,timeout=180,capture_output=True)
        files=sorted(Path(tmp).glob('page-*.ppm'),key=lambda f:int(f.stem.split('-')[-1]))
        if len(files)!=count:
            return dict(status='revise',reason=f'PDF 需要 {count} 页，实测 '
                        +('至少 ' if len(files)>count else '')+f'{len(files)} 页',pages=len(files))
        refs=[]
        ratios=[]
        issues=[]
        ambiguous=[]
        for i in range(1,count+1):
            w,h,colors=_rgb_png(folder/f'slide-{i}.png')
            ratios.append(w/h)
            refs.append(_signature(w,h,colors))
        for i,page in enumerate(files,1):
            w2,h2,colors=_pdf_page(page)
            sig=_signature(w2,h2,colors)
            errors=[math.dist(sig,ref)/math.sqrt(len(sig)) for ref in refs]
            best=errors.index(min(errors))+1
            own=errors[i-1]
            # Demand a substantially better match for another slide before
            # declaring a swap. Do not certify nearly identical alternatives.
            if best!=i and own-errors[best-1]>.2:
                issues.append(dict(page=i,closest=best,reason='该页更匹配另一张 PPT 画面'))
            elif own>6 or abs(w2/h2/ratios[i-1]-1)>.01:
                issues.append(dict(page=i,reason='PDF 画面或宽高比与 PPT 实页差异过大'))
            elif any(j!=i and error<=own+.2 for j,error in enumerate(errors,1)):
                ambiguous.append(i)
        if issues: return dict(status='revise',reason='PDF 实页与放映顺序或画面不符',issues=issues)
        if ambiguous: return dict(status='pending',reason='相似画面无法可靠区分页序，请对照实页',ambiguous=ambiguous)
        return dict(status='pass',method='ordered-rgb-v1',checked=count)


def make_proof(folder:Path,pdf:Path,count:int)->dict:
    """For simultaneous exports only. Preserve uncertainties, never infer a pass."""
    if not pdf.is_file() or pdf.is_symlink():
        return dict(status='revise',reason='PDF 缺失或路径无效')
    result=dict(pages=count)
    try:
        result.update(sha256=_sha(pdf),frames_sha256=_frames(folder,count))
        result.update(_visual(folder,pdf,count))
        if result['sha256']!=_sha(pdf) or result['frames_sha256']!=_frames(folder,count):
            result.update(status='revise',reason='核查过程中 PDF 或实页已变化')
    except (OSError,ValueError,struct.error,zlib.error,subprocess.SubprocessError) as exc:
        result.update(status='pending',reason=f'无法核对 PDF 实页，需重渲染或逐页确认（{type(exc).__name__}）')
    return result


def verify(folder:Path,pdf:Path,count:int,proof:dict|None)->dict:
    """Use a verified render receipt, otherwise compare every delivered page."""
    if proof is not None:
        try:
            if (not isinstance(proof,dict) or not pdf.is_file() or pdf.is_symlink()
                    or proof.get('sha256')!=_sha(pdf) or proof.get('pages')!=count):
                return dict(status='revise',reason='交付 PDF 与本次渲染记录的摘要或页数不符，请重新导出')
            if proof.get('status')=='pass' and proof.get('method')=='ordered-rgb-v1' and proof.get('checked')==count:
                if proof.get('frames_sha256')!=_frames(folder,count):
                    return dict(status='revise',reason='PDF 验证时的实页与本次不符，请重新导出')
                return dict(proof,receipt=True)
        except OSError:
            return dict(status='pending',reason='无法读取交付 PDF 或实际渲染页，请核实文件')
    return make_proof(folder,pdf,count)
