"""Independent standard typed C and deliberately dirty raw AAPCS64 observers."""
CTYPE={'u8':'uint8_t','u32':'uint32_t','u64':'uint64_t','i8':'int8_t','i32':'int32_t','i64':'int64_t'}
def render(work,texts):
    lines=['typedef __INT8_TYPE__ int8_t;','typedef __INT32_TYPE__ int32_t;','typedef __INT64_TYPE__ int64_t;'];targets=[];cases=[];asm=['.text'];observed=[];expected=[]
    for i,(f,code) in enumerate(zip(work,texts)):
        name=f['name'];types=[x['type'] for x in f['document']['functions'][0]['params']];ret=CTYPE[f['type']];assert len(types)==3
        lines.append('extern '+ret+' '+name+'('+','.join(CTYPE[t] for t in types)+');')
        args=','.join('('+CTYPE[t]+')a['+str(j)+']' for j,t in enumerate(types));lines.append('static uint64_t call_'+str(i)+'(const uint64_t *a) { return '+name+'('+args+'); }')
        raw='raw_call_'+str(i);lines.append('extern uint64_t '+raw+'(const uint64_t *);');lines.append('static const unsigned char text_'+str(i)+'[] = {'+','.join(map(str,code))+'};')
        asm += ['.global '+raw,'.type '+raw+', %function',raw+':','ldr x1, [x0, #8]','ldr x2, [x0, #16]','ldr x0, [x0]']
        for j,t in enumerate(types):
            if t in ('u8','i8'):asm += ['ubfx x'+str(j)+', x'+str(j)+', #0, #8','movz x9, #0xab00','movk x9, #0x1234, lsl #16','movk x9, #0x5678, lsl #32','movk x9, #0xfedc, lsl #48','orr x'+str(j)+', x'+str(j)+', x9']
            elif t in ('u32','i32'):asm += ['ubfx x'+str(j)+', x'+str(j)+', #0, #32','movz x9, #0x5678, lsl #32','movk x9, #0xfedc, lsl #48','orr x'+str(j)+', x'+str(j)+', x9']
        asm += ['b '+name,'.size '+raw+', .-'+raw]
        for mode,call in enumerate(('call_'+str(i),raw)):
            index=len(targets);targets.append('{(const unsigned char *)(uintptr_t)&'+name+',text_'+str(i)+','+str(len(code))+','+call+'}')
            for row in f['cases']:
                a=row['arguments']+[0]*3;cases.append('{'+str(index)+',{'+','.join('UINT64_C('+str(x & ((1<<64)-1))+')' for x in a)+'},UINT64_C('+str(row['expected'])+')}')
            observed.append(f);expected.append(code)
    lines += ['static const struct target targets[] = {'+','.join(targets)+'};','static const struct test_case cases[] = {'+','.join(cases)+'};'];asm+=['.section .note.GNU-stack,"",%progbits']
    return '\n'.join(lines)+'\n','\n'.join(asm)+'\n',observed,expected

def verify_raw_wrapper(image,work):
    """Decode actual final linked observer wrappers, not merely intended source."""
    import struct
    from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,signed
    p=Elf(image,2);rows=[]
    for i,f in enumerate(work):
        n='raw_call_'+str(i);body=p.body(n);words=struct.unpack('<'+'I'*(len(body)//4),body);assert words[:3]==(0xf9400401,0xf9400802,0xf9400000)
        j=3;types=[x['type'] for x in f['document']['functions'][0]['params']];masks=[]
        for reg,t in enumerate(types):
            if t in ('u64','i64'):continue
            width=8 if t in ('u8','i8') else 32;assert words[j]==((0xd3401c00 if width==8 else 0xd3407c00)|(reg<<5)|reg);j+=1
            val=0;first=True
            while j<len(words)-1:
                w=words[j];kind=w&0xff800000
                if kind not in (0xd2800000,0xf2800000):break
                assert w&31==9 and (kind==0xd2800000)==first
                shift=16*((w>>21)&3);imm=(w>>5)&65535
                val=(0 if first else val&~(65535<<shift))|(imm<<shift);first=False;j+=1
            assert not first and words[j]==(0xaa090000|(reg<<5)|reg);j+=1
            assert val!=0 and val&((1<<width)-1)==0
            masks.append({'arg':reg,'type':t,'actual_nonzero_upper_mask':f'{val:016x}','actual_low_bits_cleared_from_upper_first':True})
        assert j==len(words)-1 and words[j]>>26==5 and p.defs[n][0]+4*j+4*signed(words[j]&0x3ffffff,26)==p.defs[f['name']][0]
        rows.append({'wrapper':n,'actual_target':f['name'],'actual_tail_branch':True,'actual_masks':masks,'actual_machine_bytes':len(body)})
    return rows
