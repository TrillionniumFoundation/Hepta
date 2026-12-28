# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One private Worker review cycle around the exact, isolated Pair8 observation test."""
import argparse
import os
from pathlib import Path
import platform
import secrets
import select
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(HERE))
import observe_frozen as obs
from check import decode, fields, fingerprint, need, same, sha, wire
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_runner import _child_setup, _execution_temporary_root

PROFILE = "hia.experiment.pair8-frozen-owner.v1"
PINS = obs.baseline.PINS
OUTPUT = "3250bf655dc11f10d9381dbff1db36454bf30299c807a9a6ba7025dc681ba19a"
SCOPE = dict(obs.SCOPE,worker_package_review_only=True,production_execution_owner_selected=False,
             authenticated_runtime_principal=False,reusable_execution_ticket=False)


def options(argv):
    p = argparse.ArgumentParser(allow_abbrev=False,description=__doc__)
    p.add_argument("--qualify-frozen-worker-test",required=True,action="store_true",
                   help="Require new static Worker reviews around the one approved native mapping test")
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--report-sha256",required=True)
    p.add_argument("--runtime-sha256",required=True)
    return p.parse_args(argv)


def platform_checks():
    need(sys.flags.isolated and sys.dont_write_bytecode and platform.system() == "Linux"
         and platform.machine() == "x86_64" and os.sysconf("SC_PAGE_SIZE") == 4096 and hasattr(os,"pidfd_open"))
    same(installation_manifest(),PINS)


def inputs(args):
    """Both parent and child require the original admitted SSH transcript and all fresh proofs."""
    prior = obs.custody(args)
    with obs.c.Evidence(args.directory) as e:
        raw = e.read("report.json",32<<20)
        need(sha(raw) == args.report_sha256)
        data = decode(raw)
        images,pins = obs.prepare(e,data)
        need(pins["static_recheck_sha256"] == prior["frozen_baseline"]["static_recheck_sha256"])
        payload = e.read("static-publication/checked.json",65536)
        need(sha(payload) == obs.operator.PACKAGE)
    return images,payload,data["worker_package"]["expected_review"],dict(static=pins,installation=PINS,
           report_sha256=args.report_sha256,runtime_binary_sha256=obs.c.BINARY_SHA,sources=obs.baseline.SOURCES,
           verified_inventory_sha256=prior["verified_inventory_sha256"],
           images={k:dict(core_sha256=obs.PINNED[k][1],object_sha256=sha(v[0]),image_sha256=sha(v[1]))
                   for k,v in images.items()})


def environment(work):
    return dict(PATH="",HOME=str(work),TMPDIR=str(work),LC_ALL="C.UTF-8")


def run_worker(work,argv,body,*,expected=0):
    """Only existing one-shot upload and static package review invocations, with a private fresh root."""
    result = subprocess.run([sys.executable,*argv],cwd=ROOT,env=environment(work),input=body,
                            close_fds=True,capture_output=True,timeout=60)
    need(result.returncode == expected and not result.stderr and 0 < len(result.stdout) <= 16384)
    message = decode(result.stdout)
    need(result.stdout == wire(message)+b"\n")
    return message


def challenge(subject, nonce, parent):
    need(type(nonce) is str and obs.c.digest(nonce) == nonce and type(parent) is int and parent > 0)
    return fingerprint(dict(profile=PROFILE,parent=parent,uid=os.geteuid(),nonce=nonce,subject=subject))


def upload_request(work, marker, payload):
    need(sha(payload) == obs.operator.PACKAGE and obs.c.digest(marker) == marker)
    profile = dict(state_root=str(work/"worker"),artifact_roots=[str(work/"inputs")])
    manifest = dict(schema="hepta.hia.agent.artifact-profile.v1",inline_utf8_characters=65536,
                    max_path_bytes=8*1024**2,path_root_count=1,path_roots_sha256=fingerprint(profile["artifact_roots"]),
                    symlink_capture=False,path_authority="administrator configured roots only")
    params = dict(request_key="pair8-observe/"+marker,catalog_sha256=PINS["catalog_sha256"],
                  artifact_profile=dict(id="hia-artifact-v1",sha256=fingerprint(manifest)),
                  source=dict(kind="utf8",text=payload.decode()))
    request = dict(schema="hia-agent-worker-request-v1",tool="hia_artifact",arguments=params,
                   profile_sha256=fingerprint(dict(**profile,installation=PINS,marker=marker)),
                   catalog_sha256=PINS["catalog_sha256"])
    request["request_sha256"] = fingerprint(request)
    return profile,params,request


