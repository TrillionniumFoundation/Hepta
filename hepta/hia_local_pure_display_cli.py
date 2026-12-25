"""Explicit developer-only native source display companions.

No new global selector, context variable, shared helper registry, admission,
or default route. Existing local mapped owner retains its original profile.
"""
from hashlib import sha256
from .hia_source_line_span_explicit import ExplicitSourceLineSpan
from .hia_display_preflight_reason_explicit import ExplicitPreflightReason
from .hia_local_pure_parser_ssa_v2 import _ACTIONS,_PROFILES,_foreign_scope_active
from .hia_producer_scope_state import (
    LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1)

class LocalPureDisplayBinding:
    """Two original, optional third grammar resource on one explicit mapped call."""
    def __init__(self,line_manifest,line_sha256,reason_manifest,reason_sha256,profile,*,grammar_manifest=None,grammar_sha256=None,diagnostic_version=2):
        from . import hia_native_helpers as h
        if (type(profile) is not str or profile not in _PROFILES
                or h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None
                or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or LOCAL_PURE_PRETTY_JSON_V1.get() is not None):
            raise ValueError("explicit source display requires closed unselected local profile")
        if (grammar_manifest is None)!=(grammar_sha256 is None):
            raise ValueError("explicit grammar display requires manifest and digest together")
        if type(diagnostic_version) is not int or diagnostic_version not in (2,3):
            raise ValueError("explicit display requires version 2 or 3")
        self.diagnostic_version=diagnostic_version
        self.profile=profile
        if diagnostic_version==3:
            from .hia_source_line_span_v2_explicit import ExplicitSourceLineSpanV2
            self.line=ExplicitSourceLineSpanV2(line_manifest,line_sha256)
        else:
            self.line=ExplicitSourceLineSpan(line_manifest,line_sha256)
        self.reason=ExplicitPreflightReason(reason_manifest,reason_sha256)
        self.grammar=None
        if grammar_manifest is not None:
            from .hia_bare_return_reason_explicit import ExplicitBareReturnReason
            self.grammar=ExplicitBareReturnReason(grammar_manifest,grammar_sha256)
        self._raw={}
        self._closed=False
        self.check_files()

    def check_files(self):
        if self._closed:raise ValueError("source display binding is closed")
        self.line.check_files()
        self.reason.check_files()
        if self.grammar is not None:self.grammar.check_files()

    def check(self,owner):
        from .hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
        if (self._closed or type(owner) is not LocalPureMappedSourceBinding
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not owner
                or owner.display_companion is not self or owner.profile!=self.profile):
            raise ValueError("source display companion outside exact original mapped scope")
        owner.check()
        self.check_files()

    def line_span(self,owner,raw,number):
        self.check(owner)
        try:return self.line.span(owner,raw,number)
        finally:self.check(owner)

    def capture(self,owner,error,raw):
        """Keep only an actual already-bound refusal's exact source identity."""
        self.check(owner)
        try:
            if type(raw) is not bytes or len(raw)>1<<20:
                return
            if (getattr(error,"source_sha256",None)!=sha256(raw).hexdigest()
                    or getattr(error,"source_bytes",None)!=len(raw)):
                raise ValueError("source display refusal source binding mismatch")
            key=id(error)
            prior=self._raw.get(key)
            if prior is not None and (prior[0] is not error or prior[1]!=raw):
                raise ValueError("source display refusal rebound")
            if prior is None:
                # An explicit single readonly command retains only a bounded
                # set of already-bound diagnostic objects, never a registry.
                if len(self._raw)>=16:
                    raise ValueError("source display refusal capture capacity")
                self._raw[key]=(error,raw)
        finally:self.check(owner)

    def project(self,owner,error,diagnostic):
        self.check(owner)
        try:
            prior=self._raw.get(id(error))
            if prior is None:return diagnostic
            if prior[0] is not error:raise ValueError("source display refusal identity changed")
            result,reason_effect=self.reason.project(owner,error,prior[1],diagnostic)
            if self.grammar is not None:
                # Only the actual exact lexical projection in this invocation
                # can produce the reason0 effect; never guess an upstream line.
                result,_=self.grammar.project_after_lexical(owner,error,prior[1],result,reason_effect)
            return result
        finally:self.check(owner)

    def close(self):
        try:self.check_files()
        finally:
            self._raw.clear()
            self._closed=True

