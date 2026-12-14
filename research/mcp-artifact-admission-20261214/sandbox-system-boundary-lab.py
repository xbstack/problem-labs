"""Limited macOS legacy sandbox-exec differential tests on lab-created files and localhost only.
Not a production sandbox profile, not platform certification. No real user data.
"""
import json,os,platform,shutil,socket,subprocess,sys,tempfile
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
exe="/usr/bin/sandbox-exec" if Path("/usr/bin/sandbox-exec").is_file() else None
rows=[]
if exe:
 with tempfile.TemporaryDirectory(prefix="xb-sandbox-") as tmp:
  t=Path(tmp).resolve()
  f=t/"dummy.txt";f.write_text("fixture-only")
  # Probe only the lab-created marker. Restrict selected resource, not full system.
  literal=json.dumps(str(f))
  profile='(version 1) (allow default) (deny file-read-data (literal '+literal+')) (deny file-write* (literal '+literal+')) (deny network*)'
  # An actual local loopback listener is used for baseline; no external address.
  with socket.socket() as listener:
   listener.bind(("127.0.0.1",0));listener.listen(4);port=listener.getsockname()[1]
   child='''import json,socket,sys
from pathlib import Path
try:
 mode=sys.argv[1]
 if mode=="read": Path(sys.argv[2]).read_text()
 elif mode=="write": Path(sys.argv[2]).write_text("fixture-only")
 elif mode=="loopback":
  with socket.create_connection(("127.0.0.1",int(sys.argv[2])),timeout=2):pass
 print(json.dumps({"allowed":True}))
except OSError as e: print(json.dumps({"allowed":False,"errno":e.errno,"error_type":type(e).__name__}))
'''
   for mode,arg in [("read",str(f)),("write",str(f)),("loopback",str(port))]:
    for confined in [False,True]:
     cmd=([exe,"-p",profile] if confined else [])+[sys.executable,"-I","-S","-c",child,mode,arg]
     r=subprocess.run(cmd,cwd=t,env={"HOME":tmp,"PATH":"/usr/bin:/bin","LC_ALL":"C"},capture_output=True,text=True,timeout=8)
     try:observed=json.loads(r.stdout)["allowed"]
     except Exception:observed=None
     expected=not confined
     rows.append({"resource":mode,"legacy_profile":confined,"expected_allowed":expected,"observed_allowed":observed,"exit_code":r.returncode,"pass":r.returncode==0 and observed==expected,"stdout":r.stdout.strip(),"stderr":r.stderr.replace(str(t),"<TEMP>")[:500]})
report={"checked_at":datetime.now(timezone.utc).isoformat(),"environment":{"os":platform.system(),"machine":platform.machine(),"python":platform.python_version(),"macos":platform.mac_ver()[0]},"scope":"Legacy sandbox-exec, allow-default lab profile denying only one synthetic file's data/read/write and networking; localhost-only network probe. Not comprehensive sandbox, not integrated with MCP fixture, no external connection or real data.","tool_available":bool(exe),"executable":exe,"rows":rows,"passed":sum(x["pass"] for x in rows),"total":len(rows)}
(ROOT/"sandbox-system-boundary-result.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
if not rows or report["passed"]!=report["total"]:sys.exit(1)
