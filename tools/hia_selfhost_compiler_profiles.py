"""Explicit source and B1/B2/B3 identities for native compiler profiles.

A profile names a complete source/image pair. Unknown sources or mixed images
are refused; recognizing a pair does not grant matching-cold qualification.
"""
from hashlib import sha256

LEGACY = "selfhost-word-io-v9"
LINE_SCAN = "selfhost-line-scan-v1"
PROFILES = {
    LEGACY: {
        "source": {"bytes": 474960, "sha256": "4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"},
        "image": {"bytes": 641344, "sha256": "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"},
    },
    LINE_SCAN: {
        "source": {"bytes": 474369, "sha256": "0b0ddafaa053e93023f7aafb91150c55ce3d242044c1a3add8e80f7559223315"},
        "image": {"bytes": 639666, "sha256": "d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c"},
    },
}


def compiler_profile(source, *, expected=None):
    if type(source) is not bytes:
        raise ValueError("native compiler profile needs complete immutable source bytes")
    if expected is not None and expected not in PROFILES:
        raise ValueError("unknown explicit native compiler profile")
    pin = {"bytes": len(source), "sha256": sha256(source).hexdigest()}
    matches = [name for name, row in PROFILES.items() if row["source"] == pin]
    if len(matches) != 1 or expected is not None and matches != [expected]:
        raise ValueError("native compiler source differs from its explicit profile")
    name = matches[0]
    return {"profile": name, "source": dict(PROFILES[name]["source"]),
            "image": dict(PROFILES[name]["image"]),
            "matching_cold_qualification": False}


def check_compiler(source, image, *, expected=None):
    profile = compiler_profile(source, expected=expected)
    if (type(image) is not bytes or len(image) != profile["image"]["bytes"]
            or sha256(image).hexdigest() != profile["image"]["sha256"]):
        raise ValueError("native compiler image differs from its exact source profile")
    return profile
