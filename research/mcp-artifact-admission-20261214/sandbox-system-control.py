"""Repeat bounded lab using the documented absolute system path if available.
No bypass of tool access controls, no real data, no production modifications.
"""
import json, pathlib, subprocess, sys, tempfile, datetime
exe=pathlib.Path("/usr/bin/sandbox-exec")
report={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"system_path":str(exe),"exists":exe.is_file(),"rows":[]}
if exe.is_file():
 with tempfile.TemporaryDirectory(prefix="xb-sandbox-system-") as t:
  for label,args,expected in [("baseline true",["/usr/bin/true"],0),("deny-default true",[str(exe),"-p","(version 1) (deny default)","/usr/bin/true"],"nonzero")]:
   r=subprocess.run(args,cwd=t,env={"HOME":t,"PATH":"/usr/bin:/bin","LC_ALL":"C"},capture_output=True,text=True,timeout=5)
   report["rows"].append({"case":label,"exit_code":r.returncode,"expected":expected,"pass":r.returncode==expected if isinstance(expected,int) else r.returncode!=0,"stderr":r.stderr[:400]})
pathlib.Path(__file__).with_name("sandbox-system-control-result.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
