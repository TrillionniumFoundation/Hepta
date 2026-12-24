"""Direct p24 integer/Q32 rounding and explicit reverse status pairs."""
import hashlib,re,subprocess
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';BASE32='97d45e35d22911fc6ab3eb415a05c941ae2296302821258fec09e68736c1a7ed';CORE32='264c66f184972402445f8b60149c7d061eb1de19a75d802c07bc6f195463506c';BASE64_REF='a8b1b033f61a272cf51491cd2fec29ad4de48bb1';BASE64_PATH='experiments/hia-binary64-integer-q32-1549-20261224/binary64_integer_q32.hepta';BASE64='2cb8cd120e87751ca8230f4aa6a519fddfbdca92acb6a5b6c1de892a56a1b6dd';CORE64='725607a45cffb2e65142081457aefa441288558f383c0b336197d0cbd948e269'
MODES={'u64':(False,0),'i64':(True,0),'u64_q32':(False,32),'i64_q32':(True,32)}
def forward_name(mode):return {'u64':'u64_to_binary32_bits','i64':'i64_bits_to_binary32_bits','u64_q32':'u64_q32_to_binary32_bits','i64_q32':'i64_q32_to_binary32_bits'}[mode]
def reverse_names(mode):return ('binary32_rne_'+mode+'_status','binary32_rne_'+mode+'_bits' if MODES[mode][0] else 'binary32_rne_'+mode+'_value')
EXPORTS=tuple(forward_name(m) for m in MODES)+tuple(n for m in MODES for n in reverse_names(m));HELP32=('floor64','shift_jam','round32');HELP64=('highest_bit',)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,y):
 if not x:raise ValueError(y)
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def bodies(b):return {f[3:f.index(b'(')].decode():f.decode() for f in re.findall(rb'(?ms)^fn [a-zA-Z0-9_]+\(.*?^end\n',b)}
def one(s,a,b):require(s.count(a)==1,'exact adaptation seam '+a);return s.replace(a,b,1)
def construct(core,base32):
 from hepta.hia_agent_assembly import assemble_program
 require(sha(base32)==BASE32,'exact previous FP32 source');old32=assemble_program(base32);require(sha(old32.canonical_bytes)==CORE32,'exact previous FP32 Core');base64=git(core,'show',BASE64_REF+':'+BASE64_PATH);require(sha(base64)==BASE64,'exact previous FP64 bridge');old64=assemble_program(base64);require(sha(old64.canonical_bytes)==CORE64,'exact previous bridge Core');p32,p64=bodies(base32),bodies(base64);f=p64['from_magnitude'];f=one(f,'fn from_magnitude(','fn from_magnitude32(');f=one(f,'target:u64 = const() {"value":55}','target:u64 = const() {"value":26}');f=one(f,'{"function":"round_pack"}','{"function":"round32"}')
 s=p64['from_signed_bits'];s=one(s,'fn from_signed_bits(','fn from_signed_bits32(');s=one(s,'  sign:u64 = bit.and(bits,sign_mask)\n  negative:bool = compare.ne(sign,zero)','  sign64:u64 = bit.and(bits,sign_mask)\n  negative:bool = compare.ne(sign64,zero)\n  sign32:u64 = const() {"value":2147483648}\n  sign:u64 = select(negative,sign32,zero)');s=one(s,'{"function":"from_magnitude"}','{"function":"from_magnitude32"}')
 r=p64['convert_pair'];r=one(r,'fn convert_pair(','fn convert_pair32(')
 for field,old,new in [('frac_mask',4503599627370495,8388607),('hidden',4503599627370496,8388608),('sign_mask',9223372036854775808,2147483648),('exponent_mask',2047,255),('exponent_shift',52,23),('raw_right_min',1022,126),('raw_integer_min',1075,150),('raw_large_max',1086,190)]:r=one(r,f'{field}:u64 = const() {{"value":{old}}}',f'{field}:u64 = const() {{"value":{new}}}')
 lines=['hia-asm.v1 hepta.hia.program.v8 binary32_integer_q32','exports('+','.join(EXPORTS)+')'];raw=('\n'.join(lines)+'\n'+''.join(p32[k] for k in HELP32)+p64['highest_bit']+f+s+r)
 for m,(signed,scale) in MODES.items():
  name=forward_name(m);base=127-scale;lines=[f'fn {name}(x:u64) -> (u64) effects(trap) entry(start)','block start(x:u64)',f'  base:u64 = const() {{"value":{base}}}']
  if signed:lines.append('  result:u64 = call(x,base) {"function":"from_signed_bits32"}')
  else:lines.extend(['  zero:u64 = const() {"value":0}','  result:u64 = call(x,base,zero) {"function":"from_magnitude32"}'])
  lines+=['  ret(result)','end'];raw+='\n'.join(lines)+'\n'
  for i,name in enumerate(reverse_names(m)):
   typ='u32' if i==0 else 'u64';ret='status' if i==0 else 'value';lines=[f'fn {name}(bits:u64) -> ({typ}) effects(trap) entry(start)','block start(bits:u64)',f'  scale:u64 = const() {{"value":{scale}}}',f'  signed_mode:bool = const() {{"value":{str(signed).lower()}}}','  status:u32,value:u64 = call(bits,scale,signed_mode) {"function":"convert_pair32"}',f'  ret({ret})','end'];raw+='\n'.join(lines)+'\n'
 raw=raw.encode();checked=assemble_program(raw);a={f['name']:f for f in old32.as_dict()['functions']};b={f['name']:f for f in old64.as_dict()['functions']};c={f['name']:f for f in checked.as_dict()['functions']};require(len(c)==19 and all(c[k]==a[k] for k in HELP32) and all(c[k]==b[k] for k in HELP64),'exact previous helper bodies');return raw,checked
