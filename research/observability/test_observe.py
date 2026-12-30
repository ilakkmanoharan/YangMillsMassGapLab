import unittest, copy
from observe import project, checked, sync
def n(i,k,p=None,s="open",v="public"):
    return {"id":i,"kind":k,"parent":p,"status":s,"visibility":v,"source":"pinned source"}
def base():
    return {"schema":"research-observability.v1","family":"sample","observed_at":"2026-12-30T00:00:00Z","coverage_complete":False,"nodes":[n("T","theory"),n("C","conjecture","T"),n("O","objective","C"),n("R","reduction","O"),n("H","hypothesis","R")]}
class Tests(unittest.TestCase):
    def test_tree(self):
        p=project(base());self.assertEqual([i["milestone"] for i in p["issues"]],["O"]*3);self.assertEqual(p["counts"]["hypothesis"],1);self.assertEqual(p["counts"]["lean_verified_proofs"],0)
    def test_duplicates(self):
        d=base();d["nodes"].append(d["nodes"][1]);self.assertRaises(ValueError,project,d)
    def test_orphan(self):
        d=base();d["nodes"][-1]["parent"]="bad";self.assertRaises(ValueError,project,d)
    def test_false_proof(self):
        d=base();d["nodes"][-1]["status"]="verified";self.assertRaises(ValueError,project,d)
    def test_private_parent(self):
        d=base();d["nodes"][3]["visibility"]="private";self.assertRaises(ValueError,project,d)
    def test_missing_catalog(self):
        self.assertIn("CATALOG-INCOMPLETE",[b["id"] for b in project(base())["blockers"]])
    def test_automation(self):
        d=base();d["automations"]=[{"id":"worker","enabled":True,"last_status":"completed","evidence_interrupted":True}];self.assertIn("AUTO:worker",[b["id"] for b in project(d)["blockers"]])
    def test_backup(self):
        d=base();d["repositories"]=[{"role":"backup","worker_enabled":True}];self.assertTrue(any(b["severity"]=="P0" for b in project(d)["blockers"]))
    def test_private_export(self):
        d=base();d["nodes"][-1]["visibility"]="private"
        def api(ep,*a,**k):
            if ep=="repos/u/r":return {"private":False}
            if ep=="graphql":return {"data":{"user":{"projectV2":{"id":"X","public":False}}}}
            raise AssertionError("must not mutate")
        self.assertRaises(ValueError,sync,project(d),"u/r","u",1,api)
    def test_public_board(self):
        def api(ep,*a,**k):
            if ep=="repos/u/r":return {"private":True}
            if ep=="graphql":return {"data":{"user":{"projectV2":{"id":"X","public":True}}}}
            raise AssertionError("must not mutate")
        self.assertRaises(ValueError,sync,project(base()),"u/r","u",1,api)
    def test_receipt(self):
        e={"verdict":"success","full_statement_match":True,"source_blob_match":True,"axiom_policy_pass":True,"declaration":"A","source_blob":"b"*40,"checked_commit":"c"*40,"run_url":"https://example.test/run","toolchain":"Lean","statement_sha256":"d"*64}
        d=base();p=n("P","proof","H","verified");p["evidence"]=e;d["nodes"].append(p);self.assertEqual(project(d)["counts"]["lean_verified_proofs"],1)
        e["full_statement_match"]=False;self.assertFalse(checked(e));self.assertRaises(ValueError,project,d)
    def test_idempotent_projection(self):self.assertEqual(project(base()),project(copy.deepcopy(base())))
if __name__=="__main__":unittest.main()
