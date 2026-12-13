"""Private reference-VM instrumentation; no product file or VM algorithm is edited.

Only the two frozen original unittest methods may construct a profiled machine.
The original invoke/tick implementation still performs every HIA operation.
Checkpoint I/O and bookkeeping are included in the one120+3 diagnostic owner.
"""
from __future__ import annotations
import hashlib,json,os,time
from pathlib import Path

ORIGINAL_STEPS=2_000_000
DIAGNOSTIC_STEPS=4_000_000
HEAP_BYTES=16<<20
MAX_DEPTH=256
MAX_MACHINES=3
EXPECTED_IDS=(
 "tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests.test_partial_module_representation_does_not_fabricate_or_admit_an_import",
 "tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_independent_VM_full_frame_and_real_partial_import_not_admitted",
)
EXPECTED_CASE_MACHINES=(1,2)

def require(condition,message):
    if not condition:raise ValueError(message)

def wire(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)+"\n").encode()

def identity(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
      "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

class DiagnosticProfiles:
    def __init__(self,runtime,output):
        self.runtime=runtime
        self.original_machine=runtime._Machine
        self.output=Path(output)
        self.active_case=None
        self.case_order=[]
        self.case_counts={name:0 for name in EXPECTED_IDS}
        self.machines=[]
        self.raw_artifacts=[]
        require(self.output.is_dir() and not self.output.is_symlink()
          and self.output.resolve()==self.output,"ordinary absolute diagnostic output required")
        registry=self
        original=self.original_machine

        class InstrumentedMachine(original):
            def __init__(self,program,max_steps,max_heap_bytes,allocation_fail_at,max_call_depth):
                require((max_steps,max_heap_bytes,allocation_fail_at,max_call_depth)==
                  (ORIGINAL_STEPS,HEAP_BYTES,None,MAX_DEPTH),
                  "an original reference helper VM limit changed")
                case=registry.active_case
                require(case in EXPECTED_IDS and len(registry.machines)<MAX_MACHINES,
                  "unexpected diagnostic machine or absent active original method")
                case_index=EXPECTED_IDS.index(case)
                require(registry.case_counts[case]<EXPECTED_CASE_MACHINES[case_index],
                  "original method constructed an unexpected additional machine")
                original.__init__(self,program,DIAGNOSTIC_STEPS,max_heap_bytes,allocation_fail_at,max_call_depth)
                self.diagnostic_index=len(registry.machines)
                self.diagnostic_case=case
                self.diagnostic_original_limit=max_steps
                self.diagnostic_stack=[]
                self.diagnostic_counts={name:{"calls":0,"inclusive_ticks":0,"exclusive_ticks":0}
                  for name in self.functions}
                self.diagnostic_function_ids={name:{
                    "definition":identity(wire(fn)),
                    "params":[p["type"] for p in fn["params"]],"returns":fn["returns"],
                    "blocks":len(fn["blocks"]),"ops":sum(len(b["ops"]) for b in fn["blocks"])
                  } for name,fn in self.functions.items()}
                self.diagnostic_program=identity(program.canonical_bytes)
                self.diagnostic_peak_depth=0
                self.diagnostic_threshold=None
                self.diagnostic_error=None
                self.diagnostic_root_started=False
                self.diagnostic_root_ended=False
                self.diagnostic_returned=False
                self.diagnostic_return_values=None
                self.diagnostic_started_ns=None
                self.diagnostic_ended_ns=None
                self.diagnostic_roots=None
                self.diagnostic_input=None
                self.diagnostic_initial_buffers=None
                self.diagnostic_output=None
                self.diagnostic_prefix=None
                registry.case_counts[case]+=1
                registry.machines.append(self)

            def diagnostic_snapshot(self,stage):
                # Counts include open frames, without assigning child ticks to
                # both caller-exclusive and callee-exclusive totals.
                rows={name:dict(row) for name,row in self.diagnostic_counts.items()}
                frames=self.diagnostic_stack
                for index,frame in enumerate(frames):
                    elapsed=self.steps-frame["started_at_tick"]
                    active_child=(self.steps-frames[index+1]["started_at_tick"]) if index+1<len(frames) else 0
                    exclusive=elapsed-frame["closed_child_ticks"]-active_child
                    require(exclusive>=0,"negative observed exclusive HIA ticks")
                    rows[frame["function"]]["inclusive_ticks"]+=elapsed
                    rows[frame["function"]]["exclusive_ticks"]+=exclusive
                require(sum(row["exclusive_ticks"] for row in rows.values())==self.steps,
                  "profile exclusive ticks do not partition the original VM counter")
                return {"schema":"hepta.audit.reference-vm-machine-observation.v1",
                  "stage":stage,"machine_index":self.diagnostic_index,"test_id":self.diagnostic_case,
                  "monotonic_ns":time.monotonic_ns(),"original_reference_max_steps":ORIGINAL_STEPS,
                  "diagnostic_max_steps":DIAGNOSTIC_STEPS,"actual_heap_limit":self.max_heap_bytes,
                  "actual_call_depth_limit":self.max_call_depth,"allocation_fail_at":self.allocation_fail_at,
                  "last_observed_steps":self.steps,
                  "terminal_total_steps":self.steps if self.diagnostic_root_ended else None,
                  "terminal_total_known":self.diagnostic_root_ended,
                  "last_observation_is_lower_bound_if_interrupted":not self.diagnostic_root_ended,
                  "root_invocation_started":self.diagnostic_root_started,
                  "root_invocation_ended":self.diagnostic_root_ended,
                  "VM_returned":self.diagnostic_returned,"return_values":self.diagnostic_return_values,
                  "original_limit_crossed":self.steps>ORIGINAL_STEPS,
                  "diagnostic_limit_crossed":self.steps>DIAGNOSTIC_STEPS,
                  "current_HIA_call_stack":[{"function":f["function"],"depth":f["depth"],
                    "started_at_tick":f["started_at_tick"]} for f in frames],
                  "original_limit_first_crossing":self.diagnostic_threshold,
                  "first_exception_before_unwind":self.diagnostic_error,
                  "peak_HIA_call_depth":self.diagnostic_peak_depth,
                  "function_counts":rows,"function_identities":self.diagnostic_function_ids,
                  "program_canonical":self.diagnostic_program,"input":self.diagnostic_input,
                  "initial_buffers":self.diagnostic_initial_buffers,"final_output_buffer":self.diagnostic_output,
                  "returned_output_prefix":self.diagnostic_prefix,
                  "invoke_started_ns":self.diagnostic_started_ns,"invoke_ended_ns":self.diagnostic_ended_ns,
                  "instrumented_invoke_wall_seconds":None if self.diagnostic_ended_ns is None else
                    (self.diagnostic_ended_ns-self.diagnostic_started_ns)/1e9,
                  "wall_time_includes_instrumentation":True,
                  "invoke_clock_scope":"Root invoke includes tick/call bookkeeping and threshold I/O; constructor/input capture and final output publication are outside this sub-timer but inside the120s owner.",
                  "native_execution":False,
                  "qualification_pass":False,"original_2m_failure_relabelled":False}

            def diagnostic_checkpoint(self,stage,freeze_threshold=False):
                value=self.diagnostic_snapshot(stage)
                registry.atomic_json("vm-%02d.latest.json"%self.diagnostic_index,value)
                if freeze_threshold:
                    registry.new_json("vm-%02d.original-limit.json"%self.diagnostic_index,value)

            def tick(self):
                original.tick(self)
                if self.steps==ORIGINAL_STEPS+1:
                    require(self.diagnostic_threshold is None,"original threshold observed twice")
                    self.diagnostic_threshold={"step":self.steps,"monotonic_ns":time.monotonic_ns(),
                      "HIA_call_stack":[{"function":f["function"],"depth":f["depth"],
                        "started_at_tick":f["started_at_tick"]} for f in self.diagnostic_stack]}
                    self.diagnostic_checkpoint("ORIGINAL_2000001_TICK_OBSERVED",freeze_threshold=True)

            def invoke(self,fn,arguments,depth=0):
                root=not self.diagnostic_stack
                if root:
                    require(not self.diagnostic_root_started and depth==0 and registry.active_case==self.diagnostic_case,
                      "a diagnostic machine cannot retry its root invocation")
                    require(fn["name"]=="f0" and [p["type"] for p in fn["params"]]==["readbuf","mutbuf","mutbuf"]
                      and fn["returns"]==["u32"] and len(arguments)==3,
                      "exact original JSON helper entry signature differs")
                    roots=[runtime._underlying(v) for v in arguments]
                    require(all(type(v) is runtime._View for v in arguments)
                      and [v.mutable for v in arguments]==[False,True,True]
                      and len({id(r) for r in roots})==3
                      and all(type(r) is runtime._Owner and type(r.data) is bytearray for r in roots),
                      "exact three original helper buffers differ")
                    self.diagnostic_roots=roots
                    self.diagnostic_input=registry.raw("vm-%02d.input.json"%self.diagnostic_index,bytes(roots[0].data))
                    self.diagnostic_initial_buffers=[identity(bytes(r.data)) for r in roots]
                    self.diagnostic_root_started=True
                    self.diagnostic_started_ns=time.monotonic_ns()
                name=fn["name"]
                require(depth==len(self.diagnostic_stack) and name in self.diagnostic_counts,
                  "diagnostic call-stack attribution differs")
                frame={"function":name,"depth":depth,"started_at_tick":self.steps,"closed_child_ticks":0}
                self.diagnostic_stack.append(frame)
                self.diagnostic_counts[name]["calls"]+=1
                self.diagnostic_peak_depth=max(self.diagnostic_peak_depth,len(self.diagnostic_stack))
                try:
                    if root:self.diagnostic_checkpoint("ROOT_STARTED")
                    result=original.invoke(self,fn,arguments,depth)
                    if root:
                        require(type(result) is list and len(result)==1 and type(result[0]) is int
                          and 0<=result[0]<=0xffffffff,"original helper returned a different result type")
                        self.diagnostic_return_values=list(result)
                        self.diagnostic_returned=True
                    return result
                except BaseException as error:
                    if self.diagnostic_error is None:
                        self.diagnostic_error={"type":type(error).__name__,"message":str(error),
                          "code":getattr(error,"code",None),"observed_step":self.steps,
                          "HIA_call_stack":[{"function":f["function"],"depth":f["depth"],
                            "started_at_tick":f["started_at_tick"]} for f in self.diagnostic_stack]}
                    raise
                finally:
                    elapsed=self.steps-frame["started_at_tick"]
                    exclusive=elapsed-frame["closed_child_ticks"]
                    require(exclusive>=0 and self.diagnostic_stack[-1] is frame,
                      "diagnostic invocation accounting differs")
                    self.diagnostic_counts[name]["inclusive_ticks"]+=elapsed
                    self.diagnostic_counts[name]["exclusive_ticks"]+=exclusive
                    self.diagnostic_stack.pop()
                    if self.diagnostic_stack:self.diagnostic_stack[-1]["closed_child_ticks"]+=elapsed
                    if root:
                        self.diagnostic_root_ended=True
                        self.diagnostic_ended_ns=time.monotonic_ns()
                        require(identity(bytes(self.diagnostic_roots[0].data))==
                          {k:self.diagnostic_input[k] for k in ("bytes","sha256","git_blob")},
                          "original read-only JSON input changed")
                        output=bytes(self.diagnostic_roots[1].data)
                        self.diagnostic_output=registry.raw("vm-%02d.output-buffer.bin"%self.diagnostic_index,output)
                        if self.diagnostic_returned and self.diagnostic_return_values[0]<=len(output):
                            self.diagnostic_prefix=registry.raw("vm-%02d.returned-output.bin"%self.diagnostic_index,
                              output[:self.diagnostic_return_values[0]])
                        self.diagnostic_checkpoint("ROOT_RETURNED" if self.diagnostic_returned else "ROOT_RAISED")

        self.machine_type=InstrumentedMachine

    def raw(self,name,data):
        require(type(data) is bytes and len(data)<=16*1024*1024
          and "/" not in name and name not in ("",".",".."),"bounded diagnostic raw file required")
        path=self.output/name
        with path.open("xb") as stream:stream.write(data)
        row={"path":str(path),**identity(data)}
        self.raw_artifacts.append(row)
        return row

    def new_json(self,name,value):
        raw=wire(value)
        require(len(raw)<=128*1024,"complete machine observation exceeds fixed128KiB; never truncate")
        return self.raw(name,raw)

    def atomic_json(self,name,value):
        raw=wire(value)
        require(len(raw)<=128*1024,"complete machine observation exceeds fixed128KiB; never truncate")
        path=self.output/name
        pending=self.output/(name+".pending")
        with pending.open("xb") as stream:
            stream.write(raw)
            stream.flush()
        os.replace(pending,path)

    def begin_case(self,name):
        require(self.active_case is None and name in EXPECTED_IDS
          and name not in self.case_order and name==EXPECTED_IDS[len(self.case_order)],
          "exact original diagnostic method order changed or retried")
        self.active_case=name
        self.case_order.append(name)

    def end_case(self,name):
        require(self.active_case==name,"diagnostic test context changed")
        self.active_case=None

    def finish(self):
        rows=[]
        for machine in self.machines:
            latest=self.output/("vm-%02d.latest.json"%machine.diagnostic_index)
            raw=latest.read_bytes() if latest.is_file() else None
            rows.append({"machine_index":machine.diagnostic_index,"test_id":machine.diagnostic_case,
              "root_invocation_ended":machine.diagnostic_root_ended,
              "VM_returned":machine.diagnostic_returned,
              "last_observed_steps":machine.steps,
              "terminal_total_steps":machine.steps if machine.diagnostic_root_ended else None,
              "observation":None if raw is None else {"path":str(latest),**identity(raw)}})
        value={"schema":"hepta.audit.reference-vm-profile-index.v1",
          "scope":"DIAGNOSTIC_ONLY","original_max_steps":ORIGINAL_STEPS,"diagnostic_max_steps":DIAGNOSTIC_STEPS,
          "expected_test_ids":list(EXPECTED_IDS),"actual_test_order":list(self.case_order),
          "expected_machine_counts_if_original_methods_complete":list(EXPECTED_CASE_MACHINES),
          "actual_machine_counts":[self.case_counts[n] for n in EXPECTED_IDS],
          "machine_count":len(self.machines),"machines":rows,"raw_artifacts":list(self.raw_artifacts),
          "instrumented_wall_time_is_not_uninstrumented_or_native_performance":True,
          "original_2m_failure_relabelled":False,"qualification_pass":False,"native_executions":0}
        return self.new_json("vm-profile-index.json",value),value
