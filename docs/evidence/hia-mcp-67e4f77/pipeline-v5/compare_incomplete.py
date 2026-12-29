"""Independently commit the two sides of the failed original single-page gate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def read(path):
    require(path.is_file() and not path.is_symlink(), 'retained regular file')
    return json.loads(path.read_bytes())


def observe(d,controller):
    cfg = d/('runtime-config.json' if controller else 'prepared/runtime-config.json')
    p = read(cfg)['hia_worker']
    profile = digest(canonical(p))
    source = []
    records = {}

    def add(tool,args,response):
        require(tool in ('hia_describe','hia_read') and tool not in records
                and response['status']=='completed','two unique original requests')
        request = dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                       catalog_sha256=p['catalog_sha256'],profile_sha256=profile)
        records[tool] = (digest(canonical(request)),digest(canonical(response)),response['result'])
        return records[tool][0]

    if controller:
        q = d/'preflight'
        failure = read(q/'rejected.json')
        require(failure['status']=='rejected' and failure['error_type']=='ValueError'
                and failure['error']=='original live HIA manifest is incomplete or bound to another artifact'
                and not (q/'candidate.json').exists() and not (q/'preflight.json').exists(),
                'original fail-closed result')
        source.append(read(q/'source-before-owner.json')['stdout_sha256'])
        for item in read(q/'stdio-transcript-incomplete.json'):
            if item['request']['method']=='tools/call':
                params = item['request']['params']
                reply = item['response']['result']['structuredContent']
                if reply['status']=='completed':
                    add(params['name'],params['arguments'],reply)
    else:
        for job in (d/'owner/jobs').iterdir():
            terminal = read(job/'exit.json')
            raw = (job/'stdout.log').read_bytes()
            report = json.loads(raw)
            require(terminal['job_id']==job.name and terminal['exit_code']==0
                    and terminal['output_complete'] and terminal['output_durable']
                    and terminal['log_bytes']['stdout']==dict(seen=len(raw),stored=len(raw))
                    and not terminal['timed_out'] and not terminal['cancelled']
                    and not (job/'stderr.log').read_bytes(),'successful original read')
            if 'binding' in report:
                require(report['binding']['phase']=='before' and not report['source_files_changed']
                        and not report['production_deployed'],'single initial source owner')
                source.append(digest(raw))
            else:
                req = read(job/'stdin.bin')
                expected = req.pop('request_sha256')
                require(report['complete'] is True and report['profile_sha256']==profile==req['profile_sha256']
                        and report['request_sha256']==expected==digest(canonical(req))
                        and req['tool']==report['tool']
                        and add(req['tool'],req['arguments'],report['response'])==expected,
                        'terminal input and report binding')
    require(set(records)=={'hia_describe','hia_read'} and len(source)==1,'three original owners')
    manifest = records['hia_describe'][2]['manifest']
    page = records['hia_read'][2]
    raw = page['content'].encode()
    require(manifest==page['artifact'] and len(raw)==65536 and page['encoding']=='utf8'
            and page['next_cursor'] and digest(raw)!=manifest['sha256'],'nonfinal first page')
    return dict(schema='hepta.audit.incomplete-manifest-pair.v1',production=False,
                config_sha256=digest(cfg.read_bytes()),profile_sha256=profile,source_sha256=source[0],
                original_jobs=3,request_response_sha256=digest(canonical({k:v[:2] for k,v in records.items()})),
                manifest_sha256=manifest['sha256'],first_page_sha256=digest(raw),first_page_bytes=len(raw),
                next_cursor_present=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('endpoint',choices=['controller','worker'])
    parser.add_argument('root',type=Path)
    args = parser.parse_args()
    print(canonical(observe(args.root,args.endpoint=='controller')).decode())
