"""Bounded follow-up: does legacy sandbox-exec even deny a harmless launch?
No real user data, no network or policy installation.
"""
import datetime,json,os,pathlib,shutil,subprocess,tempfile
exe=shutil.which("sandbox-exec")
rows=[]
with tempfile.TemporaryDirectory(prefix="xb-sandbox-control-") as t:
 for label,args,expected in [("baseline true",["/usr/bin/true"],0),("deny-default true",[exe,"-p","(version 1) (deny default)","/usr/bin/true"],"nonzero")]:
  r=subprocess.run(args,cwd=t,env={"HOME":t,"PATH":"/usr/bin:/bin","LC_ALL":"C"},capture_output=True,text=True,timeout=5)
  rows.append({"case":label,"exit_code":r.returncode,"expected":expected,"pass":r.returncode==expected if isinstance(expected,int) else r.returncode!=0,"stderr":r.stderr[:400]})
report={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"executable":exe,"rows":rows,"conclusion":"Do not trust legacy profile in this environment without verified negative controls; no production sandbox claim."}
pathlib.Path(__file__).with_name("sandbox-preflight-result.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
