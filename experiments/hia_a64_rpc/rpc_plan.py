"""Use the linked HIA router to couple the live JSON-RPC state machine to local durable owners."""
from struct import unpack_from
import join
import cases
import rpc_stream as stream
import persist_plan as old
from persist_plan import r,need,pin,canonical


class Replay(old.Replay):
    def __init__(self,root,seed):
        plan = join.mobile_link.specialized(old.Replay.__init__,router=join,layout=join.layout(),
                                            fixtures=cases.Packets(root))
        plan(self,root,seed)
        # Keep independent snapshots of the archive and the hot namespace.
        lines,ordinal = [],0
        for line in self.rows:
            lines.append(line)
            if line == "fi" and len(lines) >= 2 and lines[-2] == "  printf %s "+old.BLANK:
                ordinal += 1
                if ordinal in (4,8):
                    for i in range(1,5):
                        path = old.filename(i).replace("request-archive-v11","request-audit")
                        lines.extend([f'if [ -f {path} ] && [ ! -L {path} ]; then',
                                      f"  sha256sum {path} | head -c 64","else",
                                      "  printf %s "+old.BLANK,"fi"])
        need(ordinal == 8,"two namespace checkpoints")
        self.files["driver"] = ("\n".join(lines)+"\n").encode()
        self.report.update(upload_bytes=sum(map(len,self.files.values())),
                           uploaded=pin(canonical({k:pin(v) for k,v in self.files.items()})),
                           driver_sha256=pin(self.files["driver"]),catalog_sha256=cases.CATALOG)

    def check(self,data,diagnostics=False):
        cut = sum(n for _,_,n in self.runs)
        result = dict(build=old.Build.check(self,data[:cut]),sessions=[],snapshots=[])
        code = self.programs["./service"][1]
        for (name,src,spec,status),case in zip(self.events,cases.records(),strict=True):
            rc,ns,unchanged = unpack_from("<3Q",data,cut+len(code))
            n = 2*len(code)+24+rc
            blob = data[cut:cut+n]
            cut += n
            if diagnostics and not (4096<=rc<=1048576):
                print("unexpected return",name,rc,flush=True)
            need(4096 <= rc <= 1048576 and len(blob)==n and blob.startswith(code) and blob.endswith(code)
                 and 0 < ns <= 20000000000 and unchanged == 0,"loaded HIA image "+name)
            out = blob[len(code)+24:-len(code)]
            size = stream.check(out,case,diagnostics)
            result["sessions"].append(dict(name=name,status=status,input_sha256=pin(src),elapsed_ns=ns,
                        header=stream.header(out[:size]),bytes=rc,result_sha256=pin(out),payload_sha256=pin(out[size:]),
                        stream_sha256=pin(blob),loaded_sha256=pin(code)))
            if name in ("publish4","after"):
                hashes = [data[cut+64*j:cut+64*(j+1)].decode() for j in range(8)]
                need(hashes == stream.snapshots(name == "after"),"all hot and durable records agree")
                result["snapshots"].append(hashes)
                cut += 512
        need(cut == len(data),"all returned bytes")
        return result
