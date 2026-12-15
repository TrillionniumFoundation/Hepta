"""Exact source-only slot observation candidate; never imports product modules."""
from pathlib import Path
import ast
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parent
BEFORE = ROOT / 'before'
AFTER = ROOT / 'after'


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('source anchor changed', old[:160], text.count(old), count))
    return text.replace(old, new)


def read(repo, path):
    return (BEFORE / repo / path).read_text()


def write(repo, path, text):
    out = AFTER / repo / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)


SLOT_TOOL = '''tool('hia_slot_status',
     'Observe an Agent artifact slot through the selected native slot ledger. '
     'Supply a new observation_id for a new observation; retry the identical ID and '
     'arguments to retrieve that original observation, including after a lost reply. '
     'An unknown original operation is retained and never replaced automatically. '
     'The result is a snapshot, never adoption authority: adopt/rollback still require '
     'their original generation/epoch compare-and-swap and evidence. This is not '
     'the controller installed-Worker release selector. No reference fallback is used.',
     obj({'catalog_sha256': SHA, 'observation_id': IDENT, 'target_slot': IDENT}),
     obj({'observation_id': IDENT, 'target_slot': IDENT, 'current': CURRENT,
          'active_artifact': nullable(ARTIFACT), 'context': nullable(IDENT),
          'in_flight_leases': {'type': 'integer', 'minimum': 0, 'maximum': 18446744073709551615},
          'snapshot_is_adoption_authority': {'const': False},
          'snapshot_replayed': {'type': 'boolean'},
          'observation_delivery': enum('worker_observation', 'new_observation', 'original_observation'),
          'observation_operation': nullable(OPERATION)},
         oneOf=[
             {'properties': {'observation_delivery': {'const': 'worker_observation'},
                             'observation_operation': {'type': 'null'}}},
             {'properties': {'observation_delivery': {'const': 'new_observation'},
                             'snapshot_replayed': {'const': False},
                             'observation_operation': OPERATION}},
             {'properties': {'observation_delivery': {'const': 'original_observation'},
                             'observation_operation': OPERATION}},
         ]), readonly=True)

'''


