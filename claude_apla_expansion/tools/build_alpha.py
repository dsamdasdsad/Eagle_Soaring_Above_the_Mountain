"""Build a local, non-debug TFR submod archive. Never change the launcher."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import re, hashlib
root=Path(__file__).resolve().parents[1]
out=root/'dist'
out.mkdir(exist_ok=True)
folder='claude_apla_alpha'
archive=out/'Claude-Temporary-Authority-0.3.0-alpha.zip'
desc=(root/'descriptor.mod').read_text(encoding='utf-8-sig').replace('0.2.0-tfr-debug','0.3.0-alpha').replace('Temporary Authority"', 'Temporary Authority (Alpha)"')
assert '0.3.0-alpha' in desc and 'replace_path' not in desc
files={'descriptor.mod':desc.encode()}
for d in ['common','events','history','gfx','interface','localisation']:
    for p in sorted((root/d).rglob('*')):
        if not p.is_file() or 'claude_apla_debug' in p.name:
            continue
        if p.suffix not in {'.txt','.gui','.gfx','.dds','.tga','.yml'}:
            continue
        rel=p.relative_to(root).as_posix()
        raw=p.read_bytes()
        if p.suffix=='.yml':
            s=raw.decode('utf-8-sig')
            s=re.sub(r'(?m)^ claude_apla_(?:dispatch_(?:test\w*|confirm)|dispatch\.(?:7|1[0-3])\.\w+|switchboard_(?:preview_\w+|keep|stop)):.*\n?', '', s)
            raw=s.encode('utf-8-sig')
        elif p.suffix=='.txt':
            s=raw.decode('utf-8-sig')
            s=re.sub(r'if = \{ limit = \{ is_debug = yes \} log = "claude_apla_probe_v2 [^"]*" \}', '',s)
            s=re.sub(r'(?m)^# Debug trace:.*\n','',s)
            s=re.sub(r'(?m)^\s*immediate = \{\s*\}\s*$', '',s)
            if p.name=='claude_apla_switchboard.txt':
                s=re.sub(r'(?m)^\s*AND = \{ tag = USA .*claude_apla_switchboard_preview \}\n','\n',s)
                s=re.sub(r'(?m)^\s*option = \{ name = claude_apla_switchboard_keep .*?\n','\n',s)
                s=re.sub(r'option = \{\s*name = claude_apla_switchboard_stop\s*trigger = \{ tag = USA \}\s*clr_country_flag = claude_apla_switchboard_preview\s*\}', '', s)
                s=s.replace('OR = { tag = USA has_country_flag = claude_apla_switchboard_human }','has_country_flag = claude_apla_switchboard_human')
                s=re.sub(r'if = \{ limit = \{ tag = USA \} country_event = \{ id = claude_apla_switchboard.7 \} \}\s*else = \{ country_event = \{ id = claude_apla_switchboard.2 \} \}', 'country_event = { id = claude_apla_switchboard.2 }',s)
            if rel=='common/decisions/categories/claude_apla_dispatch.txt':
                s=s.replace('\t\t\ttag = USA\n','')
            assert s.count('{')==s.count('}') and not re.search('claude_apla_debug|claude_apla_probe_v2|claude_apla_switchboard_preview|is_debug = yes',s),rel
            raw=s.encode()
        files[rel]=raw
def texts(prefix):
    return '\n'.join(v.decode('utf-8-sig') for k,v in files.items() if k.startswith(prefix) and k.endswith(('.txt','.yml','.gui')))
def keys(language):
    ids=re.findall(r'(?m)^\s*([\w.]+):',texts('localisation/'+language+'/'))
    ids=[k for k in ids if k!="l_"+language]
    assert len(ids)==len(set(ids))
    return set(ids)
en=keys('english')
assert en==keys('simp_chinese')
scripts=texts('common/')+texts('events/')+texts('interface/')
events=texts('events/')
defined=set(re.findall(r'(?m)^\s*id = (claude_apla\w*\.\d+)',events))
assert set(re.findall(r'country_event\s*=\s*\{\s*id\s*=\s*(claude_apla\w*\.\d+)',scripts))<=defined
assert set(re.findall(r'(?:name|title|desc)\s*=\s*(claude_apla[\w.]+)',events))<=en
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
    z.writestr(folder+'.mod',desc.rstrip()+'\npath="mod/'+folder+'"\n')
    for k,v in files.items():
        z.writestr(folder+'/'+k,v)
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(z.read(folder+'/'+k)==v for k,v in files.items())
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n',encoding='ascii')
print(archive,len(files)+1,'files',len(defined),'events',len(en),'keys per language')
