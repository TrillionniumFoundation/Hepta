"""Materialize the independently pinned drivers in a new private directory."""
import argparse
from hashlib import sha256
import os
from pathlib import Path


BASE = {
    "audit_preflight.py": "bac254014a49cd5c6259249707e200a58ed5a4308763d752e0b19145ec6d3474",
    "audit_worker.py": "0b5cae134096def9ff85f3eed09d14a1f9b64433d920dec1705fa4bc01c77bb0",
    "bind_streams.py": "b7a40718f7f70d06f8f28ae477f29cad2ee5b821baf50e6f6ea92e6d38312c7b",
    "lifecycle.py": "25ee0bcbdb7581ababf0566a274dcaec7181516cbc815c8a867a303b70101177",
    "loopback.py": "b9cee2b8d08f73ac69a75dd05f9fb73046d32043c1a83c22afcae9ac645969fe",
    "prepare_pipeline.py": "6f3624adc9ce8b5e62d6b8dc0d4b9cced9600ed5afce4fa3faa3e5161ffd4cc9",
    "replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c"
}
LIVE = {
    "audit_preflight.py": "51b6b5f63c366914118aadfb5aa6666f7b5eed86a143452e72cd5029cb5d5223",
    "audit_worker.py": "0b5cae134096def9ff85f3eed09d14a1f9b64433d920dec1705fa4bc01c77bb0",
    "bind_streams.py": "b7a40718f7f70d06f8f28ae477f29cad2ee5b821baf50e6f6ea92e6d38312c7b",
    "lifecycle.py": "2bb04d5fceb8ff6efe33be23fd6b6ef4f5cfada443ca212b9efb87c622f33f86",
    "loopback.py": "32b1e9f244d40e78d227b1a02c6a2a1696bd0d62cd0baacc1b825fb9aa435d02",
    "prepare_pipeline.py": "4618cc8dfbb5fe34933924113f932340711eaa0ec2ae432c65dc6931d78f56c8",
    "replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c"
}
SUPPORT = {
    "hia_agent_native_transport.py": "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4",
    "hia_candidate_cross_host.py": "172e202b4a901c36612bd3a7047939d922d52398d514f6206bfae44262772506",
    "hia_candidate_cross_host_v5.py": "89282be8da6205adedd57012a8625c832c7d595e77a75e67789922885ebbe212",
    "hia_candidate_preflight.py": "9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e",
    "hia_worker_source_evidence.py": "5f7ec347aa61c201570c4db254edfd6127da59727940fc71710da576c30d8486",
    "hia_worker_source_observer.py": "72b99f85b23b6bb08b432f5ad7d37a4a4bc01412166b8328c5bbfd92536c587d"
}
SOURCE_PAIR = {
    "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e": "9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8",
    "e328d8229e0cfeb39a149c1518c5c253786b29f2": "94d879ef14bbb79f67b71f592781ec5fc60f72cc"
}


def check(data,pin):
    if sha256(data).hexdigest()!=pin:
        raise ValueError('reviewed source digest differs')
    return data


def stage(previous,tools,output):
    files = {}
    for name,pin in BASE.items():
        raw = check((previous/name).read_bytes(),pin)
        for a,b in SOURCE_PAIR.items():
            raw = raw.replace(a.encode(),b.encode())
        files[name] = check(raw,LIVE[name])
    for name,pin in SUPPORT.items():
        files[name] = check((tools/name).read_bytes(),pin)
    output.mkdir(mode=0o700)
    for name,data in files.items():
        with (output/name).open('xb') as stream:
            stream.write(data)


if __name__=='__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    for key in ('previous','tools','output'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    stage(args.previous,args.tools,args.output)
