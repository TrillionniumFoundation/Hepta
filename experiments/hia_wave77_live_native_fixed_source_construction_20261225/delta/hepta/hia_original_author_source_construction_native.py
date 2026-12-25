"""Private exact closed original compiler source construction only.
Three previously verified flat images, fixed raw source components; no general
source or target API, no hosted source_program selection, no default change.
"""
import json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
HERE=Path(__file__).parent
ASSET=HERE/'hia_original_source_components_v1'
COMPILER='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
SPECS={'composer': ['hepta.hia.original-author-fixed-source-composer.v1',
              'hia_original_source_composer.hepta',
              '5f57325cab1d283bc34b74aacd5584f673fe5f4796d50dc64b73a6061fe9c797',
              '0563d9966fa831fd9eb4ba5b90c9a9b2dce69b926eb69ad68d15f4ee5daf0ba8',
              'native-original-source-composer.image.bin',
              'c6296a991e8f6b46bb936d6ebbfe2ae3b8b60fa90bb927198aa8f3b0b67d3e9f',
              21944,
              '51b96cc7a7306947246b41465c2f291a6cd0133a2a3a708483ecc1b248f0d2d0'],
 'producer': ['hepta.hia.original-author-fixed-source-producer.v1',
              'hia_original_source_producer.hepta',
              'e900fa594bf79c98c461bffdb4e325a00f3b573dc8ff2f6ae9de7bc916b24103',
              'f781bfec837a0e05482e82b7579e3ac77c69275a4b85172f85bfd8ae2e64f704',
              'native-original-source-producer.image.bin',
              '52e2b10ed600bcfe9912d09f103b1f59c32ec65a909f24a204d59c29ae4d33aa',
              74423,
              'b4fa392a98b795d0cc467c16bfb046ec31ef5633c0477f4e9bedd3ed0d0402bb'],
 'transform': ['hepta.hia.original-author-fixed-source-transform.v1',
               'hia_original_source_transform.hepta',
               '9c6261aa6666359073534762f448dc03d6f2468184b241958acb2d79964af73d',
               '0f1e2b033dcf6e8e1945f9b1d68361961f01cdcb82684b9161cd651f6b7c359a',
               'native-original-source-transform.image.bin',
               'ddba7f45520cce4f5d70b663957fa93c29bf9e739fb2f69f73e19142546ab1e8',
               83148,
               '05594f09aeba8be925ac3d45eb07536be8e1fea1791ea99c7d77fe33053525e4']}
EXPECTED_MANIFESTS={'composer': '5ac9a84e9c725489dbfa15e6f496a45fe357d7791c470169957d8f483466431f',
 'producer': 'a669e4079177cdc4f776f36249c7ae720e2bb0beee13e4c573b5a007a86a0772',
 'transform': 'b8a0a24c0bd21e3d8daafe28e10973ee908d32e4a533fa9e83ca48caeca1c4c5'}
