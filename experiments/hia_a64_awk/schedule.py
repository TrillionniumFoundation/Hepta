"""Use the retained resident schedule with the boot image observed on Android."""
from struct import pack
import flow
from plan import Schedule, r, pin, need, Case


class OnDevice(Schedule):
    def prepare(self, actual):
        # Static preflight supplied no native file. Compare the exact
        # Android-generated executable before staging later workloads.
        source, _, large, _ = self.sources
        reference, meta = r.reference(source)
        need(actual == reference[0] and dict(meta, key="cold") == self.images["cold"], "actual Android boot")
        self.bodies["cold"] = reference[2]
        corpus, digest = r.resume.roster(self.root)
        need(digest == self.prior["roles_sha256"], "role inputs")
        tools = r.workload.tools(self.root)
        math = r.boundary.programs()
        partition = (r.n.cycle.link.prior.PART/"partition.hepta").read_bytes()
        support = [(self.root/r.n.cycle.link.prior.SRC/(k+".hepta")).read_bytes() for k in r.scalar.WORDS]
        subjects = {pin(v):v for v in (source, r.cold.assembly(edited=True), r.cold.assembly(sparse=True),
                    partition, *tools.values(), *math.values(), *support, *corpus.values())}
        phases = {i:p for p in self.prior["phases"] for i in range(p["begin"], p["end"])}

        def produce(ix):
            phase = phases[ix]
            for held in self.runs[ix]["rows"][3::4]:
                key = held["name"]
                raw = subjects[phase["sources"][key]]
                products, meta = r.reference(raw, phase["edited"], phase["sparse"])
                need(dict(meta, key=key) == self.images[key], "reconstructed image "+key)
                self.bodies[key] = products[2]
                case = Case(key, r.frame(raw), products[0], fill=phase["fill"])
                self.add(ix, pack("<I", 1)+case.wire(), child=key, cases=[case])

        for i in range(10):
            produce(i)
        self.agent()
        order = iter([23, 24, *range(26, 34), *range(46, 129)])

        def probes(key, cases):
            self.cases(next(order), key, cases)

        for key in ("json", "dispatch"):
            name = "app-"+key
            need(r.resume.probes(probes, name, tools[key]) == self.prior["probes"][name], "frontend")
        self.cases(25, "partition", r.challenges.planner(self.root, r.n.cycle.link.prior.PART))
        r.boundary.exercise(probes, {k:k for k in math}, math)
        sample = (self.root/r.n.cycle.link.prior.SRC/"bytesum.hepta").read_bytes()
        self.cases(34, "restored", r.refusal_cases(sample))
        for ix in range(35, 46):
            produce(ix)
        for key, src in corpus.items():
            need(r.resume.probes(probes, key, src) == self.prior["probes"][key], "role "+key)
        for ix in range(129, 132):
            produce(ix)
        for j, key in enumerate(sorted(large["records"])):
            cases, _, observations = r.arena.cases(r.wide.admit(corpus[key]))
            need(observations == large["records"][key], "workspace return "+key)
            self.cases(132+j, "large-"+key, cases)
        produce(139)
        self.scalar()
        need(set(ix for ix, _, _ in self.controls) == set(range(144)) and len(self.bodies) == 94 and
             sum(len(s["calls"]) for s in self.steps) == 689 and next(order, None) is None, "all subjects")
        flow.inspect(self.steps)
