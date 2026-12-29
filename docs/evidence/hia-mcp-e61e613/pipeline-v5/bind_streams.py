"""Derive the same redacted full request-response commitment independently at both endpoints."""
import argparse
import json
import os
from pathlib import Path
import sys


sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay_private import digest, encode, require
from lifecycle import sha, save


def read(path):
    return json.loads(path.read_bytes())


def summarize(d,controller):
    sources,records = {},{}
    config = d/('runtime-config.json' if controller else 'prepared/runtime-config.json')
    profile = read(config)['hia_worker']
    signature = digest(encode(profile))

    def add(tool,args,response):
        require(response['status']=='completed','only complete operations')
        request = dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                       profile_sha256=signature,catalog_sha256=profile['catalog_sha256'])
        key = digest(encode(request))
        require(key not in records,'duplicate original request')
        records[key] = digest(encode(response))
        return key

    if controller:
        q = d/'preflight'
        for phase in ('before','after'):
            file = q/('source-'+phase+'-owner.json')
            require(sha(file)==read(q/'preflight.json')['evidence']['source_observations'][file.name],
                    'source observation hash')
            sources[phase] = read(file)['stdout_sha256']
        tape = q/'stdio-transcript.json'
        require(sha(tape)==read(q/'preflight.json')['evidence']['captures'][tape.name],'discovery tape hash')
        for item in read(tape):
            if item['request']['method']=='tools/call':
                response = item['response']['result']['structuredContent']
                if response['status']=='completed':
                    params = item['request']['params']
                    add(params['name'],params['arguments'],response)
        require(len(records)==66,'discovery')
        for path in sorted((d/'compile').glob('*-intent.json')):
            request = read(path)
            response = read(path.with_name(path.name.replace('-intent','-response')))
            add(request['tool'],request['arguments'],response)
    else:
        for folder in (d/'owner/jobs').iterdir():
            stdout = folder/'stdout.log'
            result = read(stdout)
            if 'binding' in result:
                phase = result['binding']['phase']
                require(phase not in sources,'duplicate source')
                sources[phase] = sha(stdout)
            else:
                request = read(folder/'stdin.bin')
                require(add(request['tool'],request['arguments'],result['response'])==
                        request['request_sha256']==result['request_sha256'],'request digest')
    require(len(records)==75 and set(sources)=={'before','after'},'original pair inventory')
    return dict(schema='hepta.audit.pipeline-original-streams.v1',config_sha256=sha(config),
                profile_sha256=signature,original_pairs=len(records),
                request_response_sha256=digest(encode(records)),source_sha256=sources)


if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('endpoint',choices=('controller','worker'))
    parser.add_argument('root',type=Path)
    args=parser.parse_args()
    output=args.root/(args.endpoint+'-streams.json')
    save(output,summarize(args.root,args.endpoint=='controller'))
    print(sha(output))
