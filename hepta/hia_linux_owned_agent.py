"""Selected Linux MCP operations over the original durable owned-slot API."""
from .hia_agent_store import decode_data, reject, uint64, wire
from .hia_linux_owned_profile import MODE, TOOL, OBSERVE_TOOL, MAX_PENDING_KEYS
from .hia_owned_leases import OwnedSlotLeases


def _selection(service, tool):
    from .hia_linux_owned_scope import selected_linux_owned_execution
    selected = selected_linux_owned_execution()
    if selected is None or selected is not getattr(service, "linux_owned", None):
        reject("E_HIA_OWNED_PROFILE", "Linux owned operation requires its fixed operator selection")
    selected.authorize(tool)
    if service.store.root != selected.state_root:
        reject("E_HIA_OWNED_NAMESPACE", "service journal is outside the fixed operator namespace")
    return selected


def _owner(service, selected, *, create):
    return OwnedSlotLeases(service, selected.owner, selected.session_binding(), create=create)


def _lease(value):
    if value is None:
        return None
    lease = value["lease"]
    return {"request_key": value["request_id"], "lease_id": lease["id"],
            "target_slot": lease["slot"], "generation": lease["generation"],
            "artifact": lease["artifact"], "state": value["state"]}


def _values(result):
    if result is None or result.get("status") != "returned":
        return None
    values = result.get("values")
    if (type(values) is not list or len(values) != 1
            or any(type(value) is not int or not 0 <= value < 1 << 64 for value in values)):
        reject("E_HIA_OWNED_RESULT", "owned scalar receipt does not contain one unsigned result")
    return [str(value) for value in values]


def _base(selected, owner):
    return {"execution_mode": MODE, "owner": selected.owner,
            "namespace": selected.namespace, "binding_sha256": selected.binding_sha256,
            "owner_state": owner.observe_owner()["state"]}


def mutate(service, args):
    selected = _selection(service, TOOL)
    service._profile(args["execution_profile"], "linux_owned")
    action = args["action"]
    owner = _owner(service, selected, create=action == "acquire")
    lookup = native = None
    released = closed = False
    invocation_key = None
    if action == "acquire":
        result = owner.acquire(args["request_key"], args["target_slot"],
            expected_generation=args["expected_generation"], expected_artifact=args["expected_artifact"])
        lookup = owner.lookup(args["request_key"])
    elif action == "invoke":
        acquire = args["acquire_request_key"]
        values = [uint64(value, "owned argument") for value in args["arguments"]]
        lookup = owner.lookup(acquire)
        # The shared owner API admits a new selected call before its intent.
        result = owner.invoke(acquire, args["request_key"], args["function"], values)
        native = result
        invocation_key = args["request_key"]
        lookup = owner.lookup(acquire)
    elif action == "release":
        result = owner.release(args["acquire_request_key"])
        released = result["released"] is True
        lookup = owner.lookup(args["acquire_request_key"])
    elif action == "close":
        result = owner.close()
        closed = result["closed"] is True
    else:
        reject("E_HIA_OWNED_ACTION", "unknown owned mutation")
    receipt = service.store.json({"schema": "hepta.hia.linux-owned-operation.v1",
        "operator": selected.session_binding(), "action": action,
        "request_key": args["request_key"], "result": decode_data(wire(result))},
        "owned-operation")
    return {**_base(selected, owner), "action": action, "lease": _lease(lookup),
            "invocation_request_key": invocation_key,
            "native_status": native.get("status") if native is not None else None,
            "native_values": _values(native),
            "termination_confirmed": native is not None and native.get("termination_confirmed") is True,
            "released": released, "closed": closed, "receipt": receipt}


def observe(service, args):
    selected = _selection(service, OBSERVE_TOOL)
    service._profile(args["execution_profile"], "linux_owned")
    owner = _owner(service, selected, create=False)
    status = owner.observe_owner()
    kind = args["kind"]
    lookup = invocation = None
    pending = []
    if kind in ("lease", "invocation"):
        lookup = owner.lookup(args["acquire_request_key"])
        pending = lookup["pending_invocations"]
    if kind == "invocation":
        invocation = owner.observe_invocation(args["acquire_request_key"], args["invocation_request_key"])
    if len(pending) > MAX_PENDING_KEYS:
        reject("E_HIA_OWNED_OBSERVATION_LIMIT", "pending invocation set exceeds selected report bound")
    native = invocation["result"] if invocation is not None else None
    return {**_base(selected, owner), "kind": kind, "lease": _lease(lookup),
            "invocation_request_key": args.get("invocation_request_key"),
            "invocation_state": invocation["state"] if invocation is not None else None,
            "native_status": native.get("status") if native is not None else None,
            "native_values": _values(native),
            "termination_confirmed": native is not None and native.get("termination_confirmed") is True,
            "active_acquisitions": str(status["active_acquisitions"]),
            "pending_invocations": pending, "read_only": True, "execution_authority_granted": False}


def call(service, args, *, read_only):
    from .hia_agent_store import AgentRejected
    try:
        return observe(service, args) if read_only else mutate(service, args)
    except AgentRejected as error:
        # The SDK has an older API-specific hint; this wire catalog retains the
        # original closed retry vocabulary and points to explicit observation.
        if error.retry_action == "inspect_owner_request":
            error.retry_action = "observe_original"
        raise