def hepta_sources():
    for basename in ('generate_hia_agent_native_contract_c703.py',
                     'generate_hia_agent_native_contract_extended.py'):
        path = 'tools/' + basename
        source = read('hepta', path)
        source = replace(source, '\ncatalog = {\n', '\n' + SLOT_TOOL + 'catalog = {\n')
        source = replace(source, "samples = {\n", "samples = {\n    'hia_slot_status': {'catalog_sha256': 'd' * 64, 'observation_id': 'fixture:observation',\n                        'target_slot': 'fixture:slot'},\n")
        write('hepta', path, source)

    path = 'hepta/hia_agent_service.py'
    source = read('hepta', path)
    source = replace(source,
        '            candidate_key = arguments.get("request_key") if type(arguments) is dict else None\n',
        '            key_field = "observation_id" if tool == "hia_slot_status" else "request_key"\n'
        '            candidate_key = arguments.get(key_field) if type(arguments) is dict else None\n')
    source = replace(source,
        '                            return cached\n',
        '                            if tool == "hia_slot_status":\n'
        '                                return self._replay_slot_status(cached, arguments)\n'
        '                            return cached\n')
    source = replace(source, '    def inspect_slot(self, target_slot):\n', '''    def _hia_slot_status(self, args):
        # This new public route has no Python/reference slot fallback. The
        # existing native snapshot uses ledger opcode 2; adoption remains opcode 3.
        if self._slot_ledger is None:
            reject("E_HIA_NATIVE_SLOT_LEDGER_REQUIRED", "slot observation requires the selected native slot ledger",
                   retry_action="choose_supported_profile")
        with self.store.transaction():
            snapshot = self.inspect_slot(args["target_slot"])
        return {**snapshot, "observation_id": args["observation_id"],
                "snapshot_replayed": False, "observation_delivery": "worker_observation",
                "observation_operation": None}

    def _replay_slot_status(self, cached, arguments):
        # The persisted original response remains unchanged. Only this decoded
        # delivery copy records that no fresh snapshot was taken for this retry.
        if cached.get("status") == "completed":
            result = cached["result"]
            if (result.get("observation_id") != arguments.get("observation_id")
                    or result.get("target_slot") != arguments.get("target_slot")
                    or result.get("snapshot_is_adoption_authority") is not False
                    or result.get("snapshot_replayed") is not False
                    or result.get("observation_delivery") != "worker_observation"
                    or result.get("observation_operation") is not None):
                reject("E_HIA_RECEIPT_BINDING", "retained slot observation differs from its original request")
            result["snapshot_replayed"] = True
            self._validate_tool_response("hia_slot_status", cached)
        return cached

    def inspect_slot(self, target_slot):
''')
    write('hepta', path, source)

    path = 'hepta/hia_agent_journal_native.py'
    source = read('hepta', path)
    source = replace(source, "'hia_adopt', 'hia_rollback', 'hia_resource_read')", "'hia_adopt', 'hia_rollback', 'hia_slot_status', 'hia_resource_read')")
    source = replace(source, 'or word(16) > 12 or word(24)', 'or word(16) > 13 or word(24)')
    source = replace(source, '                        return cached\n',
        '                        if tool == "hia_slot_status":\n'
        '                            return service._replay_slot_status(cached, arguments)\n'
        '                        return cached\n')
    write('hepta', path, source)

    path = 'tools/generate_hia_agent_journal.py'
    source = read('hepta', path)
    source = replace(source, "'hia_evaluate', 'hia_adopt', 'hia_rollback', 'hia_resource_read')", "'hia_evaluate', 'hia_adopt', 'hia_rollback', 'hia_slot_status', 'hia_resource_read')")
    source = replace(source, '        if role < 1 or role > 11:\n', '        if role < 1 or role > 12:\n')
    source = replace(source, '    if code == 12:\n        put(w, p + 8, 7)\n', '    if code == 13:\n        put(w, p + 8, 7)\n')
    source = replace(source, '    key = field(w, arguments, 3)\n',
        '    key_field = 3\n    if code == 12:\n        key_field = 9\n'
        '    key = field(w, arguments, key_field)\n')
    source = replace(source, "                               'selfhost_execution_backend')),\n",
        "                               'selfhost_execution_backend', 'observation_id')),\n")
    write('hepta', path, source)


