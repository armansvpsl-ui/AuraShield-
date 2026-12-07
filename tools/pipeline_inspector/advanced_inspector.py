#!/usr/bin/env python3
"""Read-only GitHub/GitLab CI and Docker Runner inspector; stdlib only."""
import argparse, html, json, os, re, subprocess, sys, tomllib, urllib.error, urllib.parse, urllib.request
from pathlib import Path

class AuditError(RuntimeError): pass

def get_json(url, token=None, header="PRIVATE-TOKEN"):
    req=urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"AuraShield-CICD-Inspector"} | ({header:token} if token else {}), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode())
    except urllib.error.HTTPError as e: raise AuditError("API HTTP %s: %s"%(e.code,e.read().decode(errors="replace")[:250]))
    except (urllib.error.URLError, TimeoutError) as e: raise AuditError("API connection error: "+str(e))

def inspect_gitlab(base, project, token, limit):
    pid=urllib.parse.quote(project,safe="")
    root=base.rstrip("/")+"/api/v4/projects/"+pid
    pipelines=get_json(root+"/pipelines?per_page="+str(limit),token)
    if not isinstance(pipelines,list): raise AuditError("Unexpected GitLab pipelines response")
    result=[]
    for p in pipelines:
        jobs=get_json(root+"/pipelines/%s/jobs?per_page=100"%p["id"],token)
        jobs=jobs if isinstance(jobs,list) else []
        result.append({"id":p.get("id"),"status":p.get("status"),"ref":p.get("ref"),"sha":p.get("sha"),"url":p.get("web_url"),
          "failed_jobs":[{"name":j.get("name"),"stage":j.get("stage"),"status":j.get("status"),"url":j.get("web_url")} for j in jobs if j.get("status")=="failed"],
          "jobs":[{"name":j.get("name"),"stage":j.get("stage"),"status":j.get("status"),"runner":(j.get("runner") or {}).get("description")} for j in jobs]})
    runners=get_json(root+"/runners?per_page=100",token)
    return {"pipelines_checked":len(result),"pipelines":result,"runners":[{"id":r.get("id"),"description":r.get("description"),"status":r.get("status"),"online":r.get("online"),"paused":r.get("paused"),"runner_type":r.get("runner_type"),"tags":r.get("tag_list",[])} for r in runners],"read_only":True}

def command(args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=12,check=False)
        return {"available":True,"returncode":p.returncode,"stdout":p.stdout.strip()[:2500],"stderr":p.stderr.strip()[:800]}
    except FileNotFoundError: return {"available":False,"error":args[0]+" not installed"}
    except subprocess.TimeoutExpired: return {"available":False,"error":"command timed out"}

def inspect_docker():
    v=command(["docker","version","--format","{{.Client.Version}}|{{.Server.Version}}"])
    i=command(["docker","info","--format","{{.ServerVersion}}|{{.OSType}}|{{.Architecture}}|{{.NCPU}}|{{.MemTotal}}"])
    ps=command(["docker","ps","--format","{{.ID}} {{.Image}} {{.Status}} {{.Names}}"])
    runner=command(["gitlab-runner","status"])
    return {"health":"PASS" if i["available"] and i["returncode"]==0 else "BLOCKED","version":v,"daemon":i,"containers":ps,"gitlab_runner":runner,"scope":"This host only."}

def inspect_runner_config(path):
    p=Path(path).expanduser()
    if not p.is_file(): return {"status":"NOT_FOUND","path":str(p),"findings":[]}
    try: data=tomllib.loads(p.read_text(encoding="utf-8"))
    except (OSError,tomllib.TOMLDecodeError) as e: return {"status":"ERROR","error":str(e),"findings":[]}
    findings=[]; rows=[]
    for n,r in enumerate(data.get("runners",[])):
        if not isinstance(r,dict): continue
        d=r.get("docker",{}) if isinstance(r.get("docker"),dict) else {}
        privileged=bool(d.get("privileged",False)); volumes=d.get("volumes",[]) or []
        socket=any("/var/run/docker.sock" in str(x) for x in volumes)
        if privileged: findings.append({"severity":"HIGH","runner":n,"finding":"Docker privileged mode enabled"})
        if socket: findings.append({"severity":"HIGH","runner":n,"finding":"Docker socket mounted into job container"})
        rows.append({"index":n,"name":r.get("name"),"executor":r.get("executor"),"docker_image":d.get("image"),"privileged":privileged,"volumes":["[REDACTED docker socket]" if "/var/run/docker.sock" in str(x) else str(x) for x in volumes]})
    return {"status":"INSPECTED","runner_count":len(rows),"runners":rows,"findings":findings,"secrets_exposed":False}

