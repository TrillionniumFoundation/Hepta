

def lower_native_liveness_forwarding_fold(nodes,module,*,liveness_manifest,liveness_manifest_sha256,
        forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Explicit developer author route only; original lower() is unchanged."""
    from hepta.hia_author_liveness_native import _admit as admit_liveness
    from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding, _admit as admit_forward
    from hepta.hia_author_constant_fold_native import _admit as admit_fold, fold_authoring_constants_native
    admit_liveness(liveness_manifest,liveness_manifest_sha256)
    admit_forward(forward_manifest,forward_manifest_sha256)
    admit_fold(fold_manifest,fold_manifest_sha256)
    names = {n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures = {n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total = legacy.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = legacy.Builder(node,names,signatures,total)
        b.statements(node.body)
        functions.append({"name":names[node.name],"params":[b.param(v) for v in b.params],
                          "returns":[b.returns],"effects":["read","write","trap"],
                          "entry":"b0","blocks":b.blocks})
    raw = {"schema":legacy.AUTHORING_SCHEMA,"module":module,"functions":functions}
    compact,receipts,forward_receipt=compact_authoring_cfg_native_forwarding(raw,liveness_manifest=liveness_manifest,
        liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,
        forward_manifest_sha256=forward_manifest_sha256)
    folded,fold_receipt=fold_authoring_constants_native(compact,manifest=fold_manifest,
        manifest_sha256=fold_manifest_sha256)
    return folded,tuple(receipts),forward_receipt,fold_receipt


def document_native_liveness_forwarding_fold(component,*,liveness_manifest,liveness_manifest_sha256,
        forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Fixed author component inventory only, never ordinary document()."""
    if component=="initializer":
        nodes,module=ast.parse(initializer_source()).body,"selfhost_keyword_table"
    elif component=="semantic":
        nodes,module=semantic_nodes(),"selfhost_keyword_core"
    elif component=="packer":
        nodes,module=ast.parse(packer_source()).body,"selfhost_keyword_bundle_packer"
    else:
        raise ValueError("unknown keyword component")
    return lower_native_liveness_forwarding_fold(nodes,module,liveness_manifest=liveness_manifest,
        liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,
        forward_manifest_sha256=forward_manifest_sha256,fold_manifest=fold_manifest,
        fold_manifest_sha256=fold_manifest_sha256)


def generate_native_liveness_forwarding_fold(*,root,liveness_manifest,liveness_manifest_sha256,
        forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Explicit read-only exact-source developer check with actual native receipts."""
    result={};sources={};receipts={}
    for component,path in SOURCE_PATHS.items():
        doc,live,forwarding,fold=document_native_liveness_forwarding_fold(component,liveness_manifest=liveness_manifest,
            liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,
        forward_manifest_sha256=forward_manifest_sha256,fold_manifest=fold_manifest,
            fold_manifest_sha256=fold_manifest_sha256)
        inventory=counts(doc)
        if (inventory["functions"]>MAX_FUNCTIONS or inventory["blocks"]>MAX_BLOCKS
                or inventory["instructions"]>MAX_INSTRUCTIONS
                or inventory["maximum_SSA_names_per_function"]>2048
                or any(r["blocks"]>256 for r in inventory["per_function"])):
            raise ValueError(f"{component} exceeds unchanged limits: {inventory}")
        raw=render_assembly(doc).encode();target=Path(root)/path
        if target.read_bytes()!=raw:
            raise ValueError("generated component differs: "+path)
        result[component]={"path":path,"source_sha256":sha256(raw).hexdigest(),
                           "source_bytes":len(raw),**inventory}
        sources[component]=raw;receipts[component]={"liveness":live,"forwarding":forwarding,"fold":fold}
    result["table"]={"start":TABLE_START,"end":TABLE_END,"bytes":TABLE_BYTES,
                     "keyword_count":RECORD_COUNT,"length_policy":KEYWORD_LIMIT,
                     "table_sha256":sha256(table_bytes()).hexdigest()}
    return result,sources,receipts
