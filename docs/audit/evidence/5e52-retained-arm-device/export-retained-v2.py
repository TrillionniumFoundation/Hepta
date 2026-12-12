"""Export exact retained 5e52 ARM subjects without compiling or entering native images."""
from hashlib import sha1,sha256
from pathlib import Path
import io,json,os,stat,sys,time,traceback,zipfile
START=time.monotonic(); DEADLINE=START+90
ROOT=Path("/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2")
SOURCE=ROOT/"Hepta"
RETAINED=ROOT/"native-controls-attempt01"/"fixture-retained"
OUT=Path("/dev/shm/hepta-a6095-retained-arm64-device-v1")
BINDING=json.loads("{\"schema\":\"hepta.audit.5e52-retained-arm-subject-export-binding.v1\",\"commit\":\"5e52a3f1f43f2de78d9ae132e8f6698a5c136e64\",\"tree\":\"3a85f6bcc36abb387b6e2a6a0a4de52fb92d251d\",\"source_files\":3201,\"source_bytes\":83486446,\"manifest_sha256\":\"29b8e710f8bd6d478c0cf7717de9c98b4806a2028d7345f8d26d78d74f673ee3\",\"original_records\":[{\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/twenty-two-native-lowered-objects.json\",\"bytes\":122720,\"sha256\":\"26112de372fc6d176d18500d637df6dd08c66dcb806f1e2316ea4c6ed4a323ba\"},{\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/selection.json\",\"bytes\":1811,\"sha256\":\"534f1ec3667284586733a90f746b38365c42c87fdde9c9d39b34705d37aeea58\"},{\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/qualification-summary.json\",\"bytes\":5708,\"sha256\":\"7cb67ed850461f03f7cbc7b5988ffc4d9d9cdc62b05c96c01d0eadca2e7cf687\"}],\"objects\":[{\"bytes\":420,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_constant_u64-0.o\",\"sha256\":\"5fb168c757beed5beaae9517e81be78a61dfa7ea2ba92c7a445bb8565badbb01\"},{\"bytes\":760,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_constant_u64-1.o\",\"sha256\":\"796a3946a0731ffd667a26d5373cf8fcc9d0684c3e36189a1d171de6e7f8581c\"},{\"bytes\":759,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_six_u64-0.o\",\"sha256\":\"0b46eaf01d1bf01ce01760565c27e26231caf48c488dfe788f5ddb994bd570a7\"},{\"bytes\":1096,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_six_u64-1.o\",\"sha256\":\"95d7429e09e0456d4d574c440eeeb1e4ebe1e94bea7672e02fe69728b2621406\"},{\"bytes\":593,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u32_added-0.o\",\"sha256\":\"1195afc1b41597b898a59b5b234b4089e461b4e3136d91178477f3a9e6f17af9\"},{\"bytes\":928,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u32_added-1.o\",\"sha256\":\"2952ab79a95cc4c72afe5267fc3ed45ecddd1b2dfd89d3dfaf1978c31526ca56\"},{\"bytes\":598,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u32_multiplied-0.o\",\"sha256\":\"9af63cd641541c343f337402c4496f1af336d9c0d8bacb204dd1a294e6b7c552\"},{\"bytes\":936,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u32_multiplied-1.o\",\"sha256\":\"88379b793bd84eca7067acab17b90ec8ebacac5a4b876ee4fbbc7a4d0745d598\"},{\"bytes\":598,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u32_subtracted-0.o\",\"sha256\":\"fc88500c164dd81c081636a916830c101a8fff3126ffc8f053044c510716210a\"},{\"bytes\":936,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u32_subtracted-1.o\",\"sha256\":\"2452a28f626ccae54936612f8199c3018ef70f043156e54d2312a0794c3b07d3\"},{\"bytes\":537,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u64_added-0.o\",\"sha256\":\"8974eac2ab5ca869ef397d369894d1c0cec983fa49965082be27f7e3ced6cbef\"},{\"bytes\":872,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u64_added-1.o\",\"sha256\":\"cd1652e27281f6fb32ab80870042b5cbb80be09f7fb0e487060580783fd46ca9\"},{\"bytes\":542,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u64_multiplied-0.o\",\"sha256\":\"84127bd975df2105d8f418962de83212310e684ec05c0069f74c9f3489df8ef0\"},{\"bytes\":880,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u64_multiplied-1.o\",\"sha256\":\"c70e8c9d409d1c36ca59dc470cb36a150cbe2e629740fee8d9b85fdcb77c4374\"},{\"bytes\":542,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u64_subtracted-0.o\",\"sha256\":\"4f797dac51f262decb23d80242d8bed9514d5da57b55e27cbdcd56e652bae202\"},{\"bytes\":880,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u64_subtracted-1.o\",\"sha256\":\"2f014b8e801b66c81b775d13ffb4954f038c7de82351b9dfb85ca81513c4ea66\"},{\"bytes\":592,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u8_added-0.o\",\"sha256\":\"642a72114998f6a89043618c2867fe963c7259d4909eaaadc9cb05164446bbc5\"},{\"bytes\":928,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u8_added-1.o\",\"sha256\":\"267361c4c98460d26caab2873ba11b40b0c9cbcebb1ee362790ccfcd5ff2d7ea\"},{\"bytes\":597,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u8_multiplied-0.o\",\"sha256\":\"f73b090a5fe8b164464910c87b166826605c571ae739f12906bc211916b52a35\"},{\"bytes\":936,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u8_multiplied-1.o\",\"sha256\":\"8617598b1dbad09f212cedb8c7160be2e53d9a2a891e09e48bb6406887335685\"},{\"bytes\":597,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u8_subtracted-0.o\",\"sha256\":\"19c07dac71b7838ce53bc46015377e7563d8c72628f93e0c541b91a91ab478e8\"},{\"bytes\":936,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/fixture-objects/hia_portable_u8_subtracted-1.o\",\"sha256\":\"b77e7d77adb480d31504d29c9ba4f23fd09bc2ee24ba6beab36e4f32653e8b04\"}],\"fixtures\":[{\"bytes\":51,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_constant_u64.cases.json\",\"sha256\":\"0434817401a198877e4bb61b528c2313066b8d1e473deb64eeb480e785e42010\"},{\"bytes\":378,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_constant_u64.core.json\",\"sha256\":\"45266b3560dd5257b5ec925f4214c0f59a5e1755632aea02f14b3ab7d4ca89ee\"},{\"bytes\":738,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_six_u64.cases.json\",\"sha256\":\"15a7c421aca40e2fa4565b7d803b6258a78b3a1ccb7eeabee3d689395fbfdd3a\"},{\"bytes\":1559,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_six_u64.core.json\",\"sha256\":\"5dfedff860f191e535af41f8e4c0c32a6367509bf92cf3e804503131a4048dd7\"},{\"bytes\":618,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u32_added.cases.json\",\"sha256\":\"3e3e146e12e7bc33bb38f1299f3c2f19a5d2a03330eace184e53715c49d3515d\"},{\"bytes\":877,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u32_added.core.json\",\"sha256\":\"61d57772d055186f417db3d195e3c25bc038bdc6072cb90bbe346f6118585163\"},{\"bytes\":618,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u32_multiplied.cases.json\",\"sha256\":\"2f178e795c4efddb75de725bef0d1200fb0137918a65ab63aeab7eafe1a18a0d\"},{\"bytes\":887,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u32_multiplied.core.json\",\"sha256\":\"119963d5abbcfbcff68a15d61a18a354c2e6e6041302228490a91c12c612dffe\"},{\"bytes\":627,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u32_subtracted.cases.json\",\"sha256\":\"dd2868e98a30af45db6d2fb06eee221c402bd4b1894fb794b05fa2add648d4b4\"},{\"bytes\":887,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u32_subtracted.core.json\",\"sha256\":\"6818074f57e620dbc0764548047516bc172fc173ac84bd5b1f2f8634b9053562\"},{\"bytes\":760,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u64_added.cases.json\",\"sha256\":\"44f982cf04089b1eb26dac347d17ddb88f6b444554764275c71f0d5de581773d\"},{\"bytes\":887,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u64_added.core.json\",\"sha256\":\"8080d39bb92354ff8ab14127e91261dae945dcd0976629bbe69be6bf1ba9715c\"},{\"bytes\":762,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u64_multiplied.cases.json\",\"sha256\":\"58078790fb56c756845780676870017eeb1d0abde3d64c41d3dde8af00951eb2\"},{\"bytes\":897,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u64_multiplied.core.json\",\"sha256\":\"76dedccec3c611ea074973d7bfe182130dbfb546cc7a172623639210b6f8064c\"},{\"bytes\":781,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u64_subtracted.cases.json\",\"sha256\":\"8c1bd7fa6367c57e55b12a7e0ba311826fa221f2647f56ac85357902a80f6552\"},{\"bytes\":897,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u64_subtracted.core.json\",\"sha256\":\"63fc80984014076a2190f2178a134f5a175d290f9c804a75d2d2decc4bb12eb5\"},{\"bytes\":8742,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u8_added.cases.json\",\"sha256\":\"b4f9dd1fd60ffa5628de15f1ec3b026dbe0928af2931ec19956aec464691fa7b\"},{\"bytes\":860,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u8_added.core.json\",\"sha256\":\"f05765f5066680eb4d67f71a1b30cb4b76d6715fbd1f30ef87095a9d6b5ea732\"},{\"bytes\":8742,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u8_multiplied.cases.json\",\"sha256\":\"9a0b9bf4320a1d063d264d26d185b01289b4ff64d618a07c7227b33aa0127df8\"},{\"bytes\":870,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u8_multiplied.core.json\",\"sha256\":\"abde91359fc6d81de90fe55c3bc7060c3f6a46dc8530451427f44d997178cb42\"},{\"bytes\":8742,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u8_subtracted.cases.json\",\"sha256\":\"cc97b9389eb972896c16753980c0fb5b01a0e81063b9b6f8e1f7032f73128ffa\"},{\"bytes\":870,\"mode\":384,\"path\":\"/dev/shm/hepta-a6095-native-arm64-mcp-owner-custody-v2/native-controls-attempt01/fixture-retained/original-fixtures/hia_portable_u8_subtracted.core.json\",\"sha256\":\"950927b535fad25586c86d103b6d3230581b94c55d9b6347e4fff730ea3463db\"}],\"python_sha256\":\"52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41\",\"raw_head_sha256\":\"e6f94ba3d5644028785c65ac8266fbd809f5ea874120d128d53d4304441b2f54\",\"raw_index_sha256\":\"30d367004c0848cbfae6c14d663b7120a9bbe94cd4733f20127cdbc4902261df\",\"support\":[{\"path\":\"hepta/__init__.py\",\"bytes\":93,\"sha256\":\"43cd8172431b605cf0dde08fded7f88fce808aab7018b2b0158334c114ff7fec\",\"git_blob\":\"e6552fb9c70e53bf50f4887bfc1cbaa1ee0c7d5e\"},{\"path\":\"hepta/clang_capture.py\",\"bytes\":17604,\"sha256\":\"6934e8a2f2dc0c53c135f590dce48811d14482d4c1b9c30cd5083505bd93ea6a\",\"git_blob\":\"91cdfcda1e9ad21eb5c6489f29963088a686ebfe\"},{\"path\":\"hepta/darwin_capture.py\",\"bytes\":7394,\"sha256\":\"e7d081c40a9f85c7b77e7d46ed16177e82a05c424f15507f968238b0e250699c\",\"git_blob\":\"bb9d8ce76f6fe3a023bff02cf7b4151d4db89d61\"},{\"path\":\"tools/qualify_hia_macos_arm64_scalar.py\",\"bytes\":23156,\"sha256\":\"44035426b0179efa0c859db61a56534dfb6ad7500b9f1ff995adbe42e6090810\",\"git_blob\":\"952efca4642d7db4c26ad2dda8a9e11e2b3883f4\"},{\"path\":\"tools/qualify_hia_android_arm64_scalar.py\",\"bytes\":28288,\"sha256\":\"a965570b12710b2abc0354db1419eb6976047a3a00fd4c3d0b7d02e31d0699e5\",\"git_blob\":\"dc72653e3c856628febd938a22fea04d2d472cd3\"},{\"path\":\"tools/macos_arm64_scalar_observer.c\",\"bytes\":4669,\"sha256\":\"af05550d9f373322b668ca410124fcecf5ef3ae0965a71ceee54fe22b51705e3\",\"git_blob\":\"b113387bdaa13a83797507da1d1c9c879a1d238d\"},{\"path\":\"tools/macos_arm64_scalar_observer.S\",\"bytes\":1732,\"sha256\":\"5f1b9b777c5821d80205b826f1dc84eebd2b55c7a4a4ee82b6ad02525bf4f6f0\",\"git_blob\":\"2c3903c113cb84228e502e136d922519344a5291\"},{\"path\":\"tools/android_arm64_scalar_observer.c\",\"bytes\":8650,\"sha256\":\"f46a76065c632ba6e6aeedf91b188a4e919db687d67c70841b4952c924d71b08\",\"git_blob\":\"5a938aeffbdfb86c432f0d8ec9defc6779a353e6\"},{\"path\":\"tools/android_arm64_scalar_observer.S\",\"bytes\":2110,\"sha256\":\"2a449cd7c0f10fa6ae6f232feee20eb9b2731adcadc33fec16c7f3997643eb2f\",\"git_blob\":\"d2d8f543478e024f327d2dc10d490bdaae26b4d0\"},{\"path\":\"tools/android_arm64_scalar_link.ld\",\"bytes\":1492,\"sha256\":\"2ffc67e742725b167384334e5670ce534ef948eaff327da57145df9eaf5e0fa8\",\"git_blob\":\"ae5b7a6e9df69396a5cc8511c921d2063ead9061\"}],\"limits\":{\"metadata_seconds\":90,\"archive_uncompressed_bytes\":5242880,\"archive_members\":128},\"qualification_scope\":\"fixed retained 22 standalone objects; no re-emission or target execution\",\"prior_raw_receipt_continuity_proved\":false}")
def require(value,message):
    if not value: raise ValueError(message)
