"""Data projection and certificate assembly for named SelectedCore refinement.

This module does not execute Core, invoke a native backend, or prove JSON parsing.
The kernel checks the generated named-AST/actual-export acceptance certificate.
"""
from __future__ import annotations
import json
import re

MAX_INPUT = 1 << 20
IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")
NAT = r"(?:0|[1-9][0-9]*)"
TARGET = re.compile(
    r"def selectedProgram : Program := \{\n  code := \[([^\n]*)\],\n"
    r"  result := (" + NAT + r")\n\}\n\Z")
OPERATION = re.compile(
    r"(?:\.literal \(BitVec\.ofNat 32 (" + NAT + r")\)"
    r"|\.(add|sub) (" + NAT + r") (" + NAT + r"))\Z")
ORIGINAL_SUFFIX = (
    "theorem selected_program_correct (x y : Word) :\n"
    "    execute selectedProgram [x, y] = some (specification x y) := by\n"
    "  simp [selectedProgram, execute, run, executeOne, evaluate, read, specification, BitVec.add_sub_cancel]\n"
    "end HiaSelectedCore\n"
    "#print axioms HiaSelectedCore.run_append\n"
    "#print axioms HiaSelectedCore.selected_program_correct\n"
)

class BindingRejected(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise BindingRejected(message)

def fields(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), label + ": fields differ")

def name(value, label):
    require(type(value) is str and IDENT.fullmatch(value) is not None
            and not value.startswith("__hia_"), label + ": unsupported identifier")
    return value

def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def forbidden_number(value):
    raise BindingRejected("noninteger JSON number")

def parameter(value):
    fields(value, ("name", "type"), "parameter")
    require(value["type"] == "u32" and type(value["type"]) is str, "parameter must be u32")
    return name(value["name"], "parameter")

def decode_projection(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT, "raw input extent/type differs")
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                              parse_float=forbidden_number, parse_constant=forbidden_number)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise BindingRejected("raw JSON decode failed") from error
    fields(document, ("schema", "module", "functions"), "document")
    require(document["schema"] == "hepta.hia.program.v6", "standalone primitive v6 required")
    name(document["module"], "module")
    functions = document["functions"]
    require(type(functions) is list and len(functions) == 1, "one function required")
    function = functions[0]
    fields(function, ("name", "params", "returns", "effects", "entry", "blocks"), "function")
    name(function["name"], "function")
    require(type(function["params"]) is list and len(function["params"]) == 2,
            "two parameters required")
    first, second = (parameter(item) for item in function["params"])
    require(function["returns"] == ["u32"] and function["effects"] == [],
            "signature/effects differ")
    require(type(function["blocks"]) is list and len(function["blocks"]) == 1,
            "one block required")
    block = function["blocks"][0]
    fields(block, ("id", "params", "ops", "term"), "block")
    require(name(function["entry"], "entry") == name(block["id"], "block"),
            "entry is not the single block")
    require(type(block["params"]) is list and len(block["params"]) == 2,
            "block parameters differ")
    for item in block["params"]:
        parameter(item)
    require(block["params"] == function["params"], "function/block parameter order differs")
    operations = block["ops"]
    require(type(operations) is list and 1 <= len(operations) <= 128,
            "selected instruction extent differs")
    code = []
    for item in operations:
        fields(item, ("op", "args", "out", "attrs"), "instruction")
        require(type(item["out"]) is list and len(item["out"]) == 1, "one output required")
        output = parameter(item["out"][0])
        require(type(item["args"]) is list, "arguments must be a list")
        opcode = item["op"]
        require(type(opcode) is str, "opcode must be a string")
        if opcode == "const":
            fields(item["attrs"], ("value",), "constant attributes")
            require(item["args"] == [], "constant arguments differ")
            value = item["attrs"]["value"]
            require(type(value) is int and 0 <= value < 2**32, "constant must be a u32 integer")
            code.append({"output": output, "operation": "literal", "value": value})
        else:
            require(opcode in ("int.add.wrap", "int.sub.wrap"), "unsupported operation")
            fields(item["attrs"], (), "arithmetic attributes")
            require(len(item["args"]) == 2, "binary operation arity differs")
            left, right = (name(arg, "operand") for arg in item["args"])
            code.append({"output": output, "operation": "add" if opcode == "int.add.wrap" else "sub",
                         "left": left, "right": right})
    fields(block["term"], ("op", "values"), "terminator")
    require(block["term"]["op"] == "ret" and type(block["term"]["values"]) is list
            and len(block["term"]["values"]) == 1, "one-value return required")
    result = name(block["term"]["values"][0], "return")
    # Name resolution/freshness remains the Lean converter's responsibility.
    return document, {"first": first, "second": second, "code": code, "result": result}