def check_terminal(terminal,params,request,payload):
    ref = terminal["response"]["result"]["artifact"]
    need(ref["sha256"] == obs.operator.PACKAGE)
    response = dict(contract_version=obs.c.CONTRACT,status="completed",
                    request_id="r-"+fingerprint(dict(tool="hia_artifact",arguments=params)),
                    result=dict(artifact=ref,byte_length=str(len(payload)),execution_authority_granted=False,
                                content_admitted_as_program=False))
    same(terminal,dict(schema="hia-agent-worker-report-v1",tool="hia_artifact",complete=True,**PINS,
        request_sha256=request["request_sha256"],profile_sha256=request["profile_sha256"],response=response))


def upload(work, marker, payload):
    profile,params,request = upload_request(work,marker,payload)
    argv = ["-B","-E","-s","-m","hepta.hia_agent_worker","--state-root",profile["state_root"],
            "--artifact-root",profile["artifact_roots"][0],"--request-json-stdin"]
    for key,pin in PINS.items():
        argv.extend(["--expected-"+key.replace("_","-"),pin])
    terminal = run_worker(work,argv,wire(request)+b"\n")
    check_terminal(terminal,params,request,payload)
    return terminal


def review_request(work, marker, payload, expected, terminal, *, refusal=False):
    profile,arguments,request = upload_request(work,marker,payload)
    if not refusal:
        check_terminal(terminal,arguments,request,payload)
    return obs.operator.worker_protocol(profile,("issued",payload,expected),
            dict(arguments=arguments,response=terminal["response"]),pins=PINS)


def review(work, marker, payload, expected, terminal, *, refusal=False):
    """Check the Worker's own completed upload journal. Never give it a native test command."""
    argv,_,body,expected_result = review_request(work,marker,payload,expected,terminal,refusal=refusal)
    original = run_worker(work,argv,body,expected=2 if refusal else 0)
    if refusal:
        same(original,dict(schema="hepta.hia.worker.pair8-review-report.v1",status="rejected",
             code="E_HIA_PAIR8_WORKER_REVIEW",execution_authority=False,deployment_authority=False,release_qualified=False))
    else:
        same(original,expected_result)
    return sha(wire(original)+b"\n")


def live_binding(work, marker, payload, expected, opening):
    """Reopen the actual static Worker upload using the Worker's read-only journal consumer."""
    from hepta.hia_pair8_worker import _snapshot
    _,_,body,reviewed = review_request(work,marker,payload,expected,opening["terminal"])
    same(opening,dict(terminal=opening["terminal"],review_sha256=sha(wire(reviewed)+b"\n")))
    original = _snapshot(work/"worker",decode(body))
    need(original[0] == payload and original[1] == reviewed["upload_request_sha256"])
    return original


def check_observation(result,images):
    """Independently derive each reported executable segment, checked page and expected result."""
    required = {}
    for role,(obj,image,binding) in images.items():
        layout,core,object_pin,image_pin,offset,size,rx = obs.PINNED[role]
        need((sha(obj),sha(image)) == (object_pin,image_pin))
        required[role] = dict(core_sha256=core,object_sha256=object_pin,image_sha256=image_pin,
            linked_text_sha256=binding["linked_text_sha256"],entry_file_offset=offset,symbol_bytes=size,
            executable_bytes=rx,executable_sha256=sha(image[4096:4096+rx]),
            rx_page_sha256=sha(image[4096:8192]),permissions="r-xp")
    same(result,dict(images=required,frozen_cases_per_image=1,frozen_result_u32=0,additional_cases_per_image=66660,
         additional_output_sha256=OUTPUT,calls=133322,same_bytes_crossed_handles_rejected=2,
         rx_pages_checked_before_and_after=2,rx_page_bytes=4096,loaded_checker_sources_sha256=obs.LOADED))


def observe_once(work, request, images, payload, expected, subject, memory):
    nonce, opening = request["nonce"],request["opening"]
    marker = challenge(subject,nonce,os.getppid())
    same(request,dict(marker=marker,nonce=nonce,opening=opening,parent=os.getppid()))
    live = live_binding(work,marker,payload,expected,opening)
    observation = obs.exercise(images,memory_fd=memory)
    need(live == live_binding(work,marker,payload,expected,opening) and os.getppid() == request["parent"])
    check_observation(observation,images)
    return dict(profile=PROFILE,child=os.getpid(),parent=os.getppid(),marker=marker,
                opening_sha256=fingerprint(opening),observation=observation)


