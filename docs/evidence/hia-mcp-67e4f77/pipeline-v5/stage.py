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
    "audit_preflight.py": "09041558b02e9837086ab7c3c36da98a5e13e799ab4bf75390bafef5491a256c",
    "audit_worker.py": "0b5cae134096def9ff85f3eed09d14a1f9b64433d920dec1705fa4bc01c77bb0",
    "bind_streams.py": "b7a40718f7f70d06f8f28ae477f29cad2ee5b821baf50e6f6ea92e6d38312c7b",
    "lifecycle.py": "d6b350408546a48b634af566bf8c3ec7e1a8c3d0842118e1ddccc0a7292c7987",
    "loopback.py": "bfd2afbd901738e9692c34699c6dc04ab6d43f85c9cb48d332bd7a1b38411b1d",
    "prepare_pipeline.py": "54f0ff50a23192eae568d7fcb39028439574b06350771871da913d613c30314f",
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
    "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e": "67e4f7714b5761a7d63ad91ecd181858b5827835",
    "e328d8229e0cfeb39a149c1518c5c253786b29f2": "724b9105f7df9de892b6039b742fe1f320fc2dca"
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
