"""Detached metadata for the explicitly built native assembly frontend.

This module performs no discovery, selection, source loading or qualification.
Its availability in a Python package does not install a native executable.
"""


def native_assembly_frontend_profile():
    return {
        'profile': 'hepta.hia.assembly-v2-native.v1',
        'source_formats': ['hia-asm.v1', 'hia-asm.v2'],
        'core_schemas': ['hepta.hia.program.v8', 'hepta.hia.program.v9'],
        'parser_owner': 'hia-native-separate-image',
        'host': 'linux-x86_64',
        'build_api': 'tools.build_hia_agent_stdio.build',
        'commands': ['assemble', 'check-assembly'],
        'source': 'examples/hia_bootstrap/assembly_v2_frontend.hepta',
        'frame_magic': 'HIAAGNT2',
        'image_count': 4,
        'source_bytes_max': 1048576,
        'expanded_bytes_max': 1048576,
        'v2_lines_max': 16384,
        'v2_line_bytes_max': 16384,
        'v2_whitespace': 'ASCII space/tab and LF/CRLF',
        'v2_text': 'valid UTF-8; no BOM or unsupported controls',
        'v1_path': 'unchanged bytes to existing native compiler',
        'lowering': 'explicit v2 conveniences to v1; no inferred semantics',
        'semantic_admission': 'mandatory bounded primitive v8/v9 native compiler',
        'selection': 'explicit source build with completed matching cold receipt',
        'source_tree_build_required': True,
        'runtime_python_required': False,
        'default_mcp_selected': False,
        'installed_worker_handler': False,
        'whole_native_delivery_qualified': False,
    }
