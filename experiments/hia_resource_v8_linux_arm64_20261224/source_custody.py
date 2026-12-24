"""Immutable explicit hosted-only resource admission and exact observer profile."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from hashlib import sha256
from pathlib import Path
import os
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_native_helpers import native_helpers_scope_active
from hepta.hia_producer_scope_state import (
    COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE)

SOURCE="c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143"
CORE="18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02"
sha=lambda b:sha256(b).hexdigest()

def require(value,message):
    if not value:raise ValueError(message)

def hosted_owner_guard():
    # Presence, including an empty manifest variable, can select a native
    # assembly path. This experimental hosted caller accepts no such owner.
    require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
            "explicit hosted resource only: native manifest selection")
    require(not native_helpers_scope_active(),"explicit hosted resource only: native helper scope")
    require(all(x.get() is None for x in (COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,
            MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE)),
            "explicit hosted resource only: private producer state")

def admit_resource_source(raw):
    hosted_owner_guard()
    require(type(raw) is bytes and sha(raw)==SOURCE,"exact immutable resource source")
    checked=assemble_program(raw)
    require(checked.sha256==CORE,"original exact resource Core")
    hosted_owner_guard()
    return checked
