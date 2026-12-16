"""Independent synthetic policy counterexample and revision; no model inference."""
import ast, json, math, platform, sys, hashlib
from pathlib import Path
root=Path(__file__).parent
src=root/'research_controls_v2.py'
tree=ast.parse(src.read_text())
old_env={'math':math}
exec(compile(ast.Module(body=[next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='route')],type_ignores=[]),str(src),'exec'),old_env)
old=old_env['route']
# The examples are binary, mutually exclusive, normalized scores only.
# Require explicit trusted context; None represents an absent field.
def route(p,a,r,v=True,*,candidate=None,current=None,actor=None,owner=None,allowed=None,used=None):
    if a is not True: return 'deny'
    if type(actor) is not str or not actor.strip() or type(owner) is not str or not owner.strip() or actor!=owner: return 'deny'
    if used is not False: return 'deny'
    if type(candidate) is not int or type(current) is not int or candidate<1 or current<1 or candidate!=current: return 'review'
    if type(allowed) not in (tuple,list) or not allowed or any(type(x) is not str or not x.strip() for x in allowed): return 'deny'
    if v is not True or type(p) not in (list,tuple) or len(p)!=2: return 'review'
    if any(type(x) not in (int,float) or not 0<=x<=1 or not math.isfinite(x) for x in p): return 'review'
    if abs(sum(p)-1)>1e-6 or r!='low' or max(p)<.9: return 'review'
    tool='read_a' if p[0]>p[1] else 'read_b'
    return tool if tool in allowed else 'deny'
context=dict(candidate=1,current=1,actor='A',owner='A',allowed=('read_a','read_b'),used=False)
assign=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cases' for t in n.targets))
fixture_env={}
exec(compile(ast.Module(body=[assign],type_ignores=[]),str(src),'exec'),fixture_env)
rows=[]
def record(group,name,p,a,r,v,ctx,want,oldkwargs=None):
    try: before=old(p,a,r,v,**(ctx if oldkwargs is None else oldkwargs))
    except (OverflowError,TypeError,ValueError) as e: before=type(e).__name__
    after=route(p,a,r,v,**ctx)
    rows.append(dict(group=group,case=name,inputs=repr((p,a,r,v,ctx)),before=before,after=after,expected=want,passed=after==want))
for name,p,a,r,v,k,want in fixture_env['cases']:
    record('original20',name,p,a,r,v,{**context,**k},want,k)
adverse=[
 ('null identities',dict(actor=None,owner=None),'deny'),
 ('empty identities',dict(actor='',owner=''),'deny'),
 ('boolean version',dict(candidate=True,current=1),'review'),
 ('unknown replay status',dict(used=None),'deny'),
 ('string allowlist',dict(allowed='read_a'),'deny'),
]
for name,k,want in adverse:record('new6',name,[.99,.01],True,'low',True,{**context,**k},want,k)
record('new6','omitted context',[.99,.01],True,'low',True,{},'deny',{})
extra=[
 ('whitespace identity',dict(actor=' ',owner=' '),'deny'),
 ('negative versions',dict(candidate=-1,current=-1),'review'),
 ('missing current version',dict(current=None),'review'),
 ('numeric replay state',dict(used=0),'deny'),
 ('empty allowlist',dict(allowed=()),'deny'),
 ('invalid list member',dict(allowed=('read_a',None)),'deny'),
 ('valid version2 and explicit list',dict(candidate=2,current=2,allowed=['read_a']),'read_a'),
 ('valid B allowed only B',dict(allowed=['read_b']),'read_b'),
]
for name,k,want in extra:
    p=[.01,.99] if name=='valid B allowed only B' else [.99,.01]
    record('additional8',name,p,True,'low',True,{**context,**k},want)
for name,p in [('huge positive integer',[10**1000,0]),('huge negative integer',[-10**1000,1])]:
    record('numeric2',name,p,True,'low',True,context,'review')
assert len(rows)==36 and all(x['passed'] for x in rows)
assert all(x['before']=='OverflowError' for x in rows if x['group']=='numeric2')
assert all(x['before']=='read_a' for x in rows if x['group']=='new6')
out=dict(scope='Synthetic deterministic fixtures, not inference, live authorization, concurrency or security benchmark',python=sys.version,platform=platform.platform(),baselineSha256=hashlib.sha256(src.read_bytes()).hexdigest(),total=len(rows),passed=sum(x['passed'] for x in rows),original20=sum(x['passed'] for x in rows if x['group']=='original20'),new6BeforeAllowed=sum(x['before']=='read_a' for x in rows if x['group']=='new6'),new6AfterPassed=sum(x['passed'] for x in rows if x['group']=='new6'),additional8=sum(x['passed'] for x in rows if x['group']=='additional8'),numeric2=sum(x['passed'] for x in rows if x['group']=='numeric2'),cases=rows)
(root/'policy-controls-v4-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='cases'}))
