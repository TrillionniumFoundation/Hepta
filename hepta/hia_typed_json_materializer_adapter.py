"""One closed six-argument Worker view of the native typed materializer."""
from .hia_typed_workspace_json_native import (
    MATERIAL_SOURCE as SOURCE, MATERIAL_SCHEMA as SCHEMA, NativeTypedJsonMaterializer,
)
from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
