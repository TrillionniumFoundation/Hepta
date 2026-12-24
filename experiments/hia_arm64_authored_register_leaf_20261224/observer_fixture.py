"""Exact original eleven typed C observers plus adversarial raw narrow caller."""
import struct
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,signed
CTYPE={'u8':'uint8_t','u32':'uint32_t','u64':'uint64_t'}
def render(work,texts):
    lines=[];targets=[];cases=[];asm=['.text'];observed=[];expected=[]
    for i,(f,code) in enumerate(zip(work,texts)):
        name=f['name'];t=f['type'];typ=CTYPE[t];count=len(f['document']['functions'][0]['params']);lines.append('extern '+typ+' '+name+'('+(','.join([typ]*count) or 'void')+');')
        a=','.join('('+typ+')a['+str(j)+']' for j in range(count));call='call_'+str(i);lines.append('static uint64_t '+call+'(const uint64_t *a) { '+('(void)a; ' if not count else '')+'return '+name+'('+a+'); }');lines.append('static const unsigned char text_'+str(i)+'[] = {'+','.join(map(str,code))+'};');routes=[call]
        if t!='u64':
            assert count==1;raw='raw_call_'+str(i);routes.append(raw);lines.append('extern uint64_t '+raw+'(const uint64_t *);');asm+=['.global '+raw,'.type '+raw+', %function',raw+':','ldr x0, [x0]','ubfx x0, x0, #0, #'+('8' if t=='u8' else '32')];asm+=['movz x9, #0xab00','movk x9, #0x1234, lsl #16','movk x9, #0x5678, lsl #32','movk x9, #0xfedc, lsl #48'] if t=='u8' else ['movz x9, #0x5678, lsl #32','movk x9, #0xfedc, lsl #48'];asm+=['orr x0,x0,x9','b '+name,'.size '+raw+', .-'+raw]
        for route in routes:
            ix=len(targets);targets.append('{(const unsigned char *)(uintptr_t)&'+name+',text_'+str(i)+','+str(len(code))+','+route+'}')
            for row in f['cases']:
                a=row['arguments']+[0]*(6-len(row['arguments']));cases.append('{'+str(ix)+',{'+','.join('UINT64_C('+str(x)+')' for x in a)+'},UINT64_C('+str(row['expected'])+')}')
            observed.append(f);expected.append(code)
    lines+=['static const struct target targets[] = {'+','.join(targets)+'};','static const struct test_case cases[] = {'+','.join(cases)+'};'];asm+=['.section .note.GNU-stack,"",%progbits'];return '\n'.join(lines)+'\n','\n'.join(asm)+'\n',observed,expected

def verify_raw_wrapper(image,work):
    p=Elf(image,2);rows=[]
    for i,f in enumerate(work):
        t=f['type']
        if t=='u64':continue
        n='raw_call_'+str(i);body=p.body(n);words=struct.unpack('<'+'I'*(len(body)//4),body);width=int(t[1:]);assert words[:2]==(0xf9400000,0xd3401c00 if width==8 else 0xd3407c00);j=2;mask=0;first=True
        while words[j]&0xff800000 in (0xd2800000,0xf2800000):
            w=words[j];assert w&31==9 and (w&0xff800000==0xd2800000)==first;shift=16*((w>>21)&3);mask=(0 if first else mask&~(65535<<shift))|(((w>>5)&65535)<<shift);first=False;j+=1
        assert not first and mask!=0 and mask&((1<<width)-1)==0 and words[j]==0xaa090000;j+=1;assert j==len(words)-1 and words[j]>>26==5 and p.defs[n][0]+4*j+4*signed(words[j]&0x3ffffff,26)==p.defs[f['name']][0];rows.append({'wrapper':n,'target':f['name'],'actual_upper_mask':f'{mask:016x}','actual_type':t,'actual_tail_branch':True,'actual_bytes':len(body)})
    return rows