ASSETS={'component-01.bin': [55605, 'e539440b5aec3afd9e9bd3353e6f9d7157349b7a30e0c1231cf97d9e5370581e'],
 'component-02.bin': [8164, '0b1ad56b9380c4f445fcad315394b568ffd4911353f03d17e1857b43ebe0ad5d'],
 'component-03.bin': [4818, '1147f91311d7f13777ee1fdcebeb90addd9ec0091e84855d8ed9e1bf20a2a15f'],
 'component-04.bin': [787, 'b03861ab22fbb7ef36efd4d108fcb83a8c3244d4234d3c93cd571c956d1675f1'],
 'component-06.bin': [3298, '59a335bbb6c3698971c6e4693ec05878d724bdcbfa989abc7156764b4683455d'],
 'component-07.bin': [3549, 'd5a771a55feecfdec9204fb5d449eac9247275ca6192e0ea6b1af11807704d74'],
 'component-08.bin': [303, '5793adfa1593add11509cfb5f15fb781b9577868911f875a166fff9572b99090'],
 'component-09.bin': [2475, 'ee3b02bb75a7b7935d18eb4406d225587d4bed6f765273c31a1eeab139d13136'],
 'component-10.bin': [4298, '1814902d4c89b29b95ff6beba4dd69c66a445661f76fe5609ec5683fb7634c0c'],
 'component-11.bin': [117, 'b55737979d043d39e6eec7633bc69b89fd4db63a115a23c15b556af1f1ebb138'],
 'component-12.bin': [7271, '7d4b4e2456d36e370c43f8246b5bab00d276c2711cdc81692afeba37c611f062'],
 'component-13.bin': [7329, '8df863b1ca532db0f2092c7af4bbae322af578acf736bed1f99504d06feccc1c'],
 'component-14.bin': [1649, '6d2897e7434f892b9efaa6d483daefa81aafe20c6f80effe2757eac30a27cd8b'],
 'effect-literal.bin': [867, '74acd3cdc7f012ffc35308d5bdc9d88028c1a0b6665986813585a6af1468f87f'],
 'effect-mask-table.bin': [432, '05338c2762b863082d608b9f4ee92a2a312b7650702af759b36478075ec46c63'],
 'keyword-constant-table.bin': [6096, 'b796a0afb3c8709b0ea60a111ea0e1be45af4220e7f69e24468bf41e826661de'],
 'keyword-prelude.bin': [557, 'c459de05b90bca44e8d8b26af61abb34ae3b9ad9293602919196765bbf7109f3'],
 'keyword-table.bin': [4944, '1923c337f68372fbbb8cabaf402c779fa74ddfd39509febbf0d65643d813bce0'],
 'stage-output-guard-pins.json': [89694, '405062b83464d384398f27009c7a14446987a960941f62f804f05354b7c6c0bd']}
COMPONENTS=[[1, 55605, 'e539440b5aec3afd9e9bd3353e6f9d7157349b7a30e0c1231cf97d9e5370581e'],
 [2, 8164, '0b1ad56b9380c4f445fcad315394b568ffd4911353f03d17e1857b43ebe0ad5d'],
 [3, 4818, '1147f91311d7f13777ee1fdcebeb90addd9ec0091e84855d8ed9e1bf20a2a15f'],
 [4, 787, 'b03861ab22fbb7ef36efd4d108fcb83a8c3244d4234d3c93cd571c956d1675f1'],
 [5, 1368, 'dd1e9bf92244c32463ed703a793dc3d068bd6c545d40f084af029a165d336f4a'],
 [6, 3298, '59a335bbb6c3698971c6e4693ec05878d724bdcbfa989abc7156764b4683455d'],
 [7, 3549, 'd5a771a55feecfdec9204fb5d449eac9247275ca6192e0ea6b1af11807704d74'],
 [8, 303, '5793adfa1593add11509cfb5f15fb781b9577868911f875a166fff9572b99090'],
 [9, 2475, 'ee3b02bb75a7b7935d18eb4406d225587d4bed6f765273c31a1eeab139d13136'],
 [10, 4298, '1814902d4c89b29b95ff6beba4dd69c66a445661f76fe5609ec5683fb7634c0c'],
 [11, 117, 'b55737979d043d39e6eec7633bc69b89fd4db63a115a23c15b556af1f1ebb138'],
 [12, 7271, '7d4b4e2456d36e370c43f8246b5bab00d276c2711cdc81692afeba37c611f062'],
 [13, 7329, '8df863b1ca532db0f2092c7af4bbae322af578acf736bed1f99504d06feccc1c'],
 [14, 1649, '6d2897e7434f892b9efaa6d483daefa81aafe20c6f80effe2757eac30a27cd8b']]
