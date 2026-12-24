# Original CLI package static import closure audit

Exact main vs #1844 complete Git package source inventory, parsed 309/309
main and 359/359 candidate Python modules without executing source code.
Static conservative closure from hepta, hepta.cli and hepta.__main__:
201 main vs 241 current reachable modules, 40 new reachable modules,
zero previously reachable modules absent. All ordinary import sites,
including conditional/lazy and package ancestors, are counted; literal
absolute import_module/__import__ inferred and nonliteral sites recorded.

Static reachability is NOT runtime execution, native semantic ownership,
dynamic import closure or retirement approval. This is a prioritization
map for actual ordinary package semantic migration, not a claim that all
359 are runtime owners. Reproduce with audit.py and exact repository
commit identities; independent generic-script replay output byte-identical.
