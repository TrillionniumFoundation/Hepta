"""Exact data comparison for a finite ordinary import/slice/drop journal."""
import collections,hashlib,struct

U64=(1<<64)-1

def expected_segments(nodes,sample):
    assert len(nodes)==258
    for i,n in enumerate(nodes):
        if i==0:
            assert (n['op'],n['target'],n['args'],n['payload'])==(1,1,[],b'sample')
            result=sample
        elif i==257:
            assert (n['op'],n['target'],n['args'],n['payload'])==(11,0,[1],b'')
            result=b''
        elif i%2:
            assert (n['op'],n['target'],n['args'],n['payload'])==(3,2,[1,0,U64],b'')
            result=sample
        else:
            assert (n['op'],n['target'],n['args'],n['payload'])==(11,0,[2],b'')
            result=b''
        yield b'HIAQJL01'+struct.pack('<7Q',i,n['op'],n['target'],n['argc'],n['payload_bytes'],len(result),0)
        yield n['input']
        yield result

class ExactLogicalBytes:
    def __init__(self,nodes,sample):
        self.parts=iter(expected_segments(nodes,sample));self.part=b'';self.at=0
        self.total=0;self.hash=hashlib.sha256();self.completed=False
    def next_part(self):
        while self.at==len(self.part):
            try:self.part=next(self.parts);self.at=0
            except StopIteration:self.completed=True;return False
        return True
    def feed(self,data):
        at=0
        while at<len(data):
            assert self.next_part(),'unexpected logical journal suffix'
            amount=min(len(data)-at,len(self.part)-self.at)
            assert data[at:at+amount]==self.part[self.at:self.at+amount],('logical byte mismatch',self.total)
            self.hash.update(data[at:at+amount]);self.total+=amount;at+=amount;self.at+=amount
    def finish(self):
        assert not self.next_part(),'missing logical journal suffix'
        return dict(logical_bytes=self.total,logical_sha256=self.hash.hexdigest(),all_258_record_headers_inputs_results_full_bytes_equal=True)

def compare_journal(raw,plan,sample,decoder):
    nodes=decoder.plan(plan);logical=ExactLogicalBytes(nodes,sample)
    at=0;cache=[None]*8192;chunks=0;backrefs=0;modes=collections.Counter();largest=0
    while at<len(raw):
        assert len(raw)-at>=32
        magic,size,payload,mode=struct.unpack_from('<4Q',raw,at)
        signature=raw[at:at+8];assert 1<=size<=65504;largest=max(largest,size)
        if signature==b'HIAQAZ03':
            assert payload==8 and mode==3 and len(raw)-at>=40
            prior=decoder.q(raw,at+32);assert prior<at and at-prior>=64
            assert raw[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02')
            prior_size=decoder.q(raw,prior+8);prior_payload=decoder.q(raw,prior+16);encoded=prior_payload+32
            assert 32<=prior_payload<=65504 and encoded<=at-prior and prior_size==size
            body=raw[prior:prior+encoded];fp=decoder.fingerprint(body);retained=cache[fp&8191]
            assert retained is not None and retained[:3]==(fp,prior+1,encoded)
            assert retained[3]==body,'backreference complete physical bytes differ'
            decoded=retained[4];assert len(decoded)==size
            # Exact immutable encoded bytes were decoded before entering the cache.
            # Every expanded logical byte is still compared below.
            advance=40;backrefs+=1
        else:
            assert signature in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            encoded=32+payload;assert encoded<=len(raw)-at
            body=raw[at:at+encoded];decoded=decoder.decode(body);assert len(decoded)==size
            if encoded>=64:
                fp=decoder.fingerprint(body);cache[fp&8191]=(fp,at+1,encoded,body,decoded)
            advance=encoded
        logical.feed(decoded);at+=advance;chunks+=1;modes[mode]+=1
    assert at==len(raw)
    return logical.finish()|dict(physical_bytes_consumed=at,physical_chunks=chunks,backreferences=backrefs,chunk_modes=dict(modes),largest_raw_chunk=largest,physical_partial_bytes=0,logical_record_count=258,all_record_statuses_zero=True)
