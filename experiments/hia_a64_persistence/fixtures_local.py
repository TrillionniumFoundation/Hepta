"""Fixed private records and an independent model of the intended durable outcomes."""
import json
from struct import pack, pack_into, unpack_from
from flow import need, pin, canonical

NAMES = ["hia_describe","hia_read","hia_context","hia_verify"]
STATES = ["unknown","completed","failed"]
OWNERS = ["a","b","a","a"]
STATUS = [1,2,0,2]


def entry(i, state=None, owner=None):
    status = STATUS[i-1] if state is None else state
    return dict(request_id=str(i)*64,owner=(owner or OWNERS[i-1])*64,tool_name=NAMES[i-1],state=STATES[status],
                accepted_unix_ms=1700000000000+10*i,elapsed_ms=i*7 if status else None)


def record(fields):
    row = bytearray(256)
    row[:128] = (fields["request_id"]+fields["owner"]).encode()
    name = fields["tool_name"].encode()
    row[128:128+len(name)] = name
    pack_into("<6Q",row,192,len(name),STATES.index(fields["state"]),fields["accepted_unix_ms"],
              0,int(fields["elapsed_ms"] is not None),fields["elapsed_ms"] or 0)
    return bytes(row)


def file_bytes(i, changed=False):
    return json.dumps(
        entry(i, 1 if changed and i == 3 else None), separators=(",",":")).encode()


def body(i, state=None, owner=None):
    return record(entry(i,state,owner))


def cases():
    rows = []

    def item(k, mode, src, response=None, rc=0, limit=0, cursor=0, expired=False):
        wire = pack("<4Q",mode,limit,cursor,int(expired))+src.ljust(256,b"\0")
        need(len(wire) == 288, "private fixture")
        rows.append((k,wire,response,rc))

    def query(k, owner, ids, more=False, limit=2, after="", changed=False, error=0, expired=False):
        js = dict(owner=owner,ids=ids,more=more,changed=changed) if not error else None
        item(k,4,(owner*64+after*64).encode(),js,error,limit,len(after)*64,expired)

    def usage(k, owner, changed=False):
        item(k,5,(owner*64).encode(),dict(owner=owner,changed=changed))

    for i in range(1,5):
        item("publish"+str(i),1,body(i))
    item("read-first",3,b"1"*64,body(1))
    item("read-pending",3,b"3"*64,body(3))
    query("page-one","a",[1,3],True)
    query("page-two","a",[4],after="3")
    query("foreign-cursor","a",[],after="2",error=38)
    query("other-owner","b",[2])
    usage("before","a")
    usage("other-usage","b")
    item("complete",2,body(3,1))
    item("read-complete",3,b"3"*64,body(3,1))
    item("idempotent",2,body(3,1))
    item("reject-terminal",2,body(3,2),rc=21)
    item("reject-owner",2,body(3,1,"b"),rc=20)
    item("reject-duplicate",1,body(1),rc=31)
    item("missing",3,b"5"*64,rc=117)
    query("expired","a",[],error=37,expired=True)
    item("read-after-errors",3,b"3"*64,body(3,1))
    query("renamed-record","a",[],error=38)
    query("all-final","a",[1,3,4],limit=3,changed=True)
    usage("after","a",True)
    return rows


def verify_reply(k, mode, expected, payload):
    if expected is None:
        need(not payload, k+" private response")
        return
    if type(expected) is bytes:
        need(payload == expected, k+" complete original record")
        return
    owner = expected["owner"]
    ids = [1,3,4] if owner == "a" else [2]
    values = {i:entry(i,1 if i == 3 and expected["changed"] else None) for i in ids}
    row = json.loads(payload)
    need(payload == canonical(row)[:-1] and row["contains_parameters_or_output"] is False, k+" canonical reply")
    need(not any(bytes([ch])*64 in payload for ch in b"ab") and
         all((str(i)*64).encode() not in payload for i in range(1,5) if i not in ids), k+" scope")
    if mode == 4:
        selected = expected["ids"]
        items = [{field:x for field,x in values[i].items() if field != "owner"} for i in selected]
        cursor = str(selected[-1])*64 if expected["more"] else None
        need(row["total"] == len(ids) and row["requests"] == items and row["next_after_id"] == cursor and
             row["history_is_live"] is True and row["automatic_operation_retry"] is False, k+" page")
    else:
        need(mode == 5 and row["total_requests"] == len(ids) and row["active"] == 0 and
             row["tool_counts"] == {values[i]["tool_name"]:1 for i in ids} and
             row["first_accepted_unix_ms"] == values[ids[0]]["accepted_unix_ms"] and
             row["last_accepted_unix_ms"] == values[ids[-1]]["accepted_unix_ms"] and
             all(row[state] == sum(v["state"] == state for v in values.values()) for state in STATES),
             k+" exact usage")
