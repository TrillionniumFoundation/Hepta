"""Complete MCP pagination source relation above the retained deadline history.

The previous fixture and every original strict-wire assertion remain unchanged.
This relation selects whole historical source bytes for those controls only;
it does not replace the live transport or grant protocol/native qualification.
"""
from hashlib import sha256
import json
from pathlib import Path

PREVIOUS = (13116, 'dc6693aa41c9fe381e706defbd88beb6e08ad00749f879040da84afcdab72d5f')
PAGINATION = (13345, '1642029bcc97696a0ecc68661ed2258df135cb8268c18a500692efdedf09ba1f')
CURRENT = (17745, 'f7b5053cc02e5aabd6e302c4c324ddff51e3a00265562253d7587bab14ce467c')
OBSERVATION_FIXTURE = (7257, '0a0889c406fc1707ac15724d78aee7afbcb95434f6b3687683ab1c37f7c4361b')
BEFORE = b'            cursor = result.get("nextCursor")\n            if cursor is None:\n                return tools\n            if not isinstance(cursor, str) or not cursor or cursor in cursors:\n'
AFTER = b'            # MCP ends pagination by omitting nextCursor. A present cursor is\n            # an opaque string, including an empty string; JSON null is not an\n            # alternate end marker and cannot certify a complete observation.\n            if "nextCursor" not in result:\n                return tools\n            cursor = result["nextCursor"]\n            if not isinstance(cursor, str) or cursor in cursors:\n'


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("complete immutable source bytes required")
    return len(raw), sha256(raw).hexdigest()


def observation_relation():
    raw = (Path(__file__).parent / "fixtures" /
           "hia_mcp_transport_observation_history_v1.json").read_bytes()
    if pin(raw) != OBSERVATION_FIXTURE:
        raise ValueError("complete original-observation relation differs")
    relation = json.loads(raw)
    if (relation["schema"] != "hepta.hia.mcp-transport-observation-history.v1"
            or relation["predecessor_commit"] !=
            "c70309069c56a222cd08d1cea93c6a50d159deb7"
            or tuple(relation["predecessor"].values()) != PAGINATION
            or tuple(relation["current"].values()) != CURRENT):
        raise ValueError("original-observation source identity differs")
    return relation["replacements"]


def observation_forward(raw):
    if pin(raw) != PAGINATION:
        raise ValueError("complete original-observation predecessor differs")
    result = raw
    for change in observation_relation():
        before, after = (change[key].encode() for key in ("before", "after"))
        if result.count(before) != 1:
            raise ValueError("original-observation replacement count differs")
        result = result.replace(before, after, 1)
    if pin(result) != CURRENT:
        raise ValueError("complete current observation source differs")
    return result


def observation_predecessor(raw):
    if pin(raw) != CURRENT:
        raise ValueError("complete current observation source differs")
    result = raw
    for change in reversed(observation_relation()):
        before, after = (change[key].encode() for key in ("before", "after"))
        if result.count(after) != 1:
            raise ValueError("original-observation inverse count differs")
        result = result.replace(after, before, 1)
    if pin(result) != PAGINATION or observation_forward(result) != raw:
        raise ValueError("complete original-observation inverse/replay differs")
    return result


def forward(raw):
    if pin(raw) != PREVIOUS or raw.count(BEFORE) != 1 or raw.count(AFTER) != 0:
        raise ValueError("complete previous pagination source differs")
    result = raw.replace(BEFORE, AFTER, 1)
    if pin(result) != PAGINATION:
        raise ValueError("complete pagination source differs")
    return observation_forward(result)


def predecessor(raw):
    original = raw
    raw = observation_predecessor(raw)
    if pin(raw) != PAGINATION or raw.count(AFTER) != 1 or raw.count(BEFORE) != 0:
        raise ValueError("complete current pagination source differs")
    result = raw.replace(AFTER, BEFORE, 1)
    if pin(result) != PREVIOUS or forward(result) != original:
        raise ValueError("complete pagination inverse/replay differs")
    return result
