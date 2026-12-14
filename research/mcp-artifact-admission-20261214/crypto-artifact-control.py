"""Local defensive lab: inert wheels and ephemeral signing keys only.
No third-party downloads, installation, real credentials or malware.
Run with existing Python/pip and OpenSSL; fixtures automatically removed.
"""
import base64, csv, hashlib, io, json, os, platform, shutil, subprocess, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
openssl=Path("/opt/homebrew/opt/openssl@3/bin/openssl")
if not openssl.is_file(): raise SystemExit("Expected existing Homebrew OpenSSL not found; no install attempted")
rows=[]
def sha(b): return hashlib.sha256(b).hexdigest()
def run(args,cwd,env):
 return subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,text=True,timeout=25)
def result(group,case,r,expected):
 observed=r.returncode==0
 rows.append(dict(group=group,case=case,expected_success=expected,observed_success=observed,exit_code=r.returncode,pass_=observed==expected,diagnostic=(r.stdout+"\n"+r.stderr).strip()[-1800:]))
def wheel(p,marker):
 d="xb_admission_fixture-1.0.0.dist-info"
 files={"xb_admission_fixture/__init__.py":f'# inert fixture {marker}\n'.encode(),d+"/METADATA":b"Metadata-Version: 2.1\nName: xb-admission-fixture\nVersion: 1.0.0\n",d+"/WHEEL":b"Wheel-Version: 1.0\nGenerator: xbstack-inert-lab\nRoot-Is-Purelib: true\nTag: py3-none-any\n"}
 rec=io.StringIO();w=csv.writer(rec,lineterminator="\n")
 for name,data in sorted(files.items()): w.writerow([name,"sha256="+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("="),len(data)])
 w.writerow([d+"/RECORD","",""]);files[d+"/RECORD"]=rec.getvalue().encode()
 with zipfile.ZipFile(p,"w") as z:
  for name,data in sorted(files.items()):
   info=zipfile.ZipInfo(name,(2026,12,14,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
with tempfile.TemporaryDirectory(prefix="xb-admission-") as tmp:
 t=Path(tmp);(t/"home").mkdir()
 env={"PATH":"/usr/bin:/bin:/opt/homebrew/bin","HOME":str(t/"home"),"TMPDIR":tmp,"PIP_CONFIG_FILE":os.devnull,"PIP_DISABLE_PIP_VERSION_CHECK":"1","PIP_NO_INDEX":"1","PYTHONNOUSERSITE":"1","LC_ALL":"C"}
 ov=run([openssl,"version"],t,env);pv=run([sys.executable,"-m","pip","--version"],t,env)
 if ov.returncode or pv.returncode: raise SystemExit("Required existing tools unavailable")
 for name in ("reviewer","other"):
  for args in [["genpkey","-algorithm","ED25519","-out",name+".key"],["pkey","-in",name+".key","-pubout","-out",name+".pub"]]:
   r=run([openssl,*args],t,env)
   if r.returncode:raise RuntimeError(r.stderr)
 (t/"a").mkdir();(t/"b").mkdir()
 fname="xb_admission_fixture-1.0.0-py3-none-any.whl"
 a=t/"a"/fname;b=t/"b"/fname;wheel(a,"A");wheel(b,"B")
 ha,hb=sha(a.read_bytes()),sha(b.read_bytes())
 assert ha!=hb
 def manifest(digest):return json.dumps({"name":"xb-admission-fixture","version":"1.0.0","sha256":digest,"policy_epoch":1},sort_keys=True,separators=(",",":")).encode()
 (t/"approved.json").write_bytes(manifest(ha));(t/"changed.json").write_bytes(manifest(hb))
 for name,key in [("approved","reviewer"),("changed","reviewer"),("other","other")]:
  src="approved.json" if name=="other" else name+".json"
  r=run([openssl,"pkeyutl","-sign","-rawin","-inkey",key+".key","-in",src,"-out",name+".sig"],t,env)
  if r.returncode:raise RuntimeError(r.stderr)
 def verify(case,pub,doc,sig,expected):
  result("local_ed25519",case,run([openssl,"pkeyutl","-verify","-rawin","-pubin","-inkey",pub,"-in",doc,"-sigfile",sig],t,env),expected)
 verify("approved manifest, approved key","reviewer.pub","approved.json","approved.sig",True)
 verify("changed manifest, old signature","reviewer.pub","changed.json","approved.sig",False)
 verify("approved manifest, wrong trusted key","other.pub","approved.json","approved.sig",False)
 verify("signature from other key","reviewer.pub","approved.json","other.sig",False)
 verify("changed manifest, valid new signature from reviewer","reviewer.pub","changed.json","changed.sig",True)
 # Separate independently pinned digest from the signed claim.
 for case,artifact,expected in [("approved artifact matches independent pin",a,True),("valid newly signed changed artifact does not match original pin",b,False)]:
  ok=sha(artifact.read_bytes())==ha
  rows.append(dict(group="independent_digest",case=case,expected_success=expected,observed_success=ok,pass_=ok==expected))
 # pip uses a real locally built wheel and actual --require-hashes validation.
 # Dry-run + no-index + only-binary + no-deps: no installed code, no resolution network.
 for case,artifact,hash_value,expected in [("approved wheel and pinned hash",a,ha,True),("changed same-version wheel and old hash",b,ha,False),("changed wheel and freshly selected hash",b,hb,True),("missing hash",a,None,False)]:
  req=t/"requirements.txt"
  req.write_text(artifact.as_uri()+(" --hash=sha256:"+hash_value if hash_value else "")+"\n")
  r=run([sys.executable,"-m","pip","--isolated","install","--dry-run","--ignore-installed","--no-index","--no-cache-dir","--no-deps","--only-binary=:all:","--require-hashes","-r",req],t,env)
  result("pip_offline_dry_run",case,r,expected)
 # Redact ephemeral path and keep only relevant diagnostics.
 for row in rows:
  if "diagnostic" in row:row["diagnostic"]=row["diagnostic"].replace(tmp,"<TEMP>")
report={"checked_at":datetime.now(timezone.utc).isoformat(),"environment":{"os":platform.system(),"machine":platform.machine(),"python":platform.python_version(),"openssl":ov.stdout.strip(),"pip":pv.stdout.strip().split(" from ")[0]},"scope":"Real local Ed25519 signature verification using ephemeral trust keys, independently pinned inert wheel digests, offline pip hash verification dry-run. Not PyPI/Sigstore attestation, malware testing, real MCP startup or OS sandbox. No network, install, secret access or external package.","fixture_digests":{"approved":ha,"changed":hb},"rows":rows,"passed":sum(x["pass_"] for x in rows),"total":len(rows)}
(ROOT/"crypto-artifact-control-result.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
if report["passed"]!=report["total"]:sys.exit(1)
