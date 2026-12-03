"""Retain full bytes from one completely validated original plan, without replay."""
from __future__ import annotations
import io,struct,threading
import hia_cold_journal_diagnostic as d

def extract(stream,plan_raw,target_image,*,expected_plan_sha256,expected_nodes,
            expected_physical_sha256,driver_pid,deadline_ns,observation_deadline=None):
    d.require(type(target_image) is bytes and len(target_image)>=176,"complete target image required")
    d.require(threading.active_count()==1,"isolated parser extension")
    original_capture,original_journal=d.ResultCapture,d.DiagnosticJournal
    cases=[];instances=[]
    class FullCapture(original_capture):
        def __init__(self,node,result_size):
            super().__init__(node,result_size)
            d.require(0<=result_size<=64*d.MIB,"full result retention bound")
            self.raw=bytearray()
        def feed(self,raw):
            super().feed(raw)
            self.raw.extend(raw)
    class FullJournal(original_journal):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.raw_handles={};instances.append(self)
        def exact_handle(self,ident):
            handle=self.handle(ident);raw=self.raw_handles.get(ident)
            d.require(raw is not None and len(raw)==handle["size"]
                      and d.sha(raw)==handle["current_sha256"],
                      "complete current live-handle bytes are unavailable")
            return raw
        def commit_result(self,node,capture,record):
            # The parent finish_record has already validated the complete
            # plan prefix, request, receipt, partitions and observed FD map.
            op,args,ident=node["op"],node["args"],node["id"]
            raw=bytes(capture.raw)
            d.require(len(raw)==capture.size and d.sha(raw)==capture.digest.hexdigest(),
                      "full retained result differs from admitted bytes")
            selected=None
            if op==5:
                run=self.runs[-1]
                d.require(run["record"]==self.completed and run["decoded"]
                          and run["journal_failure_u64"]=="0"
                          and run["original_driver_custody_fields_valid"],
                          "only fully admitted original RUNs may retain cases")
                image=self.exact_handle(args[0])
                if image==target_image:
                    d.require(len(args)==5 and args[3]==0 and args[4]==0,
                              "selected original case must have no mutable or passed descriptors")
                    d.require(self.handle(args[0])["kind"]==0 and self.handle(args[1])["kind"]==0,
                              "selected image and stdin must be immutable")
                    stdin=self.exact_handle(args[1])
                    parts={};at=64
                    for part in capture.parts:
                        body=raw[at:at+part["size"]];at+=part["size"]
                        d.require(d.pin(body)=={"bytes":str(part["seen"]),"sha256":part["digest"].hexdigest()},
                                  "complete retained RUN partition differs")
                        parts[part["name"]]=body
                    d.require(at==len(raw) and not parts["shared"],"complete RUN partition consumption")
                    argv=d.plan_argv(node["payload"])
                    d.require([v.hex() for v in argv]==[v["hex"] for v in run["request"]["argv"]],
                              "actual original argv equals complete plan argv")
                    d.require(run["request"]["environment_hex"]==[v.hex() for v in d.ENVIRONMENT],
                              "actual original environment")
                    selected={"record":self.completed,"stdin":stdin,"parts":parts,
                              "argv":argv,"exit_code":int(run["receipt"]["exit_code_signed"]),
                              "custody":run,"result":raw}
                # Parent validation deliberately clears unobserved mutable
                # hashes. Never retain an old raw snapshot as a current input.
                for value in ([args[3]] if args[3] else [])+list(args[5:]):
                    if self.handle(value)["kind"] in (1,3,4):
                        self.raw_handles.pop(value,None)
                if args[3]:
                    at=64
                    for part in capture.parts:
                        if part["name"]=="shared":
                            self.raw_handles[args[3]]=raw[at:at+part["size"]]
                        at+=part["size"]
            super().commit_result(node,capture,record)
            if op==11:
                for value in args:self.raw_handles.pop(value,None)
            elif ident:
                self.raw_handles[ident]=raw
                d.require(len(self.raw_handles)<=4096,"original live-handle limit")
            if selected is not None:cases.append(selected)
    d.ResultCapture,d.DiagnosticJournal=FullCapture,FullJournal
    try:
        report=d.parse_stream(stream,plan_raw,expected_plan_sha256=expected_plan_sha256,
            expected_nodes=expected_nodes,expected_physical_sha256=expected_physical_sha256,
            driver_pid=driver_pid,deadline_ns=deadline_ns,observation_deadline=observation_deadline)
        d.require(report["all_plan_records_and_physical_frames_complete"]
                  and report["all_plan_records_complete"] and not report["failed_records"],
                  "a partial/failed original plan cannot admit a replay corpus")
        d.require(len(instances)==1,"one original parser instance")
        selected_runs=[r for r in report["run_custody"]
                       if r["inputs"][0]["current_sha256"]==d.sha(target_image)
                       and r["inputs"][0]["bytes"]==str(len(target_image))]
        d.require([r["record"] for r in selected_runs]==[c["record"] for c in cases],
                  "all selected original RUNs retained exactly once and in original order")
        return report,cases
    finally:
        d.ResultCapture,d.DiagnosticJournal=original_capture,original_journal
