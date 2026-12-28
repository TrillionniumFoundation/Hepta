"""Audit an original checked-release trial, including fresh replay of retained solver input."""
import base64
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

if len(sys.argv) != 3 or not sys.flags.isolated or not sys.dont_write_bytecode:
    raise SystemExit("use Python -IB checked_audit.py HEPTA TRIAL")
sys.path.insert(0,str(Path(__file__).resolve().parent))
from checked_prepare import HEPTA, TREE, MANIFEST, IMAGE, BACKENDS, PROFILES, sha, git, require as check
ROOT = Path(sys.argv[1]).resolve(strict=True)
if git(ROOT,'rev-parse','HEAD') != HEPTA or git(ROOT,'status','--porcelain'):
    raise ValueError('clean source')
sys.path.insert(0,str(ROOT))
import z3
from hepta.hia_agent_store import AgentStore
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS
from tools.qualify_hia_agent_borrowed_execution import SOURCES
from tools.qualify_hia_agent_scalar_call_execution import SOURCE_FILES
from tools.qualify_hia_capability_trace import checkout_identity


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def wire(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode()


def signature(tool, arguments, response):
    return digest(wire([tool, arguments, response]))


def check_record(directory):
    check(not directory.is_symlink() and directory.is_dir(), 'job directory')

    def read(name):
        file = directory / name
        check(not file.is_symlink() and file.is_file(), 'retained regular file')
        return file.read_bytes()

    terminal = read('exit.json')
    info = json.loads(terminal)
    check(info['job_id'] == directory.name and info['output_complete'] is True and
            info['output_durable'] is True and info['cancelled'] is False and
            info['timed_out'] is False and info['terminal_publication_protocol'] == 1, 'terminal')
    request, stdout, stderr = read('stdin.bin'), read('stdout.log'), read('stderr.log')
    for stream, content in [('stdout', stdout), ('stderr', stderr)]:
        check(info['log_errors'][stream] is None and info['log_synced'][stream] is True and
                info['log_truncated'][stream] is False and
                info['log_bytes'][stream] == {'seen': len(content), 'stored': len(content)},
                'incomplete or truncated log')
    fingerprints = [digest(data) for data in [terminal, request, stdout, stderr]]
    if info['exit_code'] == 2:
        check(not stdout and stderr, 'wrong-pin output')
        return info, fingerprints, None, None
    check(info['exit_code'] == 0 and not stderr, 'process result')
    req, worker = json.loads(request), json.loads(stdout)
    pin = req.pop('request_sha256')
    check(pin == digest(wire(req)) == worker['request_sha256'] and
            req['schema'] == 'hia-agent-worker-request-v1' and
            worker['schema'] == 'hia-agent-worker-report-v1' and worker['complete'] is True and
            all(req[k] == worker[k] for k in ('tool', 'profile_sha256', 'catalog_sha256')),
            'Worker request binding')
    outcome = worker['response']['status']
    check(outcome in {'completed', 'rejected'}, 'typed result')
    return info, fingerprints, signature(worker['tool'], req['arguments'], worker['response']), outcome


def replay(store, rows, validation, prefix):
    obligations = validation["obligations"]
    check(validation["status"] == "smt_validated" and validation["complete"] and
          len(obligations) == len(rows) == len(ARTIFACT_OBLIGATIONS) == 5, "incomplete obligations")
    digests = []
    for query, row, expected in zip(rows, obligations, ARTIFACT_OBLIGATIONS):
        data, _ = store.get(query["artifact"], kind="machine-validation-query")
        check(sha256(data).hexdigest() == query["sha256"] == row["query_sha256"]
              and (row["name"], row["result"]) == expected and row["expected"] == expected[1]
              and query["name"] == prefix + row["query_file"], "query subject or digest mismatch")
        solver = z3.Solver(ctx=z3.Context())
        solver.set(timeout=60000)
        solver.from_string(data.decode("utf8"))
        check(str(solver.check()) == expected[1], "fresh solver replay differs")
        digests.append(query["sha256"])
    return digests


def inspect(folder):
    config = read(folder/'runtime-config.json')
    profile = config['hia_worker']
    selected = profile['checked_encoding']
    case = (folder/'selection').read_text()
    name = PROFILES[case]
    borrowed = name != PROFILES['depth4']
    expected = 27 if borrowed else 23
    config_sha,profile_sha = sha(folder/'runtime-config.json'),digest(wire(profile))
    check(selected['execution_profile'] == name and selected['manifest_sha256'] == MANIFEST
          and sha(Path(selected['manifest'])) == MANIFEST and profile['backend_sha256'] == BACKENDS[name]
          and profile['state_root'] == str(folder/'state') and profile['working_directory'] == str(ROOT)
          and profile['timeout_seconds'] == 120, 'selection')
    report = read(folder/'report.json')
    pins = read(folder/'installation.json')
    check(pins == report['installation'] and all(profile[k] == pin for k,pin in pins.items()),'operator pins')
    sources = SOURCES if borrowed else SOURCE_FILES + ('examples/hia_bootstrap/machine_encoding.hepta',)
    check(report['source_checkout'] == checkout_identity(HEPTA,required_sources=sources)
          and report['complete'] and not report['runtime_mcp_qualified']
          and report['acceptance_profile']['id'] == 'hia-checked-release-v1'
          and report['machine_encoding']['manifest_sha256'] == MANIFEST
          and report['machine_encoding']['image_sha256'] == IMAGE, 'release')
    check(report['released_lease_rejected'] == 'E_HIA_LEASE' and report['durable_lease_reopened']
          and report['original_native_cap_ms'] == 10000 and report['original_memory_cap_bytes'] == 536870912
          and report['actual_owned_children'] == 3, 'original limits')
    if borrowed:
        check(report['execution_profile'] == name and report['worker_requests'] == expected
              and report['missing_proof_rejected'] == 'E_HIA_CLAIM_REQUIRED', 'borrowed profile')
    else:
        check(report['case'] == case and profile['scalar_call_execution_profile'] == name
              and report['transport'] == 'worker', 'scalar profile')
    jobs = sorted((folder/'owner/jobs').iterdir())
    terminals = {}
    for job in jobs:
        _,parts,key,outcome = check_record(job)
        check(outcome in ('completed','rejected') and key not in terminals, 'typed terminal')
        receipt = read(job/'stdout.log')
        check(receipt['profile_sha256'] == profile_sha and all(receipt[k] == v for k,v in pins.items()),
              'installation binding')
        terminals[key] = parts
    original = read(folder/'tool-records.json')
    rows = [json.loads(b) for b in (folder/'coordinator.jsonl').read_bytes().splitlines()]
    check(len(original) == expected and len(rows) == 2*(expected + (1 if borrowed else 3)),
          'driver calls')
    by_call,counts,sequence,tools = {},Counter(),[],{}
    for i in range(len(rows)//2):
        req,reply = rows[2*i:2*i+2]
        args,tool,result = req['arguments'],req['tool'],reply['response']
        check(req['sequence'] == reply['sequence'] == i+1 and digest(wire(req)) == reply['request_sha256'],
              'driver response')
        key = signature(tool,args,result)
        check(key in terminals,'missing original process')
        if i < len(original):
            item = original[i]
            check((item['tool'],item['arguments'],item['response']) == (tool,args,result), 'driver log')
        counts[key] += 1
        sequence.append(dict(tool=tool,status=result['status'],report_sha256=terminals[key][2]))
        by_call[key] = (tool,args,result)
        tools.setdefault(tool, {})[key] = (args,result)
    replayed = [by_call[k][0] for k,v in counts.items() if v == 2]
    check(set(counts) == set(terminals) and len(terminals) == len(sequence)-5 and
          replayed == ['hia_emit','hia_verify','hia_evaluate','hia_adopt','hia_rollback'], 'durable identities')
    denied = [(tool,r['error']['code']) for tool,_,r in by_call.values() if r['status'] == 'rejected']
    check(denied == ([('hia_evaluate','E_HIA_CLAIM_REQUIRED')] if borrowed else []), 'proof refusal')

    def one(tool):
        entry, = [(a,r['result']) for a,r in tools[tool].values() if r['status'] == 'completed']
        return entry

    args,frozen = one('hia_context')
    check(args['budget']['max_total_wall_ms'] == 600000 and args['budget']['max_native_wall_ms'] == 10000
          and int(args['budget']['max_memory_bytes']) == 536870912, 'unmodified budgets')
    def read_json(ref):
        raw = bytearray()
        next_cursor = None
        used = set()
        pages = [(a,r['result']) for a,r in tools['hia_read'].values() if a['artifact'] == ref]
        for i,(a,page) in enumerate(pages):
            check(a.get('cursor') == next_cursor and page['artifact'] == ref and next_cursor not in used,
                  'page identity')
            used.add(next_cursor)
            part = (page['content'].encode() if page['encoding'] == 'utf8'
                    else base64.b64decode(page['content'],validate=True))
            check(len(part) <= a['max_bytes'], 'page limit')
            raw.extend(part)
            next_cursor = page['next_cursor']
        check(next_cursor is None and digest(raw) == ref['sha256'], 'artifact read')
        return json.loads(raw)

    context = read_json(frozen['manifest'])
    check(context['acceptance_profile'] == report['acceptance_profile'],'checked release selection')
    emission,build = one('hia_emit')
    native = build['native_artifact']
    check(build['linker_used'] and not build['llvm_codegen_used'] and not build['external_assembler_used']
          and not build['native_execution_observed'] and emission['output_kind'] == 'shared'
          and emission['codegen']['kind'] == 'canonical','canonical unexecuted emission')
    claims,receipts = {},[]
    for arguments,response in tools['hia_verify'].values():
        result = response['result']
        receipts.append(result['verification_receipt'])
        for row in result['checks']:
            check(row['claim'] not in claims and row['status'] == 'proved'
                  and row['execution_authority_granted'] is False, 'verification')
            claims[row['claim']] = row
    check(set(claims) == {'core_admission','behavior_equivalence','lowering_refinement'},'required claims')
    proof = claims['lowering_refinement']
    check(proof['subject']['native_artifact'] == native and proof['subject']['build_receipt'] == build['build_receipt']
          and proof['checker']['installation'] == pins, 'native proof')
    ev,evaluation = one('hia_evaluate')
    adoption,adopted = one('hia_adopt')
    rollback,rolled = one('hia_rollback')
    _,slot = one('hia_slot_status')
    check(receipts == ev['verification_receipts'] == adoption['verification_receipts']
          and ev['candidate_artifact'] == ev['baseline_artifact'] == adoption['candidate_artifact'] == native
          and ev['build_receipt'] == build['build_receipt']
          and adoption['evaluation_receipt'] == evaluation['evaluation_receipt'], 'release receipts')
    check(adopted['current'] == rollback['expected_current'] == dict(epoch='1',generation='1')
          and rolled['current'] == slot['current'] == dict(epoch='2',generation='0')
          and slot['in_flight_leases'] == 0 and not slot['snapshot_is_adoption_authority']
          and slot['target_slot'] == rollback['target_slot'] == adoption['target_slot'], 'states')
    measurements = read(folder/'measurements.json')
    lease = read(folder/'lease-execution.json')
    check(measurements == read_json(evaluation['measurements']) and measurements['outcome'] == 'unchanged'
          and measurements['planned_workload_complete'] and evaluation['termination_confirmed']
          and lease['lease']['generation'] == '1','consumer or measurement')
    with tempfile.TemporaryDirectory(prefix="borrowed-query-replay-") as tmp:
        state = Path(tmp) / "state"
        shutil.copytree(folder / "state", state)
        store = AgentStore(state)
        try:
            evidence, _ = store.get_json(proof["evidence_artifact"], kind="verification-evidence")
            subject = evidence["validation"]["subject"]
            check(subject["final_image_sha256"] == native['sha256'], "wrong formal artifact")
            query_digests = replay(store, evidence["queries"], evidence["validation"], "")
            runs = [measurements["native_runs"][side]["normal"] for side in ("baseline", "candidate")] + [lease["outcome"]]
            pids, timing = set(), []
            for run in runs:
                child = run["report"]
                pids.add(child["worker_pid"])
                timing.append(run["wall_ns"])
                field = "borrowed_word_execution_profile" if borrowed else "scalar_call_execution_profile"
                check(child[field] == name and child["artifact_sha256"] == native["sha256"] and
                      child["native_code_executed"] and child["fresh_execution_process"]
                      and child["fresh_supplied_byte_validation"] and child["full_rax_observed"]
                      and not child["retained_receipt_authorizes_execution"] and not child["successor_process_reuse"]
                      and run["termination_confirmed"] and run["status"] == "returned" and child["complete"]
                      and child["loaded_before"]["loaded_binding"] == child["loaded_after"]["loaded_binding"]
                      and child["loaded_before"]["loaded_binding"]["exact_live_executable_bytes_observed"]
                      and child["loaded_before"]["loaded_binding"]["exact_sealed_file_bytes_observed"]
                      and child["original_child_deadline_met"] and len(run["execution_queries"]) == 15,
                      "independent process")
                if borrowed:
                    check(child["observations"][0]["buffers"] == run["buffer_snapshots"][0]["buffers"]
                      and child["observations"][0]["buffers"][-1]["sha256"] == report["target_buffer_sha256"]
                      and len(run["execution_queries"]) == 15, "incomplete original process report")
                for stream in ("stdout", "stderr"):
                    data, _ = store.get(run["execution_process_output"][stream], kind="execution-process-" + stream)
                    check(sha256(data).hexdigest() == run[stream + "_sha256"] and
                          (data == b"" if stream == "stderr" else json.loads(data) == child), "lost original stream")
                for i, phase in enumerate(("preload", "before", "after")):
                    validation = child["validation"] if i == 0 else child["loaded_" + phase]["semantic_validation"]
                    check(validation["subject"] == subject, "execution and formal subjects differ")
                    rows = run["execution_queries"][i * 5:i * 5 + 5]
                    query_digests += replay(store, rows, validation, phase + "/")
            check(len(pids) == 3 and len(query_digests) == 50, "missing child or original query")
        finally:
            store.close()
    cleanup = None
    if (folder/'daemon').exists():
        p = folder/'daemon/private-local-ssh-cleanup.json'
        closed = read(p)
        check(not closed['errors'] and closed['original_daemon_returncode'] == 0
              and not closed['existing_ssh_configuration_restored_or_modified']
              and set(closed['removed_private_credentials']) == {'client_key','host_key','authorized_keys'},
              'fixture cleanup')
        cleanup = sha(p)
    return dict(schema='hepta.audit.checked-release-ssh-worker.v1',case=case,profile=name,
        hepta=HEPTA,hepta_tree=git(ROOT,'rev-parse','HEAD^{tree}'),runtime_tree=TREE,
        pins=pins,manifest_sha256=MANIFEST,image_sha256=IMAGE,acceptance_profile=report['acceptance_profile'],
        checkout_inventory_sha256=report['source_checkout']['file_inventory_sha256'],
        driver_calls=expected,driver_sha256=sha(folder/'report.json'),config_sha256=config_sha,
        profile_sha256=profile_sha,journal_sha256=sha(folder/'coordinator.jsonl'),sequence=sequence,
        terminal_jobs=len(jobs),raw_terminal_set_sha256=digest(wire(sorted(terminals.values()))),
        receipt_set_sha256=digest(wire(sorted(x[2] for x in terminals.values()))),replayed=replayed,
        claims={k:v['status'] for k,v in claims.items()},native_checker=proof['checker']['method'],
        native_artifact_sha256=native['sha256'], target_buffer_sha256=report.get('target_buffer_sha256'),
        released_lease_rejected=report['released_lease_rejected'],denied=denied,
        adopted=adopted['current'],restored=rolled['current'],ending_leases=slot['in_flight_leases'],
        native_cap_ms=report['original_native_cap_ms'],memory_cap_bytes=report['original_memory_cap_bytes'],
        fresh_solver_replays=len(query_digests), ordered_queries_sha256=digest(wire(query_digests)),
        solver=z3.get_version_string(),distinct_children=len(pids),children_ns=timing,production=False,
        fixture_cleanup_sha256=cleanup)


if __name__ == '__main__':
    os.umask(0o077)
    os.chdir(ROOT)
    print(json.dumps(inspect(Path(sys.argv[2]).resolve(strict=True)), indent=2, sort_keys=True))
