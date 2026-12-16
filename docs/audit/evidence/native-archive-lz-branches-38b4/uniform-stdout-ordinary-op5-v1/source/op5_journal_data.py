"""Complete ordinary op5 journal data relations with explicit dynamic fields."""
import collections,hashlib,struct
U64=(1<<64)-1

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def result_relation(raw,golden,packet,target,call,previous_deadline):
    assert len(raw)==len(golden) and len(raw)>=407
    header=struct.unpack_from('<8Q',raw);expected=struct.unpack_from('<8Q',golden)
    assert raw[:64]==golden[:64] and raw[:8]==b'HIAQRR01'
    assert header[2:]==(0,128,0,0,215,0)
    assert len(raw)==64+sum(header[k] for k in (1,2,3,4,6))
    assert packet[:8]==b'HIAOBS02' and len(packet)>=56
    image_n,source_n,capacity,workspace,fill,output_fd=struct.unpack_from('<6Q',packet,8)
    assert len(packet)==56+image_n+source_n and (capacity,workspace,fill,output_fd)==(1048576,1048576,0,U64)
    source=packet[56+image_n:]
    receipt=raw[64:192];old_receipt=golden[64:192]
    stdout=raw[192:192+header[1]];old_stdout=golden[192:192+header[1]]
    request=raw[-215:];old_request=golden[-215:]
    assert len(stdout)==24+source_n+capacity+workspace and stdout[:8]==b'HIAOBR02'
    assert stdout[:16]==old_stdout[:16] and stdout[24:]==old_stdout[24:]
    assert stdout[24:24+source_n]==source
    returned,native_elapsed=struct.unpack_from('<2Q',stdout,8)
    assert 0<returned<=capacity and 0<native_elapsed<20_000_000_000
    r=struct.unpack('<16Q',receipt);old_r=struct.unpack('<16Q',old_receipt)
    assert receipt[:8]==b'HIASBR01'
    assert all(r[i]==old_r[i] for i in range(16) if i not in (4,14))
    assert r[1:4]==(0,0,0) and r[5:12]==(header[1],header[1],0,0,0,0,0) and (r[12],r[13],r[15])==(1,1,1)
    assert 1<r[4]<=2147483647 and r[4]!=call['pid']
    assert native_elapsed<=r[14]<20_000_000_000
    q=struct.unpack_from('<16Q',request);old_q=struct.unpack_from('<16Q',old_request)
    assert request[:8]==b'HIASUB01' and request[128:]==old_request[128:]
    imports={x['alias']:x for x in call['imports']}
    assert set(imports)=={'fast','cold','target','request'}
    assert imports['target']['source']==pin(target) and imports['request']['source']==pin(packet)
    assert q[1]==call['pid'] and q[3]==imports['target']['fd'] and q[4]==imports['request']['fd'] and q[7]==call['request_words'][3]
    assert q[9:]==old_q[9:]==(1,4,16777216,16777216,3000000000,0,0)
    assert len({q[i] for i in (3,4,5,6,7,8)})==6
    assert all(3<=q[i]<=2147483647 for i in (3,4,5,6,7,8))
    assert all(q[i] not in call['inherited_fd_values'] for i in (5,6,8))
    start=call['native_started_ns'];end=call['native_finished_ns'];deadline=call['global_deadline_ns']
    assert start<end<=deadline and q[2]<=deadline
    assert min(deadline,start+20_000_000_000)<=q[2]<=min(deadline,end+20_000_000_000)
    assert previous_deadline is None or q[2]>=previous_deadline
    return dict(result=pin(raw),stdout=pin(stdout),receipt=pin(receipt),job_request=pin(request),
        result_header_full_bytes_equal=True,stdout_all_bytes_except_offset16_length8_equal=True,complete_source_output_workspace_equal=True,
        receipt_all_words_except_pid4_elapsed14_equal=True,receipt_success_reaped_empty_group_fields_equal=True,
        request_fixed_words_and_complete_argument_environment_tail_equal=True,request_image_stdin_directory_fds_match_actual_driver_imports=True,
        request_new_stdout_stderr_receipt_fds_distinct_from_inherited=True,request_deadline_matches_same_owner_and_original20second_window=True,
        target_pid_reported=r[4],subprocess_elapsed_ns=r[14],native_elapsed_ns=native_elapsed,job_deadline_ns=q[2],
        original_return_u64=returned,receipt_words=[str(x) for x in r],job_request_words=[str(x) for x in q])

