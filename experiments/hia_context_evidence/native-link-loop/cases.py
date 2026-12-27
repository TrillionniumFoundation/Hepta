"""Raw ET_REL objects and malformed data copies. Nothing here maps executable memory."""
import base64
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,pack_into,unpack_from
import zlib

HERE = Path(__file__).resolve().parent
WORK,OUT = 4096,2584
PINS = {
    "../native-call-object/controlled.json":"e44c767021cc134b93b453eda2a21ba622d3f250b9b486cf11c925b6279a7a13",
    "../native-call-object/linked.json":"90003dee7399c2b0649881b48d55c68c8cdb22fec405ce097522606d196d6b76",
    "../native-call-object/call_loop.hepta":"d7c617f080706dc64728c9eda114790256b41d295780337af33a9ab2b5b4bfe1",
    "../native-batch-object/controlled.json":"649b1c0c0a12ba5d5145d1410b3232a38522281c56b2917919d764f6f7d68ccb",
    "edge/maximum_span.hepta":"77ad8c8ae49189c084469c32ea3e17084c13511ce6c9539373108ab370eba704",
    "edge/maximum_span.json":"32bfae2821a512f2a860a34c48dd7e3bf3b8287c2d75aaaf676dad615e4fe358",
    "edge/maximum_span.plan.json":"5481863cc27204a8a5570825fe287d6f9fac164c3234d241146f69bbac1e802a",
    "edge/minimum.hepta":"0b0fcc64ca765a5ebe3bd917bca2f991a780158e9b94b955ae17a6705b799f9e",
    "edge/minimum.json":"557bc9549423dd7528e9fd65c34b2fbe0d2636956241a09dcc1d8745e885712f",
    "edge/minimum.plan.json":"ab6621fd0d17d8cfa28ae4b5447067b68953c3016d1f5d48a47cb73a3ba29af7"}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def read(path,pin=None):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**20,"regular bounded file")
    data = path.read_bytes()
    require(len(data)<=2**20 and (not pin or digest(data)==pin),"fixture identity")
    return data


def unique(pairs):
    result = dict(pairs)
    require(len(result)==len(pairs),"duplicate JSON field")
    return result


