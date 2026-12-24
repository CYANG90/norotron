import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/loopguard"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/agent-protocol"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/validators"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/hands-mcp"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/memory"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/pairing"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/security"))
from loopguard import LoopGuard,LoopStop
import protocol, validators, server, uia_driver, temporal_store, redaction, pairing, seams, scheduled_sweep, sweep_orchestrator
class T(unittest.TestCase):
    def test_loop(self):
        g=LoopGuard(); g.record("click","1","ok")
        with self.assertRaises(LoopStop): g.record("click","1","ok")
    def test_protocol(self):
        d=protocol.Deduper(); m=protocol.envelope({"a":1})
        self.assertEqual(d.accept(m),"OK"); self.assertEqual(d.accept(m),"E_DUPLICATE")
        self.assertEqual(protocol.negotiate({"schemas":["norotron-link/1"]})["schema"],"norotron-link/1")
    def test_validators(self):
        self.assertTrue(validators.strict_json('{"a":1}',["a"])[0])
        self.assertFalse(validators.estimative_ok("about 60-65%"))
        self.assertTrue(validators.completion_ok({"task_id":"1","status":"COMPLETED","evidence":"x"}))
    def test_hands(self):
        self.assertFalse(server.call("click")["ok"])
        self.assertFalse(server.call("delete",approved=True)["ok"])
        self.assertTrue(server.call("screenshot")["ok"])
if __name__=="__main__": unittest.main()

class T2(unittest.TestCase):
    def test_uia_driver_import_safe(self):
        self.assertTrue(hasattr(uia_driver, "WindowsUIADriver"))
    def test_hands_mock_driver_verify(self):
        class Fake:
            size=(10,10)
            def __init__(self): self.n=0
            def screenshot(self): self.n+=1; return bytes([self.n])
            def act(self,tool,args): return {"did":tool}
        d=Fake(); before=server.observe(d)["sha256"]
        self.assertTrue(server.call("click",{"x":1,"y":2},approved=True,driver=d)["ok"])
        self.assertTrue(server.call("verify",{"before_hash":before},driver=d)["changed"])

class T3(unittest.TestCase):
    def test_temporal_store(self):
        s=temporal_store.TemporalStore(); a=s.add("favorite color blue")
        b=s.supersede(a["id"],"favorite color orange")
        self.assertEqual([r["text"] for r in s.current()],["favorite color orange"])
        self.assertEqual(len(s.search_current("blue")),0)
        s.dispute(b["id"]); self.assertEqual(len(s.current()),0)

class T4(unittest.TestCase):
    def test_redaction(self):
        sample="a"+"@"+"b.com"; out,hits=redaction.redact_text(f"mail {sample} call 555-123-4567")
        self.assertNotIn(sample,out); self.assertTrue(hits)
    def test_pairing(self):
        p=pairing.Pairing(); code=p.issue_code()
        self.assertFalse(p.redeem(code)["ok"])
        self.assertTrue(p.redeem(code,owner_approved=True)["ok"])
        self.assertTrue(p.revoke()["ok"])

class T5(unittest.TestCase):
    def test_shared_redaction_covers_uia_tree(self):
        fake="x"*16
        tree={"title":"Inbox user@example.com",
              "address":"https://example.com/?token="+fake,
              "children":[{"name":"Bearer "+fake},{"name":"call 555-123-4567"}]}
        out=seams.redact_uia_tree(tree)
        blob=str(out)
        self.assertNotIn(fake,blob); self.assertNotIn("555-123-4567",blob)
        self.assertIn("[REDACTED:url-token]",out["address"])
        self.assertIn("[REDACTED:bearer]",out["children"][0]["name"])
    def test_approval_binding_fails_closed_on_drift(self):
        state={"window":"editor","focus":"save"}
        binding=seams.bind_approval("msg-1","click",{"x":1,"y":2},state)
        self.assertTrue(seams.verify_approval(binding,"click",{"x":1,"y":2},state))
        self.assertFalse(seams.verify_approval(binding,"click",{"x":9,"y":2},state))
        self.assertFalse(seams.verify_approval(
            binding,"click",{"x":1,"y":2},{"window":"editor","focus":"delete"}))
        self.assertFalse(seams.verify_approval(binding,"type",{"x":1,"y":2},state))
    def test_rag_abstain_escalates_no_fallback(self):
        out=seams.route_rag_result({"abstain":True,"reason":"no current source"})
        self.assertEqual(out["route"],"security_ask_first")
        self.assertIsNone(out["fallback"])
        ok=seams.route_rag_result({"abstain":False,"sources":["doc-1"]})
        self.assertEqual(ok["route"],"answer_with_provenance")
        self.assertEqual(ok["sources"],["doc-1"])
    def test_loop_key_state_aware(self):
        a=seams.loop_key("click","save",{"step":1})
        self.assertEqual(a,seams.loop_key("click","save",{"step":1}))
        self.assertNotEqual(a,seams.loop_key("click","save",{"step":2}))
        self.assertNotEqual(a,seams.loop_key("click","cancel",{"step":1}))

