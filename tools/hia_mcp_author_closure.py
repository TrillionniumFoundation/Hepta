"""Current Core author closure for the complete HIA MCP service source family.

The canonical 64 roles and their 62 unique sources retain the reviewed f66983
role domain. All authors execute from the current admitted Hepta source bundle.
The HTTP session is an explicit supplemental source, outside those counts.
This module only authors complete HIA source: it grants no native, cold, public
route, or default selection qualification. Runtime sealed adapters are external.
"""
from __future__ import annotations

SERVICE_ROLES = ('bootstrap', 'setup', 'stream', 'dispatch', 'transport',
    'response', 'scheduler', 'files', 'state', 'audit_transport', 'session',
    'reply', 'canonical', 'config', 'admission', 'catalog', 'input_schema',
    'controller_json', 'output_schema', 'sdk_request', 'json', 'sha', 'bridge', 'audit')
BRIDGE_ROLES = ('bootstrap', 'provider', 'registry', 'process', 'transport',
    'result', 'fence', 'files', 'audit', 'status', 'pages', 'replay', 'compat',
    'transactions', 'json', 'sha', 'terminal', 'canonical')
AUDIT_ROLES = ('session', 'files', 'records', 'archive', 'layout', 'retention',
    'root', 'scan', 'write', 'recovery', 'leases', 'open', 'response', 'metadata',
    'intent', 'history', 'archive_query', 'batch', 'index', 'index_tree', 'json')

def require(value, message):
    if not value:
        raise ValueError(message)


def current_component_sources():
    """Replay all 64 canonical roles from the current captured Hepta author package."""
    import importlib
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_mcp_service as service
    from tools import generate_hia_mcp_job_bridge as bridge
    from tools import generate_hia_mcp_request_audit as audit

    from tools.hia_mcp_service_tool_ordinals import public_tool_names
    public_tool_names()
    require(tuple(service.ROLES) == SERVICE_ROLES
            and tuple(bridge.ROLES) == BRIDGE_ROLES
            and tuple(audit.ROLES) == AUDIT_ROLES,
            'complete current role order differs')
    result = {}
    def add(path, rendered):
        raw = rendered.encode() if isinstance(rendered, str) else rendered
        require(path not in result or result[path] == raw,
                'shared current component authors disagree: ' + path)
        result[path] = raw

    for label, module, roles in (
            ('service', service, (*service.COMPONENTS, 'json', 'packer')),
            ('job_bridge', bridge, (*bridge.COMPONENTS, 'json', 'packer')),
            ('request_audit', audit, (*audit.ROLES, 'packer'))):
        for role in roles:
            name = 'mcp_' + label + '_' + role
            if role == 'packer':
                source = module.packer_source()
            elif role == 'json':
                source = (bridge.json_source() if label == 'job_bridge'
                          else module.generic_json(wire_spans=True))
            else:
                source = importlib.import_module('tools.generate_hia_' + name).source()
            add('examples/hia_bootstrap/' + name + '.hepta',
                render_assembly(module.document(source, name)))

    for name, author in (
            ('mcp_service_session', 'mcp_service_session'),
            ('mcp_service_reply', 'mcp_service_reply'),
            ('mcp_canonical', 'mcp_canonical'),
            ('mcp_service_config', 'mcp_service_config'),
            ('mcp_service_admission', 'mcp_service_admission'),
            ('mcp_catalog_wire', 'mcp_catalog'),
            ('mcp_sdk_request', 'mcp_sdk_request'),
            ('job_terminal_receipt', 'job_terminal_receipt')):
        module = importlib.import_module('tools.generate_hia_' + author)
        add('examples/hia_bootstrap/' + name + '.hepta', module.render())

    from tools import generate_hia_mcp_input_diagnostic as diagnostic
    from tools import generate_hia_worker_config_json as controller
    from tools import generate_hia_agent_schema as schema
    from tools import generate_hia_sha256_stream as sha
    add('examples/hia_bootstrap/mcp_input_diagnostic.hepta',
        render_assembly(diagnostic.document(diagnostic.source_program(), 'mcp_input_diagnostic')))
    add('examples/hia_bootstrap/worker_config_json.hepta',
        render_assembly(controller.document(controller.source_program(), 'worker_config_json')))
    add('examples/hia_bootstrap/agent_response_schema.hepta',
        render_assembly(schema.document(profile='response')))
    add('examples/hia_bootstrap/sha256_stream.hepta', render_assembly(sha.document()))

    roles = {}
    for label, module, names in (
            ('service', service, (*SERVICE_ROLES[:-2], 'packer')),
            ('bridge', bridge, (*BRIDGE_ROLES, 'packer')),
            ('audit', audit, (*AUDIT_ROLES, 'packer'))):
        prefix = {'service': 'mcp_service_', 'bridge': 'mcp_job_bridge_',
                  'audit': 'mcp_request_audit_'}[label]
        companions = getattr(module, 'COMPANIONS', {})
        for role in names:
            path = companions.get(role, 'examples/hia_bootstrap/' + prefix + role + '.hepta')
            require(path in result, 'current component author is missing: ' + label + ':' + role)
            roles[label + ':' + role] = path
    require(len(roles) == 64 and set(result) == set(roles.values()),
            'complete current component author domain differs')
    return result, roles

def current_supplemental_sources():
    from tools import generate_hia_mcp_service_session as session
    # Preserve the complete module and original function order. Only the
    # explicit HTTP line/BOM policy differs from the canonical stdio role.
    return {'examples/hia_bootstrap/mcp_service_http_session.hepta':
            session.render(allow_line_bom=False).encode()}