def bundle(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def capture():
    return {name:read(HERE/name,pin) for name,pin in PINS.items()}


def inputs(data,trim=None):
    args = [data,b"\xcc"*WORK,b"\xa5"*OUT]
    if trim is not None:
        args[trim] = args[trim][:-1]
    return args


def positive(name,category,row,old=None):
    if "object_hex" in row:
        raw = bytes.fromhex(row["object_hex"])
    else:
        raw = zlib.decompress(base64.b64decode(row["object_zlib_base64"],validate=True))
    require(len(raw)==row["object_bytes"] and digest(raw)==row["object_sha256"],"previous object")
    text = bytearray(raw[64:64+row["text_bytes"]])
    require(digest(text)==row["text_sha256"],"previous text")
    for link in row.get("relocations",[]):
        # Oracle only. The controller receives the original unchanged object, never these values.
        p = link["offset"]
        delta = link["target_offset"]-p-4
        require(delta==link["displacement"] and text[p:p+4]==bytes(4),"previous patch")
        pack_into("<i",text,p,delta)
    if "resolved_text_sha256" in row:
        require(digest(text)==row["resolved_text_sha256"],"previous model")
    if old is not None:
        require(old["name"]==name and old["object_sha256"]==digest(raw)
                and old["linked"]["linked_text_hex"]==text.hex(),"retained GNU result")
    return dict(name=name,category=category,inputs=inputs(raw),status=0,expected=bytes(text),prior=row)


def tests(data):
    def doc(path):
        return json.loads(data[path],object_pairs_hook=unique)
    cases = []
    previous = doc("../native-call-object/controlled.json")
    linked = doc("../native-call-object/linked.json")
    require(linked["controlled_sha256"]==PINS["../native-call-object/controlled.json"],"retained model")
    for row,old in zip([r for r in previous["records"] if not r["core_status"]],linked["cases"],strict=True):
        cases.append(positive(row["name"],"call",row,old))
    for name in ("minimum","maximum_span"):
        row = doc("edge/"+name+".json")["inspection"]
        require(row["source_sha256"]==PINS["edge/"+name+".hepta"]
                and row["plan_sha256"]==PINS["edge/"+name+".plan.json"],"edge source")
        cases.append(positive(name,"edge",row))
    for row in doc("../native-batch-object/controlled.json")["records"]:
        if not row["core_status"]:
            cases.append(positive(row["name"],"batch",row))
    originals = {c["name"]:c["inputs"][0] for c in cases}
    require(len(originals)==len(cases)==37,"object corpus")
    def add(name,data,status,trim=None):
        cases.append(dict(name=name,category="refusal",inputs=inputs(data,trim),status=status))
    def edit(name,status,at,replacement,key="pricing"):
        obj = originals[key]
        if type(replacement) is int:
            replacement = pack("<Q",replacement)
        updated = obj[:at]+replacement+obj[at+len(replacement):]
        require(updated!=obj and len(updated)==len(obj),"unchanged control "+name)
        add(name,updated,status)
    def word(raw,offset):
        return unpack_from("<Q",raw,offset)[0]
    obj = originals["pricing"]
    sh = word(obj,40)
    rela = word(obj,sh+152)
    sym = word(obj,sh+216)
    strings = word(obj,sh+280)
    local = sym+48
    first = sym+72
    second = sym+96
    add("short_input",originals["minimum"][:-1],1)
    add("long_input",originals["maximum_3816"]+b"\0",1)
    add("short_work",obj,1,1)
    add("short_output",obj,1,2)
    add("truncated_table",obj[:-1],2)
    edit("zero_text",2,sh+96,0)
    edit("oversize_text",2,sh+96,(1<<64)-1)
    edit("bad_rela_multiple",2,sh+160,47)
    edit("too_many_relocations",2,sh+160,72)
    edit("bad_symbol_count",2,sh+224,118)
    edit("no_export",2,sh+236,pack("<I",5))
    edit("oversize_strings",2,sh+288,512)
    edit("magic",3,0,b"!ELF")
    edit("shoff",3,40,(1<<64)-1)
    edit("writable_text",3,sh+72,7)
    edit("rela_offset",3,sh+152,rela+1)
    edit("symtab_link",3,sh+232,pack("<I",1))
    edit("stack_flags",3,sh+392,1)
    edit("text_padding",3,64+49,b"\x7f")
    edit("undefined_sym",3,sym,3)
    edit("visibility",4,local+5,b"\x00")
    edit("section_reference",4,local+6,b"\x02")
    edit("bad_name_offset",4,first,pack("<I",0))
    edit("name_starts_inside",4,first,pack("<I",2))
    edit("duplicate_name",4,second,obj[first:first+4])
    edit("noncanonical_order",4,strings+1,b"z")
    edit("non_ascii",4,strings+2,b"\xff")
    edit("range_too_large",4,local+16,(1<<64)-1)
    edit("body_outside",4,local+8,(1<<64)-1)
    edit("overlap",5,first+8,20)
    edit("gap",5,first+8,22)
    edit("wrong_opcode",6,64+4,b"\xe9")
    edit("occupied_immediate",6,64+5,b"\x01")
    edit("wrong_post",6,64+15,b"\xc8")
    edit("late_stack_cleanup",6,64+21+12,b"\x10")
    edit("bad_ret",6,64+48,b"\x90")
    edit("leaf_stack_operand",6,64+35+3,b"\xfc")
    edit("leaf_nonvolatile",6,64+35+3,b"\xfb")
    edit("first_early_return",6,64,b"\xc3")
    edit("wrong_operand_position",7,rela,6)
    edit("wrong_relocation_type",7,rela+8,pack("<I",2))
    edit("null_symbol",7,rela+12,pack("<I",0))
    edit("section_symbol",7,rela+12,pack("<I",1))
    edit("global_target",7,rela+12,pack("<I",3))
    edit("extreme_symbol_index",7,rela+12,pack("<I",0xffffffff))
    edit("wrong_addend",7,rela+16,0)
    edit("late_bad_addend",7,rela+24+16,0)
    edit("late_duplicate_slot",7,rela+24,5)
    edit("missing_record",7,64,bytes.fromhex("4883ec08e8000000004883c408c3"),"plain")
    edit("extra_record",7,64+21,bytes.fromhex("48b8e8c30000000000004889c0c3"))
    chain = originals["cascade"]
    last = word(chain,word(chain,40)+152)+48
    edit("late_self",8,last+12,pack("<I",4),"cascade")
    edit("late_backward",8,last+12,pack("<I",3),"cascade")
    require(len({c["name"] for c in cases})==len(cases),"duplicate test")
    return cases