class Logical:
    def __init__(self,nodes,target,packet,golden,call):
        assert len(nodes)==67
        self.nodes=nodes;self.target=target;self.packet=packet;self.golden=golden;self.call=call
        self.header=bytearray();self.current=None;self.index=0;self.total=0;self.hash=hashlib.sha256();self.results=[];self.wide=[]
    def finish_record(self):
        c=self.current;node=self.nodes[self.index];raw=bytes(c['result'])
        if self.index==0:
            assert (node['op'],node['target'],node['args'],node['payload'])==(1,1,[],b'target') and raw==self.target
        elif self.index==1:
            assert (node['op'],node['target'],node['args'],node['payload'])==(1,2,[],b'request') and raw==self.packet
        elif self.index==66:
            assert (node['op'],node['target'],node['args'],node['payload'])==(11,0,[1,2],b'') and raw==b''
        elif self.index%2==0:
            assert (node['op'],node['target'],node['args'],node['payload'])==(5,3,[1,2,20,0,0],struct.pack('<QQ',1,5)+b'child')
            prior=None if not self.results else self.results[-1]['job_deadline_ns']
            self.results.append(dict(plan_node=self.index,**result_relation(raw,self.golden,self.packet,self.target,self.call,prior)))
        else:
            assert (node['op'],node['target'],node['args'],node['payload'])==(11,0,[3],b'') and raw==b''
        self.index+=1;self.current=None
    def feed(self,data):
        if len(data)>16384:
            c=self.current
            assert len(data)==65504 and c is not None and self.nodes[self.index]['op']==5
            begin=c['seen']-c['input_bytes']
            stdout_bytes=struct.unpack_from('<Q',self.golden,8)[0]
            assert 192<=begin and begin+len(data)<=192+stdout_bytes
            assert data==data[:8]*8188
            self.wide.append(dict(plan_node=self.index,result_offset=begin,raw_bytes=len(data),uniform_word=data[:8].hex()))
        self.hash.update(data);self.total+=len(data);at=0
        while at<len(data):
            if self.current is None:
                assert self.index<len(self.nodes)
                n=min(64-len(self.header),len(data)-at);self.header.extend(data[at:at+n]);at+=n
                if len(self.header)<64:continue
                h=struct.unpack('<8Q',self.header);node=self.nodes[self.index]
                assert bytes(self.header[:8])==b'HIAQJL01' and h[1]==self.index and h[7]==0
                assert h[2:6]==(node['op'],node['target'],node['argc'],node['payload_bytes'])
                expected=len(self.target) if self.index==0 else len(self.packet) if self.index==1 else len(self.golden) if node['op']==5 else 0
                assert h[6]==expected
                self.current=dict(input_bytes=h[4]*8+h[5],body_bytes=h[4]*8+h[5]+h[6],seen=0,result=bytearray())
                self.header.clear()
                if self.current['body_bytes']==0:self.finish_record()
            else:
                c=self.current;n=min(c['body_bytes']-c['seen'],len(data)-at);part=data[at:at+n];begin=c['seen'];end=begin+n
                if begin<c['input_bytes']:
                    count=min(n,c['input_bytes']-begin)
                    assert part[:count]==self.nodes[self.index]['input'][begin:begin+count]
                if end>c['input_bytes']:c['result'].extend(part[max(0,c['input_bytes']-begin):])
                at+=n;c['seen']=end
                if c['seen']==c['body_bytes']:self.finish_record()
    def finish(self):
        assert self.index==67 and self.current is None and not self.header and len(self.results)==32
        return dict(logical_bytes=self.total,logical_sha256=self.hash.hexdigest(),complete_records=67,normal_op5_records=32,
            every_header_input_and_static_result_byte_checked=True,full_raw_old_new_journal_equality_claimed=False,
            all_source_output_workspace_bytes_equal_original_golden=True,all_receipt_request_and_elapsed_fields_explicitly_checked=True,
            exact_dynamic_field_domains=dict(stdout=[dict(offset=16,bytes=8,meaning='native elapsed ns')],
                receipt=[dict(word=4,meaning='target PID'),dict(word=14,meaning='subprocess elapsed ns')],
                job_request=[dict(word=i,meaning=n) for i,n in ((1,'driver PID'),(2,'deadline'),(3,'image fd'),(4,'stdin fd'),(5,'stdout fd'),(6,'stderr fd'),(7,'directory fd'),(8,'receipt fd'))]),
            wide_chunks=len(self.wide),all_wide_chunks_are_exact_8188_equal_words_inside_op5_stdout=True,wide_chunk_rows=self.wide,op5_rows=self.results)

def compare_journal(raw,plan,target,packet,golden,call,decoder):
    nodes=decoder.plan(plan);logical=Logical(nodes,target,packet,golden,call)
    at=chunks=refs=0;cache=[None]*8192;modes=collections.Counter();largest=0
    while at<len(raw):
        assert len(raw)-at>=32
        magic,size,payload,mode=struct.unpack_from('<4Q',raw,at);signature=raw[at:at+8]
        assert 1<=size<=65504;largest=max(largest,size)
        if signature==b'HIAQAZ03':
            assert payload==8 and mode==3 and len(raw)-at>=40
            prior=decoder.q(raw,at+32);assert prior<at and at-prior>=64
            assert raw[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02')
            prior_size=decoder.q(raw,prior+8);prior_payload=decoder.q(raw,prior+16);encoded=32+prior_payload
            assert 32<=prior_payload<=65504 and encoded<=at-prior and prior_size==size
            body=raw[prior:prior+encoded];fp=decoder.fingerprint(body);retained=cache[fp&8191]
            assert retained is not None and retained[:3]==(fp,prior+1,encoded) and retained[3]==body
            decoded=retained[4];advance=40;refs+=1
        else:
            assert signature in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            encoded=32+payload;assert encoded<=len(raw)-at
            body=raw[at:at+encoded];decoded=decoder.decode(body);assert len(decoded)==size
            if encoded>=64:
                fp=decoder.fingerprint(body);cache[fp&8191]=(fp,at+1,encoded,body,decoded)
            advance=encoded
        assert len(decoded)==size
        logical.feed(decoded);at+=advance;chunks+=1;modes[mode]+=1
    assert at==len(raw)
    return logical.finish()|dict(physical_bytes_consumed=at,physical_chunks=chunks,backreferences=refs,chunk_modes=dict(modes),largest_raw_chunk=largest,
        physical_partial_bytes=0,all_record_statuses_zero=True)
