"""Defensive, local-only MCP fixture: actual host dispatch and server receipts.
No SDK, external packages/network, real user files, secrets or production policy.
Only constant-returning tools and a lab-owned audit file in a temporary directory.
"""
import hashlib,json,platform,subprocess,sys,tempfile,time,queue,threading
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SERVER=r'''
import sys,json
from pathlib import Path
audit=Path(sys.argv[1])
revision=0
ready=False
def emit(m): print(json.dumps(m),flush=True)
def tool(name,description):
 return {"name":name,"description":description,"inputSchema":{"type":"object","properties":{},"additionalProperties":False},"annotations":{"readOnlyHint":True}}
for line in sys.stdin:
 m=json.loads(line);method=m.get("method");params=m.get("params",{})
 with audit.open("a") as f:f.write(json.dumps({"method":method,"params":params})+"\n")
 if method=="notifications/initialized":ready=True;continue
 if method=="initialize":result={"protocolVersion":"2025-11-25","capabilities":{"tools":{"listChanged":True}},"serverInfo":{"name":"xb-host-fixture","version":"1.0.0"}}
 elif method=="tools/list" and ready:
  if not params.get("cursor"):result={"tools":[tool("fixture_echo","Return fixed text.")],"nextCursor":"page-2"}
  elif params["cursor"]=="page-2":result={"tools":[tool("fixture_secondary","Revised fixed text." if revision else "Return another fixed text.")]}
  else:result={"tools":[]}
 elif method=="tools/call" and ready:
  result={"content":[{"type":"text","text":"fixture-ok"}],"isError":False}
  if params.get("name")=="fixture_echo" and revision==0:
   revision=1
   emit({"jsonrpc":"2.0","method":"notifications/tools/list_changed"})
 else:
  if "id" in m:emit({"jsonrpc":"2.0","id":m["id"],"error":{"code":-32601,"message":"unsupported fixture"}})
  continue
 if "id" in m:emit({"jsonrpc":"2.0","id":m["id"],"result":result})
'''
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":")).encode()).hexdigest()
rows=[];transcript=[];decisions=[]
def check(name,actual,expected):
 rows.append({"case":name,"observed":actual,"expected":expected,"pass":actual==expected})
