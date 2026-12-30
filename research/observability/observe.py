#!/usr/bin/env python3
"""Deterministic research projection; no network or writes without explicit --apply."""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
from datetime import datetime, timezone, timedelta

KINDS = {"theory":None,"conjecture":"theory","objective":None,"reduction":"objective","hypothesis":"reduction","proof":"hypothesis"}
STATUS = {"proposed","open","ready","in_progress","blocked","in_review","conditional","verified","refuted","superseded","unknown"}
def checked(e):
    return isinstance(e,dict) and e.get("verdict")=="success" and e.get("full_statement_match") is True and e.get("source_blob_match") is True and e.get("axiom_policy_pass") is True and all(isinstance(e.get(k),str) and e[k].strip() for k in ("declaration","source_blob","checked_commit","run_url","toolchain","statement_sha256")) and bool(re.fullmatch("[0-9a-f]{64}",e["statement_sha256"])) and bool(re.fullmatch("[0-9a-f]{40,64}",e["source_blob"])) and bool(re.fullmatch("[0-9a-f]{40,64}",e["checked_commit"]))
def project(data):
    if data.get("schema") != "research-observability.v1": raise ValueError("schema")
    nodes=data["nodes"]; ids={}
    for n in nodes:
        k=n["kind"]; i=n["id"]
        if k not in KINDS or not isinstance(i,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]+",i) or i in ids or n["status"] not in STATUS or not n.get("source"): raise ValueError("invalid or duplicated node "+str(i))
        if n.get("visibility") not in {"public","private"}: raise ValueError("visibility required")
        if n["status"]=="verified" and not checked(n.get("evidence")): raise ValueError("unsupported verified status: "+i)
        ids[i]=n
    for i,n in ids.items():
        p=n.get("parent"); required=KINDS[n["kind"]]
        if required and (p not in ids or ids[p]["kind"]!=required): raise ValueError("invalid parent "+i)
        if p and (p not in ids or n["kind"]=="theory" or (n["kind"]=="objective" and ids[p]["kind"] not in {"theory","conjecture"})): raise ValueError("invalid parent "+i)
        if p and n["visibility"]=="public" and ids[p]["visibility"]=="private": raise ValueError("private parent")
        seen={i}
        while p:
            if p in seen: raise ValueError("cycle")
            seen.add(p); p=ids[p].get("parent")
    blockers={}
    def block(key, severity, message, owner="designated research worker"):
        blockers[key]={"id":key,"severity":severity,"message":message,"owner":owner,"status":"open"}
    if not data.get("coverage_complete"): block("CATALOG-INCOMPLETE","P1","Historical catalog is incomplete; reconcile exact IDs and evidence.")
    for n in nodes:
        if n["status"]=="blocked": block("NODE:"+n["id"],"P1",n.get("blocker","Root cause not yet recorded"))
        if n["kind"]=="hypothesis" and n["status"] not in {"verified","refuted","superseded"}: block("PROOF:"+n["id"],"P2","Exact hypothesis remains open")
    for r in data.get("repositories",[]):
        if r.get("role")=="backup" and r.get("worker_enabled"): block("BACKUP-WORKER:"+r["role"],"P0","Unexpected active worker on passive backup")
        if (r.get("latest_run") or {}).get("conclusion") in {"failure","cancelled","timed_out","action_required"}: block("CI:"+r["role"],"P1","Latest recorded workflow did not succeed")
    for a in data.get("automations",[]):
        if a.get("expected_enabled") and not a.get("enabled"): block("AUTO:"+a["id"],"P0","Required automation disabled")
        elif a.get("enabled") and (a.get("last_status") in {"failed","interrupted"} or a.get("evidence_interrupted")): block("AUTO:"+a["id"],"P1","Last automation run failed or was interrupted")
        elif a.get("enabled") and not a.get("last_status"): block("AUTO:"+a["id"],"P1","No run evidence")
        if a.get("enabled") and a.get("heartbeat_deadline") and a.get("last_status")!="in_progress":
            if datetime.fromisoformat(data["observed_at"].replace("Z","+00:00"))>datetime.fromisoformat(a["heartbeat_deadline"].replace("Z","+00:00")): block("STALE:"+a["id"],"P1","Heartbeat deadline exceeded")
    counts={k:sum(n["kind"]==k for n in nodes) for k in KINDS}
    receipt_ids={(n["evidence"]["declaration"],n["evidence"]["source_blob"]) for n in nodes if n["kind"]=="proof" and n["status"]=="verified"}
    counts["lean_verified_proofs"]=len(receipt_ids)
    issues=[]
    for n in sorted(nodes,key=lambda n:({"objective":0,"reduction":1,"hypothesis":2,"proof":3}.get(n["kind"],4),n["id"])):
        if n["kind"] not in {"objective","reduction","hypothesis","proof"}: continue
        ancestor=n
        while ancestor["kind"]!="objective": ancestor=ids[ancestor["parent"]]
        issues.append({"id":n["id"],"kind":n["kind"],"title":f'[{n["kind"]}] {n["id"]}',"parent":n.get("parent") if n["kind"]!="objective" else None,"milestone":ancestor["id"],"status":n["status"],"source":n["source"],"visibility":n["visibility"],"evidence":n.get("evidence")})
    return {"schema":"research-observability.projection.v1","family":data["family"],"observed_at":data["observed_at"],"coverage_complete":bool(data.get("coverage_complete")),"counts":counts,"blockers":list(blockers.values()),"issues":issues,"history_metrics":data.get("history_metrics",{}),"repositories":data.get("repositories",[]),"automations":data.get("automations",[]),"role":data.get("role"),"visibility":data.get("visibility")}

