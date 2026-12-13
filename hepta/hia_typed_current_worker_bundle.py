"""Explicit typed products retaining the complete current v24 Worker authority.

The original v3/v6 envelopes retain their closed legacy base. These separately
named profiles bind the current native Store constructor, capture its complete
18-role surface, and keep the same original base objects and native images.
"""
from __future__ import annotations

from .hia_loaded_source import loaded_source_identity, register_loaded_module
from .hia_typed_workspace_worker_bundle import NativeTypedWorkspaceWorkerBinding
from .hia_typed_program_worker_bundle import NativeTypedProgramWorkerBinding

WORKSPACE_SCHEMA = 'hepta.hia.typed-current-workspace-worker-bundle.v3'
PROGRAM_SCHEMA = 'hepta.hia.typed-current-program-worker-bundle.v6'
STORE_SCHEMA = 'hepta.hia.native-helpers.v24'
HOST_SOURCES = (
    'hia_typed_current_worker_bundle.py', 'hia_typed_workspace_worker_bundle.py',
    'hia_typed_program_worker_bundle.py', 'hia_worker_store_profile.py',
    'hia_native_helpers.py',
    'hia_selected_input.py', 'hia_nominal_selection.py',
    'hia_release_image_custody.py',
)
STORE_ATTRIBUTES = (
    'native_store', 'native_store_initializer', 'native_evaluate_case_executable',
    'native_evaluate_request_executable', 'native_evaluate_authority_executable',
    'native_edit_query', 'native_candidate_import', 'native_reference_executable',
    'native_owned_reference_executable', 'native_direct_call_executable',
    'native_direct_call_protocol', 'native_agent_read_page_executable',
    'native_agent_journal_executable', 'native_agent_store_unique_executable',
    'native_worker_journal_cost_executable', 'native_worker_data_executable',
    'native_worker_terminal_executable', 'native_worker_admission_executable',
)


def _forward_current_store(owner, base):
    names = {name for name in vars(base) if name.startswith('native_')}
    if names != set(STORE_ATTRIBUTES):
        raise ValueError('current typed Worker requires the complete registered native Store surface')
    values = tuple((name, getattr(base, name)) for name in STORE_ATTRIBUTES)
    owner._current_store_values = owner._current_store_values_original = values
    owner._current_store_original = base
    for name, value in values:
        setattr(owner, name, value)


def _check_current_store(owner, base):
    if (owner._current_store_original is not base
            or owner._current_store_values is not owner._current_store_values_original
            or tuple(name for name, _ in owner._current_store_values) != STORE_ATTRIBUTES
            or {name for name in vars(base) if name.startswith('native_')} != set(STORE_ATTRIBUTES)
            or {name for name in vars(owner) if name.startswith('native_')} != set(STORE_ATTRIBUTES)):
        raise ValueError('current typed Worker native Store custody shape changed')
    for name, value in owner._current_store_values:
        if getattr(owner, name) is not value or getattr(base, name) is not value:
            raise ValueError('current typed Worker lost its exact native Store role: ' + name)
    if loaded_source_identity(__name__, HOST_SOURCES) != owner._current_source_identity:
        raise ValueError('current typed Worker executing source changed')


class NativeCurrentTypedWorkspaceWorkerBinding(NativeTypedWorkspaceWorkerBinding):
    """Typed-v3 admission over the existing full v24 Store/import constructor."""

    def __init__(self, snapshot, expected_sha256):
        from .hia_worker_store_profile import WORKER_EVALUATE_AUTHORITY_SCHEMA
        if WORKER_EVALUATE_AUTHORITY_SCHEMA != STORE_SCHEMA:
            raise ValueError('current typed Worker Store profile registration changed')
        self._current_source_identity = loaded_source_identity(__name__, HOST_SOURCES)
        self._initialize(snapshot, expected_sha256,
                         profile_schema=WORKSPACE_SCHEMA, store_schema=STORE_SCHEMA)
        _forward_current_store(self, self._base_binding)
        self.check_files()

    def check_files(self):
        super().check_files()
        _check_current_store(self, self._base_binding)

    def ordinary_binding(self):
        self.check_files()
        return super().ordinary_binding()


class NativeCurrentTypedProgramWorkerBinding(NativeTypedProgramWorkerBinding):
    """Whole native v6 product over one complete current typed-v3 Worker."""

    def __init__(self, snapshot, expected_sha256):
        self._current_source_identity = loaded_source_identity(__name__, HOST_SOURCES)
        self._initialize(snapshot, expected_sha256, profile_schema=PROGRAM_SCHEMA,
                         base_schema=WORKSPACE_SCHEMA,
                         base_type=NativeCurrentTypedWorkspaceWorkerBinding)
        _forward_current_store(self, self._base)
        self.check_files()

    def check_files(self):
        super().check_files()
        _check_current_store(self, self._base)

    def ordinary_binding(self):
        self.check_files()
        return super().ordinary_binding()


register_loaded_module(__name__)
