"""Derive bounded intervals from existing exact request clocks, without execution."""
from pathlib import Path
import collections,hashlib,json,zipfile
R=Path(__file__).resolve().parent
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def main():
    raw=(R/'TIMING_ROWS.json').read_bytes();assert pin(raw)['git_blob']=='55c6e98b98be11fe090621e21266e4f52312c863'
    data=json.loads(raw);original=json.loads((R.parent/'RESULT_PARTITION_HEADERS.json').read_bytes())
    phases=[]
    for phase in original['phases']:
        rows=data['phases'][phase['phase']];headers={x['node_index']:x for x in phase['op5_header_rows']}
        intervals=[];groups={}
        for a,b in zip(rows,rows[1:]):
            if a['request_clock_exact_ns'] is None or b['request_clock_exact_ns'] is None:continue
            elapsed=b['request_clock_exact_ns']-a['request_clock_exact_ns']
            receipt=a['receipt_interval_ns'];outside=elapsed-receipt;assert outside>=0
            h=headers[a['node']];next_h=headers[b['node']]
            row=dict(previous_node=a['node'],next_node=b['node'],begin_ns=a['request_clock_exact_ns'],end_ns=b['request_clock_exact_ns'],
                request_interval_ns=elapsed,inside_previous_receipt_interval_ns=receipt,outside_previous_receipt_interval_ns=outside,
                previous_native_compiler_elapsed_ns=a['native_elapsed_ns'],previous_target_terminal_status=a['target_terminal_status'],
                previous_stdout_protocol=a['stdout_protocol'],previous_result_bytes=h['result_bytes'],previous_stdout_bytes=h['header_words'][1],
                original_image_handle=h['arguments'][0],original_input_handle=h['arguments'][1],
                previous_result_to_next_result_logical_distance=next_h['result_start']-h['result_start'],
                intervening_plan_node_count=b['node']-a['node']-1)
            intervals.append(row)
            key=a['stdout_protocol']+' / '+a['target_terminal_status'];g=groups.setdefault(key,dict(intervals=0,request_interval_ns=0,receipt_interval_ns=0,outside_receipt_interval_ns=0,compiler_elapsed_ns=0,previous_result_bytes=0))
            g['intervals']+=1;g['request_interval_ns']+=elapsed;g['receipt_interval_ns']+=receipt;g['outside_receipt_interval_ns']+=outside;g['compiler_elapsed_ns']+=a['native_elapsed_ns'] or 0;g['previous_result_bytes']+=h['result_bytes']
        assert len(intervals)==sum(x['request_clock_exact_ns'] is not None for x in rows)-1
        phases.append(dict(phase=phase['phase'],exact_intervals=len(intervals),intervals=intervals,groups=groups,
            total_request_interval_ns=sum(x['request_interval_ns'] for x in intervals),total_receipt_interval_ns=sum(x['inside_previous_receipt_interval_ns'] for x in intervals),
            total_outside_receipt_interval_ns=sum(x['outside_previous_receipt_interval_ns'] for x in intervals),
            largest_outside_intervals=sorted(intervals,key=lambda x:x['outside_previous_receipt_interval_ns'],reverse=True)[:12]))
    report=dict(schema='hepta.failed-cold-original-uncapped-clock-intervals.v1',source_head=data['source_head'],actual_native_calls=0,
        rows=pin(raw),phases=phases,scope='Only adjacent requests whose original global-deadline min was not capped; all original bounded requests remain in TIMING_ROWS.json.',
        interpretation='The difference is observed time outside the prior subprocess elapsed interval. It includes driver work, journaling, intervening plan nodes, process setup/return overhead, scheduling and other unobserved intervals. It is not a function self-time or a measurement of SHA, compression, fsync or reread.',
        extrapolation_to_capped_suffix_or_other_phases=False,whole_cold_qualification=False)
    out=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    with (R/'UNCAPPED_INTERVALS.json').open('xb') as f:f.write(out)
    print(json.dumps(dict(report=pin(out),phases=[{k:p[k] for k in ('phase','exact_intervals','total_request_interval_ns','total_receipt_interval_ns','total_outside_receipt_interval_ns','groups','largest_outside_intervals')} for p in phases])))
if __name__=='__main__':main()
