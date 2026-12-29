"""Join original local M3 observations to independent Agent bootstraps."""
from hashlib import sha256
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / "docs/evidence"
PINS = {
    "0833b58": ("70824391bf41d581cd1f8abc1a0cad1a76c146ec0c4fcacba1d6c718c3f0d4a9",
                "e1c3f53f1057a072ba64233e4f1bff498086ff0f61b74736ab8a202d4614bff8"),
    "c462f37": ("23ad777b0b60fdf37f3df1adea7bdf811787b7f054a0755a885b0c745946a0e4",
                "e81e09ef071bce8f874567e23e718a78add60f90067f8ce7cc6af6f093300098"),
    "c415ccc": ("33dee3bbcdd16cd286e332b6c90f568636414e0dfca32a08e2f1ecf6b3dfb204",
                "824f8fd79dd1bd9542f76805e689cf974663aca9b002c9c30cefad02b84dafb7"),
    "57627c2": ("4ed61150843c78bae633fb2a014c882c25d39474011231a847cd3b0e5a4861ed",
                "1566d0780a5967415e43621ff7100a17802d7930cd702b14b5043e134204c63b"),
    "135c62a": ("3c7b6f278f2489f192e4a52b3bb3c22be30e0ff69655758c2490cfab92598408",
                "8a3444d3bd9de38e3d58616b0b53e281556686d63af6ae63314e370b6b6a6429"),
    "e24519b": ("8f5ae4bac235e1cb243a327467e1617b49db485b960be9daf84571de7c96aa05",
                "1fcb5e1b584592ca4cf5fa19180b588288864e5598e593c229810dc888a330db"),
    "399323c": ("d99ef573f716a07bcf4ca9eb9fa82deb3bc246089790793f419d6e0f7a424a54",
                "909129a729f49172b590b5e1b9f1e0a29e562ecde722586ad111a732f01e74ae"),
    "6b03eb1": ("9789e76d980688126c8c20f06323125f2a0a6e214564a1e3a973f2d8eea346b5",
                "1206965b9db9c94694cc01b1d5bccd5d0f32e760db2bfc7bf66004a29eb3f3d4"),
    "d4d84c5": ("206dd80228f617649381b53b81a4366231b54929d4883243d7f7f941a2ccff90",
                "e8639d19fa27e7e3a0fee9673bb54f53188fb021a645b10aaea302c112d33975"),
    "0daf438": ("575a3b4bec2da6ebab7fda5c05e793154f278b2e0629b737f4e6a714fe9e6f06",
                "4b52dde2f2e984e24b2d81ae5e78230238abffa0847d389a8539f77ba2593dc6"),
    "7d5a2e5": ("2909f090f304868453ee8264df0e147cdbbf018974f1f6d50800925a97fb839a",
                "ef2228240b49544b383711fa0e323b93f6415390fd098cec1afceac7359b6105"),
    "630afeb": ("236c5bb726f0167181859ae0195d141932ca0f39c68b7e96219d5d66b2da416f",
                "c8bd8f34ab46f81ecb2af9f73d5fec1c0ad67069ef53907cb1e5c5f2f316c9ee"),
    "0bb03a5": ("9cf5de4df4b73d4fc906f73a7c290fefe7c9162470bc3fc49ddcb6d02083b708",
                "69a273ea56306073c1bd3678f54ddef06cd2b926d134aefebbb1751642ecaa08"),
    "eab6106": ("eff10c0cd3e6e4410dde40bebbe41aca337db3741d31c2f83c2baac7473ea5c3",
                "c27bef60a1798623441e9e90ecb14ae33fe7cd9d55cde6a9f4922a4252d3dd69"),
    "9874cb6": ("a93ff45aa00994061b31e8fe378311aee71d098e29946f20be98ffded49b7031",
                "2e599fd75bcba1ba51c117c3e0c9b4f9ecd58fc867efae5359e281b701f6f5d2"),
    "42c18dc": ("7bb32d3eae5fd77b309277758b89719f64832ac68cf0d52f098d100217496ca0",
                "36903a0954976099423dcff93e99d7cfa9b9614e2a6965e0586e8331a93df315"),
    "6234595": ("9999558f50bbe99ddd6ccecc6ded48cce81459889f25d0580199b69e0f8c2f80",
                "d92db58013d17d9fb196cb52865cff49eeede27294ff79ad8a4a6388423291d6"),
    "4a93725": ("c64529e99d28a611c7a92ca2c50a9c356fe106950877a3b077e424131b3725d0",
                "9cd22e0e401b3df4305ee62dbe2e0fff6473c2b688013c88491ba18cffcd6872"),
    "b348e7a": ("ec07544a53a3a7631a8eb2ef1dc7f3cc071c8b77f367faae3bf3429c88fdb28d",
                "ff0a79a58fc70c2aa38997e16789d8b65e480eb60346b350e6ec3e04d44a7764"),
    "38c94fa": ("e449dd8a4bc5ce0d2b6ca8fea044bc16f85e5d6bf68a443a0ce45434ec367c96",
                "975001ac6f285e37bafa992c728500aaaa7097c5c27e7da6c932ff6abe55fb93"),
    "79a31d3": ("a77f9f748276bc99c0a88abbceb4342341a4ca318c17986298b8be7eb2cc1784",
                "7ee91957a7dc5b154c75a616418f5c8307b100eb4d6607782a77949b7bdb25fa"),
    "9f8f164": ("d30c5952052ffa7277b4db8672d98e99e730789d4f6f5c7b6dd08cbc5ccc8452",
                "cb0e7606b9a30174f2d25745357d24c37cafa2ddf858f8e235f4282fb44ae49f"),
    "7601d11": ("012bd9f59a9faf04d91f1a453b3d1b3e215ff759be1abf4a2f66a9b46973c1e8",
                "f859ccbb71fb9698b64f9276a49310d33c909ddcfb42e12c95635e3e9a96a9b9"),
    "699955c": ("7f81438bca75bcc2ea8e59f15ff4ba9d6806dda678f0963bf73eda787c0fb381",
                "0017d0251bb4bcd4af16dbb9f42be81b14868f323949a412e1ccdeb82a0983a6"),
    "e61e613": ("ee109952da9cee5b2e4026c3d3d3cc20b09b613d9a3fb5ab4b4ec9c8f348fd3a",
                "202af021ce2893bf5f2b72e9b40decd1ab060e3383369da795fdd868f8da0c73"),
    "439ec91": ("241defc623a5ed47b65afadd60e7313d12a94c627bf5de0f15e6eb255a199f70",
                "06a2d76115a78a1aadba7929b16b62c264b9448724318e57b24eb5bbf63b5611"),
    "e1c140d": ("16a2e9b0b457137e418ab091970caf202ddd23405c18b9c09e1cfa9448a3fa2f",
                "0d7b4106290a05da058a6ba780c32ec161f9b65996cc041c640fb852c08cc931"),
    "bb85818": ("23672be0c411a159711fe25915c3aa840e9fd21f17a45613cba2a307dab54712",
                "f98a2398e518fb207504b32c3507deb24ebe44bb59ad1d138572bf2ef622832c"),
    "550254a": ("746d9421e739cbd5b66a56439d8d5935a58c273867d1cd75f07c7e7b9b21a8c4",
                "53574784bd22e4e103c73c800f5f16d9b2f6ede6db7702fd06767ddc8e007cd4"),
    "c3c4409": ("0befe28ca8ae1e4acb7c55ab19d226a1b1859c8586327e42fe7d400cf4a3284b",
                "0f115da42af0a5ef0a60f19f58096f2626044107a0a3f9ea7a4da2d1f2e6a08c"),
    "e99f317": ("241d7206398781f63ea291a879336c7124610ceeff07a697669ee0d039dab76b",
                "88120bb118e73e72f2d302ab754aaf9d60b7f7d7999bfbc5829ab45f5c1dba92"),
    "7ceaa79": ("1d9238503d5e1566667d316555b07b23e0a7b4debe63cb2fb7944d80277789f4",
                "88e9ba51ce5f411d17ed8370dce2eda3146aca1a5b4c174a070968ab71ee7747"),
    "9c71ac0": ("7aaf11814ca3669e32e838403a0d0d96cf79f17c621c27732ba9b2b1620d7f15",
                "e917388641f22015087d8ed0878fe3e500855bf3bcbe85d478eeaf9923b47179"),
    "d133a71": ("803ab256c084bf8127a7ee0ac867e671dd744ad9415801f5273bbc20f3022902",
                "7db14a69262c8e8ca319ef4ab1e5a50acc00958d42cbef57883088548e2dcefe"),
    "67e4f77": ("f34bb9582553b45c328141e6028dd16fde1de4b40e24aff0fac344e00f3c7865",
                "d66fe44f54bfa34c69769d5683baaecaf14144bb49d9f3abcaf679edae5ef3f8"),
    "5765a0b": ("642f8229b9b701eb2de776d35bbf0ee123d06eac64550e7448098f11872f393e",
                "cb30f57f5e225bba283f3cd0a1bf6d38e7bf4bd93454e935c3024e347be3cdc5"),
    "e031b90": ("4d2711a6e47c69de7c9e6e8252cc16c15954b69bd810966a8b34bb87d869367b",
                "937c0db56e2f530a73655b4157f00a13735a5e3def565901b2a5dc96ecb5733f"),
    "7c10082": ("14ee3a62727f7cae0750f046edd2d10ed968b090ecb275b7422c1fd7057ef96f",
                "4dcfedb36ac1bfc1c832d31905dc66cb5169fad0ce3735f7748246b2e4275dd1"),
}