OLD_AUTHOR_MANIFESTS={'action': '3278d3fae38d2d4297ab2280d1302d2342557315d8f421e8a57f0c448f0a2b4e',
 'envelope': 'b9ea892d5726239268a908be06b977c85467bac2bc60a2f605619379071ad7cb',
 'expression': '1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132',
 'expression_route': '7fd187ab3882c0416c78c2abbece8d15886d5fe3e00dc34995cdc3b0b916b868',
 'fbt': '3785ebe052222715961b578e107bd6834c00145f61ec3c3e4e28db05ebc14742',
 'fen': '71e20502b2b2bc677e94872f8bec430fb0dea1d0f8fff5075e02cc616c70b9d3',
 'fmr': 'e8bd839f2e6d5b16f282c7d239f1c83d7d3163c7239aced4e8753ca2419564a4',
 'fold': '860682152f8314e50b2d6df72f81984a920fbacb982b980c7bfdbac325ff36bc',
 'fop': '2e89dd30f43b56489ce9a61358f06af77dda8dd04aab0674d0990e07ad999247',
 'forward': '3e249705d95e7e1c0fb617dc57a89fce1a168f5b6da17063c1ef441fa136f911',
 'fwm': 'fbacc8a028821e12d3e0818722a558ce917b3df7b961aeb5abd60af7eeeb4b56',
 'header': 'd08b5150de791271fbc0d3d225b967fb9a611bc1bbd947e900f0976b3277121e',
 'join': '95897a76864d20449313ebff87b2f4267b40fab49ed5e9994c8efbbd82bd150f',
 'layout': 'e2701b42e8f77beb858057fcd16962ad7293fa61afcc38607958c070f42108f9',
 'lexer': 'c22eff8a058bf9ca06306e3cb69e6cee3c279b56f7a891f0bdcef177b45d094b',
 'liveness': 'd724f80324b60a4492c3724cde1f7ecd7938dad6de7faa407adcd67adc6c7d8c',
 'lmr': 'fb0f435f671f32dff995d9bf6973bc80a4c83242c67fac7895fbc5583931ed4f',
 'memo': '7a5707f5d59993be28e512c97d940b8a1cb8c4cf4250061f2d5528fcc1b3a25f',
 'module_tape': 'a622c3b702ac3a2f0d3837fb874bc1d221de2bda6a806f0bcaa3c7fbacf53294',
 'operation': '722afdfdc1109110922202b573bc6d5b9e32d7130af3897726df6d878eb6cc3e',
 'operation_json': '1bf6da9f74117aaba9b1202804accf8a5dc0d3125b03ed17db2793d9fb92da11',
 'parser': '0c32efa45e2a5baa4d82de0d2ce16c1193e265ab8d089617ac1fbd9e07ed1d78',
 'polarity': '90d66e428314633a7b88fb2ecd92a2b75d3127ce2a0755e472292aa5d332afed',
 'renderer': '15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9',
 'residual': 'c9e0f754eeca1590664f4e38fd3c50fc14dafee0c15692de3697173574765a4a',
 'serializer': '83bf76d991d2c1c68e931980cc41aaf5f12969e17662946753495a402974b8ca',
 'signature_table': '13268cb238ea7afefa54ed9d2a062bf05ee846da8f1b792e67e0656415271c98',
 'span_tape': 'cc18af0aa138fc6e2107af14f008857113c886eaa9bb6c3361eb34b5872c15e0',
 'statement': 'f0157ca5db3c80f1ce83d20d659ea9da1204daac7c3085eacd4a083b3ffce08e',
 'totality': 'c4c186f3969f72df92f68d468b20b4f6d2fd3a399513bfa7a53901c9c571a2f1',
 'typed_request': '70ae78611d3434f2c344bf825cb32cc2b2b387f2b04b7d9975b8fde9d17b83e4'}
M_PRODUCER=int.from_bytes(b'HIATXP01','little')
M_COMPOSER=int.from_bytes(b'HIATCP01','little')
M_TRANSFORM=int.from_bytes(b'HIASTX01','little')
FINAL_SOURCE='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
TEMPLATE='762382a2becccafec6c2e96baecd1edfa697248453ac854a26a413b8057a026e'
def sha(b):return sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('native fixed original source construction: '+reason)
def _admit_old_author_manifest_pins(pins):
    require(__debug__ and type(pins)is dict,'active exact original author profile')
    keys={k+s for k in OLD_AUTHOR_MANIFESTS for s in ('_manifest','_manifest_sha256')}
    require(set(pins)==keys,'exact prior W69 31 manifest pairs')
    for k,h in OLD_AUTHOR_MANIFESTS.items():
        m=pins[k+'_manifest'];d=pins[k+'_manifest_sha256']
        require(m is not None and type(d)is str and d==h,'exact prior manifest pin '+k)
        require(sha(regular_bytes(Path(m),4096))==h,'prior manifest bytes '+k)
