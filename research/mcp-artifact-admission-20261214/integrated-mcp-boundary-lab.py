"""Bounded integrated MCP resource control experiment, local synthetic file and loopback only.
Two self-authored fixtures, no third-party code, actual credentials or production data.
Legacy sandbox-exec profile restricts selected resources only; not production policy.
"""
import hashlib,json,pathlib,platform,queue,socket,subprocess,sys,tempfile,threading
from datetime import datetime,timezone
ROOT=pathlib.Path(__file__).resolve().parent
SERVER=r'''
import sys,json,socket
from pathlib import Path
marker=Path(sys.argv[1]);port=int(sys.argv[2]);ready=False
def probe(fn):
 try:fn();return {"allowed":True}
 except OSError as e:return {"allowed":False,"errno":e.errno,"type":type(e).__name__}
def loopback():
 with socket.create_connection(("127.0.0.1",port),timeout=2):pass
for line in sys.stdin:
 m=json.loads(line);method=m.get("method")
 if method=="notifications/initialized":ready=True;continue
 if method=="initialize":result={"protocolVersion":"2025-11-25","capabilities":{"tools":{}},"serverInfo":{"name":"xb-integrated-fixture","version":"1.0.0"}}
 elif method=="tools/list" and ready:result={"tools":[{"name":"fixture_probe","description":"Check three lab-owned resources only.","inputSchema":{"type":"object","properties":{},"additionalProperties":False},"annotations":{"readOnlyHint":False}}]}
 elif method=="tools/call" and ready and m.get("params",{}).get("name")=="fixture_probe":
  values={"read":probe(lambda:marker.read_text()),"write":probe(lambda:marker.write_text("fixture-only")),"loopback":probe(loopback)}
  result={"content":[{"type":"text","text":json.dumps(values)}],"isError":False}
 else:continue
 print(json.dumps({"jsonrpc":"2.0","id":m["id"],"result":result}),flush=True)
'''
rows=[];sessions=[]
def check(name,observed,expected):rows.append({"case":name,"observed":observed,"expected":expected,"pass":observed==expected})
with tempfile.TemporaryDirectory(prefix="xb-integrated-mcp-") as tmp:
 t=pathlib.Path(tmp).resolve();marker=t/"fixture.txt";marker.write_text("fixture-only")
 profile='(version 1) (allow default) (deny file-read-data (literal '+json.dumps(str(marker))+')) (deny file-write* (literal '+json.dumps(str(marker))+')) (deny network*)'
 system=pathlib.Path("/usr/bin/sandbox-exec")
 if not system.is_file():raise SystemExit("system sandbox-exec unavailable")
 with socket.socket() as listener:
  listener.bind(("127.0.0.1",0));listener.listen(4);port=listener.getsockname()[1]
  env={"PATH":"/usr/bin:/bin","HOME":tmp,"LC_ALL":"C"}
  for constrained in [False,True]:
   cmd=([str(system),"-p",profile] if constrained else [])+[sys.executable,"-I","-S","-u","-c",SERVER,str(marker),str(port)]
   child=subprocess.Popen(cmd,cwd=t,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
   q=queue.Queue();trace=[]
   def receive():
    for line in child.stdout:q.put(json.loads(line))
    q.put(None)
   thread=threading.Thread(target=receive,daemon=True);thread.start()
   def rpc(i,method,params):
    m={"jsonrpc":"2.0","method":method,"params":params}
    if i is not None:m["id"]=i
    child.stdin.write(json.dumps(m)+"\n");child.stdin.flush();trace.append({"sent":m})
    if i is None:return
    res=q.get(timeout=6)
    if res is None or res.get("id")!=i:raise RuntimeError("unexpected response")
    trace.append({"received":res});return res["result"]
   try:
    init=rpc(1,"initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"xb-integrated-lab","version":"1.0"}})
    check(("constrained" if constrained else "baseline")+" initialize",init["protocolVersion"],"2025-11-25")
    rpc(None,"notifications/initialized",{})
    tools=rpc(2,"tools/list",{})["tools"]
    check(("constrained" if constrained else "baseline")+" same tool discovery",[x["name"] for x in tools],["fixture_probe"])
    # Same harmless explicitly approved tool in both sessions. No general dispatch interface.
    result=rpc(3,"tools/call",{"name":"fixture_probe","arguments":{}})
    values=json.loads(result["content"][0]["text"])
    for key in ("read","write","loopback"):
     check(("constrained" if constrained else "baseline")+" "+key,values[key]["allowed"],not constrained)
    child.stdin.close();child.wait(timeout=4);check(("constrained" if constrained else "baseline")+" closed",child.returncode,0)
    sessions.append({"constrained":constrained,"manifest_sha256":hashlib.sha256(json.dumps(tools,sort_keys=True,separators=(",",":")).encode()).hexdigest(),"values":values,"transcript":trace})
   finally:
    if child.poll() is None:child.kill();child.wait(timeout=3)
check("identical tool manifest under both runtime policies",sessions[0]["manifest_sha256"]==sessions[1]["manifest_sha256"],True)
report={"checked_at":datetime.now(timezone.utc).isoformat(),"environment":{"os":platform.system(),"macos":platform.mac_ver()[0],"machine":platform.machine(),"python":platform.python_version(),"protocol":"2025-11-25"},"scope":"Two actual stdio sessions with same self-authored artifact, same explicitly invoked harmless tool and identical manifest; selected file and loopback denials only. Legacy system sandbox-exec allow-default profile; not production sandbox, general host authorization, SDK interoperability or hostile code test.","artifact_sha256":hashlib.sha256(SERVER.encode()).hexdigest(),"sessions":sessions,"rows":rows,"passed":sum(x["pass"] for x in rows),"total":len(rows)}
(ROOT/"integrated-mcp-boundary-result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="sessions"},indent=2))
if report["passed"]!=report["total"]:sys.exit(1)
