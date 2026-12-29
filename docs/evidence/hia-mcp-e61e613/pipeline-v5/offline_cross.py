"""Replay retained cross-host observations against a separate verified Runtime checkout.

The original qualification records and original recorded root remain immutable. This
comparison checks all source data except the absolute location of the additional checkout.
"""
from collections import Counter
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit_preflight import CANDIDATE, CONTRACT, HEPTA, RUNTIME, SOURCE, TOOL
from lifecycle import sha, OBJECT
from replay_private import encode, require, digest
from bind_streams import summarize


def audit(root, runtime, pin):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    d = root/'paged'
    q = d/'preflight'
    contract = root/'base-compact.json'
    require(sha(HERE/'hia_candidate_cross_host_v5.py')==TOOL and sha(q/'preflight.json')==pin
            and sha(contract)==CONTRACT,'pinned preflight files')
    from hia_agent_native_transport import MCPStdio
    import hia_candidate_cross_host_v5 as gate
    e,o,s,payload,implementation = gate.implementation()

    class Playback(MCPStdio):
        def __init__(self,tape):
            self.timeout = 180
            self.protocol_records = tape
            self.offset = 0
            self.completed = Counter()
            self.rpc('initialize',dict(protocolVersion='2025-03-26',capabilities={},
                     clientInfo=dict(name='hia-agent-native-qualification',version='1')))

        def rpc(self,method,params,**kwargs):
            rec = self.protocol_records[self.offset]
            self.offset += 1
            e.same(rec['request'],dict(jsonrpc='2.0',id=self.offset,method=method,params=params),
                   'original playback request')
            reply = rec['response']
            require(reply['jsonrpc']=='2.0' and reply['id']==self.offset and 'error' not in reply,
                    'original playback response')
            if method=='tools/call':
                result = e.rpc_result(rec,params['name'],params['arguments'])
                require(result['status'] in ('accepted','completed'),'nonfinal observation')
                if result['status']=='completed':
                    self.completed[params['name']] += 1
            return reply['result']

        def done(self):
            require(self.offset==len(self.protocol_records),'extra protocol calls')

    def load(name,root=q):
        return e.decode((root/(name+'.json')).read_bytes())

    c,res = load('candidate'),load('preflight')
    controller = c['controller']

    s.configure_runtime(runtime,RUNTIME)
    selected = s.ToolContract.load(contract,CONTRACT)
    snapshot = o.source_snapshot(runtime,RUNTIME,CANDIDATE)
    recorded = c['source']['runtime']
    require(recorded['root']==controller['runtime_root'] and snapshot['root']==str(runtime),
            'independent root identity')
    e.same({k:v for k,v in snapshot.items() if k!='root'},
           {k:v for k,v in recorded.items() if k!='root'}, 'independent full Runtime tree')
    require(c['schema']==gate.SCHEMA and c['source_qualified'] and c['worker_matches_commit']
            and c['production_deployed'] is False and c['qualification_implementation']==implementation
            and res['schema']==gate.PREFLIGHT_SCHEMA and res['status']=='passed'
            and res['entrypoint_observed'] and not res['binary_build_provenance_attested']
            and not res['production_deployed'] and res['full_contract_file_sha256']==CONTRACT,
            'private source qualification')
    require(c['source_pair']['runtime_commit']==RUNTIME and c['source_pair']['hepta_commit']==HEPTA
            and digest(encode(c['source_pair']))==c['source_pair_sha256']==res['source_pair_sha256']
            and res['candidate_sha256']==sha(q/'candidate.json') and controller['runtime_tree']==CANDIDATE
            and controller['configuration_sha256']==c['configuration_sha256']==res['configuration_sha256']
            ==sha(q/'runtime-config.json')==sha(d/'runtime-config.json'),'source and config binding')
    o.read_pinned(Path(controller['runtime_binary']),controller['runtime_binary_sha256'],'actual binary',512<<20)
    owners,source_pages,observations = {},{},{}
    for phase in ('before','after'):
        prefix = 'source-'+phase
        binding = load(prefix+'-binding')
        record = load(prefix+'-owner')
        require(binding['phase']==phase and binding['controller']==controller and binding['worker']==c['worker']
                and binding['source_pair']==c['source_pair'] and binding['hepta_tree']==SOURCE
                and binding['observation_id']==c['source_observation_id']
                and binding['selection']==c['worker_selection']['options'],'phased observation')
        observed = e.verify(record,binding,payload)
        observations[phase] = observed['report']
        owners[phase] = observed['owner']
        source_pages[phase] = len(record['pages'])
        require(c['source_observations'][prefix+'-owner.json']==sha(q/(prefix+'-owner.json'))
                and observations[phase]['source_before']==c['source']['hepta']
                and observations[phase]['installation']==c['source_pair']['installation']
                and observations[phase]['worker_source_files']==c['worker_source_files'],'original source identity')
    for field in ('source_before','source_after','worker_source_files','installation','selected_originals',
                  'selected_originals_after_sha256','platform'):
        e.same(observations['before'][field],observations['after'][field],field)
    evidence = res['evidence']
    require(evidence['source_owners']==owners and evidence['source_observations']==c['source_observations'],
            'retained owner pair')
    e.ordered_sessions(evidence['ordered_sessions'],owners,sha(q/'stdio-transcript.json'))
    playback = Playback(load('stdio-transcript'))
    checks,files = gate.discovery(playback,s,c,selected)
    playback.done()
    require(checks==res['checks'] and set(files)==set(evidence['captures']),'complete captures')
    for name,raw in files.items():
        require(raw==(q/name).read_bytes() and digest(raw)==evidence['captures'][name],'retained '+name)
    manifest,resources = load('manifest-pages'),load('discovery-resources')
    require(playback.completed==dict(hia_describe=1,hia_read=manifest['page_count']+resources['total_pages']),
            'logical discovery coverage')
    summary = dict(schema='hepta.audit.paged-discovery.v1',preflight_schema=res['schema'],hepta=HEPTA,
        runtime=RUNTIME,hepta_tree=SOURCE,runtime_tree=CANDIDATE,system=controller['system'],
        architecture=controller['machine'],worker_files=len(c['worker_source_files']),owner_pages=source_pages,
        source_files={k:v['file_count'] for k,v in c['source'].items()},
        source_bytes={k:v['total_bytes'] for k,v in c['source'].items()},
        installation=c['source_pair']['installation'],implementation=implementation['files'],checks=checks,
        completed_calls=playback.completed,transcript_records=playback.offset,captures=evidence['captures'],
        source_observations=c['source_observations'],manifest_bytes=manifest['bytes'],
        manifest_pages=manifest['page_count'],manifest_sha256=manifest['sha256'],preflight_sha256=pin,
        candidate_sha256=res['candidate_sha256'],config_sha256=res['configuration_sha256'],
        binary_sha256=controller['runtime_binary_sha256'],contract_sha256=CONTRACT,production=False,
        build_attested=False,**{k:resources[k] for k in ('reference_count','resource_count','total_bytes','total_pages')})
    rejection = root/'preflight'
    failed = load('rejected',rejection)
    require(failed['status']=='rejected' and failed['error_type']=='ValueError' and
            failed['error']=='original live HIA manifest is incomplete or bound to another artifact' and
            not (rejection/'candidate.json').exists() and not (rejection/'preflight.json').exists(),
            'original v4 rejection')
    binding = load('source-before-binding',rejection)
    require(binding['source_pair']==c['source_pair'] and binding['selection']==c['worker_selection']['options']
            and binding['controller']['runtime_binary_sha256']==controller['runtime_binary_sha256'],
            'v4 fixed inputs')
    e.verify(load('source-before-owner',rejection),binding,payload)
    trial = Playback(load('stdio-transcript-incomplete',rejection))
    try:
        gate.V4.discovery(trial,s,c,selected)
    except ValueError as exc:
        require(str(exc)==failed['error'],'different original rejection')
    else:
        raise ValueError('original nonfinal first page appeared complete')
    trial.done()
    last = trial.protocol_records[-1]
    page = trial._domain_result(last['response']['result'])['result']
    require(page['next_cursor'] and page['artifact']==last['request']['params']['arguments']['artifact']
            and len(page['content'].encode())==65536,'actual v4 first page')
    summary['v4_rejection'] = dict(status='rejected',first_page_bytes=65536,next_cursor_present=True,
        same_producer=True,rejected_sha256=sha(rejection/'rejected.json'),
        transcript_sha256=sha(rejection/'stdio-transcript-incomplete.json'),
        source_before_sha256=sha(rejection/'source-before-owner.json'))
    e.same(summary,e.decode((d/'discovery-summary.json').read_bytes()),'retained summary')
    e.same(summarize(d,True),e.decode((d/'controller-streams.json').read_bytes()),'original controller pairs')
    require(sha(d/'compile/core.o')==OBJECT,'retained ELF read')
    print('PASS original v4 rejection, v5 playback, full independent Runtime tree, streams and ELF')
    print(snapshot['files_sha256'],sha(d/'discovery-summary.json'),sha(d/'controller-streams.json'))


if __name__=='__main__':
    root,runtime,pin = sys.argv[1:]
    audit(Path(root).resolve(strict=True),Path(runtime).resolve(strict=True),pin)
