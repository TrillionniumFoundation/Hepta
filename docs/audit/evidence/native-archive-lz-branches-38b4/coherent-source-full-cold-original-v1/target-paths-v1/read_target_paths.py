"""Read existing cold bytes only; no project module, fixture, or image executes."""
import base64, collections, hashlib, importlib.util, json, pathlib, struct, sys, time, zipfile
ROOT = pathlib.Path(__file__).resolve().parent
OLD = ROOT.parent / 'fullcold-original-001/analysis'
P = OLD / 'read_journals_actual.py'
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
def fixed(path, git):
    raw = path.read_bytes(); assert pin(raw)['git_blob'] == git, str(path); return raw
fixed(P, 'f0d7e4662b45ec17ceb59148f89103cd59ce9d24')
spec = importlib.util.spec_from_file_location('existing_data_only_reader', P)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
trace = fixed(OLD / 'full-cold.exec.trace', '8b467fa44b16a34faae200d90a150c9d9492ea1e')
pid_raw = fixed(OLD / 'PID_ROWS.json', 'ac5c4524607d0aaeea0b02795d0a0706c7c0ade0')
pids = {int(k): v for k, v in json.loads(pid_raw).items()}
prefix_raw = fixed(OLD / 'PHASE_PREFIX_MAP.json', '6f1b7d2e04576de47a872096af095f1c23d3f5c9')
phase_pids = {r['phase']: r['phase_driver_pid'] for r in json.loads(prefix_raw)['rows']}
original_manifest_raw = fixed(ROOT.parent / 'fullcold-original-001/readback/MANIFEST.json', '8d281280d1c9ce3fe06b5e56a1448d7d93dac3f3')
manifest = json.loads(original_manifest_raw)
if isinstance(manifest, dict):
    manifest = manifest.get('members', manifest.get('files', manifest.get('rows')))
assert isinstance(manifest, list)
member_pins = {r.get('path', r.get('name')): r for r in manifest}
children = collections.defaultdict(list)
for pid, row in pids.items():
    for ch in row.get('sigchld', []): children[ch['parent']].append(pid)

def member(z, path):
    raw = z.read(path); expected = member_pins[path]
    assert all(pin(raw)[k] == expected[k] for k in ('bytes', 'sha256', 'git_blob')), path
    return raw

