"""Expected canonical archive and usage bytes from the fixed owner-visible events."""
from flow import canonical, need
import fixtures_local as f

COVERAGE = "metadata_retained_at_archive_introduction_and_subsequent_admitted_requests"


def payload(expected):
    if not expected:
        return b""
    if type(expected) is bytes:
        return expected
    owner = expected["owner"]
    selected = []
    for i in range(1,5):
        e = f.entry(i,1 if expected["changed"] and i == 3 else None)
        if e.pop("owner") == owner*64:
            selected.append(e)
    common = dict(contains_parameters_or_output=False, coverage=COVERAGE)
    if "ids" in expected:
        keys = [str(i)*64 for i in expected["ids"]]
        page = [v for v in selected if v["request_id"] in keys]
        doc = dict(common,archive_retention="no_automatic_metadata_eviction", automatic_operation_retry=False,
                   history_is_live=True, next_after_id=keys[-1] if expected["more"] else None,
                   requests=page,total=len(selected))
    else:
        counts = {k:sum(v["state"] == k for v in selected) for k in f.STATES}
        doc = dict(common,**counts,active=0,first_accepted_unix_ms=selected[0]["accepted_unix_ms"],
                   last_accepted_unix_ms=selected[-1]["accepted_unix_ms"], schema="hepta-private-usage-v1",
                   retention="archive_metadata_not_evicted_with_hot_cache",
                   scope="same_verified_credential_or_native_session",
                   semantics="dispatch_observation_not_transport_delivery_or_business_success",
                   tool_counts={v["tool_name"]:1 for v in selected},total_requests=len(selected))
    return canonical(doc)[:-1]
