"""One closed six-argument Worker view of the native typed JSON framer."""
from .hia_typed_workspace_json_native import (
    FACTS_SOURCE as SOURCE, FACTS_SCHEMA as SCHEMA, NativeTypedJsonFacts,
)
from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
