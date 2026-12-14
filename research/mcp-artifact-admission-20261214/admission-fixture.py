"""Offline defensive admission-policy experiment on inert invented data.
No package installation, MCP startup, network, actual token, or malware.
The verified_provenance field is synthetic input, not an attestation verifier.
"""
import hashlib, json, platform, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
artifact_a=b"XB-DEMO-ARTIFACT: reviewed benign fixture A\n"
artifact_b=b"XB-DEMO-ARTIFACT: different benign fixture B\n"
approved={"name":"xb-demo-mcp","version":"1.0.0","digest":sha(artifact_a),"publisher":"demo-review-workflow","review_id":"fictional-review-001"}
base={"name":approved["name"],"version":approved["version"],"publisher":approved["publisher"],"verified_provenance":True,"review_id":approved["review_id"]}
def check(record,artifact,approved_record):
    failures=[]
    if not record["verified_provenance"]: failures.append("provenance not verified")
    for key in ("name","version","publisher","review_id"):
        if record.get(key)!=approved_record[key]: failures.append(key+" differs")
    if sha(artifact)!=approved_record["digest"]: failures.append("artifact digest differs")
    return failures
cases=[
 ("approved fixture",{},artifact_a,True),
 ("same version changed content",{},artifact_b,False),
 ("different version",{"version":"1.0.1"},artifact_a,False),
 ("different publisher",{"publisher":"another-demo-workflow"},artifact_a,False),
 ("missing provenance verification",{"verified_provenance":False},artifact_a,False),
 ("different package name",{"name":"another-demo-mcp"},artifact_a,False),
 ("missing independent review",{"review_id":None},artifact_a,False),
 ("changed content with new self-reported hash",{"digest":sha(artifact_b)},artifact_b,False),
]
rows=[]
for name,changes,artifact,expected in cases:
 record={**base,**changes}
 failures=check(record,artifact,approved)
 observed=not failures
 rows.append({"case":name,"expected_accept":expected,"observed_accept":observed,"reasons":failures,"pass":expected==observed})
# A deliberately restricted child environment demonstrates only explicit
# environment inheritance; no actual machine secret is accessed or printed.
# Both environments contain only controlled dummy inputs.
child="import os; print(int('XB_FIXTURE_ONLY' in os.environ))"
for name,env,expected in [
 ("explicit dummy env includes marker",{"XB_FIXTURE_ONLY":"not-a-secret"},1),
 ("explicit allowlist omits dummy marker",{},0)]:
 r=subprocess.run([sys.executable,"-I","-S","-c",child],env=env,capture_output=True,text=True,timeout=5,check=True)
 observed=int(r.stdout.strip())
 rows.append({"case":name,"expected_marker_present":expected,"observed_marker_present":observed,"pass":expected==observed})
report={"checked_at":datetime.now(timezone.utc).isoformat(),"environment":{"platform":platform.system(),"machine":platform.machine(),"python":platform.python_version()},"scope":"offline synthetic artifact admission unit checks and two child environment inheritance observations; not actual provenance signature verification, package installation, malware analysis, or OS sandbox test","approved_artifact_sha256":approved["digest"],"other_benign_artifact_sha256":sha(artifact_b),"rows":rows,"passed":sum(r["pass"] for r in rows),"total":len(rows)}
(ROOT/"admission-fixture-result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["passed"]!=report["total"]:sys.exit(1)
