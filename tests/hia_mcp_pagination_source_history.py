"""Complete MCP pagination source relation above the retained deadline history.

The previous fixture and every original strict-wire assertion remain unchanged.
This relation selects whole historical source bytes for those controls only;
it does not replace the live transport or grant protocol/native qualification.
"""
from hashlib import sha256

PREVIOUS = (13116, 'dc6693aa41c9fe381e706defbd88beb6e08ad00749f879040da84afcdab72d5f')
CURRENT = (13345, '1642029bcc97696a0ecc68661ed2258df135cb8268c18a500692efdedf09ba1f')
BEFORE = b'            cursor = result.get("nextCursor")\n            if cursor is None:\n                return tools\n            if not isinstance(cursor, str) or not cursor or cursor in cursors:\n'
AFTER = b'            # MCP ends pagination by omitting nextCursor. A present cursor is\n            # an opaque string, including an empty string; JSON null is not an\n            # alternate end marker and cannot certify a complete observation.\n            if "nextCursor" not in result:\n                return tools\n            cursor = result["nextCursor"]\n            if not isinstance(cursor, str) or cursor in cursors:\n'


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("complete immutable source bytes required")
    return len(raw), sha256(raw).hexdigest()


def forward(raw):
    if pin(raw) != PREVIOUS or raw.count(BEFORE) != 1 or raw.count(AFTER) != 0:
        raise ValueError("complete previous pagination source differs")
    result = raw.replace(BEFORE, AFTER, 1)
    if pin(result) != CURRENT:
        raise ValueError("complete current pagination source differs")
    return result


def predecessor(raw):
    if pin(raw) != CURRENT or raw.count(AFTER) != 1 or raw.count(BEFORE) != 0:
        raise ValueError("complete current pagination source differs")
    result = raw.replace(AFTER, BEFORE, 1)
    if pin(result) != PREVIOUS or forward(result) != raw:
        raise ValueError("complete pagination inverse/replay differs")
    return result
