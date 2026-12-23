"""Selected HIA discovery handler with explicit original foreign operations.

The HIA image chooses cursor/backend/language behavior and builds the complete
result bytes. This adapter snapshots foreign service facts, performs exactly the
HIA-requested existing opcode_catalog/AgentStore.profile operation, and preserves
the surrounding request/report/journal/SQLite owners. It is not a native Worker
release, and selected failures never fall back to the reference handler.
"""
from __future__ import annotations
import ctypes, json, os
from .hia_agent_store import AgentRejected, wire, decode_data
from .hia_agent_journal_native import buffer_sizes
from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path

SOURCE=_source_resource_path("examples/hia_bootstrap/agent_describe.hepta")
SCHEMA="hepta.hia.agent-describe-native.v1"
SELECTOR="HEPTA_HIA_AGENT_DESCRIBE_MANIFEST"
REQUIRES=("HEPTA_HIA_WORKER_REQUEST_MANIFEST","HEPTA_HIA_WORKER_REPORT_MANIFEST",
          "HEPTA_HIA_AGENT_JOURNAL_MANIFEST")
MAX_BYTES=8<<20

def _custody(message):
    raise AgentRejected("E_HIA_DESCRIBE_NATIVE_CUSTODY",message,retry_action="stop")

def selected_agent_describe():
    selected=os.environ.get(SELECTOR)
    if selected is None:return None
    if not selected or any(not os.environ.get(name) for name in REQUIRES):
        raise ValueError("native describe requires explicit native request, report and journal owners")
    return _installed_json_image(selected,SOURCE,SCHEMA,NativeAgentDescribe)

def _facts(service):
    return {"catalog_sha256":service.catalog_sha256,"manifest":service.manifest,
            "profiles":service.profiles,"profile_artifacts":service.profile_artifacts,
            "resources":service.resources,"hosted_scalar":service.hosted_scalar is not None,
            "checked_execution":service._checked_execution(),
            "hosted_scalar_proof":service._hosted_scalar_proof()}

def _native_error(value):
    if type(value) is not dict: _custody("native describe returned a non-object")
    if "native_error" not in value:return value
    error=value["native_error"]
    if (set(value)!={"native_error"} or type(error) is not dict
            or set(error)!={"code","message","retry_action"}
            or any(type(error[key]) is not str for key in error)
            or not 1 <= len(error["message"]) <= 4096
            or (error["code"],error["retry_action"]) not in {
                ("E_HIA_DESCRIBE_NATIVE_CUSTODY","stop"),
                ("E_HIA_CURSOR","correct_input"),
                ("E_HIA_PROFILE","correct_input"),
                ("E_HIA_PROFILE","choose_supported_profile")}):
        _custody("native describe returned an invalid error transport")
    raise AgentRejected(error["code"],error["message"],retry_action=error["retry_action"])

class NativeAgentDescribe(NativeHiaJsonImage):
    def _run(self,raw):
        if type(raw) is not bytes or len(raw)>MAX_BYTES:
            _custody("native describe requires immutable bounded input")
        output_size,scratch_size=buffer_sizes(len(raw))
        canary=bytes(range(64))
        source=ctypes.create_string_buffer(raw+canary)
        output=ctypes.create_string_buffer(output_size+len(canary))
        scratch=ctypes.create_string_buffer(scratch_size+len(canary))
        ctypes.memmove(ctypes.addressof(output)+output_size,canary,len(canary))
        ctypes.memmove(ctypes.addressof(scratch)+scratch_size,canary,len(canary))
        returned=self._checked_default_entry(source,len(raw),output,output_size,scratch,scratch_size)
        if (ctypes.string_at(source,len(raw)+len(canary))!=raw+canary
                or ctypes.string_at(ctypes.addressof(output)+output_size,len(canary))!=canary
                or ctypes.string_at(ctypes.addressof(scratch)+scratch_size,len(canary))!=canary):
            _custody("native describe changed input or crossed a declared extent")
        if type(returned) is not int or not 0<returned<=min(output_size,0xffffffff):
            _custody("native describe refused its full-width byte protocol")
        raw_result=bytes(output.raw[:returned])
        try:
            value=decode_data(raw_result)
            canonical=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
        except (ValueError,TypeError,UnicodeError) as error:
            raise RuntimeError("native describe returned invalid JSON transport") from error
        if type(value) is not dict or canonical!=raw_result:
            _custody("native describe returned noncanonical result bytes")
        return value

    def describe(self,service,arguments):
        identity=self._observation_identity()
        owners=(service.store,service.store.db,service.profiles,service.profile_artifacts,service.resources)
        arguments_raw=wire(arguments)
        environment_raw=wire(_facts(service))
        captured_arguments=decode_data(arguments_raw)
        environment=decode_data(environment_raw)
        packet={"phase":0,"arguments":captured_arguments,"environment":environment,
                "language_profile":None,"language_artifact":None}
        instruction=_native_error(self._run(wire(packet)))
        if (set(instruction)!={"language_schema"} or type(instruction["language_schema"]) is not str):
            _custody("native describe requested an unsupported foreign operation")
        # Fixed, existing foreign operations. The adapter does not select a
        # language, section, backend, resource order or response field.
        from .hia_opcodes import opcode_catalog
        schema=instruction["language_schema"]
        language=opcode_catalog(schema)
        profile,language_ref=service.store.profile(schema,language)
        self._check_custody(service,arguments,owners,arguments_raw,environment_raw,identity)
        profile_raw,artifact_raw=wire(profile),wire(language_ref)
        packet.update(phase=1,language_profile=decode_data(profile_raw),
                      language_artifact=decode_data(artifact_raw))
        result=_native_error(self._run(wire(packet)))
        self._check_custody(service,arguments,owners,arguments_raw,environment_raw,identity)
        if wire(profile)!=profile_raw or wire(language_ref)!=artifact_raw:
            _custody("native describe lost its original issued profile or artifact bytes")
        return result

    def _check_custody(self,service,arguments,owners,arguments_raw,environment_raw,identity):
        current=(service.store,service.store.db,service.profiles,service.profile_artifacts,service.resources)
        if (any(a is not b for a,b in zip(current,owners))
                or wire(arguments)!=arguments_raw or wire(_facts(service))!=environment_raw
                or self._observation_identity()!=identity):
            _custody("native describe lost its original service, request or captured facts")