class T6(unittest.TestCase):
    def test_kill_switch_and_overlap_lock(self):
        import tempfile, pathlib as pl
        with tempfile.TemporaryDirectory() as td:
            off=pl.Path(td)/"sweep.off"
            self.assertFalse(scheduled_sweep.kill_switch_present(off))
            off.write_text("")
            self.assertTrue(scheduled_sweep.kill_switch_present(off))
            lock=scheduled_sweep.OverlapLock(pl.Path(td)/"sweep.lock")
            self.assertTrue(lock.acquire())
            self.assertFalse(scheduled_sweep.OverlapLock(
                pl.Path(td)/"sweep.lock").acquire())
            self.assertTrue(lock.release())
            with scheduled_sweep.OverlapLock(pl.Path(td)/"sweep.lock"):
                pass
            self.assertTrue(scheduled_sweep.OverlapLock(
                pl.Path(td)/"sweep.lock").acquire())
    def test_batch_items_budget(self):
        items=[{"item":"a"*40},{"item":"b"*40},{"item":"c"*40}]
        batches=scheduled_sweep.batch_items(items,110)
        self.assertEqual([len(b) for b in batches],[2,1])
        self.assertEqual(scheduled_sweep.batch_items([],100),[])
        with self.assertRaises(ValueError):
            scheduled_sweep.batch_items(items,0)
    def test_dedupe_keeps_highest_severity(self):
        results={"network":{"findings":[
            {"item":"Listener  Example","severity":"low"},
            {"item":"listener example","severity":"high"},
            {"item":"other","severity":"info"}],
            "items_scanned":3}}
        out=scheduled_sweep.dedupe_findings(results)
        found=out["network"]["findings"]
        self.assertEqual(len(found),2)
        self.assertEqual(found[0]["severity"],"high")
        self.assertEqual(len(results["network"]["findings"]),3)
    def test_triage_gate_fail_closed(self):
        clean={s:{"findings":[{"item":"x","severity":"low"}]}
               for s in scheduled_sweep.SLICES}
        gate=scheduled_sweep.triage_gate(clean)
        self.assertTrue(gate["clean"]); self.assertFalse(gate["alert"])
        truncated=dict(clean); truncated["files"]={"findings":[],"truncated":True}
        gate=scheduled_sweep.triage_gate(truncated)
        self.assertTrue(gate["incomplete_scan"]); self.assertTrue(gate["alert"])
        self.assertFalse(gate["clean"])
        missing={s:clean[s] for s in scheduled_sweep.SLICES[:3]}
        self.assertTrue(scheduled_sweep.triage_gate(missing)["alert"])
        errored=dict(clean); errored["network"]={"findings":[],"error":"timeout"}
        self.assertTrue(scheduled_sweep.triage_gate(errored)["alert"])
        high=dict(clean)
        high["persistence"]={"findings":[{"item":"y","severity":"critical"}]}
        gate=scheduled_sweep.triage_gate(high)
        self.assertTrue(gate["has_high_risk"]); self.assertTrue(gate["alert"])
        self.assertTrue(scheduled_sweep.triage_gate(
            clean,baseline_tampered=True)["alert"])
    def test_baseline_hmac_and_retention(self):
        key=b"synthetic-test-key"
        digest=scheduled_sweep.sign_baseline(b"baseline-bytes",key)
        self.assertTrue(scheduled_sweep.verify_baseline(
            b"baseline-bytes",key,digest))
        self.assertFalse(scheduled_sweep.verify_baseline(
            b"tampered-bytes",key,digest))
        names=[f"security_sweep_2026-12-{d:02d}.md" for d in range(1,32)]
        plan=scheduled_sweep.retention_plan(names,keep=30)
        self.assertEqual(len(plan["keep"]),30)
        self.assertEqual(plan["prune"],["security_sweep_2026-12-01.md"])
        self.assertEqual(scheduled_sweep.retention_plan(names,keep=0)["keep"],[])

class T7(unittest.TestCase):
    def test_orchestrator_zero_skip_and_key_gate(self):
        self.assertFalse(sweep_orchestrator.plan(0)["run_llm"])
        self.assertTrue(sweep_orchestrator.plan(3)["run_llm"])
        with self.assertRaises(SystemExit):
            sweep_orchestrator.require_key({})
