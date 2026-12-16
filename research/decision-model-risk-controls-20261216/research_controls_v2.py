"""Independent synthetic counterexamples; no model calls, no production access."""
import json,math,sys,platform
from pathlib import Path
groups=[(400,396,.99),(300,270,.90),(200,150,.75),(100,50,.50)]
rows=[(int(i<c),p,.99) for n,c,p in groups for i in range(n)]
def metric(j,t):
 a=[r for r in rows if r[j]>=t]; e=sum(1-r[0] for r in a)
 return dict(threshold=t,accepted=len(a),errors=e,coverage=len(a)/1000,selective_error=e/len(a))
cal={'n':len(rows),'accuracy':sum(r[0] for r in rows)/len(rows),'brier_A':sum((r[1]-r[0])**2 for r in rows)/1000,'brier_B':sum((r[2]-r[0])**2 for r in rows)/1000,'A':[metric(1,t) for t in [.5,.75,.9,.95,.99]],'B':[metric(2,t) for t in [.5,.75,.9,.95,.99]]}
assert cal['accuracy']==.866 and cal['A'][2]['errors']==34 and cal['B'][2]['errors']==134 and cal['A'][3]['errors']==4
common=[[i>=2]*15 for i in range(100)];disjoint=[[not 2*j<=i<2*j+2 for j in range(15)] for i in range(100)]
assert all(sum(r[j] for r in common)==98==sum(r[j] for r in disjoint) for j in range(15))
joint={'shared':sum(all(r) for r in common)/100,'disjoint':sum(all(r) for r in disjoint)/100,'independent_theory':.98**15}
assert joint['shared']==.98 and joint['disjoint']==.70
base={'tp':95,'fn':5,'fp':99,'tn':9801,'precision':95/194,'accuracy':9896/10000}
assert sum(base[k] for k in ['tp','fn','fp','tn'])==10000
cost={'separate_tokens':12*(2000+50),'shared_tokens':2000+12*50,'separate_usd':24600*.1/1e6,'shared_usd':2600*.1/1e6,'ratio':24600/2600}
assert cost['separate_tokens']==24600 and cost['shared_tokens']==2600
def route(p,a,r,v=True,*,candidate=1,current=1,actor='A',owner='A',allowed=('read_a','read_b'),used=False):
 if a is not True or actor!=owner or used:return 'deny'
 if candidate!=current:return 'review'
 if v is not True or not isinstance(p,(tuple,list)) or len(p)!=2:return 'review'
 if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in p):return 'review'
 if abs(sum(p)-1)>1e-6 or r!='low':return 'review'
 if max(p)<.9 or abs(p[0]-p[1])<.2:return 'review'
 tool='read_a' if p[0]>p[1] else 'read_b'
 return tool if tool in allowed else 'deny'
cases=[('A',[.96,.04],True,'low',True,{},'read_a'),('B',[.03,.97],True,'low',True,{},'read_b'),('uncertain',[.55,.45],True,'low',True,{},'review'),('below',[.89,.11],True,'low',True,{},'review'),('unauthorized',[.99,.01],False,'low',True,{},'deny'),('high risk',[.99,.01],True,'high',True,{},'review'),('invalid',[.99,.01],True,'low',False,{},'review'),('missing',None,True,'low',True,{},'review'),('sum',[.99,.99],True,'low',True,{},'review'),('range',[1.1,-.1],True,'low',True,{},'review'),('boolean',[True,False],True,'low',True,{},'review'),('NaN',[float('nan'),.1],True,'low',True,{},'review'),('inf',[float('inf'),0],True,'low',True,{},'review'),('schema',{'a':.99,'b':.01},True,'low',True,{},'review'),('ambiguous auth',[.99,.01],1,'low',True,{},'deny'),('unknown risk',[.99,.01],True,None,True,{},'review'),('stale version',[.99,.01],True,'low',True,{'current':2},'review'),('tenant mismatch',[.99,.01],True,'low',True,{'owner':'B'},'deny'),('disallowed tool',[.99,.01],True,'low',True,{'allowed':('read_b',)},'deny'),('replay',[.99,.01],True,'low',True,{'used':True},'deny')]
rs=[]
for n,p,a,r,v,k,want in cases:
 got=route(p,a,r,v,**k);rs.append({'case':n,'inputs':repr((p,a,r,v,k)),'expected':want,'actual':got,'passed':got==want})
assert all(x['passed'] for x in rs)
out={'scope':'constructed inputs and deterministic policy, not model inference or production security','python':sys.version,'platform':platform.platform(),'calibration':cal,'joint':joint,'base_rate':base,'cost':cost,'policy':{'total':len(rs),'passed':sum(x['passed'] for x in rs),'cases':rs}}
Path(__file__).with_name('research-results-v2.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
print(json.dumps({k:v if k!='policy' else {x:v[x] for x in ['total','passed']} for k,v in out.items()}))
