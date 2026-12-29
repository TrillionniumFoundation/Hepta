"""Bounded replay of three checked Android HIA self-generations and one compiler build."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HEAD = "c53a47f1727609d48b5a8464fc41dfc03d2b9bc7"
TREE = "4e8059463d65cb1b5d88e3472098ee4260d3dab8"
ELF = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
TEXT = "168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5"
SOURCE = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
APP = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
RUNS = "3c488bf0e10f44d171abdc0c5414c8343416e438c4775fb227d761beaafec530"


def pin(raw):
    return sha256(raw).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def checkout(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=root, timeout=15).decode().strip()
    need(git("rev-parse", "HEAD") == HEAD and git("rev-parse", "HEAD^{tree}") == TREE
         and not git("status", "--porcelain"), "clean pinned checkout")


def references(root, out):
    checkout(root)
    scripts = root / "experiments"
    cold = scripts / "hia_a64_cold"
    original = (cold / "generations.json").read_bytes()
    source = (cold / "cold.hepta").read_bytes()
    app = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    need(pin(source) == SOURCE and pin(app) == APP and pin(original) == RUNS, "frozen comparison inputs")
    records = json.loads(original)
    sys.path[:0] = [str(scripts / "hia_v9_arm64"), str(root)]
    import qualify
    need(Path(qualify.__file__).resolve().parent == scripts / "hia_v9_arm64", "historical V9 modules")
    sys.path.insert(0, str(cold))
    import run_cold as driver
    from device import Case
    need(source == driver.cold.assembly(), "HIA compiler authoring replay")
    doc = {}
    image = driver.boot(out, source, doc)
    checked = image[0].read_bytes()
    need(pin(checked) == ELF and pin(image[1]) == TEXT and len(checked) == 327680, "reviewed ELF and text")
    need(doc["boot"]["steps"] == 22651017, "checked interpreter instruction count")
    steps = []
    for index in (0, 1, 2, 8):
        unchanged = index < 3
        subject = source if unchanged else app
        title = "generation" + str(index + 1) if unchanged else "app-compiler"
        expected, meta = driver.reference(subject)
        cases = []
        for mode, suffix in ((1, ".packet"), (2, ".text"), (3, ".object"), (0, "")):
            name = title + suffix
            [record] = [row for row in records[index]["rows"] if row["name"] == name]
            data = driver.frame(subject, mode)
            need(record["input_sha256"] == pin(data) and record["input_bytes"] == len(data)
                 and record["output_sha256"] == pin(expected[mode])
                 and record["output_bytes"] == record["rc"] == len(expected[mode])
                 and record["cap"] == record["area"] == 1048576 and not record["full"], "retained case " + name)
            cases.append(Case(name, data, expected[mode], fill=record["fill"]))
        if unchanged:
            need(expected[0] == checked and expected[2] == image[1], "historical self-generation identity")
        steps.append((title, cases, meta))
    return driver, image, checked, steps, doc


def main(root, out, tools_path=None):
    need(not out.is_relative_to(root) and not out.exists(), "fresh external output")
    out.mkdir(mode=0o700)
    driver, image, checked, steps, doc = references(root, out)
    print("Checked interpreter, independent oracle and 16 retained cases", flush=True)
    if tools_path is None:
        return
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    before = tools_path.read_bytes()
    config = json.loads(before)
    tools = pinned_tools(config)
    adb = tools["adb"]["invocation_path"]
    transport = config["device"]["transport_id"]
    lines = subprocess.check_output([adb, "devices", "-l"], text=True, timeout=10).splitlines()
    online = [row.split() for row in lines if len(row.split()) > 1 and row.split()[1] == "device"]
    need(len(online) == 1 and f"transport_id:{transport}" in online[0]
         and any(v.startswith("usb:") for v in online[0]), "one bound physical USB target")
    doc.update(schema="hepta.hia.a64-cold-smoke.v1", head=HEAD, tree=TREE, smoke_sha256=pin(Path(__file__).read_bytes()),
               python=platform.python_version(), adb_sha256=tools["adb"]["sha256"], compiler_sha256=SOURCE,
               subject_sha256=APP, retained_generations_sha256=RUNS, initial_elf_sha256=ELF,
               loaded_text_sha256=TEXT, device={}, successors=[], compiler_build_executed=False)
    with driver.n.session(tools, config["device"], require_shell_v2_feature, out, doc["device"]) as batch:
        for name, requests, meta in steps:
            need(image[0].read_bytes() == checked and pin(image[1]) == TEXT, "complete preceding ELF identity")
            results = batch(image, requests)
            need(driver.n.object_bytes(results[name + ".text"]) == results[name + ".object"],
                 "device text and object consistency")
            product = driver.n.image(out, name, results[name], results[name + ".text"], meta)
            if name != "app-compiler":
                need(product[0].read_bytes() == checked and pin(product[1]) == TEXT, "whole ELF fixed point")
                doc["successors"].append(product[2])
                image = product
            else:
                doc["compiler_build"] = product[2]
    device = doc["device"]
    need(device["cleanup_confirmed"] and device["pin_rechecked"], "bound cleanup")
    need(len(device["runs"]) == 4 and len(doc["successors"]) == 3
         and all(row["loaded_before"] == row["loaded_after"] == TEXT and row["status"] == 0
                 and len(row["rows"]) == 4 for row in device["runs"]), "complete runs")
    need(tools_path.read_bytes() == before and pinned_tools(config) == tools, "unchanged tools")
    checkout(root)
    doc["status"] = "PASS"
    raw = (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode()
    need(all(item not in raw for item in (b"/home/", b"/tmp/", b"/Users/", b"/data/", b"transport_id",
                                         b"binding_sha256", b"/workspace/")), "private output")
    (out / "observed.json").write_bytes(raw)
    print("SHA256", pin(raw), flush=True)


if __name__ == "__main__":
    main(*[Path(arg).resolve() for arg in sys.argv[1:]])