class TargetReplay(m.Replay):
    phase = None
    def __init__(self, nodes):
        super().__init__(nodes); self.live = {}; self.calls = []; self.created = {}; self.run_parts = {}
    def finish(self):
        c = self.current; n = self.nodes[c['index']]; args = n['args']
        result_pin = {'bytes': c['result_bytes'], 'sha256': c['hash'].hexdigest(), 'git_blob': c['git'].hexdigest()}
        origin = {'node': n['index'], 'op': n['op']}
        if n['op'] == 1: origin['import'] = n['payload'].decode('ascii')
        elif n['op'] == 3: origin.update(source_node=self.live[args[0]]['origin']['node'], offset=args[1], size=args[2])
        elif n['op'] == 14: origin.update(run_node=self.live[args[0]]['origin']['node'], part=args[1])
        if n['op'] == 5:
            rr = c['rr']; assert len(c['receipt']) == rr[3] and len(c['request']) == rr[6]
            receipt, request = bytes(c['receipt']), bytes(c['request'])
            rq = struct.unpack_from('<16Q', request); rc = struct.unpack_from('<16Q', receipt)
            assert rq[1] == phase_pids[self.phase]
            if rr[5] == 0:
                assert request[:8] == b'HIASUB01' and receipt[:8] == b'HIASBR01' and len(receipt) == 128
                target = rc[4]; tr = pids[target]; assert len(tr['sigchld']) == 1
                owner = tr['sigchld'][0]['parent']
            else:
                assert rr[5] == 1 and request[:8] == b'HIACOW01' and receipt[:8] == b'HIACOR01'
                owner = rc[2]; assert rc[3] == rq[1] and len(set(children[owner])) == 1
                target = children[owner][0]; tr = pids[target]
            ow = pids[owner]
            assert len(ow['sigchld']) == 1 and ow['sigchld'][0]['parent'] == rq[1]
            assert len(tr['execs']) == 1 and len(ow['execs']) == 1 and ow['execs'][0]['role'] == 'hia-cold-child'
            assert len(tr['sigchld']) == 1
            cpu = tr['sigchld'][0]
            streams = {key: {'bytes': row['size'], 'sha256': row['hash'].hexdigest(), 'git_blob': row['git'].hexdigest()} for key, row in c['streams'].items()}
            image = self.live[args[0]]; inp = self.live[args[1]]
            self.calls.append({'phase': self.phase, 'node_index': n['index'], 'status': c['status'],
                'image': image, 'input': inp, 'seconds': args[2], 'shared_handle': args[3], 'owned': args[4],
                'passed_handles': args[5:], 'argv_wire': pin(n['payload']), 'argv_wire_base64': base64.b64encode(n['payload']).decode(),
                'target_pid': target, 'owner_pid': owner, 'driver_pid': rq[1],
                'target_trace': tr, 'user_ticks': cpu['utime_ticks'], 'system_ticks': cpu['stime_ticks'],
                'request': pin(request), 'receipt': pin(receipt), 'result': result_pin,
                'streams': streams, 'request_base64': base64.b64encode(request).decode(),
                'receipt_base64': base64.b64encode(receipt).decode()})
            self.run_parts[n['index']] = streams
        if n['target'] and c['status'] == 0:
            if n['op'] == 14:
                keys = ['receipt', 'stdout', 'stderr', 'shared', 'request']
                run_node = self.live[args[0]]['origin']['node']
                assert result_pin == self.run_parts[run_node][keys[args[1]]]
            self.live[n['target']] = {'pin': result_pin, 'origin': origin, 'prefix_base64': base64.b64encode(c['prefix'][:128]).decode()}
            self.created[n['index']] = self.live[n['target']]
        if n['op'] == 11:
            for h in args: del self.live[h]
        super().finish()
    def feed(self, data):
        at = 0
        while at < len(data):
            if self.current is None:
                n = min(64-len(self.header),len(data)-at);self.header.extend(data[at:at+n]);at+=n;self.logical+=n
                if len(self.header)<64:continue
                h=struct.unpack('<8Q',self.header)
                assert self.header[:8]==b'HIAQJL01' and h[1]==self.headers and 1<=h[2]<=17 and h[3]<=4096 and h[4]<=128 and h[5]<=1048576 and h[6]<=9223372036853726207
                assert self.headers<len(self.nodes)
                node=self.nodes[self.headers];assert (h[2],h[3],h[4],h[5])==(node['op'],node['target'],node['argc'],node['payload_bytes'])
                self.current={'index':h[1],'logical_offset':self.logical-64,'op':h[2],'target':h[3],'argc':h[4],'payload_bytes':h[5],'result_bytes':h[6],'status':h[7],'input_bytes':h[4]*8+h[5],'body_bytes':h[4]*8+h[5]+h[6],'seen':0,'prefix':bytearray(),'hash':hashlib.sha256(),'git':hashlib.sha1(b'blob '+str(h[6]).encode()+b'\0'),'rr':None,'receipt':bytearray(),'request':bytearray(),'streams':{}}
                self.headers+=1;self.header.clear()
                if h[7]!=0:self.nonzero.append({'index':h[1],'status':h[7],'op':h[2],'target':h[3]})
                if self.current['body_bytes']==0:self.finish()
            else:
                c=self.current;n=min(c['body_bytes']-c['seen'],len(data)-at);part=data[at:at+n];begin=c['seen'];end=begin+n
                if begin<c['input_bytes']:
                    z=min(n,c['input_bytes']-begin);assert part[:z]==self.nodes[c['index']]['input'][begin:begin+z]
                if end>c['input_bytes']:
                    result=part[max(0,c['input_bytes']-begin):];off=max(0,begin-c['input_bytes'])
                    c['hash'].update(result);c['git'].update(result);c['prefix'].extend(result[:max(0,4096-len(c['prefix']))])
                    if c['op']==5:
                        if c['rr'] is None and len(c['prefix'])>=64:
                            rr=struct.unpack_from('<8Q',c['prefix']);assert c['prefix'][:8]==b'HIAQRR01' and rr[5]<=1 and rr[7]==0
                            assert rr[1]<=16777216 and rr[2]<=16777216 and rr[3]<=4194304 and rr[4]<=1048576 and 128<=rr[6]<=65536
                            assert 64+rr[1]+rr[2]+rr[3]+rr[4]+rr[6]==c['result_bytes'];c['rr']=rr
                            pos=64
                            for key,size in zip(['receipt','stdout','stderr','shared','request'],[rr[3],rr[1],rr[2],rr[4],rr[6]]):
                                c['streams'][key]={'offset':pos,'size':size,'seen':0,'hash':hashlib.sha256(),'git':hashlib.sha1(b'blob '+str(size).encode()+b'\0')};pos+=size
                        if c['rr'] is not None:
                            for key,row in c['streams'].items():
                                lo=max(off,row['offset']);hi=min(off+len(result),row['offset']+row['size'])
                                if hi>lo:
                                    raw=result[lo-off:hi-off];row['hash'].update(raw);row['git'].update(raw);row['seen']+=len(raw)
                                    if key in ('receipt','request'):c[key].extend(raw)
                c['seen']=end;at+=n;self.logical+=n
                if c['seen']==c['body_bytes']:
                    assert all(row['seen']==row['size'] for row in c['streams'].values());self.finish()
    def summary(self):
        summary=super().summary();assert self.current is None and not self.header
        assert len(self.calls)==sum(n['op']==5 for n in self.nodes[:self.complete])
        if self.nonzero:assert len(self.nonzero)==1 and self.nonzero[0]['index']==self.complete-1
        phase_targets={pid for pid,row in pids.items() if row.get('sigchld') and row['sigchld'][0]['parent'] in children[phase_pids[self.phase]] and row['execs']}
        actual_targets={r['target_pid'] for r in self.calls};assert len(actual_targets)==len(self.calls) and actual_targets==phase_targets
        totals=collections.defaultdict(lambda: {'calls':0,'user_ticks':0,'system_ticks':0})
        duplicates=collections.defaultdict(list)
        for r in self.calls:
            key=r['image']['origin'].get('import','derived-image@'+str(r['image']['origin']['node']))
            for field in ('user_ticks','system_ticks'):totals[key][field]+=r[field]
            totals[key]['calls']+=1
            if r['status']==0 and r['shared_handle']==0 and not r['passed_handles'] and not r['owned']:
                key=(r['image']['pin']['git_blob'],r['input']['pin']['git_blob'],r['argv_wire']['git_blob'],r['seconds'])
                duplicates[key].append(r)
        repeated=[]
        for key,rows in duplicates.items():
            if len(rows)>1:
                repeated.append({'identity':list(key),'count':len(rows),'nodes':[r['node_index'] for r in rows],
                    'cpu_ticks':sum(r['user_ticks']+r['system_ticks'] for r in rows),
                    'all_stdout_bytes_same':len({r['streams']['stdout']['git_blob'] for r in rows})==1,
                    'all_stderr_bytes_same':len({r['streams']['stderr']['git_blob'] for r in rows})==1,
                    'image_origin':rows[0]['image']['origin']})
        return summary|{'phase':self.phase,'calls':self.calls,'by_image':dict(totals),
            'repeated_byte_identical_image_input_argv_without_shared_or_passed_handles':repeated,
            'trace_target_set_and_two_parent_relations_exact':True}