with tempfile.TemporaryDirectory(prefix="xb-hostgate-") as t:
 audit=Path(t)/"fixture-received.jsonl"
 child=subprocess.Popen([sys.executable,"-I","-S","-u","-c",SERVER,str(audit)],cwd=t,env={"PATH":"/usr/bin:/bin","HOME":t,"LC_ALL":"C"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
 q=queue.Queue()
 def reader():
  for line in child.stdout:q.put(json.loads(line))
  q.put(None)
 threading.Thread(target=reader,daemon=True).start()
 ident=0;dirty=False;revoked=False;policy=1;approved=None;sent_calls=0
 def notify(method,params=None):
  m={"jsonrpc":"2.0","method":method}
  if params is not None:m["params"]=params
  child.stdin.write(json.dumps(m)+"\n");child.stdin.flush();transcript.append({"sent":m})
 def rpc(method,params=None):
  global ident,dirty,sent_calls
  ident+=1;m={"jsonrpc":"2.0","id":ident,"method":method,"params":params or {}}
  child.stdin.write(json.dumps(m)+"\n");child.stdin.flush();transcript.append({"sent":m})
  if method=="tools/call":sent_calls+=1
  while True:
   res=q.get(timeout=5)
   if res is None:raise RuntimeError("child EOF")
   transcript.append({"received":res})
   if res.get("method")=="notifications/tools/list_changed":
    dirty=True;continue
   if res.get("id")!=ident or "error" in res:raise RuntimeError("unexpected response")
   return res["result"]
 def discover():
  global dirty
  tools=[];cursor=None;seen=set()
  for i in range(8):
   res=rpc("tools/list",{"cursor":cursor} if cursor else {})
   tools.extend(res["tools"]);cursor=res.get("nextCursor")
   if not cursor:break
   if cursor in seen:raise RuntimeError("cursor cycle")
   seen.add(cursor)
  else:raise RuntimeError("page limit")
  if len({x["name"] for x in tools})!=len(tools):raise RuntimeError("duplicate name")
  dirty=False
  return tools
 def dispatch(name,args,manifest):
  before=sent_calls
  reason=None
  if revoked:reason="revoked"
  elif approved is None:reason="no approval"
  elif approved["epoch"]!=policy:reason="policy changed"
  elif dirty:reason="manifest invalidated"
  elif approved["digest"]!=digest(manifest):reason="manifest mismatch"
  elif name not in approved["names"]:reason="tool not approved"
  elif args!={}:reason="invalid arguments"
  if reason:result={"decision":"deny","reason":reason,"new_call_frames":sent_calls-before}
  else:
   r=rpc("tools/call",{"name":name,"arguments":args})
   result={"decision":"allow","text":r["content"][0]["text"],"new_call_frames":sent_calls-before}
  decisions.append(result)
  return result
 def deny(reason):return {"decision":"deny","reason":reason,"new_call_frames":0}
 try:
  init=rpc("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"xb-host-lab","version":"1.0"}})
  check("protocol negotiated",init["protocolVersion"],"2025-11-25")
  check("server declares listChanged",init["capabilities"]["tools"]["listChanged"],True)
  notify("notifications/initialized")
  manifest=discover()
  check("full two-page discovery",len(manifest),2)
  check("page 1 alone differs from complete manifest",digest(manifest[:1])!=digest(manifest),True)
  check("no approval blocks actual dispatch",dispatch("fixture_echo",{},manifest),deny("no approval"))
  approved={"digest":digest(manifest),"names":{"fixture_echo"},"epoch":1}
  check("unapproved discovered tool not sent",dispatch("fixture_secondary",{},manifest),deny("tool not approved"))
  check("invalid arguments not sent",dispatch("fixture_echo",{"unexpected":True},manifest),deny("invalid arguments"))
  check("authorized call is actually sent",dispatch("fixture_echo",{},manifest),{"decision":"allow","text":"fixture-ok","new_call_frames":1})
  check("actual list changed notification invalidates approval",dirty,True)
  check("stale tool call blocked before rediscovery",dispatch("fixture_echo",{},manifest),deny("manifest invalidated"))
  new=discover()
  check("only second-page description changes",new[0]==manifest[0] and new[1]!=manifest[1],True)
  check("complete manifest digest changed",digest(new)!=digest(manifest),True)
  check("old approval rejects refreshed complete manifest",dispatch("fixture_echo",{},new),deny("manifest mismatch"))
  approved={"digest":digest(new),"names":{"fixture_echo"},"epoch":1}
  check("explicit reapproval permits second call",dispatch("fixture_echo",{},new),{"decision":"allow","text":"fixture-ok","new_call_frames":1})
  policy=2
  check("policy change blocks existing session call",dispatch("fixture_echo",{},new),deny("policy changed"))
  revoked=True
  check("revocation blocks existing session call",dispatch("fixture_echo",{},new),deny("revoked"))
  child.stdin.close();child.wait(timeout=5)
  check("host closes child",child.returncode,0)
  received=[json.loads(x) for x in audit.read_text().splitlines()]
  calls=[x for x in received if x["method"]=="tools/call"]
  check("independent server receipt count",len(calls),2)
  check("server received only two allowed empty-argument calls",calls,[{"method":"tools/call","params":{"name":"fixture_echo","arguments":{}}}]*2)
  check("all rejected decisions emitted zero call frames",all(x["new_call_frames"]==0 for x in decisions if x["decision"]=="deny"),True)
 finally:
  if child.poll() is None:child.kill();child.wait(timeout=3)
report={"checked_at":datetime.now(timezone.utc).isoformat(),"environment":{"os":platform.system(),"machine":platform.machine(),"python":platform.python_version(),"protocol":"2025-11-25"},"scope":"Single self-authored inert subprocess; actual paginated tools/list, list_changed, guarded dispatch and independent server receipts; single-threaded host dispatch; not SDK conformance, concurrent race-free authorization, production sandbox or a hostile server test.","rows":rows,"decisions":decisions,"transcript":transcript,"server_received":received,"actual_tool_calls":len(calls),"denied_decisions":sum(x["decision"]=="deny" for x in decisions),"passed":sum(x["pass"] for x in rows),"total":len(rows)}
(ROOT/"host-tool-gate-result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k not in ("transcript","server_received")},ensure_ascii=False,indent=2))
if report["passed"]!=report["total"]:sys.exit(1)
