"""Explicit composition of one local readonly native graph and source-display scope.

This is not a new default, native admission, shared registry or source parser.
The existing display projection retains its lexical/grammar and capacity limits.
"""
from .hia_local_pure_graph_cli import run_local_pure_graph_cli,_validate_graph_invocation
from .hia_local_pure_display_cli import _binding


def run_local_pure_graph_display_cli(argv, *, cli_manifest,cli_sha256,helper_bundle,helper_sha256,
                                    core_manifest,core_sha256,parser_manifest,parser_sha256,
                                    identity_manifest,identity_sha256,diagnostic_manifest,diagnostic_sha256,
                                    pretty_manifest,pretty_sha256,canonical_manifest,canonical_sha256,
                                    graph_manifest,graph_sha256,line_manifest,line_sha256,
                                    reason_manifest,reason_sha256,profile="assembly-only",grammar_manifest=None,grammar_sha256=None,diagnostic_version=2):
    """The exact same mapped invocation owns graph and display; no host fallback."""
    # Refuse malformed action, ambient selection or wrong helper roster before
    # either additional native image is mapped. Each original owner repeats its
    # own immutable binding checks, without a second source parse.
    _validate_graph_invocation(argv,profile,helper_bundle,helper_sha256)
    display=_binding(argv,profile,line_manifest,line_sha256,reason_manifest,reason_sha256,
        **({"grammar_manifest":grammar_manifest,"grammar_sha256":grammar_sha256}
           if grammar_manifest is not None or grammar_sha256 is not None else {}),
        **({"diagnostic_version":diagnostic_version} if diagnostic_version!=2 or type(diagnostic_version) is not int else {}))
    try:
        return run_local_pure_graph_cli(list(argv),cli_manifest=cli_manifest,cli_sha256=cli_sha256,
                    helper_bundle=helper_bundle,helper_sha256=helper_sha256,
                    core_manifest=core_manifest,core_sha256=core_sha256,
                    parser_manifest=parser_manifest,parser_sha256=parser_sha256,
                    identity_manifest=identity_manifest,identity_sha256=identity_sha256,
                    diagnostic_manifest=diagnostic_manifest,diagnostic_sha256=diagnostic_sha256,
                    pretty_manifest=pretty_manifest,pretty_sha256=pretty_sha256,
                    canonical_manifest=canonical_manifest,canonical_sha256=canonical_sha256,
                    graph_manifest=graph_manifest,graph_sha256=graph_sha256,
                    profile=profile,_display_companion=display)
    finally:display.close()