def audit_yaml(path):
    p=Path(path)
    if not p.is_file(): return {"status":"NOT_FOUND","findings":[]}
    findings=[]
    for n,line in enumerate(p.read_text(encoding="utf-8",errors="replace").splitlines(),1):
        if "pull_request_target" in line: findings.append({"severity":"HIGH","line":n,"finding":"Review pull_request_target permissions and untrusted code handling"})
        if re.search(r"^\s*uses:\s*[^#\s]+@(main|master|v\d+)\s*$",line): findings.append({"severity":"MEDIUM","line":n,"finding":"Action not pinned to a full commit SHA"})
        if re.search(r"\becho\s+.*\$\{\{\s*secrets\.",line,re.I): findings.append({"severity":"HIGH","line":n,"finding":"Possible secret printed to logs"})
        if re.search(r"^\s*privileged:\s*true\b",line): findings.append({"severity":"HIGH","line":n,"finding":"Privileged container requested"})
    return {"status":"INSPECTED","lines_checked":len(p.read_text(encoding="utf-8",errors="replace").splitlines()),"findings":findings}

def main():
    ap=argparse.ArgumentParser(description="Read-only multi-platform CI/CD and Docker Runner audit")
    ap.add_argument("--github-repo"); ap.add_argument("--github-branch"); ap.add_argument("--github-workflow")
    ap.add_argument("--gitlab-project"); ap.add_argument("--gitlab-url",default="https://gitlab.com")
    ap.add_argument("--docker-local",action="store_true"); ap.add_argument("--runner-config"); ap.add_argument("--ci-config")
    ap.add_argument("--limit",type=int,default=10); ap.add_argument("--json",default="aurashield-cicd-audit.json"); ap.add_argument("--html")
    a=ap.parse_args()
    if not any([a.github_repo,a.gitlab_project,a.docker_local,a.runner_config,a.ci_config]): ap.error("Select at least one inspection target")
    if not 1<=a.limit<=100: ap.error("--limit must be 1..100")
    report={"tool":"AuraShield CI/CD + Docker Runner Inspector","version":"1.0.0","read_only":True,"sections":{},"limitations":["Docker host checks describe only the machine running this script.","GitLab runner API metadata does not prove that a Docker job can execute.","No job is dispatched; no container is started; no image is pulled or built; no configuration is changed."]}
    try:
        if a.github_repo:
            from pipeline_inspector import inspect_pipeline
            report["sections"]["github_actions"]=inspect_pipeline(a.github_repo,a.github_branch,a.github_workflow,a.limit,os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN"))
        if a.gitlab_project: report["sections"]["gitlab_ci"]=inspect_gitlab(a.gitlab_url,a.gitlab_project,os.getenv("GITLAB_TOKEN"),a.limit)
        if a.docker_local: report["sections"]["docker_host"]=inspect_docker()
        if a.runner_config: report["sections"]["docker_executor_config"]=inspect_runner_config(a.runner_config)
        if a.ci_config: report["sections"]["ci_config_audit"]=audit_yaml(a.ci_config)
    except (AuditError,ValueError,OSError) as e: report["overall"]="ERROR"; report["error"]=str(e)
    rendered=json.dumps(report,indent=2,ensure_ascii=False)
    Path(a.json).write_text(rendered+"\n",encoding="utf-8")
    if a.html: Path(a.html).write_text("<!doctype html><meta charset='utf-8'><title>AuraShield Audit</title><h1>AuraShield CI/CD Audit</h1><pre>"+html.escape(rendered)+"</pre>",encoding="utf-8")
    print(rendered)
    return 2 if report.get("overall")=="ERROR" else 0

if __name__=="__main__": sys.exit(main())
