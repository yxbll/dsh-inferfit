"""No-inference integration tests for Studio's local host. No real SSH or provider calls."""
import base64
from contextlib import ExitStack
import importlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
from worker import Studio, ARCHIVE, records
from inferfit import observer, providers, catalog, remote, auto
import access, agent, multi as compare, reports as compare_report


def example(labels=("Atlas","Birch")):
    return dict(schema="inferfit-compare-v1",version="0.10.2",created="2026-01-01T00:00:00+00:00",
                identity={}, plan=dict(mode="api",model="Simulated",output=128,repeats=2,warmup=True,
                    temperature=0.0,seed=42,top_p=1,prompt_type="generated"),
                targets=[dict(label=label,hardware=dict(cpu="Example",gpu="",ram_gib=None),
                    trials=[dict(run=i,prompt_tokens=50,output_tokens=128,first_ms=200,
                            duration_s=8,end_tps=16,decode_tps=None,finish="length",cached_tokens=None,
                            prompt_evaluated=50) for i in (1,2)]) for label in labels])


def server(host="alpha.example",hostname="alpha"):
    return dict(ssh=dict(host=host,user="test",port=22),target=dict(hostname=hostname,port=9321,model="example-model",
           physical_cores=6,logical_cpus=12,cpu="Example"))