def render_named(projection):
    quote = lambda value: json.dumps(name(value, "AST name"), ensure_ascii=True)
    rows = []
    for item in projection["code"]:
        output = quote(item["output"])
        if item["operation"] == "literal":
            value = item["value"]
            require(type(value) is int and 0 <= value < 2**32, "AST literal differs")
            expression = ".literal (BitVec.ofNat 32 " + str(value) + ")"
        else:
            require(item["operation"] in ("add", "sub"), "AST operation differs")
            expression = "." + item["operation"] + " " + quote(item["left"]) + " " + quote(item["right"])
        rows.append("⟨" + output + ", " + expression + "⟩")
    return (
        "def actualNamedSource : NamedProgram :=\n"
        "  { first := " + quote(projection["first"]) + ", second := " + quote(projection["second"]) + ",\n"
        "    code := [" + ", ".join(rows) + "],\n"
        "    result := " + quote(projection["result"]) + " }\n"
    )

def decode_target_declaration(declaration):
    require(type(declaration) is str and len(declaration) <= MAX_INPUT, "target declaration extent")
    matched = TARGET.fullmatch(declaration)
    require(matched is not None, "target declaration is outside the closed grammar")
    tokens = matched.group(1).split(", ")
    require(1 <= len(tokens) <= 128, "target operation extent")
    operations = []
    for token in tokens:
        match = OPERATION.fullmatch(token)
        require(match is not None, "target operation is outside the closed grammar")
        if match.group(1) is not None:
            value = int(match.group(1))
            require(value < 2**32, "target literal differs")
            operations.append({"operation": "literal", "value": value})
        else:
            left, right = int(match.group(3)), int(match.group(4))
            require(left < 130 and right < 130, "target operand exceeds selected extent")
            operations.append({"operation": match.group(2), "left": left, "right": right})
    result = int(matched.group(2))
    require(result < 130, "target result exceeds selected extent")
    return {"code": operations, "result": result, "tokens": tokens}

def extract_actual_target(generated, model):
    require(type(generated) is str and len(generated) <= MAX_INPUT, "generated module extent")
    prefix = model + "\nnamespace HiaSelectedCore\n"
    require(generated.startswith(prefix) and generated.endswith(ORIGINAL_SUFFIX),
            "actual exporter model or suffix differs")
    declaration = generated[len(prefix):-len(ORIGINAL_SUFFIX)]
    return declaration, decode_target_declaration(declaration)

def compare_production_mapping(document, mapping, target):
    fields(mapping, ("function", "input_registers", "instructions", "result_register"), "mapping")
    function = document["functions"][0]
    require(mapping["function"] == function["name"]
            and type(mapping["input_registers"]) is list
            and all(type(value) is int for value in mapping["input_registers"])
            and mapping["input_registers"] == [0, 1], "mapping function/arguments differ")
    rows, source = mapping["instructions"], function["blocks"][0]["ops"]
    require(type(rows) is list and len(rows) == len(source) == len(target["code"]),
            "mapping instruction extent differs")
    for index, (row, original, operation, token) in enumerate(
            zip(rows, source, target["code"], target["tokens"], strict=True)):
        fields(row, ("operation_index", "hia_operation", "operand_registers",
                     "result_register", "lean_operation"), "mapping row")
        require(type(row["operation_index"]) is int and row["operation_index"] == index
                and type(row["result_register"]) is int and row["result_register"] == index + 2,
                "mapping allocation differs")
        require(json.dumps(row["hia_operation"], sort_keys=True, allow_nan=False)
                == json.dumps(original, sort_keys=True, allow_nan=False),
                "mapping source operation differs")
        expected = [] if operation["operation"] == "literal" else [operation["left"], operation["right"]]
        require(type(row["operand_registers"]) is list
                and all(type(value) is int for value in row["operand_registers"])
                and row["operand_registers"] == expected
                and row["lean_operation"] == token, "mapping/actual declaration differ")
    require(type(mapping["result_register"]) is int and mapping["result_register"] == target["result"],
            "mapping return differs")

def theorem_names(model, safety, compiler):
    old = ["HiaSelectedCore." + value for value in re.findall(r"^theorem (\w+)", model + "\n" + safety, re.M)]
    new = ["HiaNamedSelectedCore." + value for value in re.findall(r"^theorem (\w+)", compiler, re.M)]
    return old + new + ["HiaNamedSelectedBinding.bound_export_accepted",
                        "HiaNamedSelectedBinding.bound_export_refines"]

def certificate(model, safety, compiler, projection, target_declaration):
    decode_target_declaration(target_declaration)
    body = (
        "\nnamespace HiaSelectedCore\n" + target_declaration + "end HiaSelectedCore\n"
        "\nnamespace HiaNamedSelectedBinding\nopen HiaSelectedCore HiaNamedSelectedCore\n"
        + render_named(projection) +
        "\ntheorem bound_export_accepted :\n"
        "    compileNamed actualNamedSource = some HiaSelectedCore.selectedProgram := by\n"
        "  rfl\n"
        "\ntheorem bound_export_refines (x y : Word) :\n"
        "    executeNamed actualNamedSource x y = execute HiaSelectedCore.selectedProgram [x, y] := by\n"
        "  exact compile_correct actualNamedSource HiaSelectedCore.selectedProgram bound_export_accepted x y\n"
        "end HiaNamedSelectedBinding\n"
    )
    prints = "\n".join("#print axioms " + name for name in theorem_names(model, safety, compiler)) + "\n"
    return "\n".join((model, safety, compiler, body, prints))
