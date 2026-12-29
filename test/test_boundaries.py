"""Synthetic-only behavioral checks. Never open a connection or run an engine."""
import json
import sys
import time
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone,timedelta

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
from worker import Studio
import access, billing, multistep, multi, reports
from test_studio import example,server


class Permissions(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.studio=Studio(Path(tmp.name))
        self.addCleanup(self.studio.close)
        self.studio.review=False
        self.studio.strata=False
        self.call=self.studio.dispatch
        for fn in ["socket.create_connection","subprocess.Popen","inferfit.observer.host","inferfit.auto.chat",
                   "inferfit.bridge.Bridge.start","inferfit.providers.response"]:
            stub=patch(fn,side_effect=AssertionError("unexpected active operation"))
            mocked=stub.start()
            self.addCleanup(stub.stop)
            self.addCleanup(mocked.assert_not_called)

    def challenge(self,op,options):
        with self.assertRaises(access.NeedsConsent) as raised:
            self.call(op,options)
        return raised.exception

    def test_allow_and_revoke_forget_ticket(self):
        workload=dict(target="local",mode="quick")
        self.assertNotIn("ticket",self.call("preview",workload))
        ask=self.challenge("prepare",workload)
        self.assertEqual(ask.scopes,["compute"])
        accepted=dict(request=ask.key,allow=True)
        self.assertEqual(self.call("access.answer",accepted),["compute"])
        self.assertRaises(ValueError,self.call,"access.answer",accepted)
        token=self.call("prepare",workload)["ticket"]
        self.assertEqual(self.call("access.reset",{}),[])
        self.assertRaises(ValueError,self.call,"execute",dict(ticket=token,confirm=True))
        self.assertEqual(self.challenge("prepare",workload).scopes,["compute"])
        self.assertNotIn("compute",json.dumps(self.studio.store.doc))

    def test_denied_and_expired_requests(self):
        ask=self.challenge("monitor.start",dict(target="local"))
        self.assertEqual(ask.scopes,["sensors"])
        self.assertEqual(self.call("access.answer",dict(request=ask.key,allow=False)),[])
        ask=self.challenge("monitor.start",dict(target="local"))
        with patch("access.time.monotonic",return_value=time.monotonic()+121):
            self.assertRaises(ValueError,self.call,"access.answer",dict(request=ask.key,allow=True))
        self.assertFalse(self.call("access.list",{}))

    def test_server_and_provider_consent_independent(self):
        uid=self.call("server.import",dict(name="Linux",profile=json.dumps(server())))
        s=self.call("init",{})["settings"]
        self.assertNotIn("destination",s["servers"][0])
        self.assertNotIn("hostname",s["servers"][0])
        self.assertEqual(self.challenge("server.verify",dict(id=uid)).scopes,["ssh"])
        self.call("select",dict(target=uid))
        self.assertEqual(set(self.challenge("monitor.start",dict(target=uid)).scopes),{"ssh","sensors"})
        self.assertEqual(set(self.challenge("provider.chat",{}).scopes),{"provider","chat"})
        self.assertEqual(set(self.challenge("api.start",dict(inference=True)).scopes),{"bridge","forward","provider","chat"})
        self.assertEqual(self.challenge("models.scan",dict(mode="files")).scopes,["files"])
        self.assertEqual(self.challenge("models.scan",dict(mode="services")).scopes,["loopback"])
        self.assertRaisesRegex(ValueError,"strata_disabled",self.call,"prepare",dict(target=uid,mode="tune"))

    def test_import_cannot_grant_restart_or_persist_password(self):
        doc=server()
        doc["ssh"]["password"]="not-a-real-password"
        with self.assertRaises(ValueError):
            self.call("server.import",dict(name="Sample",profile=json.dumps(doc)))
        self.assertEqual(self.studio.store.doc["servers"],[])
        self.assertEqual(list((self.studio.store.root/"profiles").glob("*.json")),[])

    def test_actual_scope_checked_again_at_execution(self):
        uid=self.call("server.import",dict(name="Linux",profile=json.dumps(server())))
        self.call("select",dict(target=uid))
        self.studio.consent.granted.add("compute")
        # Scope checks at execution derive from the frozen targets, never the requester's claims.
        req=dict(target=uid,targets=["local"],mode="quick")
        with self.assertRaises(access.NeedsConsent):
            self.call("prepare",req)


class Measurements(unittest.TestCase):
    def test_gap_and_channel_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            b=billing.Ledger(tmp)
            t=datetime(2026,1,1,12,tzinfo=timezone.utc)
            def feed(n,power,rate=.6,fixed=0):
                b.feed("host",dict(at=(t+timedelta(seconds=n)).isoformat(),power_w=power),1,rate,fixed)
            feed(0,100);feed(2,200)
            self.assertAlmostEqual(b.stats("host","gpu").kwh,300/3600000)
            feed(9,100);feed(10,100,1.2)
            feed(11,120,fixed=200);feed(12,110,fixed=200)
            b.pause()
            self.assertEqual(b.stats("host","gpu").seconds,3)
            self.assertEqual(b.stats("host","fixed").seconds,1)
            restored=billing.Ledger(tmp)
            self.assertAlmostEqual(restored.stats("host","gpu","all").cost,(300*.6+100*1.2)/3600000)
            self.assertFalse(restored.stats("host","gpu","session").intervals)

    def test_gguf_memory_units_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/"models"/"gguf";d.mkdir(parents=True)
            exe=d/"llama-bench";exe.write_bytes(b"mock");exe.chmod(0o700)
            (d/"test.gguf").write_bytes(b"sample")
            p=multistep.settings(dict(mode="gguf",folder="gguf",threads=2))
            from inferfit import cpu_bench
            with patch("sys.platform","linux"),patch.object(Path,"home",return_value=Path(tmp)),\
                 patch("shutil.which",return_value="taskset"),patch("os.sched_getaffinity",return_value={0,1},create=True),\
                 patch.object(cpu_bench,"info",side_effect=[dict(MemAvailable=3072),dict(MemAvailable=1024)]),\
                 patch("subprocess.run",side_effect=AssertionError("probe must not execute")):
                self.assertEqual(multistep.gguf(p,dict(work_dir="models"),None)["identity"]["size"],6)
                self.assertRaisesRegex(multistep.CheckFailed,"memory",multistep.gguf,p,dict(work_dir="models"),None)

    def test_cancel_before_first_measurement(self):
        from threading import Event
        cancel=Event()
        hosts=[multi.Host(),multi.Host()]
        with patch.object(multi,"preview",return_value=multistep.settings({})),\
             patch.object(multi.Host,"execute",side_effect=AssertionError("cancelled")):
            cancel.set()
            self.assertRaisesRegex(multistep.CheckFailed,"cancelled",multi.execute,hosts,{},stop=cancel)

    def test_report_roundtrip_without_raw_prompt(self):
        doc=example(("=not-a-formula","Example"))
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/"out"
            self.assertTrue(reports.export(doc,folder)["matched"])
            self.assertTrue((folder/"summary.csv").read_text(encoding="utf-8-sig").splitlines()[1].startswith("'="))
            self.assertTrue(reports.analyze(json.loads((folder/"comparison.json").read_bytes()))["matched"])
            self.assertRaises(FileExistsError,reports.export,doc,folder)

if __name__=="__main__":
    unittest.main()