def gh_api(endpoint, method="GET", payload=None, paginate=False):
    args=["gh","api",endpoint,"--method",method]
    if paginate: args+=["--paginate","--slurp"]
    if payload is not None: args+=["--input","-"]
    r=subprocess.run(args,input=json.dumps(payload) if payload is not None else None,text=True,capture_output=True,check=True)
    j=json.loads(r.stdout) if r.stdout.strip() else None
    if paginate: return [item for page in j for item in page]
    return j
def sync(plan, repo, owner, number, api=gh_api):
    """Idempotent native projection. Run only by existing designated writer, after privacy/lease checks."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo): raise ValueError("repository")
    if not isinstance(number,int) or number<1 or repo.split("/")[0]!=owner: raise ValueError("owner/project")
    base="repos/"+repo
    metadata=api(base)
    proj=api("graphql","POST",{"query":"query($owner:String!,$number:Int!){user(login:$owner){projectV2(number:$number){id public}}}","variables":{"owner":owner,"number":number}})
    if proj.get("errors"): raise ValueError("project lookup failed")
    p=proj["data"]["user"]["projectV2"]
    if not p or p["public"] is not False: raise ValueError("private project required")
    if not metadata["private"] and any(i["visibility"]!="public" for i in plan["issues"]): raise ValueError("private payload prohibited in public lab")
    existing=api(base+"/issues?state=all&per_page=100",paginate=True)
    milestones=api(base+"/milestones?state=all&per_page=100",paginate=True)
    found={}; ms={}; receipts=[]
    for i in plan["issues"]:
        mid=i["milestone"]; marker=f"<!-- research-observability:{plan['family']}:{i['id']} -->"
        if mid not in ms:
            title="[objective] "+mid
            same=[m for m in milestones if m["title"]==title]
            if len(same)>1: raise ValueError("duplicate milestone "+mid)
            ms[mid]=same[0] if same else api(base+"/milestones","POST",{"title":title,"description":"Objective milestone reference; closure requires exact verified obligations."})
        same=[e for e in existing if "pull_request" not in e and marker in (e.get("body") or "")]
        if len(same)>1: raise ValueError("duplicate native issue "+i["id"])
        # Exact marker identity only. Unmarked historical matches require human reconciliation.
        if not same and any("pull_request" not in e and e.get("title")==i["title"] for e in existing): raise ValueError("unmapped historical issue "+i["id"])
        body=marker+"\nEvidence projection only; not a new task lease.\nSource: "+i["source"]+"\nRecorded status: "+i["status"]+"\n"
        if i["evidence"]: body+="Evidence: "+json.dumps(i["evidence"],sort_keys=True)+"\n"
        issue=same[0] if same else api(base+"/issues","POST",{"title":i["title"],"body":body,"milestone":ms[mid]["number"]})
        # Do not overwrite established historical issue text or independently close issues.
        if same and (same[0].get("milestone") or {}).get("number")!=ms[mid]["number"]: issue=api(base+f"/issues/{issue['number']}","PATCH",{"milestone":ms[mid]["number"]})
        found[i["id"]]=issue
        if i["parent"]:
            parent=found[i["parent"]]
            kids=api(base+f"/issues/{parent['number']}/sub_issues?per_page=100",paginate=True)
            if not any(k["id"]==issue["id"] for k in kids):
                api(base+f"/issues/{parent['number']}/sub_issues","POST",{"sub_issue_id":issue["id"]})
        result=api("graphql","POST",{"query":"mutation($p:ID!,$c:ID!){addProjectV2ItemById(input:{projectId:$p,contentId:$c}){item{id}}}","variables":{"p":p["id"],"c":issue["node_id"]}})
        if result.get("errors"): raise ValueError("project add failed")
        receipts.append({"id":i["id"],"number":issue["number"],"url":issue["html_url"],"project_item_id":result["data"]["addProjectV2ItemById"]["item"]["id"],"milestone":ms[mid]["number"]})
    for b in plan["blockers"]:
        if b["id"].startswith("PROOF:"): continue  # hypothesis issue already tracks this
        marker=f"<!-- research-observability:{plan['family']}:blocker:{b['id']} -->"
        same=[e for e in existing if "pull_request" not in e and marker in (e.get("body") or "")]
        if len(same)>1: raise ValueError("duplicate blocker "+b["id"])
        # Public lab exposes only local public-safe blocker facts; detailed automation/CI receipts remain private.
        note=b["message"] if metadata["private"] else "Research operations require reconciliation; see approved public evidence."
        body=marker+"\nSeverity: "+b["severity"]+"\n"+note+"\nOwner: designated research worker. Resolve only with evidence; do not reopen closed item automatically."
        issue=same[0] if same else api(base+"/issues","POST",{"title":"[blocker] "+b["id"],"body":body})
        result=api("graphql","POST",{"query":"mutation($p:ID!,$c:ID!){addProjectV2ItemById(input:{projectId:$p,contentId:$c}){item{id}}}","variables":{"p":p["id"],"c":issue["node_id"]}})
        if result.get("errors"): raise ValueError("project blocker add failed")
        receipts.append({"id":b["id"],"number":issue["number"],"url":issue["html_url"],"project_item_id":result["data"]["addProjectV2ItemById"]["item"]["id"]})
    return receipts
def main():
    a=argparse.ArgumentParser();a.add_argument("input",type=Path);a.add_argument("--apply",action="store_true");a.add_argument("--repo");a.add_argument("--owner");a.add_argument("--project",type=int);a.add_argument("--writer-lease",type=Path);args=a.parse_args()
    data=json.loads(args.input.read_text());p=project(data)
    if args.apply:
        if data.get("role")!="lab": raise SystemExit("Only execution lab projects may apply")
        if not args.writer_lease: raise SystemExit("Existing writer lease required; no new lease acquired by this tool")
        lease=json.loads(args.writer_lease.read_text())
        if lease.get("purpose")!="research-observability" or lease.get("family")!=data["family"] or lease.get("repository")!=args.repo or lease.get("project_number")!=args.project or datetime.fromisoformat(lease["expires_at"].replace("Z","+00:00"))<=datetime.now(timezone.utc): raise SystemExit("Invalid/expired lease")
        p["native_receipts"]=sync(p,args.repo,args.owner,args.project)
    print(json.dumps(p,indent=2,sort_keys=True))
if __name__=="__main__": main()
