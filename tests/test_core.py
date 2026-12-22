import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/loopguard"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/agent-protocol"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/validators"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/hands-mcp"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/memory"))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"src/pairing"))
from loopguard import LoopGuard,LoopStop
import protocol, validators, server, uia_driver, temporal_store, redaction, pairing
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