def need(value, label):
    if not value:
        raise ValueError(label)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    records = []
    for name, (expected, public) in PINS.items():
        path = HERE / (name + ".json")
        need(pin(path) == expected, "changed observation")
        report = json.loads(path.read_bytes())
        chain_file = DOCS / ("hia-native-" + name) / "m3.json"
        need(pin(chain_file) == public, "changed public chain")
        chain = json.loads(chain_file.read_bytes())
        need(report["head"][:7] == name, "wrong source")
        runpy.run_path(str(DOCS / "hia-native-f94386a/check.py"))["check_chain"](chain_file, report["head"])
        steps = chain["steps"]
        need(report["head"] == chain["head"] and report["chain_sha256"] == chain["private_chain_sha256"]
             and report["m3_manifest_sha256"] == steps[4]["manifest_sha256"]
             and report["driver_sha256"] == pin(HERE / "qualify.py") and report["shell_sha256"] ==
             pin(HERE / "standalone.sh"), "input pins")
        need(report["status"] == "M3_TO_PRIVATE_AGENT_PASS" and not report["worker_objects_executed"]
             and not report["active_service_changed"] and report["connections"] == 0
             and report["release_controls"] == {"positive": 4, "negative": 19, "status": "PASS"}
             and sum(report["child_exec_attempts"].values()) == 389, "observation scope")
        elf, files = report["private_f0"], report["files"]
        need(elf["text_sha256"] == report["flat_sha256"] == steps[0]["generation_sha256"][2]
             and elf["exports"] == ["f0"] and report["modified"] == steps[0]["modified_generation_sha256"]
             and all(files["compiler-" + str(i)] == files["seed"] and
                     files["flat-" + str(i)] == elf["text_sha256"] for i in (1, 2, 3))
             and files["private/g3/capabilities-1.json"] == files["private/g3/capabilities-3.json"],
             "compiler or rollback drift")
        for row in steps[-3:]:
            comp = row["compiler"]
            body = report["worker_text"][row["step"]]
            need(comp["object_sha256"] == report["worker_object_sha256"]
                 and comp["source_sha256"] == report["compiler_source_sha256"]
                 and body["wrapper_bytes"] == elf["entry_wrapper_bytes"] == 78
                 and body["body_bytes"] + 78 == elf["text_bytes"] == 628108
                 and len(body["scalar_exports"]) == 8 and "f0" not in body["scalar_exports"], "object")
        records.append(report)
    for key in ("head", "chain_sha256", "m3_manifest_sha256"):
        need(len({r[key] for r in records}) == len(records), "reused observation")
    x = records[0]
    for y in records[1:]:
        need({k for k in x.keys() | y.keys() if x.get(k) != y.get(k)} ==
             {"head", "chain_sha256", "m3_manifest_sha256"}, "unexpected cross-run difference")
    print(len(records), "M3 installations with Worker bodies, private f0, executable successors and releases verified.")


if __name__ == "__main__":
    verify()