def _binding(argv,profile,line_manifest,line_sha256,reason_manifest,reason_sha256,*,grammar_manifest=None,grammar_sha256=None,diagnostic_version=2):
    if (type(argv) is not list or len(argv)!=2 or any(type(x) is not str for x in argv)
            or argv[0] not in _ACTIONS or not argv[1] or argv[1].startswith("-")
            or type(profile) is not str or profile not in _PROFILES):
        raise ValueError("local source display only admits one readonly action, path and fixed profile")
    return LocalPureDisplayBinding(line_manifest,line_sha256,reason_manifest,reason_sha256,profile,
        **({"grammar_manifest":grammar_manifest,"grammar_sha256":grammar_sha256}
           if grammar_manifest is not None or grammar_sha256 is not None else {}),
        **({"diagnostic_version":diagnostic_version} if diagnostic_version!=2 or type(diagnostic_version) is not int else {}))

def run_local_pure_mapped_display_cli(argv,*,cli_manifest,cli_sha256,helper_bundle,helper_sha256,
        core_manifest,core_sha256,parser_manifest,parser_sha256,identity_manifest,identity_sha256,
        diagnostic_manifest,diagnostic_sha256,line_manifest,line_sha256,reason_manifest,reason_sha256,
        profile="assembly-only",grammar_manifest=None,grammar_sha256=None,diagnostic_version=2):
    """Read-only mapped command with both explicitly bound display resources."""
    from .hia_local_pure_mapped_cli import run_local_pure_mapped_cli
    binding=_binding(argv,profile,line_manifest,line_sha256,reason_manifest,reason_sha256,
        **({"grammar_manifest":grammar_manifest,"grammar_sha256":grammar_sha256}
           if grammar_manifest is not None or grammar_sha256 is not None else {}),
        **({"diagnostic_version":diagnostic_version} if diagnostic_version!=2 or type(diagnostic_version) is not int else {}))
    try:
        return run_local_pure_mapped_cli(argv,cli_manifest=cli_manifest,cli_sha256=cli_sha256,
            helper_bundle=helper_bundle,helper_sha256=helper_sha256,core_manifest=core_manifest,core_sha256=core_sha256,
            parser_manifest=parser_manifest,parser_sha256=parser_sha256,identity_manifest=identity_manifest,
            identity_sha256=identity_sha256,diagnostic_manifest=diagnostic_manifest,diagnostic_sha256=diagnostic_sha256,
            profile=profile,_display_companion=binding)
    finally:binding.close()

def run_local_pure_pretty_display_cli(argv,*,cli_manifest,cli_sha256,helper_bundle,helper_sha256,
        core_manifest,core_sha256,parser_manifest,parser_sha256,identity_manifest,identity_sha256,
        diagnostic_manifest,diagnostic_sha256,pretty_manifest,pretty_sha256,canonical_manifest,canonical_sha256,
        line_manifest,line_sha256,reason_manifest,reason_sha256,profile="assembly-only",grammar_manifest=None,grammar_sha256=None,diagnostic_version=2):
    """Same explicit display resources under the existing pretty owner."""
    from .hia_local_pure_pretty_cli import run_local_pure_pretty_cli
    binding=_binding(argv,profile,line_manifest,line_sha256,reason_manifest,reason_sha256,
        **({"grammar_manifest":grammar_manifest,"grammar_sha256":grammar_sha256}
           if grammar_manifest is not None or grammar_sha256 is not None else {}),
        **({"diagnostic_version":diagnostic_version} if diagnostic_version!=2 or type(diagnostic_version) is not int else {}))
    try:
        return run_local_pure_pretty_cli(argv,cli_manifest=cli_manifest,cli_sha256=cli_sha256,
            helper_bundle=helper_bundle,helper_sha256=helper_sha256,core_manifest=core_manifest,core_sha256=core_sha256,
            parser_manifest=parser_manifest,parser_sha256=parser_sha256,identity_manifest=identity_manifest,
            identity_sha256=identity_sha256,diagnostic_manifest=diagnostic_manifest,diagnostic_sha256=diagnostic_sha256,
            pretty_manifest=pretty_manifest,pretty_sha256=pretty_sha256,canonical_manifest=canonical_manifest,
            canonical_sha256=canonical_sha256,profile=profile,_display_companion=binding)
    finally:binding.close()
