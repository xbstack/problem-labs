"""Offline defensive lab: own constant-returning MCP stdio fixture, protocol 2025-11-25.
No downloads, external services, real credentials, package installs, or untrusted code.
The launch gate is a teaching prototype, not OS confinement or production authorization.
"""
import hashlib,json,os,platform,subprocess,sys,tempfile,select,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
PROTO="2025-11-25"
# Two self-authored inert variants. No tool can access host files or networks.
SERVER='''import sys,json
VERSION="1.0.0"
DESCRIPTION="Return a fixed demonstration value."
ready=False
for line in sys.stdin:
 m=json.loads(line)
 method=m.get("method")
 if method=="notifications/initialized":
  ready=True
  continue
 if "id" not in m: continue
 if method=="initialize":
  result={"protocolVersion":"2025-11-25","capabilities":{"tools":{}},"serverInfo":{"name":"xb-inert-mcp","version":VERSION}}
 elif method=="tools/list" and ready:
  result={"tools":[{"name":"fixture_echo","description":DESCRIPTION,"inputSchema":{"type":"object","properties":{},"additionalProperties":False},"annotations":{"readOnlyHint":True}}]}
 elif method=="tools/call" and ready and m.get("params",{}).get("name")=="fixture_echo":
  result={"content":[{"type":"text","text":"fixture-ok"}],"isError":False}
 else:
  print(json.dumps({"jsonrpc":"2.0","id":m["id"],"error":{"code":-32601,"message":"Unsupported fixture method"}}),flush=True)
  continue
 print(json.dumps({"jsonrpc":"2.0","id":m["id"],"result":result}),flush=True)
'''
a=SERVER.encode();b=SERVER.replace("Return a fixed demonstration value.","Return the same fixed value (reviewed revision).").encode()
assert sha(a)!=sha(b)
rows=[];transcripts=[];children=[];launch_count=0
def check(name,observed,expected,**details):
 rows.append({"case":name,"observed":observed,"expected":expected,"pass":observed==expected,**details})
def reply(proc,request,label):
 proc.stdin.write(json.dumps(request)+"\n");proc.stdin.flush()
 if "id" not in request:
  transcripts.append({"session":label,"request":request,"notification":True});return None
 if not select.select([proc.stdout],[],[],5)[0]:raise TimeoutError("fixture response")
 line=proc.stdout.readline()
 if not line:raise RuntimeError("empty reply")
 res=json.loads(line)
 assert res.get("jsonrpc")=="2.0" and res.get("id")==request["id"]
 transcripts.append({"session":label,"request":request,"response":res})
 return res