class TestStudio(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)
        path=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.root=path
        self.block=[]
        def deny(*a,**kw):
            self.block.append(1)
            raise AssertionError("A real system call was attempted")
        for name in ["socket.create_connection","subprocess.Popen","inferfit.observer.host",
                     "inferfit.core.hardware","inferfit.auto.chat","inferfit.telemetry.copy_benchmark",
                     "inferfit.bridge.Bridge.start","multistep.perform","inferfit.providers.response"]:
            self.stack.enter_context(patch(name,side_effect=deny))
        self.app=Studio(path)
        self.app.review=False
        self.app.strata=False
        self.app.consent.granted.update({"compute","files","ssh","bridge","provider","sensors","chat","inspect"})
        self.call=self.app.dispatch
        self.addCleanup(self.assertEqual,self.block,[])
        self.addCleanup(self.app.close)

    def add(self,name="Alpha",doc=None,**kw):
        return self.call("server.import",dict(name=name,profile=json.dumps(doc or server()),**kw))

    def test_idle(self):
        state=self.call("init",{})
        self.assertEqual(state["settings"]["target"],"local")
        self.assertFalse(state["snapshot"]["monitor"])
        self.assertFalse(state["snapshot"]["api"]["running"])
        self.assertFalse(state["snapshot"]["samples"])
        self.assertFalse(state["catalog"])
        self.assertIsNone(state["snapshot"]["job"])

    def test_core_archive_is_source_only(self):
        with zipfile.ZipFile(io.BytesIO(agent.program_bytes())) as data:
            self.assertIsNone(data.testzip())
            for name in data.namelist():
                self.assertTrue(name in ("LICENSE","__main__.py","multistep.py") or
                                (name.startswith("inferfit/") and name.endswith(("/",".py",".c"))),name)

    def test_session_key_and_provider_origin(self):
        record=dict(id="alpha",protocol="openai",name="Example",url="https://example.org/v1",models=["m","m"])
        secret="mock-test-only"
        self.call("provider.save",dict(record=record,key=secret))
        self.assertNotIn(secret,(self.root/"desktop.json").read_text())
        self.assertNotIn(secret,json.dumps(self.call("init",{})))
        p=self.app.store.provider("alpha")
        self.assertEqual(self.app.store.secret(p),secret)
        self.assertEqual(p["models"],["m"])
        self.assertRaises(ValueError,self.call,"provider.models",dict(id="alpha",keep=True,
                           record=dict(record,url="https://example.com/v1")))
        self.assertRaises(ValueError,self.call,"provider.save",dict(id="alpha",keep=True,
                           record=dict(record,protocol="anthropic")))
        self.assertRaises(ValueError,self.call,"provider.save",dict(id="alpha",
                           record=dict(record,url="http://example.com")))
        self.call("provider.delete",dict(id="alpha"))
        self.assertFalse(self.app.store.secret(p))

    def test_offline_preflight(self):
        for mode, count in [("quick",6),("full",28),("copy",0),("scan",0)]:
            self.assertEqual(self.call("preview",dict(mode=mode,target="local"))["summary"]["count"],count)
        arg=dict(mode="custom",target="local",settings=dict(inputs="2K, 4K, 8K",repeats=3,output=512))
        result=self.call("preview",arg)["summary"]
        self.assertEqual(result["count"],9)
        self.assertEqual(result["steps"][2],(8192,512,3))
        for changes in [dict(inputs="2K,2K"),dict(inputs="48"),dict(inputs="2K",prompt="hi"),
                        dict(inputs="2K",repeats=0),dict(inputs="2K",temperature=3),
                        dict(inputs="2K",port=0), dict(inputs="1K",output=32769)]:
            self.assertRaises(ValueError,self.call,"preview",dict(arg,settings=changes))

    def test_import_offline_no_restart_transferred(self):
        doc=server()
        uid=self.add(doc=doc)
        self.call("select",dict(target=uid))
        self.assertEqual(self.call("server.check",dict(id=uid))["port"],9321)
        for mode in ("quick","full","custom","cpu","memory"):
            self.call("preview",dict(mode=mode,target=uid))
        for mode in ("tune","experts","scan","copy","other"):
            self.assertRaises(ValueError,self.call,"preview",dict(mode=mode,target=uid))
        self.call("server.remove",dict(id=uid))
        self.assertEqual(self.app.uid,"local")
        self.assertTrue((self.root/"profiles"/(uid+".local.json")).is_file())

    def test_confirm_once_expiry_and_target(self):
        uid=self.add()
        req=dict(mode="quick",target="local")
        a=self.call("prepare",req)
        self.assertRaises(ValueError,self.call,"execute",dict(ticket=a["ticket"]))
        self.assertRaises(ValueError,self.call,"execute",dict(ticket=a["ticket"],confirm=True))
        a=self.call("prepare",req)
        with patch("jobs.time.monotonic",return_value=time.monotonic()+121):
            self.assertRaises(ValueError,self.call,"execute",dict(ticket=a["ticket"],confirm=True))
        a=self.call("prepare",req)
        self.call("select",dict(target=uid))
        self.assertRaises(ValueError,self.call,"execute",dict(ticket=a["ticket"],confirm=True))

    def test_preview_only_never_arms_job(self):
        args=dict(mode="custom",target="local",settings=dict(prompt="private unit test"))
        self.assertNotIn("ticket",self.call("preview",args))
        self.assertIsNone(self.app.jobs.ticket)
        self.assertRaises(ValueError,self.call,"preview",dict(args,settings={"prompt":""}))
        armed=self.call("prepare",args)
        self.call("dismiss",{"ticket":armed["ticket"]})
        self.assertIsNone(self.app.jobs.ticket)
        self.call("prepare",args)
        with patch("jobs.time.monotonic",return_value=time.monotonic()+125):
            self.app.idle_check()
        self.assertIsNone(self.app.jobs.ticket)

    def test_disconnected_monitor_pauses(self):
        ready=threading.Event()
        def sample(stop,interval,emit):
            ready.set()
            stop.wait(3)
        with patch.object(observer,"stream",side_effect=sample):
            self.call("monitor.start",dict(target="local",interval=2))
            self.assertTrue(ready.wait(1))
            self.assertTrue(self.call("heartbeat",{}))
            self.app.last_contact -= 151
            self.app.idle_check()
        self.assertFalse(self.app.live())
        self.assertFalse(self.call("heartbeat",{}))

    def test_comparison_probe_never_runs_a_trial(self):
        ids=[self.add(),self.add("Beta",server("beta.example","beta"))]
        plan=self.call("prepare",dict(mode="probe",targets=ids,settings=dict(mode="api")))
        self.assertEqual(plan["summary"]["count"],0)
        def probe(host,message,payload):
            self.assertEqual(message["phase"],"probe")
            return dict(ok=dict(node=host.hostname,models=["demo"],hardware=dict(cpu="test",gpu="",ram_gib=None)))
        with patch.object(compare.Host,"execute",new=probe),patch.object(compare,"source_payload",return_value=b""):
            self.call("execute",dict(ticket=plan["ticket"],confirm=True))
            self.app.jobs.thread.join(2)
        state=self.app.jobs.state()
        self.assertEqual(state["status"],"done",state["log"])
        self.assertEqual(state["model"],"demo")
        self.assertNotIn("record",state)

    def test_service_forwarding_and_chat_use_explicit_confirmation(self):
        r=dict(id="demo",protocol="openai",url="https://example.com/v1",name="Test",models=["demo-model"])
        self.call("provider.save",dict(record=r,key="test-only"))
        with patch.object(providers,"complete",return_value={"text":"simulated"}) as complete:
            args=dict(id="demo",model="demo-model",prompt="example")
            self.assertRaises(ValueError,self.call,"provider.chat",args)
            complete.assert_not_called()
            self.assertEqual(self.call("provider.chat",dict(args,confirm=True))["text"],"simulated")
            self.assertEqual(complete.call_args.args[:4],("openai","https://example.com/v1","test-only","demo-model"))
        with patch.object(self.app.api,"start") as start:
            self.assertRaises(ValueError,self.call,"api.start",dict(port=18765))
            start.assert_not_called()
            self.call("api.start",dict(port=18765,confirm=True))
            start.assert_called_once_with(18765,inference=False)

    def test_review_mode_denies_live_jobs(self):
        a=self.add()
        self.app.review=True
        for arg in [dict(mode=m,target="local") for m in ["quick","custom","copy","scan"]]+[
                    dict(mode=m,targets=["local",a],settings=dict(mode="api")) for m in ["compare","probe"]]:
            self.assertRaises(ValueError,self.call,"prepare",arg)
            self.assertRaises(ValueError,self.call,"execute",dict(ticket="invalid",confirm=True))
        self.assertRaises(ValueError,self.call,"api.start",dict(port=18765,confirm=True))
        self.assertRaises(ValueError,self.call,"provider.chat",dict(confirm=True))

    def test_remote_custom_envelope_is_private(self):
        uid=self.add()
        self.call("select",dict(target=uid))
        secret="Example content never persisted"
        preview=self.call("prepare",dict(mode="custom",target=uid,
                   settings=dict(prompt=secret,output=20,repeats=2,port=9234,model="new model")))
        self.assertNotIn(secret,json.dumps(preview))
        self.assertNotIn(secret,json.dumps(self.call("init",{})))
        self.assertEqual(preview["summary"]["ports"],[9234])
        self.assertNotIn(secret,(self.root/"desktop.json").read_text())
        model=(self.root/"profiles"/(uid+".local.json"))
        data=json.loads(model.read_text())
        data["target"]["port"]=6789
        model.write_text(json.dumps(data))
        self.assertRaises(ValueError,self.call,"execute",dict(ticket=preview["ticket"],confirm=True))

    def test_mock_local_dispatch_and_duplicate_guard(self):
        req=dict(mode="custom",target="local",settings=dict(inputs="1K",repeats=3,output=64,port=1234))
        pending=threading.Event()
        def fake(opts,root):
            self.assertEqual(opts.custom["inputs"],[1024])
            self.assertTrue(opts.no_copy)
            self.assertEqual(opts.port,1234)
            pending.wait(2)
            return 0
        try:
            with patch.object(auto,"live",side_effect=fake) as mocked:
                ticket=self.call("prepare",req)["ticket"]
                self.call("execute",dict(ticket=ticket,confirm=True))
                self.assertRaises(ValueError,self.call,"select",dict(target="local"))
                self.assertRaises(ValueError,self.call,"execute",dict(ticket=ticket,confirm=True))
                pending.set()
                self.app.jobs.thread.join(3)
                self.assertEqual(mocked.call_count,1)
                self.assertEqual(self.app.jobs.state()["status"],"done")
        finally:
            pending.set()

    def test_mock_remote_dispatch(self):
        uid=self.add()
        self.call("select",dict(target=uid))
        request=dict(mode="custom",target=uid,settings=dict(inputs="4K, 8K",repeats=2,output=128))
        with patch.object(self.app.jobs,"remote_task",return_value=0) as task:
            ticket=self.call("prepare",request)["ticket"]
            self.call("execute",dict(ticket=ticket,confirm=True))
            self.app.jobs.thread.join(2)
            self.assertEqual(task.call_args.args[2]["inputs"],[4096,8192])
            self.assertEqual(task.call_args.args[2]["port"],9321)
            self.assertEqual(self.app.jobs.state()["status"],"done")

    def test_compare_aliases_and_export(self):
        uid=self.add()
        b=self.add("Beta",server("beta.example","beta"))
        self.assertRaises(ValueError,self.call,"preview",dict(mode="compare",targets=[uid,uid],settings={}))
        for named in (False,True):
            args=dict(mode="compare",targets=[uid,b],settings=dict(mode="api",repeats=2),named=named)
            with patch.object(compare,"execute",side_effect=lambda *a,**kw:example(kw["labels"] or ["A","B"])):
                ticket=self.call("prepare",args)["ticket"]
                self.call("execute",dict(ticket=ticket,confirm=True))
                self.app.jobs.thread.join(5)
            state=self.app.jobs.state()
            self.assertEqual(state["status"],"done",state.get("log"))
            item=self.call("history.open",dict(id=state["record"]))
            self.assertTrue(item["stats"]["matched"])
            self.assertEqual(item["stats"]["rows"][0]["label"],"Alpha" if named else "A")
            for f in ["summary.csv","trials.csv","report.html","comparison.json"]:
                answer=self.call("history.download",dict(id=state["record"],file=f))
                self.assertTrue(answer["content"])
            self.assertRaises(ValueError,self.call,"history.download",dict(id=state["record"],file="studio.json"))
            self.assertRaises(ValueError,self.call,"history.open",dict(id="../profiles"))

    def test_mismatched_result(self):
        doc=example()
        doc["targets"][1]["trials"][0]["prompt_tokens"]=42
        data=compare_report.analyze(doc)
        self.assertFalse(data["matched"])
        self.assertFalse(data["leaders"])

    def test_local_telemetry_mock_and_tariff(self):
        event=threading.Event()
        def sampler(stop,interval,emit):
            emit(dict(hardware=dict(cpu="Example",ram_gib=20)))
            for i in range(3):
                emit(dict(sample=dict(gpu_index=0, at=f"2026-01-10T12:00:0{i}+00:00",
                                      cpu_pct=20,ram_mib=2048,power_w=100)))
            event.set()
            stop.wait(3)
        with patch.object(observer,"stream",side_effect=sampler):
            self.call("monitor.start",dict(interval=1,target="local",record=True))
            self.assertTrue(event.wait(2))
            self.call("monitor.stop",{})
        snap=self.call("snapshot",{})
        self.assertFalse(snap["monitor"])
        self.assertEqual(len(snap["samples"]),3)
        bill=snap["ledger"]["gpu"]["session"]
        self.assertAlmostEqual(bill["cost"],.6*2*100/3600000)
        self.call("energy.update",dict(target="local",rate=1.2,fixed=0))
        self.assertEqual(self.call("snapshot",{})["ledger"]["gpu"]["session"]["cost"],bill["cost"])
        self.assertIn("gpu",base64.b64decode(self.call("energy.export",{})["content"]).decode("utf-8-sig"))
        item=self.call("init",{})["settings"]["records"][0]
        self.assertEqual(len(self.call("history.open",dict(id=item["id"]))["points"]),3)
        self.call("select",dict(target=self.add()))
        self.assertFalse(self.call("snapshot",{})["samples"])

    def test_model_capacity_and_synthetic_catalog(self):
        lib=self.root/"models";lib.mkdir()
        (lib/"sample.gguf").write_bytes(b"test")
        with patch.object(catalog,"standard_roots",return_value=[lib]):
            cat=self.call("models.scan",dict(mode="files",port=8000))
        self.assertEqual(len(cat["files"]),1)
        x=self.call("models.capacity",dict(weights=8,ram=16,vram=6,kv=1,reserve=1))
        self.assertEqual(x["status"],"hybrid_candidate")
        self.assertEqual(x["min_host_weights_gib"],4)
        self.assertRaises(ValueError,self.call,"models.capacity",dict(weights=0,ram=16,vram=6,kv=1,reserve=1))

    def test_import_formats(self):
        encode=lambda data:base64.b64encode(data).decode("ascii")
        csv=b"timestamp_utc,cpu_pct,power_w\n2026-01-01T01:02:03+00:00,10,12\n"
        self.assertEqual(self.call("history.upload",dict(name="sample.csv",content=encode(csv)))["points"][0]["cpu_pct"],10)
        self.assertRaises(ValueError,self.call,"history.upload",dict(name="file.html",content=encode(csv)))
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,"w") as out:
            out.writestr("comparison.json",json.dumps(example()))
        self.assertEqual(self.call("history.upload",dict(name="sample.zip",content=encode(stream.getvalue())))["kind"],"comparison")
        self.assertRaises(ValueError,self.call,"history.upload",dict(name="file.json",content=encode(b"[]")))

    def test_unknown_method(self):
        self.assertRaises(ValueError,self.call,"test",{})
        self.assertRaises(ValueError,self.call,"api.token",dict(confirm=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