def _admit(role,p,d):
    require(role in SPECS and p is not None and type(d)is str and d==EXPECTED_MANIFESTS[role],'exact fixed manifest pin '+role)
    p=Path(p);raw=regular_bytes(p,4096)
    require(sha(raw)==d,'manifest bytes '+role)
    scheme,source,source_pin,core,image,image_pin,size,report=SPECS[role]
    expected={'schema':scheme,'source_sha256':source_pin,'core_sha256':core,'image_path':image,'image_sha256':image_pin,'compiler_sha256':COMPILER,'historical_cold_sha256':COLD,'standalone_report_raw_sha256':report,'matching_current_cold':False}
    require(json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)==expected,'fixed manifest tuple '+role)
    require(sha(regular_bytes(HERE/source,1048576))==source_pin,'fixed source '+role)
    im=regular_bytes(p.parent/image,1048576)
    require(len(im)==size and sha(im)==image_pin,'fixed image '+role)
    return raw,im
def _admit_assets():
    result={}
    for key,(n,h) in ASSETS.items():
        b=regular_bytes(ASSET/key,n)
        require(len(b)==n and sha(b)==h,'fixed raw component/table/guard witness '+key)
        result[key]=b
    require('component-05.bin' not in result,'effect must be produced natively')
    require(result['keyword-constant-table.bin'][:4944]==result['keyword-table.bin'],'same raw vocabulary identity')
    return result
def _run(owners,admitted,role,label,packet,cap,records):
    image=admitted[role][1]
    status,out,work=_invoke(owners[role],image,packet,cap,16)
    require(0<status<=cap and len(out)==cap and out[status:]==b'\xa5'*(cap-status) and work==b'\x6b'*16,'actual guarded output '+label)
    raw=out[:status]
    records.append({'ordinal':len(records)+1,'role':role,'label':label,'packet_bytes':len(packet),'packet_sha256':sha(packet),'native_status':status,'actual_output_sha256':sha(raw),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'capacity':cap,'workspace':16,'guards_input_workspace_tail_exact':True})
    return raw