def ordinary(path):
    st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.geteuid()
            and not st.st_mode&0o022,"ordinary owned immutable-to-others file required: "+str(path))
    raw=path.read_bytes(); after=path.lstat()
    require((st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_nlink)==
            (after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_nlink),
            "file changed while read: "+str(path))
    return raw,st
def digest(raw):return sha256(raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
def save(path,value):
    raw=canonical(value)
    with path.open("xb") as handle:handle.write(raw)
    return {"path":str(path),"bytes":len(raw),"sha256":digest(raw)}
def snapshot():
    raw,_=ordinary(ROOT/"evidence/metadata-finalization-v4/full-source-manifest.json")
    require(digest(raw)==BINDING["manifest_sha256"],"original complete source manifest changed")
    expected=json.loads(raw)
    require(type(expected) is list and len(expected)==BINDING["source_files"],"complete source denominator")
    rows=[]
    for row in expected:
        require(time.monotonic()<DEADLINE,"export metadata deadline")
        path=Path(row["path"])
        require(not path.is_absolute() and ".." not in path.parts,"ordinary source relative path")
        data,st=ordinary(SOURCE/path)
        actual={"path":path.as_posix(),"bytes":len(data),"sha256":digest(data),
          "git_blob":sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),
          "mode":"100755" if st.st_mode&0o111 else "100644","physical_mode":stat.S_IMODE(st.st_mode)}
        require(actual==row,"exact published source file differs: "+str(path));rows.append(actual)
    require(sum(r["bytes"] for r in rows)==BINDING["source_bytes"],"complete source bytes")
    actual_names=set()
    for path in SOURCE.rglob("*"):
        relative=path.relative_to(SOURCE)
        if relative.parts[0]==".git":continue
        require(not path.is_symlink(),"source symlink")
        if path.is_file():actual_names.add(relative.as_posix())
    require(actual_names=={r["path"] for r in expected},"exact source inventory")
    for name,key in (("HEAD","raw_head_sha256"),("index","raw_index_sha256")):
        raw_git,_=ordinary(SOURCE/".git"/name)
        require(digest(raw_git)==BINDING[key],"original actual Git metadata drift")
    return rows