def main():
    phases=sys.argv[1:] or ['reference-capacity','reference-chain','reference-keyword','base']
    m.Replay=TargetReplay
    with zipfile.ZipFile(m.ARCHIVE) as z:
        for phase in phases:
            start=time.monotonic();TargetReplay.phase=phase
            jp='chain/cold/qualification/'+phase+'/evidence.hiaqj';pp='chain/cold/source/examples/hia_bootstrap/cold_plans/'+phase+'.hiacases'
            result={'phase':phase,'passed':False,'product_executed':False,'original_cold_gate_accepted':False,
                    'source_head':'27cf72205df9af0c740f13c1f54acc078ee2b0df','artifact_id':16952804621,
                    'reader':pin(pathlib.Path(__file__).read_bytes()),'decoder_reader':pin(P.read_bytes()),
                    'cpu_annotations_are_not_wall_times':True,'duplicate_execution_removal_authorized':False}
            try:
                pb=member(z,pp);jb=member(z,jp);analysis=m.read_journal(jb,m.plan(pb))
                result.update(analysis=analysis,plan=pin(pb),journal=pin(jb),passed=True)
            except BaseException as e:result['error']=type(e).__name__+': '+str(e);raise
            finally:
                result['readback_seconds']=time.monotonic()-start
                raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();out=ROOT/(phase+'-TARGETS.json');out.write_bytes(raw)
                print(json.dumps({'phase':phase,'passed':result['passed'],'output':pin(raw),'seconds':result['readback_seconds'],
                    'by_image':result.get('analysis',{}).get('by_image'),'error':result.get('error')}),flush=True)
if __name__=='__main__':main()