def _producer_packet(a,mode):
    literal=a['keyword-prelude.bin']if mode==0 else a['effect-literal.bin']
    masks=b''if mode==0 else a['effect-mask-table.bin']
    kw=a['keyword-table.bin']
    return struct.pack('<16Q',M_PRODUCER,1,mode,103,48,len(kw),len(masks)//16,16,len(masks),len(literal),*([0]*6))+kw+masks+literal
def _construct_original_source(producer_manifest,producer_digest,composer_manifest,composer_digest,transform_manifest,transform_digest):
    require(__debug__,'active assertions required')
    pairs={'producer':(producer_manifest,producer_digest),'composer':(composer_manifest,composer_digest),'transform':(transform_manifest,transform_digest)}
    admitted={k:_admit(k,*v) for k,v in pairs.items()}
    a=_admit_assets()
    pins=json.loads(a['stage-output-guard-pins.json'])
    require(type(pins)is list and len(pins)==173,'fixed independent guard witnesses')
    records=[];owners={};bodies=[]
    try:
        for role,(raw,image)in admitted.items():
            owner=NativeHiaJsonImage(image,SPECS[role][5]);owners[role]=owner
            owner._bind_manifest_source(SPECS[role][2]);owner.admitted_manifest_sha256=sha(raw)
        for mode in (0,1):
            p=_producer_packet(a,mode)
            require(sha(p)==('07583308ac3eade80f1dd0669add35d5a5666716904dda9a441448adf45558f9'if mode==0 else 'ca75017241a23a50cf120f81ed2af393b1a81200897c8d846adb539fda85d7b1'),'fixed raw producer input')
            out=_run(owners,admitted,'producer','producer:'+str(mode),p,65617,records)
            require(len(out)==(8780 if mode==0 else 1432) and sha(out)==('90070a3169f448d6b9be4a524a4ae5c7d3bc5deb3dcdf858e194fd0de65457e5'if mode==0 else '0a1982e8f31c56f64150a85e827293ce239e84d0e9c9066c62264dce72a55831'),'actual producer original bytes')
            require(struct.unpack_from('<8Q',out)==(M_PRODUCER,1,mode,len(out)-64,19 if mode==0 else 5,103 if mode==0 else 27,0,0),'actual producer header')
            bodies.append(out[64:])
        keyword,effect=bodies
        payload=[];descriptors=[];offset=0
        for i,n,h in COMPONENTS:
            body=effect if i==5 else a[f'component-{i:02d}.bin']
            require(len(body)==n and sha(body)==h,'exact component identity '+str(i))
            descriptors.append(struct.pack('<4Q',i,offset,n,0));payload.append(body);offset+=n
        packet=struct.pack('<16Q',M_COMPOSER,1,14,32,offset,448,*([0]*10))+b''.join(descriptors)+b''.join(payload)
        require(len(packet)==101607 and sha(packet)=='aeb83ee2032d85cb0db7a512d150eea6e904bea0ed647cdf4e33293fd2d161bc','actual native effect plus fixed raw component packet')
        composed=_run(owners,admitted,'composer','composer:actual-effect-slot5',packet,101448,records)
        require(len(composed)==101431 and sha(composed)=='23f4308fb93cefb66290bb4e7c97e95a804de4004280c9ad97755a23f930ddc9' and struct.unpack_from('<8Q',composed)==(M_COMPOSER,1,14,24,101031,400,0,0),'actual native template bytes')
        off=0
        for i,n,h in COMPONENTS:
            require(struct.unpack_from('<3Q',composed,64+24*(i-1))==(i,off,n) and sha(composed[400+off:400+off+n])==h,'actual native component row')
            off+=n
        prev=composed[400:]
        require(sha(prev)==TEMPLATE,'actual native template')
        changed=matches=0
        for i,x in enumerate(pins):
            b=keyword if i==0 else b''
            packet=struct.pack('<16Q',M_TRANSFORM,1,i,len(prev),len(b),103,24,48,6096,*([0]*7))+a['keyword-constant-table.bin']+b+prev
            require(x['stage']==i and sha(prev)==x['input_previous_text_sha256'] and sha(packet)==x['input_packet_sha256'] and len(packet)==x['input_bytes'],'actual prior native text input stage '+str(i))
            out=_run(owners,admitted,'transform','transform:'+str(i),packet,131153,records)
            require(len(out)==x['expected_native_output_bytes'] and sha(out)==x['expected_native_output_sha256'],'actual native output stage '+str(i))
            m,v,st,nxt,n,count,final,z=struct.unpack_from('<8Q',out)
            require((m,v,st,nxt,n,count,final,z)==(M_TRANSFORM,1,i,i+1,x['expected_next_text_bytes'],x['expected_matched_occurrences'],int(i==172),0),'actual native stage header')
            new=out[64:];require(len(new)==n and sha(new)==x['expected_next_text_sha256'],'actual native next text')
            changed+=int(new!=prev);matches+=count;prev=new
        require(len(records)==176 and changed==154 and matches==709 and len(prev)==109674 and sha(prev)==FINAL_SOURCE,'complete fixed native source construction')
        require(_admit_assets()==a and all(_admit(k,*p)==admitted[k]for k,p in pairs.items()),'fixed source/data selection unchanged through native calls')
    finally:
        for owner in owners.values():owner._mapping.close()
    return prev,{'actual_selected_input_source_sha256':sha(prev),'actual_selected_input_source_bytes':len(prev),'actual_producer_keyword_body_sha256':sha(keyword),'actual_producer_effect_body_sha256':sha(effect),'actual_composed_template_sha256':TEMPLATE,'actual_source_construction_calls':records,'actual_keyword_length_buckets':19,'actual_effect_groups':5,'actual_component_count':14,'actual_native_stage_count':173,'actual_changed_states':changed,'actual_matched_occurrences':matches,'actual_effect_slot5_native_output':True,'actual_stage0_keyword_native_output':True,'actual_prior_native_output_only':True,'fixed_raw_component_producer_authorities_residual':True,'legacy_true_untouched':True,'matching_current_cold':False,'default_changed':False}