OUT.mkdir(mode=0o700,exist_ok=False)
R={"schema":"hepta.audit.5e52-retained-arm-subject-export.v1","status":"STARTED",
   "source_commit":BINDING["commit"],"source_tree":BINDING["tree"],"source_root":str(SOURCE),
   "source_authority":"complete original source manifest bound to independently read published Git tree",
   "actual_git_metadata_scope":"original raw HEAD/index bytes match frozen metadata; no new Git interpretation",
   "qualification_run":False,
   "native_function_calls":0,"reemission_used":False,"target_execution":False,
   "prior_raw_receipt_continuity_proved":False,"method_sha256":digest(Path(__file__).read_bytes()),
   "metadata_seconds":90,"support_scope":"exact observer/capture subset; producer tree is audited on exporter only"}
try:
    require(sys.flags.optimize==0,"assertion optimization must remain disabled")
    require(not any(k.startswith("HEPTA_HIA_") and v for k,v in os.environ.items()),"no inherited native selection")
    require(digest(Path(sys.executable).resolve().read_bytes())==BINDING["python_sha256"],"preobserved Python binary")
    before=snapshot();R["producer_source_before"]={"files":len(before),"bytes":sum(x["bytes"] for x in before),"sha256":digest(canonical(before))}
    sys.path.insert(0,str(SOURCE))
    from tools import qualify_hia_macos_arm64_scalar as mac
    from tools import qualify_hia_android_arm64_scalar as android
    from hepta.hia_program import verify_program
    from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
    require(Path(mac.__file__).resolve()==SOURCE/"tools/qualify_hia_macos_arm64_scalar.py"
            and Path(android.__file__).resolve()==SOURCE/"tools/qualify_hia_android_arm64_scalar.py",
            "exact observer module origins")
    files={}; roles={}
    def add(name,data,role):
        require(type(data) is bytes and name not in files and not Path(name).is_absolute()
                and ".." not in Path(name).parts,"unique ordinary bundle member")
        files[name]=data;roles[name]=role
    raw_manifest,_=ordinary(ROOT/"evidence/metadata-finalization-v4/full-source-manifest.json")
    add("provenance/producer-source-manifest.json",raw_manifest,"original complete source metadata")
    records={}
    for row in BINDING["original_records"]:
        raw,_=ordinary(Path(row["path"]))
        require(len(raw)==row["bytes"] and digest(raw)==row["sha256"],"original retained record differs")
        name=Path(row["path"]).name;records[name]=json.loads(raw)
        add("provenance/"+name,raw,"original retained test record")
    original=records["twenty-two-native-lowered-objects.json"]
    selection=records["selection.json"];qualification=records["qualification-summary.json"]
    require(qualification["status"]=="passed" and qualification["tests_run"]==11
        and not any(qualification[k] for k in ("errors","failures","skipped","unexpected_successes"))
        and qualification["source_tree"]==BINDING["tree"]
        and qualification["source_unchanged"] is True
        and qualification["actual_native_owner_selection"]==selection
        and qualification["selection_sha256"]==digest(files["provenance/selection.json"]),
        "original actual Native11 qualification binding")
    require(original["scope"]=="MATCHING_SOURCE_COLD_BUILD" and original["whole_function_native_calls"]==22
        and original["container_calls"]=={"aarch64-linux-android":11,"arm64-apple-macos13":11}
        and original["retained_ssa_encoding_and_containers_forbidden"] is True
        and original["target_native_calls"]==0 and len(original["observations"])==22
        and len(original["packet_sha256"])==22,"original whole-function owner observations")
    for kind,source_name in (("lowering","arm64_scalar_lowering.hepta"),("container","arm64_object_container.hepta")):
        identity=selection[kind+"_identity"]
        for role,key,hash_key in (("manifest","manifest_path","manifest_sha256"),("image","image_path","image_sha256")):
            raw,_=ordinary(Path(identity[key]));require(digest(raw)==identity[hash_key],"current retained "+kind+" "+role)
            if role=="manifest":add("provenance/"+kind+"-manifest.json",raw,"original native owner manifest")
        raw,_=ordinary(SOURCE/"examples/hia_bootstrap"/source_name)
        require(digest(raw)==identity["source_sha256"],"exact native owner HIA source")
        require(identity["compiler_sha256"]==qualification["compiler_sha256"],"same original compiler for owners")
    compiler=ROOT/"matching-cold-attempt01/hia-cold.cold/qualification.evidence/B3.image.bin"
    compiler_raw,_=ordinary(compiler)
    require(digest(compiler_raw)==qualification["compiler_sha256"],"original same-source B3 compiler retained")
    workload=mac.fixtures();frozen=mac.fixture_files()
    require(len(workload)==11 and len(frozen)==22 and sum(len(x["cases"]) for x in workload)==868,"fixed full workload")
    require({p.name for p in (RETAINED/"original-fixtures").iterdir()}==set(frozen),"complete original fixture inventory")
    for name,wanted in frozen.items():
        raw,_=ordinary(RETAINED/"original-fixtures"/name);require(raw==wanted,"unchanged independent Core/cases")
        add("fixtures/"+name,raw,"original fixed Core or independent arithmetic cases")
    expected_objects={Path(r["path"]).name:r for r in BINDING["objects"]}
    require(len(expected_objects)==22 and {p.name for p in (RETAINED/"fixture-objects").iterdir()}==set(expected_objects),
            "complete retained object inventory")
    observations=[]
    for index,fixture in enumerate(workload):
        checked=verify_program(frozen[fixture["name"]+".core.json"])
        function=checked.as_dict()["functions"][0]
        packet=scalar_lowering_packet(function,function["blocks"][0])
        for target_index,(mode,target) in enumerate((("mac","arm64-apple-macos13"),("android","aarch64-linux-android"))):
            position=index*2+target_index; row=original["observations"][position];receipt=row["receipt"]
            original_name=fixture["name"]+"-"+str(target_index)+".o"
            original_path=RETAINED/"fixture-objects"/original_name
            raw,_=ordinary(original_path);wanted=expected_objects[original_name]
            require(row["program"]==fixture["name"] and row["target"]==target
                and row["artifact_sha256"]==digest(raw)==wanted["sha256"]
                and len(raw)==wanted["bytes"]==receipt["artifact_bytes"]
                and receipt["artifact_sha256"]==digest(raw)
                and receipt["target"]==target and receipt["output"]==str(original_path)
                and receipt["core_sha256"]==digest(checked.canonical_bytes)
                and original["packet_sha256"][position]==digest(packet)
                and receipt["lowering_identity"]==selection["lowering_identity"]
                and receipt["container_identity"]==selection["container_identity"]
                and receipt["native_owners_share_compiler_sha256"] is True,
                "retained object/Core/packet/current owner identity differs")
            require(all(receipt[k]=="HIA" for k in ("ssa_name_resolution_owner","stack_slot_owner",
                "frame_layout_owner","instruction_traversal_owner","instruction_encoding_owner","object_container_owner")),
                "original native byte owners")
            require(all(receipt[k] is False for k in ("whole_backend_self_hosted","target_execution_established",
                "backend_refinement_proved","fallback_used")),"original limited claims")
            length=receipt["text_bytes"];require(type(length) is int and 0<length<=2464,"bounded exact text length")
            text=mac.macho_function(raw,fixture["name"],length) if mode=="mac" else android.elf_function(raw,fixture["name"],length)
            require(digest(text)==receipt["text_sha256"],"full supplied object text")
            object_member="objects/"+mode+"/"+fixture["name"]+".o";text_member="texts/"+mode+"/"+fixture["name"]+".bin"
            add(object_member,raw,"supplied HIA native-owner object")
            add(text_member,text,"whole supplied function text extracted independently")
            observations.append({"program":fixture["name"],"mode":mode,"target":target,
                "object_member":object_member,"text_member":text_member,"object_bytes":len(raw),
                "object_sha256":digest(raw),"text_bytes":len(text),"text_sha256":digest(text),
                "canonical_core_sha256":digest(checked.canonical_bytes),"packet_sha256":digest(packet),
                "original_receipt_index":position})
    for row in BINDING["support"]:
        raw,_=ordinary(SOURCE/row["path"])
        require(len(raw)==row["bytes"] and digest(raw)==row["sha256"]
                and sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["git_blob"],
                "exact independently reviewed observer support")
        add("support/"+row["path"],raw,"unchanged published observer or capture support")
    after=snapshot();require(before==after,"whole producer source and raw Git metadata remain stable")
    for row in BINDING["original_records"]+BINDING["objects"]+BINDING["fixtures"]:
        raw,_=ordinary(Path(row["path"]))
        require(len(raw)==row["bytes"] and digest(raw)==row["sha256"],"retained original subject changed during export")
    for kind in ("lowering","container"):
        identity=selection[kind+"_identity"]
        for path_key,hash_key in (("manifest_path","manifest_sha256"),("image_path","image_sha256")):
            raw,_=ordinary(Path(identity[path_key]))
            require(digest(raw)==identity[hash_key],"retained native owner changed during export")
    require(digest(ordinary(compiler)[0])==qualification["compiler_sha256"],"compiler changed during export")
    require(R["method_sha256"]==digest(Path(__file__).read_bytes()),"export method changed")
    require(time.monotonic()<DEADLINE,"export metadata deadline")
    R.update(status="EXPORTED_NO_TARGET_EXECUTION",producer_source_after=R["producer_source_before"],
        source_stable=True,retained_objects=22,fixed_programs=11,fixed_cases_per_target=868,
        original_record_sha256=digest(files["provenance/twenty-two-native-lowered-objects.json"]),
        current_owner_images_and_manifests_match=True,retained_subjects_stable_during_export=True,
        source_and_subjects_reemitted=False,
        exporter_python_sha256=BINDING["python_sha256"],seconds=time.monotonic()-START)
    add("provenance/export-observation.json",canonical(R),"current export observation; not device qualification")
    manifest={"schema":"hepta.audit.5e52-retained-arm-subject-bundle.v1","source_commit":BINDING["commit"],
        "source_tree":BINDING["tree"],"subjects":observations,"fixed_programs":11,"fixed_cases_per_target":868,
        "prior_raw_receipt_continuity_proved":False,"producer_tree_audited_on_exporter":True,
        "original_native_selection":selection,"observer_support":BINDING["support"],
        "files":{n:{"bytes":len(v),"sha256":digest(v),"role":roles[n]} for n,v in sorted(files.items())}}
    files["bundle-manifest.json"]=canonical(manifest)
    require(len(files)<=128 and sum(map(len,files.values()))<=5<<20,"bounded fixed bundle")
    path=OUT/"subjects-5e52-v1.zip"
    with path.open("xb") as out:
        with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
            for name,raw in sorted(files.items()):
                entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0));entry.create_system=3
                entry.external_attr=(stat.S_IFREG|0o600)<<16;entry.compress_type=zipfile.ZIP_DEFLATED
                archive.writestr(entry,raw)
    archive_raw,_=ordinary(path)
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        require(len(archive.infolist())==len(files) and set(archive.namelist())==set(files),"actual archive inventory")
        for name,raw in files.items():require(archive.read(name)==raw,"full archived member readback")
    R["archive"]={"path":str(path),"bytes":len(archive_raw),"sha256":digest(archive_raw),
                  "members":len(files),"uncompressed_bytes":sum(map(len,files.values())),"all_members_crc_and_bytes_checked":True}
    R["manifest_sha256"]=digest(files["bundle-manifest.json"])
    require(time.monotonic()<DEADLINE,"complete export readback deadline")
    R["seconds"]=time.monotonic()-START
except BaseException as error:
    R.update(status="FAILED_EXPORT",error=repr(error),traceback=traceback.format_exc(),seconds=time.monotonic()-START)
save(OUT/"export-summary.json",R)
print(json.dumps(R,sort_keys=True),flush=True)
raise SystemExit(0 if R["status"]=="EXPORTED_NO_TARGET_EXECUTION" else 1)
