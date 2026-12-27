"""Compare the independent replay to production internals on admitted pages only."""
from collections import Counter
from model import Cap,wire,digest,require,interface


def capabilities(caps):
    return {k:Cap(v.typ,v.root,v.parent,v.external,v.origin) for k,v in caps.items()}


class CheckedPage:
    def __init__(self,raw):
        from hepta import hia_program as core
        verified=core.verify_program(raw)
        require(verified.canonical_bytes==raw and verified.structured_bytes is None,"canonical admission")
        doc=verified.as_dict()
        require(wire(doc)==raw,"readback")
        self.schema=doc["schema"]
        self.funcs={f["name"]:f for f in doc["functions"]}
        self.interfaces=core._function_interfaces(self.funcs)
        for n,contract in self.interfaces.items():
            actual=(contract.params,contract.param_names,contract.returns,contract.return_loans,contract.effects)
            require(actual==interface(self.funcs[n]),"parameter binding")
        self.core=core
        self.blocks={n:{b["id"]:b for b in f["blocks"]} for n,f in self.funcs.items()}
        self.ident=verified.sha256
        require(self.ident==digest(raw),"admitted bytes")
        self.counts=Counter()

    def start(self,f,b,caps,env):
        ref=self.funcs[f["name"]]
        block=self.blocks[f["name"]][b["id"]]
        if b["id"]==f["entry"]:
            require(wire(ref)==wire(f),"actual checked body")
            initial=self.core._initial_function_capabilities(self.schema,ref)
            require(capabilities(initial)==caps,"function initialization")
            self.counts["functions"]+=1
        else:
            # The induction step was compared on every predecessor.
            initial={key:self.core._Capability(*cap) for key,cap in caps.items()}
        self.ref=self.core._BlockCheck(ref,block,initial,self.interfaces,schema=self.schema)
        require(self.ref.env==env and capabilities(self.ref.caps)==caps,"block entry")
        self.counts["blocks"]+=1

    def instruction(self,ins,env,caps,required):
        self.ref.instruction(ins)
        require(self.ref.env==env and capabilities(self.ref.caps)==caps and self.ref.required==required,
                "instruction result, capabilities or effects")
        self.counts["instructions"]+=1
        self.counts["calls"]+=int(ins["op"]=="call")

    def finish(self,b,edges,caps,required):
        self.ref.finish()
        require(self.core._edges(b["term"])==edges and capabilities(self.ref.caps)==caps and
                self.ref.required==required,"terminator")
        self.counts["returns"]+=int(not edges)

    def edge(self,edge,target,caps):
        expected=self.ref.transfer(edge,self.blocks[self.ref.fn["name"]][target["id"]])
        require(capabilities(expected)==caps,"capability transfer")
        self.counts["edges"]+=1
        self.counts["transferred_capabilities"]+=len(caps)
