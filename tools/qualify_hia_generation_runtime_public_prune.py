"""Actual retirement-driven Info pruning through public Lease.close."""
from pathlib import Path
import argparse,json,struct,traceback
from tools import qualify_hia_generation_runtime_public_methods as methods
from tools import qualify_hia_generation_runtime_info_pending as pending
lease=methods.lease
q=lease.q

def runtime_cache(v,runtime):
    raw=v.raw(26,a=runtime,on=32768)
    owned=[v.keep(raw,8224+i*24)for i in range(3)]
    base=owned[1]
    assert q.get(v.raw(7,a=base),16)==11
    fields=v.copy_caps(base)
    assert len(fields)==2
    assert q.get(v.raw(7,a=fields[0]),16)==11
    infos=v.copy_caps(fields[1])
    count=len(infos)
    abi=fields[0]
    for cap in infos+[fields[1]]+owned:v.drop(cap)
    return count,abi

def actual(path,out):
    f,v,runtime,initial,inputs=lease.shared_setup(path,out)
    entry=f.entry('hia_generation_lease_owner')
    report=dict(passed=False,whole_runtime_qualified=False,
                all_Runtime_mutation_pruning_qualified=False)
    def save():(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    try:
        row,raw=lease.acquire(f.owner,entry,runtime)
        assert row['status']==row['pending']==row['cleanup_status']==row['cleanup_count']==0,row
        assert row['known']==row['delivered']==row['disposition']==1,row
        item=v.keep(raw)
        info_row,raw=lease.info(f.owner,entry,item)
        assert info_row['status']==0,info_row
        first=v.keep(raw)
        count,abi=runtime_cache(v,runtime)
        assert count==1,count
        captured=pending.private(f.owner,49,runtime,arg=1)
        assert q.get(captured,8)==0 and q.get(captured,16)==1
        raw_runtime=struct.unpack_from('<3Q',captured,24)
        carrier=q.Carrier(f.owner)
        def snapshot():
            actual=carrier.q(4,raw_runtime,q.old.public_request(10),child=0)
            return json.loads(q.old.release_detached(actual))
        before=snapshot()
        report.update(cache_before=count,snapshot_before=before);save()
        assert len(before['generations'])==1 and before['closed']is False,before
        carrier.q(4,raw_runtime,q.old.public_request(8),child=0)
        held=snapshot()
        report['snapshot_Runtime_closed_Lease_live']=held;save()
        assert held['closed']is True and len(held['generations'])==1,held
        row,raw=methods.method(f.owner,entry,12,item)
        report['public_close']=row;save()
        result=methods.delivered(v,row,raw)
        assert v.python_value(result)is None
        v.drop(result)
        retired=snapshot()
        count_after,abi_after=runtime_cache(v,runtime)
        report.update(snapshot_after=retired,cache_after=count_after);save()
        assert retired['generations']==[],retired
        assert count_after==0,count_after
        assert v.same(abi,abi_after)
        info_row,raw=lease.info(f.owner,entry,item)
        assert info_row['status']==0,info_row
        second=v.keep(raw)
        assert v.same(first,second)
        report.update(actual_native_Runtime_close_setup=True,
                      actual_public_Lease_close_retired_generation=True,
                      runtime_cache_pruned_before_public_return=True,
                      original_ABI_identity_preserved=True,
                      closed_Lease_Info_identity_preserved=True)
        return lease.shared_finish(f,v,initial,report,out)
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc());save();raise

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=lease.factory.isolated('retired-generation-cache',
        lambda:actual(a.root,a.output/'retired-generation-cache'))
    report=dict(passed=True,groups=1,result=result,
                public_Lease_close_pruning_qualified=True,
                all_Runtime_mutation_pruning_qualified=False,
                whole_runtime_qualified=False)
    (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('PUBLIC_LEASE_RETIREMENT_PRUNE_PASS',flush=True)
if __name__=='__main__':main()
