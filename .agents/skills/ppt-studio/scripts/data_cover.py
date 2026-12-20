"""Draw an optional, transparent-to-audit data header using supplied CSV samples."""
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import io
import math
from pathlib import Path
import re

def load_data(cfg, base):
    from native import guard, need, inside, width_estimate
    name=need(cfg['file'],'数据文件')
    guard(':' not in name and not name.startswith(('/','\\','~')) and '..' not in re.split(r'[/\\]', name),
          '数据文件须在本次计划目录内')
    path=(base/name).resolve()
    guard(inside(path,base) and path.suffix.lower()=='.csv','只接受本次计划内的 CSV 文件')
    buf=path.read_bytes()
    sha=hashlib.sha256(buf).hexdigest()
    if cfg.get('sha256'):
        guard(sha==cfg['sha256'],'题图数据文件被改动，请核准新数据后同步正文')
    src=need(cfg['source'],'题图数据出处')
    title=need(cfg['caption'],'题图说明')
    guard(width_estimate(title)*16<860,'缩短题图说明')
    cx,cy=need(cfg['x'],'自变量列'),need(cfg['y'],'响应列')
    table=csv.DictReader(io.StringIO(buf.decode('utf-8-sig'),newline=''),strict=True)
    keys=table.fieldnames or []
    guard(len(keys)==len(set(keys)) and cx in keys and cy in keys and cx!=cy,'数据列名重复或缺失')
    xunit=need(cfg['x_unit'],'输入单位')
    yunit=need(cfg['y_unit'],'输出单位')
    data=[]
    for row in table:
        guard(row.get(cx) and row.get(cy) and None not in row,'题图数据行缺失或错位')
        xx=row[cx].strip()
        yy=row[cy].strip()
        try:
            x,y=float(Decimal(xx)),float(Decimal(yy))
        except (ValueError, InvalidOperation,OverflowError):
            raise ValueError('题图只能选取数值列，缺测不能自行补零')from None
        guard(math.isfinite(x) and math.isfinite(y),'不能用非有限数作图')
        guard(not data or x>data[-1][0],'题图横轴需严格递增。回扫、非单值数据请用原图，不能重排扫描顺序。')
        data.append((x,y,xx+' '+xunit,yy+' '+yunit))
    guard(len(data)>1,'题图至少需要两个点')
    xlo,xhi=data[0][0],data[-1][0]
    ylo,yhi=min(v[1] for v in data),max(v[1] for v in data)
    guard(math.isfinite(xhi-xlo) and math.isfinite(yhi-ylo),'超出显示精度，请换算单位')
    pts=[]
    for x,y,xlabel,ylabel in data:
        xx=102+756*((x-xlo)/(xhi-xlo))
        yy=147 if ylo==yhi else 176-66*((y-ylo)/(yhi-ylo))
        half=6+max(8*width_estimate(xlabel),9*width_estimate(ylabel))
        guard(half<=72 and (not pts or xx-pts[-1][0]>max(40,half+pts[-1][-1])),
              '题图标注太密。保留原图在正文，改用主题背景。不要悄悄抽取数据点。')
        pts.append((xx,yy,xlabel,ylabel,half))
    return dict(pts=pts,caption=title,credit=f'{src} · {Path(name).name} · {cx} / {cy} · {len(data)} 个点按原始值绘制，连线仅引导视线。')

def paint(page,info):
    from native import emu
    page.shape('panorama-solid',(0,0,960,329.4),'103456')
    old='<a:solidFill><a:srgbClr val="103456"><a:alpha val="100000"/></a:srgbClr></a:solidFill>'
    new=('<a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="0A233F"/></a:gs>'
         '<a:gs pos="100000"><a:srgbClr val="104C73"/></a:gs></a:gsLst>'
         '<a:lin ang="4800000" scaled="1"/></a:gradFill>')
    page.shapes[-1]=page.shapes[-1].replace(old,new,1)
    pts=info['pts']
    for j,(p,q) in enumerate(zip(pts,pts[1:])):
        x,y=p[:2]
        u,v=q[:2]
        flip=' flipV="1"' if v<y else ''
        for k,(w,alpha) in enumerate([(19,3900),(8,9200),(2.5,100000)]):
            page.shapes.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{page.next_id()}" name="series-line-{j}-{k}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
                f'<p:spPr><a:xfrm{flip}><a:off x="{emu(x)}" y="{emu(min(y,v))}"/><a:ext cx="{emu(u-x)}" cy="{emu(abs(v-y))}"/></a:xfrm>'
                f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:noFill/><a:ln w="{emu(w)}" cap="rnd"><a:solidFill>'
                f'<a:srgbClr val="61D9FB"><a:alpha val="{alpha}"/></a:srgbClr></a:solidFill></a:ln></p:spPr></p:sp>')
    for j,(x,y,label,val,_) in enumerate(pts):
        for k,(r,c,a) in enumerate([(14,'5BD5FF',15000),(8,'8BE7FC',100000),(5.5,'124275',100000),(3,'FFFFFF',100000)]):
            page.shape(f'series-{j}-ring-{k}',(x-r,y-r,r*2,r*2),c,a,'ellipse')
        page.text(f'series-x-{j}',label,(x-74,y-41,148,26),16,False,'center','B4DEED')
        page.text(f'series-y-{j}',val,(x-74,y+12,148,28),18,True,'center','FFFFFF')
    page.text('series-caption',info['caption'],(32,215,896,25),16,False,'right','CBE8F8')
    page.credits.append(info['credit'])
