"""Bind changed slides to new observations without storing private text in the history."""
from pathlib import Path
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from native import guard,need,read_spec

def digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,
                         separators=(',',':')).encode('utf-8')).hexdigest()

def normalized(value):
    string=unicodedata.normalize('NFKC',value).casefold()
    return re.sub(r'[\W_]+','',string)

def fingerprint(page,png):
    # Compare what was shown or said. Renaming an object does not change the talk.
    return digest([png,page['note_lines'],page['hidden'],page['timing'],
                   list(page['paragraphs'].values()),
                   sorted(digest([p['sha256'],p['crop'],p['box'],p.get('alt','')])
                          for p in page['pictures'].values())])

def scenes(form):
    return {x['page']:x.get('observation','') for g in form['cuts']['groups'] for x in g['screens']}

def receipt(form):
    obs=scenes(form)
    return dict(format='ppt-proof/1',brief_sha256=form['brief_sha256'],bundle=form['cuts']['bundle'],
                pages=[dict(page=row['page'],fingerprint=row.get('fingerprint',''),
                            seen=digest(normalized(need(row['observation'],'上一轮缺逐页依据'))),
                            screen=digest(normalized(obs.get(row['page'],'') or '')))
                       for row in form['pages']])

def baseline(data):
    if data.get('format') in ('ppt-review/2','ppt-review/3'):
        return receipt(data)
    result=data.get('receipt',data)
    guard(result.get('format')=='ppt-proof/1' and result.get('pages'),'需要上轮完整评审单或复核结果')
    return result

def mark(form,old):
    form['previous']=digest(old) if old else None
    prior={row['page']:row for row in old['pages']} if old else {}
    for row in form['pages']:
        if not old:
            row['revision']='first'
        elif row['page'] not in prior:
            row['revision']='added'
        elif row['fingerprint']!=prior[row['page']]['fingerprint']:
            row['revision']='changed'
        else:
            row['revision']='unchanged'
    return form

def validate(expected,result,old):
    guard(expected.get('previous')==result.get('previous')==(digest(old) if old else None),
          '缺少或更换了上轮依据。请按同一任务和 --previous 重新生成评审单')
    seen={p['seen'] for p in old['pages']} if old else set()
    earlier={p['screen'] for p in old['pages']} if old else set()
    screens=scenes(result)
    for row,ref in zip(result['pages'],expected['pages']):
        i=ref['page']
        guard(all(ref[k]==row.get(k) for k in ('fingerprint','revision')),
              f'第{i}页的画面、讲稿或修改标记与版本不符')
        if ref['revision'] not in ('changed','added'):
            continue
        obs=normalized(need(row['observation'],f'第{i}页需要新的观察证据'))
        after=normalized(need(row.get('change_evidence',''),f'第{i}页必须依据新实页说明具体改动与复查结果'))
        guard(obs and after and digest(obs) not in seen and digest(after) not in seen and obs!=after,
              f'第{i}页改动后复用了旧证据或重复填写，请重新读图说明新的可见依据')
        if i in screens and screens[i]:
            guard(digest(normalized(screens[i])) not in earlier,
                  f'第{i}页切页证据沿用旧稿，请核实本屏与相邻页的变化')

class History:
    """Only a task-local hash receipt. No global account, database or cross-project state."""
    def __init__(self,brief,form,previous):
        file=Path(brief).resolve()
        # A planner may refine the same brief while fixing a slide. Keep the lineage
        # stable across edits to that file. A renamed brief uses --previous.
        self.path=file.parent/'.ppt-studio'/('review-'+digest(os.path.normcase(file.name))+'.json')
        guard(not self.path.parent.is_symlink() and not self.path.is_symlink(),'不从链接读取复核记录')
        self.last=read_spec(self.path) if self.path.is_file() else {}
        self.version=form['cuts']['bundle']
        old=self.last.get('current')
        if old and old.get('bundle')==self.version:
            old=self.last.get('parent')
        if previous:
            override=baseline(read_spec(previous))
            guard(override['bundle']!=self.version,'--previous 需要上一个不同的版本')
            if old:
                guard(override==old,'指定的历史记录与本任务上次复核不一致，防止跳过上一轮')
            old=override
        self.old=old
        mark(form,old)

    def record(self,current):
        guard(not self.path.parent.is_symlink() and not self.path.is_symlink(),'不在链接中保存复核记录')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=self.path.parent,suffix='.tmp')
        try:
            with os.fdopen(fd,'w',encoding='utf8') as f:
                json.dump(dict(parent=self.old,current=current),f,indent=2)
            guard((read_spec(self.path) if self.path.exists() else {})==self.last,
                  '另一轮正在复核同一任务，重新读取上一轮依据后再提交')
            os.replace(name,self.path)
        finally:
            Path(name).unlink(missing_ok=True)