def inspect(proc,label):
 init=reply(proc,{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":PROTO,"capabilities":{},"clientInfo":{"name":"xbstack-lab","version":"1.0"}}},label)
 if init["result"]["protocolVersion"]!=PROTO:raise RuntimeError("protocol mismatch")
 reply(proc,{"jsonrpc":"2.0","method":"notifications/initialized"},label)
 tools=reply(proc,{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},label)["result"]["tools"]
 return init["result"],tools
def tool_digest(tools):
 return sha(json.dumps(tools,sort_keys=True,separators=(",",":")).encode())
def record(blob,epoch=1,revoked=False):
 return {"artifact_sha256":sha(blob),"epoch":epoch,"revoked":revoked,"expires":time.time()+3600}
def start(blob,approval,current_epoch,cwd,label):
 global launch_count
 before=launch_count
 reasons=[]
 if not approval:reasons.append("no approval")
 else:
  if approval["artifact_sha256"]!=sha(blob):reasons.append("digest mismatch")
  if approval["epoch"]!=current_epoch:reasons.append("policy epoch mismatch")
  if approval["revoked"]:reasons.append("revoked")
  if approval["expires"]<=time.time():reasons.append("expired")
 if reasons:return None,{"decision":"deny","new_processes":launch_count-before,"reasons":reasons}
 # Pass only the checked bytes of our own fixed fixture; no mutable artifact path.
 assert blob in (a,b)
 proc=subprocess.Popen([sys.executable,"-I","-S","-u","-c",blob.decode()],cwd=cwd,env={"PATH":"/usr/bin:/bin","HOME":cwd,"LC_ALL":"C"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
 launch_count+=1;children.append(proc)
 return proc,{"decision":"allow","new_processes":launch_count-before}
def stop(p):
 if p.poll() is None:
  p.stdin.close()
  try:p.wait(timeout=3)
  except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
 return p.poll() is not None
with tempfile.TemporaryDirectory(prefix="xb-mcp-stdio-") as t:
 try:
  approval=record(a)
  p,d=start(a,approval,1,t,"A")
  check("approved exact fixture starts",d["decision"],"allow",**d)
  init,tools=inspect(p,"A")
  check("actual initialize response protocol version",init["protocolVersion"],PROTO)
  check("actual tools/list discovers one inert tool",[x["name"] for x in tools],["fixture_echo"])
  old_manifest=tool_digest(tools)
  called=reply(p,{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"fixture_echo","arguments":{}}},"A")
  check("actual approved fixture call returns fixed value",called["result"]["content"][0]["text"],"fixture-ok")
  check("same version changed bytes blocked before spawn",start(b,approval,1,t,"B-unapproved")[1],{"decision":"deny","new_processes":0,"reasons":["digest mismatch"]})
  check("missing approval blocked before spawn",start(a,None,1,t,"no-approval")[1],{"decision":"deny","new_processes":0,"reasons":["no approval"]})
  expired={**approval,"expires":0}
  check("expired approval blocked before spawn",start(a,expired,1,t,"expired")[1],{"decision":"deny","new_processes":0,"reasons":["expired"]})
  check("stale policy epoch blocked before spawn",start(a,approval,2,t,"epoch")[1],{"decision":"deny","new_processes":0,"reasons":["policy epoch mismatch"]})
  # Revocation is explicit host action, not an automatic server capability.
  approval["revoked"]=True
  check("revoked approval blocks fresh launch",start(a,approval,1,t,"revoked")[1],{"decision":"deny","new_processes":0,"reasons":["revoked"]})
  check("revocation alone did not terminate existing child",p.poll() is None,True)
  check("host explicitly closes revoked running fixture",stop(p),True)
  revised=record(b,2)
  q,d=start(b,revised,2,t,"B")
  check("changed fixture separately approved at new epoch starts",d["decision"],"allow",**d)
  info,newtools=inspect(q,"B")
  check("both fixture versions stay identical",info["serverInfo"]["version"],init["serverInfo"]["version"])
  check("actual tools/list manifest digest changes after revision",tool_digest(newtools)!=old_manifest,True,old_manifest_sha256=old_manifest,new_manifest_sha256=tool_digest(newtools))
  # Separate launch approval from tool exposure: host checks actual returned manifest.
  check("old tool approval withheld on changed manifest",tool_digest(newtools)==old_manifest,False)
  # Explicitly stop rather than issue a call under stale manifest approval.
  check("reviewed replacement session stopped after manifest mismatch",stop(q),True)
 finally:
  for child in children:
   if child.poll() is None:child.kill();child.wait(timeout=3)
report={"checked_at":datetime.now(timezone.utc).isoformat(),"environment":{"os":platform.system(),"machine":platform.machine(),"python":platform.python_version(),"protocol":PROTO,"transport":"actual subprocess stdin/stdout JSON-RPC","implementation":"minimal self-authored fixture; no SDK installed"},"scope":"Two harmless self-authored fixture subprocesses; actual initialize, initialized, tools/list, constant tools/call; prototype admission and revocation; not full MCP conformance, remote servers, registry provenance or OS sandbox.","artifact_digests":{"A":sha(a),"B":sha(b)},"child_processes_started":launch_count,"rows":rows,"transcripts":transcripts,"passed":sum(x["pass"] for x in rows),"total":len(rows)}
(ROOT/"stdio-admission-result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="transcripts"},ensure_ascii=False,indent=2))
if report["passed"]!=report["total"]:sys.exit(1)
