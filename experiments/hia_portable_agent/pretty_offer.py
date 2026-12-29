"""Deterministic local display advice for one frozen experiment. No builds or launches."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROFILE = "c7bf433ab94c0d9d7e9e476fe1acaa385e00cdf7f40739e6ee158d673f17ceee"
TAG = "hepta.hia.pretty-offer.context.v1"
INTAKE = "45e17de71ffc2c70028e608ceff3598555e44a95"
FIELDS = {"schema", "action", "intake", "profile", "model", "affinity", "band", "calls",
          "changed", "incumbent", "available"}


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def load():
    with (HERE/"pretty-engine-profile.json").open("rb") as stream:
        raw = stream.read(16385)
    if len(raw) > 16384 or sha256(raw).hexdigest() != PROFILE:
        raise ValueError("unknown profile")
    return json.loads(raw)


def context(profile, band, calls, changed, incumbent, available):
    def product(key):
        return profile["images"][key]["sha256"] if key != "python" else "host-display-cache-v1"
    return dict(schema=TAG, action="normalize", intake=INTAKE, profile=PROFILE, model=profile["model"],
                affinity=profile["affinity"], band=band, calls=calls, changed=changed, incumbent=incumbent,
                available={k: {"state": state, "product": product(k)} for k, state in available.items()})


def retain(reason):
    return dict(decision="keep", reason=reason, target=None, authority=False)


def decide(request):
    """Select only an eligible historical product. The caller still verifies actual availability."""
    try:
        profile = load()
    except (ValueError, OSError):
        return retain("profile_unavailable")
    if type(request) is not dict or set(request) != FIELDS:
        return retain("unknown_context")
    if (request["schema"] != TAG or request["profile"] != PROFILE or request["intake"] != INTAKE or
            request["action"] != "normalize" or request["model"] != profile["model"] or
            request["affinity"] != [1] or type(request["affinity"][0]) is not int):
        return retain("unmatched_context")
    band, calls, changed = (request[k] for k in ("band", "calls", "changed"))
    if (type(band) is not str or band not in profile["credit_ns"] or type(calls) is not int or
            type(changed) is not int or not 1 <= changed <= calls <= 4096):
        return retain("unknown_workload")
    current, routes = request["incumbent"], request["available"]
    if (type(routes) is not dict or type(current) is not str or current not in routes or
            not 1 <= len(routes) <= len(profile["engines"])):
        return retain("unknown_incumbent")
    for name, offer in routes.items():
        if (name not in profile["engines"] or type(offer) is not dict or
                set(offer) != {"state", "product"} or offer["state"] not in ("ready", "source")):
            return retain("unknown_product")
        if name == "python":
            if offer != {"state": "ready", "product": "host-display-cache-v1"}:
                return retain("unknown_host")
        elif offer["product"] != profile["images"][name]["sha256"]:
            return retain("unmatched_image")
    if routes[current]["state"] != "ready":
        return retain("incumbent_not_ready")

    rows = []
    best, best_net = None, 0
    for name in profile["engines"]:
        if name == current or name not in routes:
            continue
        setup = profile["maximum_setup_ns"][name] if routes[name]["state"] == "source" else 0
        per_call = profile["credit_ns"][band][current][name]
        projected = changed*per_call-setup
        # Reserve for decision and transfer uncertainty. The actual bill is measured separately.
        reserve = max(2_000_000, (setup+7)//8)
        acceptable = per_call > 0 and projected > reserve
        rows.append(dict(target=name, per_change_ns=per_call, setup_ns=setup, reserve_ns=reserve,
                         projected_ns=projected, eligible=acceptable))
        if acceptable and projected > best_net:
            best, best_net = name, projected
    return dict(decision="switch" if best else "keep", reason="projected_gain" if best else "insufficient_gain",
                target=best, incumbent=current, options=rows, profile=PROFILE, authority=False)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def main():
    raw = sys.stdin.buffer.read(16385)
    try:
        if len(raw) > 16384:
            raise ValueError("oversized input")
        decision = decide(json.loads(raw, object_pairs_hook=unique))
    except (ValueError, RecursionError, TypeError):
        decision = retain("malformed_context")
    sys.stdout.buffer.write(wire(decision)+b"\n")


if __name__ == "__main__":
    main()
