"""Select the explicit 1918-source profile in the retained complete native author."""
import ast
from pathlib import Path
from types import SimpleNamespace
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_native_front_word_c2_service_prepare as prior
from tools import hia_front_word_c2_extended_profile as current


def preparation_function():
    raw = Path(prior.__file__).read_bytes()
    current.require(current.pin(raw) == current.PRIOR_PREPARATION_PIN,
                    "complete service preparation caller changed")
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name == "preparation_function"]
    current.require(len(functions) == 1, "retained service preparation function inventory differs")
    original = ast.Module(body=functions, type_ignores=[])
    selected = current.replace_constants(original, (
        ("from tools.hia_front_word_c2_service_profile import generate",
         "from tools.hia_front_word_c2_extended_profile import generate", 2),
        ("tools.hia_front_word_c2_service_profile",
         "tools.hia_front_word_c2_extended_profile", 2),
    ))
    scope = dict(vars(prior))
    # Retain all old lower-layer pins; only the explicit profile name changes.
    scope["current"] = SimpleNamespace(**dict(vars(prior.current), PROFILE=current.PROFILE))
    exec(compile(ast.fix_missing_locations(selected),
                 "<extended-profile-preparation-selection>", "exec"), scope)
    return scope["preparation_function"]()


def main():
    return preparation_function()()


if __name__ == "__main__":
    main()