def runtime_contract():
    path = 'src/mcp/hia_contract.rs'
    source = read('runtime', path)
    old_tools = source[source.index('pub(super) const TOOLS:'):source.index('\n\nstruct ToolSchemas')]
    new_tools = old_tools.replace('\n];', '\n\t"hia_slot_status",\n];')
    source = replace(source, old_tools, new_tools + '\n' + old_tools.replace('const TOOLS:', 'const LEGACY_TOOLS:'))
    source = replace(source, 'fn parse_catalog(bytes: &[u8]) -> Catalog {',
        'fn parse_catalog(bytes: &[u8], expected_tools: &[&str]) -> Catalog {')
    source = replace(source, 'assert!(TOOLS.contains(&name),', 'assert!(expected_tools.contains(&name),')
    source = replace(source, 'assert_eq!(tools.len(), TOOLS.len(),', 'assert_eq!(tools.len(), expected_tools.len(),')
    source = replace(source, 'parse_catalog(CATALOG_BYTES)', 'parse_catalog(CATALOG_BYTES, TOOLS)')
    source = replace(source, 'parse_catalog(RETAINED_EF881_BYTES)', 'parse_catalog(RETAINED_EF881_BYTES, LEGACY_TOOLS)')
    source = replace(source, '#[derive(Clone, Copy, Debug, PartialEq, Eq)]\nenum ContractKind {', '''#[cfg(not(hia_c703_native_contract))]
const RETAINED_CURRENT_11_BYTES: &[u8] = include_bytes!("hia_tool_catalog_retained_ecba_v1.json");
#[cfg(hia_c703_native_contract)]
const RETAINED_CURRENT_11_BYTES: &[u8] = include_bytes!("hia_tool_catalog_retained_c703_5fa_v1.json");
#[cfg(not(hia_c703_native_contract))]
const RETAINED_CURRENT_11_SHA256: &str = "ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29";
#[cfg(hia_c703_native_contract)]
const RETAINED_CURRENT_11_SHA256: &str = "5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum ContractKind {''')
    source = replace(source, 'enum ContractKind {\n\tCurrent,', 'enum ContractKind {\n\tCurrent,\n\tRetainedCurrent11,')
    source = replace(source, '\t\t#[cfg(not(hia_c703_native_contract))]\n\t\tif digest == RETAINED_EF881_SHA256 {', '''        if digest == RETAINED_CURRENT_11_SHA256 {
            return Ok(Self { kind: ContractKind::RetainedCurrent11 });
        }
\t\t#[cfg(not(hia_c703_native_contract))]
\t\tif digest == RETAINED_EF881_SHA256 {''')
    source = replace(source, '\tpub(crate) fn sha256(self) -> String {', '''    pub(crate) fn excludes_typed_workspace_profile(self) -> bool {
        #[cfg(not(hia_c703_native_contract))]
        { self.kind == ContractKind::RetainedEf881 }
        #[cfg(hia_c703_native_contract)]
        { false }
    }

\tpub(crate) fn sha256(self) -> String {''')
    source = replace(source, '\t\t\tContractKind::Current => catalog_sha256(),',
        '\t\t\tContractKind::Current => catalog_sha256(),\n'
        '\t\t\tContractKind::RetainedCurrent11 => RETAINED_CURRENT_11_SHA256.to_owned(),')
    source = replace(source, '\t\t\tContractKind::Current => catalog(),', '''\t\t\tContractKind::Current => catalog(),
            ContractKind::RetainedCurrent11 => {
                static RETAINED: OnceLock<Catalog> = OnceLock::new();
                RETAINED.get_or_init(|| {
                    assert_eq!(RETAINED_CURRENT_11_BYTES.len(), if C703_CONTRACT_SELECTED { 237692 } else { 330970 });
                    assert_eq!(sha256(RETAINED_CURRENT_11_BYTES), RETAINED_CURRENT_11_SHA256);
                    parse_catalog(RETAINED_CURRENT_11_BYTES, LEGACY_TOOLS)
                })
            }''')
    write('runtime', path, source)
    for current, retained in (
        ('hia_tool_catalog.json', 'hia_tool_catalog_retained_ecba_v1.json'),
        ('hia_tool_catalog_c703_native_v1.json', 'hia_tool_catalog_retained_c703_5fa_v1.json')):
        write('runtime', 'src/mcp/' + retained, read('runtime', 'src/mcp/' + current))


def runtime_router():
    path = 'src/mcp/server.rs'
    source = read('runtime', path)
    source = replace(source, '\t"hia_rollback",\n', '\t"hia_rollback",\n\t"hia_slot_status",\n')
    anchor = '\t#[tool(\n\t\ttitle = "Read Redacted Effective Configuration",'
    route = '''    #[tool(
        title = "HIA SLOT STATUS",
        input_schema = hia_contract::input_schema("hia_slot_status"),
        output_schema = hia_contract::output_schema("hia_slot_status"),
        annotations(read_only_hint = true, destructive_hint = false, idempotent_hint = true, open_world_hint = false),
        description = hia_contract::description("hia_slot_status")
    )]
    async fn hia_slot_status(
        &self,
        Parameters(arguments): Parameters<serde_json::Value>,
        context: RequestContext<RoleServer>,
    ) -> Result<CallToolResult, ErrorData> {
        self.dispatch_hia("hia_slot_status", arguments, &context).await
    }

'''
    source = replace(source, anchor, route + anchor)
    write('runtime', path, source)
    path = 'deploy/hia_mcp_catalog.py'
    source = read('runtime', path)
    source = replace(source, 'explicit 11-tool allowlist', 'explicit 12-tool allowlist')
    source = replace(source, 'all eleven known tools', 'all twelve known tools')
    source = replace(source, '"hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt", "hia_rollback",',
        '"hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt", "hia_rollback", "hia_slot_status",')
    write('runtime', path, source)


if __name__ == '__main__':
    hepta_sources()
    runtime_contract()
    runtime_router()
    print('Source-only first-stage candidate written; no product imported or executed.')
