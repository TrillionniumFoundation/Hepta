"""One closed six-argument Worker view of native entry export projection."""
from .hia_typed_workspace_json_native import (
    PROJECT_SOURCE as SOURCE, PROJECT_SCHEMA as SCHEMA, NativeTypedJsonProjector,
)
from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