def child(argv):
    args = options(argv)
    need(stat.S_ISFIFO(os.fstat(0).st_mode) and stat.S_ISFIFO(os.fstat(1).st_mode))
    data = sys.stdin.buffer.read(8193)
    need(0 < len(data) <= 8192)
    request = decode(data)
    need(wire(request) == data and type(request["parent"]) is int and request["parent"] == os.getppid())
    memory = _child_setup(request["parent"],536870912,60,observe_own_memory=True)
    try:
        platform_checks()
        work = _execution_temporary_root(Path.cwd())
        need(work.stat().st_mode & 0o077 == 0)
        images,payload,expected,subject = inputs(args)
        result = observe_once(work,request,images,payload,expected,subject,memory)
        same(installation_manifest(),PINS)
    finally:
        os.close(memory)
    sys.stdout.buffer.write(wire(result))


def transact(process, request):
    """Use the process handle through reaping. Never accept a previous stdout as a live terminal."""
    try:
        fd = os.pidfd_open(process.pid)
        try:
            poll = select.poll()
            poll.register(fd,select.POLLIN)
            need(not poll.poll(0))
            stdout,stderr = process.communicate(wire(request),timeout=90)
            need(process.returncode == 0 and stderr == b"" and 0 < len(stdout) <= 8192)
            event, = poll.poll(1000)
            need(event[0] == fd and event[1] in (select.POLLIN,select.POLLIN|select.POLLHUP))
            try:
                os.waitpid(process.pid,os.WNOHANG)
            except ChildProcessError:
                pass
            else:
                raise ValueError("expected a reaped child")
        finally:
            os.close(fd)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
    result = decode(stdout)
    need(wire(result) == stdout)
    return result


def completed(request, actor, result, images):
    same(result,dict(profile=PROFILE,child=actor,parent=os.getpid(),marker=request["marker"],
                     opening_sha256=fingerprint(request["opening"]),observation=result["observation"]))
    check_observation(result["observation"],images)
    return fingerprint(dict(profile=PROFILE,original=request["marker"],reply_sha256=fingerprint(result),
                            exit_code=0,reaped=True))


def operate(args,argv):
    platform_checks()
    images,payload,expected,subject = inputs(args)
    with TemporaryDirectory(prefix="pair8-private-owner-") as root:
        work = _execution_temporary_root(Path(root).resolve(strict=True))
        (work/"inputs").mkdir(mode=0o700)
        nonce = secrets.token_hex(32)
        marker = challenge(subject,nonce,os.getpid())
        first = upload(work,marker,payload)
        opening = dict(terminal=first,review_sha256=review(work,marker,payload,expected,first))
        # Keep the uploaded package and installation unchanged, but present a
        # fresh, correctly encoded review request for a different journal key.
        wrong = challenge(subject,secrets.token_hex(32),os.getpid())
        review(work,wrong,payload,expected,first,refusal=True)
        request = dict(nonce=nonce,marker=marker,opening=opening,parent=os.getpid())
        code = 'import runpy,sys; runpy.run_path(sys.argv[1])["child"](sys.argv[2:])'
        with subprocess.Popen([sys.executable,"-IB","-c",code,str(HERE/"qualify_frozen_owner.py"),*argv],
                cwd=work,env=environment(work),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                close_fds=True) as process:
            result = transact(process,request)
            closing = completed(request,process.pid,result,images)
        need(marker != closing)
        # A second, distinct static upload key commits the observed terminal
        # after the parent reaps its child. The Worker revalidates only the package.
        last = upload(work,closing,payload)
        final = review(work,closing,payload,expected,last)
        need(opening["review_sha256"] != final)
        same(first["response"]["result"]["artifact"],last["response"]["result"]["artifact"])
        same(inputs(args)[3],subject)
    need(not os.path.lexists(work))
    return dict(schema=PROFILE,status="PASS",subject=subject,scope=SCOPE,observation=result["observation"],
        opening_review_sha256=opening["review_sha256"],closing_review_sha256=final,
        wrong_upload_key_refused=True,fresh_static_worker_uploads=2,fresh_static_worker_reviews=2,
        child_parent_checked=True,child_nondumpable=True,child_exit_code=0,pidfd_exit_and_reap_observed=True,
        temporary_worker_store_removed=True,execution_handle_returned=False,
        remaining=["adoption","future_calls","loaded_bytes"])


def main(argv):
    args = options(argv)
    try:
        need(args.directory.is_absolute())
        print(wire(operate(args,argv)).decode())
        return 0
    except Exception:
        print('{"status":"HOLD"}')
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
