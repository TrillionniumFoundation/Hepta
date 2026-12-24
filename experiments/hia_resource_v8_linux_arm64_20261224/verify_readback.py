"""Independently compare every retained original resource call and reconstruct bytes."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,struct
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED={"source":"c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143","descriptor":"985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8","object":"92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4","dso":"63f23a92c81e4aaa98008b67d6c56f63adc97cd25d7b9eb0d4bfe3ec2a7adef7","observer":"09880bd844e4415511899e9ef95d17538d98c7535923635877a8f6ab99a916b6","actual":"c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21"}
OBSERVER_PROFILES=("historical","dot-gcc14-named-objects")
NAMED_OBSERVER_SHA="0b3d18cf5a61f2791348cd90ffbeb8ef6872d91526a795762f6cbc7c63c3bc37"
OBSERVER_SOURCES={"observer.c":"b6aa6d58c1bec05ab41f6a602c4491c4d2af065df1f59269e67e0adb16cdb6cb",
    "../hia_linux_arm64_ndu_emulated_20261224/observer.S":"46b37d2673dc22ba8fececb708d0fe45b2903bf452fd8843f44e175efc1e2d8b"}

def expected_hashes(profile):
    assert profile in OBSERVER_PROFILES
    result=dict(EXPECTED)
    if profile=="dot-gcc14-named-objects":
        here=Path(__file__).resolve().parent
        assert all(sha((here/p).read_bytes())==want for p,want in OBSERVER_SOURCES.items())
        result["observer"]=NAMED_OBSERVER_SHA
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in (*EXPECTED,"stdout","stderr"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--observer-profile",choices=OBSERVER_PROFILES,default="historical")
    n=a.parse_args();expected=expected_hashes(n.observer_profile);data={k:getattr(n,k).read_bytes() for k in expected}
    assert {k:sha(v) for k,v in data.items()}==expected
    raw,desc=data["actual"],data["descriptor"];assert raw[:8]==b"HRSCV801" and raw[8:16]==struct.pack("<Q",1077) and len(raw)==34480 and len(desc)==8559
    rows=list(struct.iter_unpack("<4Q",raw[16:]));assert rows[:2]==[(0,0,8559,1),(1,0,1070,1)]
    actual=bytearray()
    for i,(kind,index,value,ok) in enumerate(rows[2:1072]):
        assert (kind,index,ok)==(2,i,1);word=value.to_bytes(8,"little")
        assert word==desc[i*8:i*8+8].ljust(8,b"\0");actual.extend(word)
    assert rows[1072:]==[(2,i,0,1) for i in (1070,1071,1<<32,1<<63,(1<<64)-1)]
    assert bytes(actual[:8559])==desc and actual[8559:]==b"\0"
    stdout=n.stdout.read_bytes();stderr=n.stderr.read_bytes();assert not stderr and sha(stdout)=="9d0e6ba193ee922e8912456f9131ff8813f544fe2fe96fe9cfc0f0179e965951"
    assert stdout==b"actual original 1077 scalar calls; all 1070 words, 5 invalid u64 indexes, 2 metadata; actual ABI and full DSO/glibc loaded text before/after; x18 unchanged 1077\n"
    report={"original_remote_head":"a16ecafb4025e565d4a2876aa7f4099faab98339","original_source_git_blob":"cf7c867f83dff51a34e7ee8e95528773d7655d6b","original_descriptor_git_blob":"5eb33a73676ccbe67911582d277ebe5a25bc1f98","original_core_sha256":"18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02","exact_input_and_result_hashes":expected,
      "actual_raw_bytes":len(raw),"all_original_rows":len(rows),"all_original_word_rows":1070,"all_invalid_rows":5,"metadata_rows":2,"descriptor_bytes":len(desc),
      "reconstructed_descriptor_sha256":sha(bytes(actual[:8559])),"exact_zero_padding_byte_verified":True,"all_original_rows_exact":True,"actual_stdout_sha256":sha(stdout),"actual_stderr_sha256":sha(stderr),"terminal_lines":1,
      "readback_reexecuted_target":False,"physical_arm64_execution":False,"production":False}
    if n.observer_profile!="historical":
        report.update({"explicit_observer_profile":n.observer_profile,"observer_source_sha256":OBSERVER_SOURCES,
                       "historical_observer_receipt_inherited":False})
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
