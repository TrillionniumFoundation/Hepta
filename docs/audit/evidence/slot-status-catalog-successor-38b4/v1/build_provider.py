"""Apply exact owned-source changes; no Runtime or Worker code is executed."""
from build_candidate import read, write, replace

path = 'src/mcp/hia_provider.rs'
source = read('runtime', path)
source = replace(source, '\tvalidate_typed_request_scope(tool, &arguments, &profile)?;\n', '''\tvalidate_typed_request_scope(tool, &arguments, &profile)?;
    if tool == "hia_slot_status" && profile.native_helpers_manifest.is_none() {
        bail!("slot observation requires the pinned native helper selection");
    }
''')
source = replace(source, '\tmatch tool {\n\t\t"hia_evaluate" | "hia_adopt" | "hia_rollback" => {', '''\tmatch tool {
        "hia_slot_status" => {
            bail!(TypedWorkspaceScopeError(
                "HIA Typed workspace profile does not select native slot observation"
            ));
        }
\t\t"hia_evaluate" | "hia_adopt" | "hia_rollback" => {''')
source = replace(source, '\n\tlet key = format!("hia-agent-{}", sha256(&canonical(&identity)?));\n', '''
    let key = match slot_observation_owner_key(tool, &worker.arguments)? {
        Some(key) => key,
        None => format!("hia-agent-{}", sha256(&canonical(&identity)?)),
    };
''')
source = replace(source, '\t\tlet key = format!("hia-agent-{}", sha256(&canonical(&identity)?));\n', '''        let key = match slot_observation_owner_key(tool, &self.worker.arguments)? {
            Some(key) => key,
            None => format!("hia-agent-{}", sha256(&canonical(&identity)?)),
        };
''')
source = replace(source, 'impl PreparedRequest {\n', '''/// An observation is a durable request, not a cache keyed only by slot contents.
/// The complete payload/profile deliberately stay outside this owner key so a
/// changed retry collides with its original admitted request instead of reading again.
pub(crate) fn slot_observation_owner_key(tool: &str, arguments: &Value) -> Result<Option<String>> {
    if tool != "hia_slot_status" {
        return Ok(None);
    }
    arguments.get("observation_id").and_then(Value::as_str).map(|id| {
        Ok(format!("hia-agent-{}", sha256(&canonical(
            &json!({"tool": tool, "observation_id": id})
        )?)))
    }).transpose()
}

fn durable_request_owner_key(tool: &str, arguments: &Value) -> Result<Option<String>> {
    if tool == "hia_slot_status" {
        slot_observation_owner_key(tool, arguments)
    } else {
        mutation_owner_key(tool, arguments)
    }
}

impl PreparedRequest {
''')
source = replace(source, '\t\tif !contract.is_current()\n\t\t\t&& serde_json::to_value(&self.profile)?',
    '\t\tif contract.excludes_typed_workspace_profile()\n\t\t\t&& serde_json::to_value(&self.profile)?')
source = replace(source, '\tlet result = &response["result"];\n', '''\tlet result = &response["result"];
    if tool == "hia_slot_status" {
        if profile.native_helpers_manifest.is_none()
            || result["observation_id"] != arguments["observation_id"]
            || result["target_slot"] != arguments["target_slot"]
            || result["snapshot_is_adoption_authority"] != false
            || result["snapshot_replayed"].as_bool().is_none()
            || result["observation_delivery"] != "worker_observation"
            || !result["observation_operation"].is_null()
            || ["generation", "epoch"].iter().any(|field| {
                result["current"][*field].as_str().and_then(|value| value.parse::<u64>().ok()).is_none()
            })
        {
            bail!("slot observation report differs from its original request or native profile");
        }
    }
''')
source = replace(source, 'async fn observe_prepared_with_contract(\n', '''fn slot_observation_delivery(
    contract: ContractView,
    prepared: &PreparedRequest,
    mut response: Value,
    operation: Value,
    reused: Option<bool>,
) -> Result<Value> {
    if prepared.worker.tool != "hia_slot_status" || response["status"] != "completed" {
        return Ok(response);
    }
    let Some(reused) = reused else {
        return pending_with_contract(contract, prepared, operation, Some((
            "HIA_OBSERVATION_DELIVERY_UNKNOWN",
            "The native owner did not establish original-request reuse. Retain this observation ID and operation; no fresh observation is claimed.",
        )));
    };
    let replayed = response["result"]["snapshot_replayed"].as_bool()
        .context("slot observation omitted its Worker journal replay state")?;
    response["result"]["observation_delivery"] = json!(if reused || replayed {
        "original_observation"
    } else {
        "new_observation"
    });
    response["result"]["observation_operation"] = operation;
    contract.validate_output(&prepared.worker.tool, &response)?;
    Ok(response)
}

fn new_slot_observation_admission(prepared: &PreparedRequest, expected_job: &str, raw: &Value) -> bool {
    prepared.worker.tool == "hia_slot_status"
        && raw["reused"].as_bool() == Some(false)
        && operation(prepared, raw).is_ok_and(|value| value["job_id"] == expected_job)
}

async fn observe_prepared_with_contract(
''')
source = replace(source, '\t\t\t\tOk(response) => Ok(response),\n', '''                Ok(response) => slot_observation_delivery(
                    contract, &prepared, response, original_operation, raw["reused"].as_bool()
                ),
''')
source = replace(source, '\tif let Some(key) = mutation_owner_key(tool, &arguments)? {\n',
    '\tif let Some(key) = durable_request_owner_key(tool, &arguments)? {\n')
source = replace(source, '\tlet mutation = mutation_owner_key(tool, &arguments)?;\n',
    '\tlet mutation = durable_request_owner_key(tool, &arguments)?;\n')
source = replace(source,
    '\t\t(_, Some(owner)) => observe_frozen(owner, lock.clone(), tool, &arguments, config).await,\n', '''        (started, Some(owner)) => {
            // Only the real native admission receipt can distinguish a new
            // owner from a simultaneous/retained binding. An earlier absence,
            // timestamp, or successful terminal report is not that evidence.
            let newly_admitted = started.as_ref().ok()
                .and_then(|raw| serde_json::from_str::<Value>(raw).ok())
                .is_some_and(|raw| new_slot_observation_admission(&owner.prepared, &owner.job_id, &raw));
            let prepared = owner.prepared.clone();
            let operation = retained_operation(&owner);
            let response = observe_frozen(owner, lock.clone(), tool, &arguments, config).await?;
            if newly_admitted {
                slot_observation_delivery(ContractView::current(), &prepared, response, operation, Some(false))
            } else {
                Ok(response)
            }
        }
''')
source = replace(source,
    '/// A selected mutation first consults its durable original owner. A new\n',
    '/// A selected mutation or slot observation first consults its durable original owner. A new\n')
write('runtime', path, source)
print('Provider source written; original native/jobs and lease/CAS implementations unchanged.')
