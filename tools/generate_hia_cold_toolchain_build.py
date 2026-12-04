"""Development serializer for the public, entirely native cold toolchain build.

The emitted HIAQPL01 plans perform every source projection, machine emission,
link, pack and binding operation at run time.  This serializer selects source
paths and topology; it embeds neither machine images nor historical results.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import struct

from tools.generate_hia_cold_qualification_plan import Plan, U64
from tools.hia_cold_qualification_plan_parts import call

ROOT = Path(__file__).resolve().parents[1]
BOOT = "examples/hia_bootstrap/"
PLANS = BOOT + "cold_build_plans/"
AUTHORITY = BOOT + "cold_build_sources.hiadat"
RECIPE = BOOT + "cold_build_recipe.hiadat"
POST_RECIPE = BOOT + "cold_source_bootstrap_recipe.hiadat"
BUNDLE_RECIPE = BOOT + "cold_bundle_recipe.hiadat"
BOOTSTRAP = (
    "hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
    "hia-seed-filter-pack", "hia-cold-qualification-driver",
    "hia-independent-subprocess", "hia-cold-process-owner",
)
TOP_ROOTS = {
    0: BOOTSTRAP[4], 2: BOOTSTRAP[5], 3: BOOTSTRAP[6],
    4: BOOTSTRAP[0], 5: BOOTSTRAP[1], 40: BOOTSTRAP[2],
}
COLD_ASSEMBLY = "tmp-cold-assembly"
OPERATIONAL_PROFILES = {'source_contract_generate': 'v1', 'cold_master': 'word', 'cold_source_export': 'v1', 'cold_plan_inventory': 'v1', 'cold_descriptor_compose': 'v1', 'cold_cli_bind': 'v1'}

PROFILE_SOURCE = {
    "v1": "seed_backend", "div": "seed_div_backend",
    "bulk": "seed_bulk_backend", "div-bulk": "seed_div_bulk_backend",
    "word": "seed_word_backend", "endian": "seed_endian_backend",
    "cold-bulk": "seed_cold_bulk_backend", "cold-endian": "seed_cold_endian_backend",
    "cold-endian-shift": "seed_cold_endian_shift_backend",
    "cold-sha": "seed_cold_sha_backend",
    "cold-direct": "seed_cold_direct_backend",
    "cold-bulk-word": "seed_cold_bulk_word_backend",
    "owned": "seed_owned_backend",
    "vm": "seed_vm_backend",
}
FRONT = (
    "seed_front_bulk/core_cli/assembly_syntax_diagnostics",
    "seed_front_bulk/core_admission", "seed_front_bulk/json_canonical",
    "seed_front_bulk/core_cli/assembly_diagnostic_report",
    "seed_front_bulk/core_cli/assembly_pretty", "core_cli/assembly_driver",
    "seed_front_bulk/core_edit/publication_frontend",
    "seed_front_bulk/core_edit/publication_import", "core_edit/publication_policy",
)
GENERIC_ROOTS = (
    (8, "cases_gate", "cold_cases_gate"),
    (10, "check", "cold_qualification_flat"),
    (12, "linked_check", "cold_qualification_linked"),
    (13, "linker", "cold_export_linker"),
    (14, "owned_inventory", "cold_owned_elf_inventory"),
    (15, "util", "cold_qualification_util"),
    (20, "structure", "cold_source_structure"),
    (23, "word_source", "cold_export_word_source"),
    (27, "mutate", "cold_qualification_mutation"),
    (28, "alpha_tool", "cold_qualification_alpha"),
    (42, "observer_linker", "cold_observer_linker"),
    (44, "export_inventory", "cold_export_inventory"),
    (45, "general_linker", "elf_shared_linker"),
    (47, "allocator_bundle", "cold_allocator_bundle"),
    (48, "allocator_bind", "cold_allocator_bind"),
    (50, "allocator_gate", "cold_allocator_validate"),
)


def q(*values):
    return struct.pack("<" + "Q" * len(values), *values)


def artifact(index, name):
    return f"artifact-{index:03d}-{name}"


def root_path(index, name):
    return TOP_ROOTS.get(index, "roots/" + artifact(index, name))

# This predecessor pins the complete original 53-role, sixty-phase topology.
# The extension below appends derived tools; none of its original root records,
# phase plans, observations, resource limits or unrelated bindings are replaced.
ORIGINAL_QUALIFICATION_RECIPE_BYTES = 304864
ORIGINAL_QUALIFICATION_RECIPE_SHA256 = "cb3ff5a00c0a282aa29d08b255e4f4c9f51d58d87dc7f7d97c880144d43ac7e0"
QUALIFICATION_HELPERS = (
    (53, "qualification_assembly", "assembly", 4),
    (54, "qualification_projector", "projector", 5),
)
PROJECTOR_FRONT = "seed_front_bulk/evaluate_reference_wire"

# These are source predecessors of two explicitly optimized frontend functions.
# Runtime plans validate the complete captured current source, reconstruct the
# exact predecessor, and validate that complete predecessor before emitting the
# original bootstrap lane. The derived lane separately projects current bytes.
FRONTEND_SOURCE_HISTORY = {
    "seed_front_bulk/core_admission": {
        "current_bytes": 463452,
        "current_sha256": "79cc9309040f3d48e840b313bfed75673f4b082fd23cd95c3bb9c399ba4eb4e2",
        "historical_bytes": 464026,
        "historical_sha256": "68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c",
        "function": "f32",
        "offset": 140281,
        "current_function_bytes": 27364,
        "current_function_sha256": "c6e8ea5ac737cbe9bf58b2b43d484dcc6be59c8f3a098d2feb101e80f68ee141",
        "historical_function_bytes": 27938,
        "historical_function_sha256": "bcdb01a169795f3ea4483b61dbef112eea76cb6222a9a4bc49415d6542826aee",
        "historical_function_zlib_base64": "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"
    },
    "seed_front_bulk/json_canonical": {
        "current_bytes": 113194,
        "current_sha256": "5911f2842c10822306f30c27b1b279d28510d736b3a382f0c2b27473dad7f82e",
        "historical_bytes": 113768,
        "historical_sha256": "531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d",
        "function": "f12",
        "offset": 49615,
        "current_function_bytes": 27364,
        "current_function_sha256": "d6828a84a2108f476cacde5078969597f07095bd5a6f2ad64df6177182717f77",
        "historical_function_bytes": 27938,
        "historical_function_sha256": "3cf13e0821c5159453d048b4bddadcb4d91dfd1fc59ac5d2b40ad7d16b961724",
        "historical_function_zlib_base64": "eNqtPduSZClu7/sVFfM0E5GeQAgETIT9L1091d7x9nSv++awHf53IwmBTuahzvbsvFSTmSB0QxJC0O8+PL2D+OO38Munlze/Pn99d/sGv/z+9Yu04mj99PQv//b041eMPz29vHv38vbL5x+59+2/Pv325eX25dObv/cfPnz59N8/Poef/vL8/uPbvz09hyugf3l6+oa/fP382/+8PP3rU//m3cunn9+/fOjj5Lf0y1dK/ZffPnz5+e2bz19+/IY/Pf3vD79//PXlh19++K8+6w//x/3y6Pf244feibt8e/P+a+9TsVYKVTrRL88fP76XXr///c2nl5//vcNLt2+Zp3r+9ObD27/2Tk/PzIqObUfz9o1+enqG+XkS1r8qi7A6CWueMMinlDX9kR5Ig3xKG5QdcRCVMKj3lL1ncNSRLjzZf3z9/e9CVum4diT793WS0r8GcEKKkxjA1Uwyg2cUpKdn5LE8hjt3TqXDZ5uBe7U1QwxLD8DzK26liEJm7CzDeGBZPGXZpxf+iSYCHa0YHQKLrpgOCGw5jVExqLsOQX9v9vub9+/7pF25Yud5rNzz3dcPb7/89vFDx/RdBJUthh3ApKJFeICI4QFaGNDiDlom7YCP0OIWWtrqnf6ez7QOu/wx6cKmLYCQai4Dp3K2LAUMKZip3fzPzx8/9V9z/7Xor+1qdaRwOgF2ELoUEzxO0JdJCl7dEzw9Z9Yj1h9WnK7u5D/fFOel9r13clqXltalg9bl+LraZ3xQ+xy3ap8XAh295KxUWmYqtdnMooH9X1E0RSid2q2k3Mr5wXDldG6U6Uo0ubyuYrm6ud78+uvPDLzP1xmdVfy5XSxZCg7E71/fG4gu4KwEEZxP0s0nqReieKbpuSshwcF3xKfnwkxnZjOXu45U/5nZzayeIuq9CZeIKE25UPY6UvB1HSnpQUcKbnWkpIlAR4+qQ2ApRllmuoDqSIlTR8q5b6Oqvz46t3Lu3MpWA1R8xWvA579++vntX1/e/u3l1w6wy6eoEpT2uhrVcCrh0mVSVAcqnEm4dD2rqgI1vkZvxQd66+kS/VbTjp6Kk56aT/GtaeFrDP788r7HYv03uCm6eTn8xvixTFmY+nPp5qoOxg0N6L2qj2WWlahLGdqwEm1oQovjX5wa0dLrkmz5dCG2jlEbEOhMCK3zpR1CtNZjNAiMNqPLeDKCjNxNwXEoArDpsOwjw2iO9ObiuEU6hEE7BLBGtMYiHwBepx8gnjKgA7nx6IPcWmF0GA9BQCaXibmrC0OBxycXvYXsECfXLoZyHQ0IDvfzGLxDG78/xuEA55E4wD4WHx3onA/AZILNWE5DWhDM6RCHQumMiMIIYYBQzhqAd98JG4QFQv7iooTAzgoCOPHPcFURwwtvDfjorgH3/hpcxCAY9yjYBeNOhD06XW2TokacHG4v/w37yE3CVNUySDKZTCLQBayAFHD8Z/kJ6Y0eNXSooUMNDTU01JKtm7T8ByS8UJOUztUkMWYJB5TTGLRPxH3ScbuSOxVZqBDsBW3BV3C9GeTIqkOv91tsYYCJHFuSY4WLuCAZNyzggmxWJDsrQvH1HQbQMYQHDi46hBsP3e0ygNIFs+nc4wzA6aej1iS6jYk5rAGOa4ADm04Sd8+LPczH7O1TdvYpOw3KZp+yqQ85+0R0xZVy5AoHb32U/NlzxW2b78B++fT1ZXRq207v3rz//OIWVBFihcjbQCGLdKqQszDiP/JdW5ziwcUnS8pKl0Bxm3INBbmRrEHWMN4VU7aqex9uwdzB9w/xkvK5bmoPaqEKdoKVoCN4CA4yv8wt88qcMh0vo3Y3bJHLAKuLfKGu0BeqU5JqxFXTkGrEWTACFo1AD0cGuW0lLL7FUC627aEe1admTlOU3c44hnbXn3eA4WGXDzj6QziFz3/aRj0n/1t6eo5hTAJVOJCF+jH8OcLjrxzkAcc/wMGPdAaOjYDDqQ5Tx05xsKCat+7Nrc1WDh6w7G3U2HP1LlvrDmhd0pEnHPIwbPmL20VbKL8e7Pcej3kiHrZ3wX3ESod1VkefEIsuIxZdSizC0MMYl/2O3ROeRVJR47v+e32IpPqY00gqYrt3bi//yRkHVjas3rn1rh3zKPMIxoKq4Mj6gXc/LGKB4Tn7HONaetEFHzEWI3bYmIjBGtEaaI00lmEcOSJukTFpIc2aLbk5AZxlSplL5pE5BL7AFmgCiEnK3zMsubGTdOZWcgY3JpefTk7mqS7x7h0RpZGjLHcpNkaDTX6Hs1PqSFd5xe6FHlKfVF/Jfa61LdLPztTGvExtzPmYAA1XGdAC+6TO6BGPHGBvGNkL9LFbDuwTHDA6PGY44ispjuhyHKJjxVm3WJxml+LaptzmQGMFa5hy12QNMt1W16TpSN4knhmAksfv8fFII8CpAcCAD5nLlx95Ok4CR7+WetdOJ8k8Qp8Qxgul3H0nVAqFQp1QJlQJRULMYhyvsuo2RtGlBGJzeXxzxdFccWzGpkbWMBPSqjGutdHCsKI9ggt3TY/nHWIY2YOQnnjMjBzUp+eEQoagL3jzSUW6+06IEAIEeUH8pjAj78Qjb8U7mos5xJJzthPd3hvn3luljlfrCnG7rtrocFxWyPtZZEvXh26PF/BiWSE+Lqs+aLus0G0JWbUQXP4EYe130G2hMQ5XgRGsgdbI1iBrmHag7m0HA/MVIXS6g0H2D330gHJ+1sCbvI7k6FNP+0TpA6NPezwx4E0iHt0yiluuwiZhj/CFV2W7+07mlwmEOTfDSf5U4cXiOwP0ngud58J0PFvdO6yhd+yv7hVA90znCkDOPDAV3rOg8yzodnqYTbi2zcM8DCySqQRFa1j0gBrqDULqtKse0/OsMrK/rM4Ef3zzq+DKQDVliyU8GmJq5+D2Tq8N9SvxzCQhu70+esy4X4wRB5j0ChgcYPKj8vGODMshvOr9np4xGNlZuJ5FGCIIEYIIQJgvjBeeMyQ2kQh/dOw8+OXZi8uOoHO2WJy1MH+L1UxFNXUwf4vVTEUtpiC12lfLVKSQrk8E84U5TuE8SYm8uUojLZrmvvJocxInHTuE0ale6E4Kp3E+smPqo8cRZXjd/qWr9HOa6Wc7Mujz3hgw/4ExyzG5hEWOQfn4CrbJpQQXyaUEecMmATykBhcpngTlBDdgcQDtcdsyH2j0aK8hN7gfzw+QsAoOo1QlwhmCzOMYtgjGuIGcPeQzsXB5xx6ypqRSlAUoC++m45ADP+QcTV9isrwYjLSWZZel37yLac7FtOja5sgt3kOL97DZ4mxjcacAY+EmO0FJ7gQlxa0iYRrcymcrJfEJSh99OK6PbP2ikCHoC96CsCAriAqSgqAgxzYPv2uEULK4FvnE35m75FL2Kbrjd8vaJ9tEJ9tEJ0zWyNYoK5WV8jFrkqJowWPmKQ/9yvliWeWHQ7cPfY+R2OT3wQeWZuo0pjlpGTM/Y737TigU6oQyoUooEmoWvzqzkw9kkgtkktuCpzS0LCXjTiJrVGsYT/PUsrzOG1I9puz6vNLhgXFpMK7tK3P69qBRiS2PnnCqlGK+27GGpEGnmmx2Pm9Ict6A5e47oVnoFVqFTqFR6ONyghUPikiyL/TITtXyoSQt1YuKi8Qu9S4e7IO28WDvvxBhypoveWmu5qXdFb1cJRFz3IdLYfS4Wwy8SDPbsj52Z3FzvNhJ5JMys/xKnVl2hWYsxxycKHKortLGVd3ALLsBa6A1sjXIGrYlytFV6cSLbXKOx6x2Zn+feYl2MK+6DV7QmR1g5qNSHQdSuAKCqCApCApyi3weF12pX8aVI8gIrj3MXbacYTZzl7FYY6zsPAq4Rm1SuqA6nfqIzMd3+XgkmPlIEJvgLLgKkoKdYCZYCUaCDWcNwj/aWdBejOFJ/DFhdseE2R0TZrNiedZl2TFhzskaa1uUC12e5KxQILMlyXxwl5Ng2GQimUQmEOBcW+VqJ5lkcvnwTMswZ0LXNvzIREkmSjKqilE19kuDiHJdKFYvVm3xcdznr89WxcVbpz5aJ6pXaZhc4bxcjKOmPGqBcj0P2jIHWR3C6HRxwJ0PpUAOCodlffSAsrVWeUCh4yIn1kQO6vrQy9gw8wYu8wZOxw3xiehEbDdj4IpyeBwFZ+UpLCWg4CrYwtADCmSNsaTJzB+Z+SPApRAE9D2HrsRlMcRBIAWZJcucMp/MJfPwH5KJFik9ACFfmkyuNpmOxcmUrvaMlOji0IvScQ9DnO7pgPnPdg9D6UL1KT0eDlDaHw5QWrEDp0EJvTDRCROdMM0+E5owzT5TMmFaoQelOBwWJZyttDK8OVwteMpwQXWOpwueOIKiDGMivBJaPi8zIbaIlHGAOd/BEtvODmF0Oq5E4pi3j9wdItO++NVYUDezssKM+lfK7WzWup2VtqyPo0ic6PwIo+uJTkmPRxh9zGnmjAjPCnSI49oO55CqJ+z6mGUe0cPbIIbdKnE6lNitEofJKmQOk4nDZAWnbOF+mXOsqfw5oBjR5ckFQXJZf6KV5yQi1x7Oj8jWiTk/KtEaaA3LeVLJs2ULrRikMiGtdBe1s8RoH3wuj3aWGCUB2kbtbnhMjPZhZ+CGIykGgT0H8VknsfsgKT5l90GcniQuGKEi6GchT0gTsoQkrlJ1jO5QS3BxRwnR1Saja4+4o5i/KVbsWMKIO4r5mwK2OSwQZwvtR4NkIXixELzAOuIrUK+9U+91UZRcYjgLVAtH1n2wXxq9a2dIFYYII4QDQrqQLSQLuUKqkCkUCnFCmNAidPAfiWXbnwlvio2xjF5s0YnN3bwp0ZhtR0DFagyKpUeKpUcKTrHhFJttHYqlTIq5pmJ7iDIOc0bJ+sWGqeTTc8XCBqMMe1vylVgpvAKkjfL4xxsnhavECh3yBb3f03MOwlHhpLBQeCd8E54Jv4RXwidhkXBHOHMbM/O2pMgeJsOfCW/KnbUJXShVkrs/4PI6JQ3jVyypU5IpQDKxWVKnJDsgLjnMlt1GsJ1RsZ1RyQZpZLW0YCnsz1ZH+WDA0+ObkrXIGwzOxWlq75Feg4MG5/EEh1GQPsei1d716ZlQeCs8FWYKF4WDwj3hnHBNOCbMEj4Jj246fWGf1vnC15bSnwlvXndiPSUXSha3OSzuZkux/WEhW6/mIou5yDKvnJS53gvOlsm7GCRzkaVMSM2t/HZRX1Pa6RFMYfdUhl+sYRs5NRzXTOAcCl9BCOMeSYgH2b/5wFdZOJ3cR3vR946dp1F4KrwUJgr3hHPCNeGYcEs4JUwS/vA6x+8Zq8OEpcK8JVY2F9UlaUt1i7k6424VMsVO7IrVbhY7pytWu1naXM5tmnarHSl2qFCaydcOFUpzyfC6rzLUzXGldJbc7mD5Fgwe2N3hPOcstAqNQhyzke6+E0qFSqFQqBPKhCohSGgROgR1QXsxtMu0BndqXt2euboakmrb5mrxTLV4ptq2uUK0hq2OCmm2VqKoYvsHE0UtCH6ClyAkmAgWgoHMLjPLrDKhzHXjSRaZyHegXCBQXSBQXSBQLRCoFghUCwSqBQLVAoE63X8191/N/Vfv7GsKr++uajq/9lfZx9U0VmvaZqnTgHI8mqvsTitb1Jq2J6Y1pe+RBfvqyr5agUdllbBJWCTs4QmVP8Ia4caSRdfrSq4ArrqNSqVDeW8LcLFlbmHLFMijxx1XeDvQONbsY3dcaeHivnHj+P4uz9EHbfMcLayLCLyKq683r67evLp682o2q1q9eTWbVa3IrZqhqrPevLa56MxmVbNZ1c4/W3CJ7Ba22aKUBr3lzJ3UJrfZDnegetdOYxEahTYhSqgRSoQKoUCwF8wFacFXcBX02N7VfwKKW/6FBeBKB5s7/WgQXNuuFJopa7YNa7b7alCsYSchDSwybFZd1uK8nJgdn68ODFq6OBBq6by0rHHFVh89pjmm9hrIj4zNPrXX9qm9Ojq0zdS8lpIGJi2Hs6mbIvdaCpjNS+McaWOzruPYtje27Q1UBMJ+Yb1w/Tbojm5xVcbInW40d+7d3Ll3M3vezJ43nBdJTeiWaGxo9bUNy2yNQKK5q2RtnyocgVnLp+F946C35UPY1bt2gpoQJIQIBYK6oC0oC7qCqqApGApyHFyHu7GLTQzVl8s1Vy7XXLlcs3K5ZuVyzcrlmpXLNSuXa2Q2qM3CueYK51r9Hsffsty2lSmzYCJYCAYyu8wss8qEMhdfVV0rXxhQnONv7vZSK3hwNu3qQKa1fR54mMl2LIxtHMs2ue7btoWxrV1s5Vp7LIxtbV8Y29oqjCW5eIr+VmDwNyQDVv/BrjOFNC8ap3nB2AoeeivPli2M3iyrWefvE2KeN5bnZcOQ0W+Ny9V9w1DwbO0wbLlPGw3QK1V32UDlDSjZ+pZkoOhxi8R4SKd83B8X6vzOym/lszJYOatcVY4qN5WTykVloPKOVy7982CU/bdJk3+NIwmpx8va/ra2vw4Z5n3IMC9EBpr6QVOahLOVpipQXk2av0+INPWjTIjFXw+M1C7usvNFkVNR8pEhyPUTJ6Xe++m5DPqVbiVYKVUqlUKlTilTqpQgpUXpUMwV6y63kv9MwELAAj+lJ5OU4qVX/DIu/sWAOvla5wqsU1J1ruR5uTHUtZBrXc3m3xfA7zDkjKviqMgpVoqRYqOYKBaKgU6u88qTBE55ZW0cbggGf0UwNG/f2lRZC31hPZ4wHk2QVpqtqbH8asFslvn7fLUAJhxwJQQAcFU8CPwywUk2gEEKuGPmrffuZBclW8lVOtlS1MevlW6lWelVWpVOpVHJU8qUKqVjsbkIPt5z8EsIk7Mwb1gMqvPlVUzYH4GOEliAu6JCnkaeYpDXJvL+Libkq7uYfMf74S4m5FfuYoJLKQqf+TUDxw50JvPwBgHg1Jb5BAFMlwrTpUKa+pemybSHBKRJ8/cJMXvzCPnutjmgTku7MkyAfJGB7D3auXaKGevjj9qZW2dPc3Nnw+C5hMevlT/KG+WL8kT5obxQNigHlHqlfIlD5iN/SR3I3VIHikftbPVKPVo7UY9WX1EPt8dUQkvz+NTg8KkeuToVYFpimJZ43S6HOpWntqkTM10J69b5unYOzR83xH2i2FZcDOfJJ9A72nEki3sj3mmaWO8YYHe+33+7OqSIIe0mV+Bok+e7ycWN6P1+RUTvmsegSKcH9aeJ1NUDDvEx2SHqH4POcHzyJXK+o8ApTn0EL4K4QTiqBkzk9ZI8iN/Tu/LQws2YofLo8l1KB4KVfy0mBv9cjMttQIy0HHhMJ7aw99grex+x5o3S2wcg0W2t+wePhO2vewtmC2crzxbN1gxAItbVNP8dpyWNKXllTxdVLBDTeRkLgxRwxSBdBp13iQ6mWSDIqzWpXeY6IOorN/rMjQ7GoFxSDil3lDPKFWWI8kKpXyKRF3TK4fFM/1JHLOg/WLATy2S/HVvBvHAMccaOscKUQ42rOcVYJ8RpvWJ1OXDA/cMXeUgHQz1fd7IsOoDDuuu9O9mkZCu5SievuPL4tdKtNCu9SqvSqTQqeUqZUqV0LDZnwcebeX/3GKK7mwLzAnJvTUa1yfA2GdXWC0rTzGMIq2nrBudrXzjjVbRSE8DgTT/u3by9DpVPTxoZ9k3GH/nNbr5UpV/pVoKVUqVSKVTqlDIlRalQChRTllL7A8Dk7vMpyMGMAX5KTJ5PCl5i6M0iAhzf1Lqsrexd9sWVxbrchWUI+oiVoLfPwvbfruIUPCmx5GGvvOrliixlZeDBdKM33ehNN07TjdN04zTdOE03TtONy3TjMt04TTdO040H0437KsxgygpXjMnnpdA8vegz2Fx3z1ahvjImr0Zh3r9chfnq6SrcFGcy3QLcHkXbP0c612Y5R1IUKNO1f0HxL3Jj2waLf0F9Tk38C+q7YvqwmL4spk+LKce8f+GFj4d4G328jeTfap6ZIKRppmb2B2m+yjazP1imf8Eybdx8Xorv6jplaXQlh1Y2chA/gI0MUn39TBXGhUEnB0ncoFgkbNtnVPquJnxPigQlKySXmG0KyQ2hMU8Zp0y7CXhlm3JMebSk1YRWHxiiTwqh35rgzAvNi84wbzr31pTb9Oy40kK4NibY5tqe+5J5JxPmpczeckdikPZnvNk4GU/DArkMyeOPT+txrUoNSr/SrQTz+7fw+LUyQIlXwpVoJViJVTqVRCVPCVJi1vu1PGvy5RSQXD0FpHB44KZvdq8eDIa0Lx2AZl3g7hU+8YFJnwdMYa+h+4ICsB4n70em9MoDkimtPJ1wO/myC0iu7gJS9G+6W+UFJCu9gGS1FzAvqcK8pdpb02SkWYnRmzh/nxBnNib5sgxI++PYcezdu5wfEyQxlun+WUe+xFWjkq3kKp1KoBKnhClRSpASo3QoCYq+Isx6i38SyGUhFMvja5GH5yIP70XOU5w0X4xM8xQn5cnoPEWXZ+aUr4POZp2/T4jkz4BSvToDSvUqp5A2l5l4enkm0t7rrHc5haQvSIod6ED2C6de+Z91tfUBBRFQJUOhnqNQBqKXXj7p+5f6AKYOljOfJNFMkrSpXKBm4ahgVCa3yQ9yS1YUzV8p6J9ckjO5Wp3+YS6r6dHTPMVJ042n6cbTvFrQm3k1zcOk6t7ZdLekt6d4qZ0f/SSx63Ix2S/PFjqJ+mioop2VJiVGCVEilABFXhFXnBVdXpL5Ecxio8zRDpavecvXvOWbjjHNvWGae8PU1lut87HW+XZBb8bVdE+38oXc74g+kni0JBuvpG61DYwUG8VEsVAMdHKdV15bdbaFeZMPW67st1z5bsuV9/+VhfnBHPfKMNZcxruMjNwQZuDyt22Xc8arnYVcEb73gxlh7wczroMU4TBfQFzsIP8cNoXiP6w3Z03y82IikF0P6a00W3Ml2V1FaZoGUYyP/19K/7IjBoqYIqSYKAo6vU6t0+qUOp3OpJP8NJ6L/cNgFpsEm+ijJ4oueiL3HGT/QJO8Rehk2NytktX0AF8mNN7MNyFhXCUcL/vu71PY07508fQN0OZ/cAC57wU0/hcHWBfXhraSuHG54wXjBtv5Q8GEp3cNQe6X+QlOy/95vM5z1AcuOW6oElDO3yZO8iY3SYBBEmCQhBYDEr/Q9tzSHxuq0lg6IBjQYal4l0Pkl8r0OjT3kVSm5KfXoZnttAtt4+1YXyL/qo1UDScVoD6bXBQBnVwn1kl1Qp3sJpMs6oRJh5eGyT81TP6tYZr7Lpr7LprPDdPcYdFMMtJ6cZj8k8NQXimStf+1qVwe1ZTDUY1XPHEbxY5qyuWDVr3L5tl9ufTFEAzUJoySa2IMxvpd1C5CCW0HSZ76HU9bQdm/bTVCjgJ32y2qKucmT0u//gaSKpLklqmqRLPKWuWsMlb53oyzJA6ZuKjr5cOvf/l/y15SsQ=="
    }
}


def frontend_source_predecessor(current, role):
    """Return a checked source preimage, never a compiler image or observation."""
    from base64 import b64decode
    from zlib import decompress
    row = FRONTEND_SOURCE_HISTORY[role]
    if len(current) != row['current_bytes'] or sha256(current).hexdigest() != row['current_sha256']:
        raise ValueError('complete current frontend source differs: ' + role)
    start = row['offset']
    end = start + row['current_function_bytes']
    if not 0 < start < end < len(current):
        raise ValueError('frontend source inverse bounds: ' + role)
    current_function = current[start:end]
    historical_function = decompress(b64decode(row['historical_function_zlib_base64'], validate=True))
    if (sha256(current_function).hexdigest() != row['current_function_sha256']
            or len(historical_function) != row['historical_function_bytes']
            or sha256(historical_function).hexdigest() != row['historical_function_sha256']):
        raise ValueError('complete frontend function inverse differs: ' + role)
    historical = current[:start] + historical_function + current[end:]
    if (len(historical) != row['historical_bytes']
            or sha256(historical).hexdigest() != row['historical_sha256']):
        raise ValueError('complete historical frontend source differs: ' + role)
    if historical[:start] + current_function + historical[start+len(historical_function):] != current:
        raise ValueError('frontend source inverse does not round trip: ' + role)
    return historical, historical_function



def qualification_helper_row(index, name):
    alias = artifact(index, name).encode("ascii")
    path = root_path(index, name).encode("ascii")
    if len(alias) >= 128 or len(path) >= 192:
        raise ValueError("qualification helper record extent")
    return (q(0, len(alias), len(path), 0) + bytes(32)
            + alias.ljust(128, b"\0") + path.ljust(192, b"\0"))


def original_qualification_recipe(raw):
    """Recover and verify every original topology byte from the explicit extension."""
    if len(raw) < 256 or raw[:8] != b"HIAQBT01":
        raise ValueError("qualification recipe header")
    roots, phases, bindings = struct.unpack_from("<3Q", raw, 16)
    if (roots not in (53, 55) or phases != 60 or bindings != 907
            or len(raw) != 256 + (roots + phases) * 384 + bindings * 288
            or struct.unpack_from("<2Q", raw, 96) != (len(raw), len(raw))):
        raise ValueError("original complete qualification topology differs")
    if roots == 53:
        original = bytes(raw)
    else:
        root_end = 256 + 53 * 384
        for index, name, _, _ in QUALIFICATION_HELPERS:
            actual = raw[256 + index * 384:256 + (index + 1) * 384]
            if actual != qualification_helper_row(index, name):
                raise ValueError("derived qualification helper identity differs")
        original = bytearray(raw[:root_end] + raw[root_end + 2 * 384:])
        struct.pack_into("<Q", original, 16, 53)
        struct.pack_into("<2Q", original, 96, len(original), len(original))
        start = 256 + (53 + phases) * 384
        for i in range(bindings):
            at = start + i * 288
            kind, role = struct.unpack_from("<2Q", original, at)
            size = struct.unpack_from("<Q", original, at + 24)[0]
            alias = bytes(original[at + 160:at + 160 + size])
            for added, _, expected_alias, predecessor in QUALIFICATION_HELPERS:
                if kind == 0 and role == added and alias == expected_alias.encode("ascii"):
                    struct.pack_into("<Q", original, at + 8, predecessor)
        original = bytes(original)
    if (len(original) != ORIGINAL_QUALIFICATION_RECIPE_BYTES
            or sha256(original).hexdigest() != ORIGINAL_QUALIFICATION_RECIPE_SHA256):
        raise ValueError("original qualification roots, plans or bindings changed")
    return original


def qualification_helper_recipe(raw):
    """Append separately derived compiler roles without changing any original plan."""
    original = original_qualification_recipe(raw)
    root_end = 256 + 53 * 384
    extra = b"".join(qualification_helper_row(index, name)
                     for index, name, _, _ in QUALIFICATION_HELPERS)
    extended = bytearray(original[:root_end] + extra + original[root_end:])
    struct.pack_into("<Q", extended, 16, 55)
    struct.pack_into("<2Q", extended, 96, len(extended), len(extended))
    start = 256 + (55 + 60) * 384
    replaced = {alias: 0 for _, _, alias, _ in QUALIFICATION_HELPERS}
    for i in range(907):
        at = start + i * 288
        kind, role = struct.unpack_from("<2Q", extended, at)
        size = struct.unpack_from("<Q", extended, at + 24)[0]
        alias = bytes(extended[at + 160:at + 160 + size])
        for added, _, expected_alias, predecessor in QUALIFICATION_HELPERS:
            if kind == 0 and role == predecessor and alias == expected_alias.encode("ascii"):
                struct.pack_into("<Q", extended, at + 8, added)
                replaced[expected_alias] += 1
    if not all(replaced.values()):
        raise ValueError("missing complete qualification compiler bindings")
    result = bytes(extended)
    if original_qualification_recipe(result) != original:
        raise AssertionError("qualification helper extension lost original topology")
    return result



def normalize_bundle_recipe(path):
    raw = bytearray(path.read_bytes())
    if raw[:8] != b"HIAQBT01":
        raise ValueError("closed bundle recipe magic")
    count = struct.unpack_from("<Q", raw, 16)[0]
    seen = set()
    for i in range(count):
        at = 256 + 384 * i
        name_n = struct.unpack_from("<Q", raw, at + 8)[0]
        name = bytes(raw[at + 64:at + 64 + name_n]).decode("ascii")
        index = int(name.split("-")[1])
        if index in TOP_ROOTS:
            if struct.unpack_from("<Q", raw, at + 24)[0] != 0:
                raise ValueError("bootstrap root must be a tool file")
            target = TOP_ROOTS[index].encode("ascii")
            struct.pack_into("<Q", raw, at + 16, len(target))
            raw[at + 192:at + 384] = target.ljust(192, b"\0")
            seen.add(index)
    if seen != set(TOP_ROOTS):
        raise ValueError("missing bootstrap root from bundle recipe")
    raw = qualification_helper_recipe(bytes(raw))
    if raw != path.read_bytes():
        path.write_bytes(raw)
    return raw


def phase_sources(raw):
    nr, np = struct.unpack_from("<2Q", raw, 16)
    start = 256 + nr * 384
    result = []
    for i in range(np):
        at = start + i * 384
        n = struct.unpack_from("<Q", raw, at + 176)[0]
        path = raw[at + 256:at + 256 + n].decode("ascii")
        if not path or path.startswith("/") or ".." in path.split("/"):
            raise ValueError("phase source path")
        result.append(path)
    if len(result) != 60 or len(set(result)) != 60:
        raise ValueError("the complete source-bound sixty phase set is required")
    return result


class Build:
    def __init__(self, root, plan_prefix=PLANS):
        self.root = Path(root)
        self.plan_prefix = plan_prefix
        self.stages = []
        self.publications = []
        self.by_publication = {}

    def stage(self, name):
        s = Stage(self, len(self.stages), name)
        self.stages.append(s)
        return s

    def finish(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        source_paths = set()
        rows = []
        for stage in self.stages:
            packed = stage.p.pack()
            path = self.plan_prefix + f"{stage.index:02d}-{stage.name}.hiacases"
            (self.root / path).write_bytes(packed)
            if len(stage.bindings) > 64:
                raise ValueError((stage.name, "more than sixty-four stage imports"))
            source_paths.update(b["source"] for b in stage.bindings if b["kind"] == 1)
            source_paths.add(path)
            rows.append({
                "id": stage.index, "name": stage.name, "plan": path,
                "plan_sha256": sha256(packed).hexdigest(), "plan_bytes": len(packed),
                "nodes": len(stage.p.nodes), "bindings": stage.bindings,
                "publication_start": stage.publication_start,
                "publication_count": len(stage.publications),
                "publications": stage.publications,
                "peak_handle": stage.p.next_id - 1,
            })
        result = {
            "schema": "hepta.hia.native-cold-toolchain-build.v1",
            "scope": "immutable construction topology; qualification is separate",
            "bootstrap": list(BOOTSTRAP), "stages": rows,
            "publications": self.publications,
            "source_paths": sorted(source_paths | {AUTHORITY, RECIPE, BUNDLE_RECIPE}),
            "target_compiler_required": False,
            "maximum_stage_imports": max(len(s.bindings) for s in self.stages),
            "total_nodes": sum(len(s.p.nodes) for s in self.stages),
        }
        (directory / "build-plan.json").write_text(json.dumps(result, indent=2) + "\n")
        return result


class Stage:
    def __init__(self, build, index, name):
        self.build = build
        self.index = index
        self.name = name
        self.p = Plan()
        self.bindings = []
        self.bound = {}
        self.flats = {}
        self.tools = {}
        self.publications = []
        self.publication_start = len(build.publications)
        self.bind("fast", 0, 5)
        self.bind("cold", 0, 6)

    def bind(self, alias, kind, index=0, source=None):
        key = (kind, source if kind == 1 else index)
        if key in self.bound:
            return self.bound[key]
        encoded = alias.encode("ascii")
        if not encoded or len(encoded) > 95:
            raise ValueError("stage import alias")
        if any(x["alias"] == alias for x in self.bindings):
            raise ValueError("duplicate stage alias")
        row = {"alias": alias, "kind": kind, "index": index}
        if source is not None:
            row["source"] = source
        self.bindings.append(row)
        h = self.p.imported(alias)
        self.bound[key] = h
        return h

    def boot(self, index):
        return self.bind("bootstrap-" + str(index), 0, index)

    def source(self, path):
        for b in self.bindings:
            if b["kind"] == 1 and b["source"] == path:
                return self.bound[(1, path)]
        return self.bind("source-" + str(len(self.bindings)), 1, source=path)

    def prior(self, name):
        i = self.build.by_publication[name]
        if i >= self.publication_start:
            raise ValueError("a stage import must precede its publications")
        return self.bind(name, 2, i)

    def semantic_roots(self):
        if self.index == 0:
            self.A, self.R, self.G = self.boot(0), self.boot(1), self.boot(3)
            self.seeds = {"v1": self.boot(2)}
        else:
            self.A, self.R, self.G = (
                self.prior(COLD_ASSEMBLY), self.prior(BOOTSTRAP[1]),
                self.prior(BOOTSTRAP[3]),
            )
            self.seeds = {"v1": self.prior(BOOTSTRAP[2])}
        return self

    def seed(self, profile):
        if profile not in self.seeds:
            self.seeds[profile] = self.prior("tmp-seed-" + profile)
        return self.seeds[profile]

    def profile(self, role):
        path = self.build.root / (BOOT + role + ".hepta")
        text = path.read_text()
        div = "int.div" in text or "int.rem" in text
        bulk = "buffer.move_within" in text
        word = "buffer.store.u64.le" in text or "buffer.store.u64.be" in text
        endian = "buffer.load.u64.be" in text or "buffer.store.u64.be" in text
        if endian:
            if div or bulk:
                raise ValueError((role, "no combined endian/div/bulk constructor declared"))
            return "cold-endian"
        if word:
            if div:
                raise ValueError((role, "no combined word/div constructor declared"))
            return "cold-bulk-word" if bulk else "word"
        return "div-bulk" if div and bulk else "div" if div else "cold-bulk" if bulk else "v1"

    def operational_profile(self, role):
        profile = self.profile(role)
        expected = OPERATIONAL_PROFILES.get(role)
        if expected is None:
            return profile
        if profile != expected:
            raise ValueError("source requirements differ for fixed cold operational profile: " + role)
        return "cold-bulk-word"

    def core(self, role):
        source = self.source(BOOT + role + ".hepta")
        return call(self.p, self.A, source, argv=("hia-seed-assembly", "--agent-compact"),
                    label=role + ":actual-source-to-Core")

    def projected(self, core, entry="f0"):
        left = self.p.literal(b"[")
        right = self.p.literal(b"," + json.dumps(entry).encode("ascii") + b",1]")
        wire = self.p.concat(left, core, right)
        result = call(self.p, self.R, wire, label=entry + ":actual-Core-to-reference-wire")
        self.p.drop(left, right, wire)
        return result

    def flat(self, role, profile=None):
        profile = self.operational_profile(role) if profile is None else profile
        key = (role, profile)
        if key in self.flats:
            return self.flats[key]
        core = self.core(role)
        projected = self.projected(core)
        flat = call(self.p, self.seed(profile), projected,
                    label=role + ":independent-" + profile + "-machine-emission")
        self.p.drop(core, projected)
        self.flats[key] = flat
        return flat

    def frontend_history_pair(self, role, profile):
        """Emit historical bootstrap and current derived source lanes separately."""
        row = FRONTEND_SOURCE_HISTORY[role]
        raw = (self.build.root / (BOOT + role + '.hepta')).read_bytes()
        historical, historical_function = frontend_source_predecessor(raw, role)
        p = self.p
        current = self.source(BOOT + role + '.hepta')
        observed = p.sha256(current)
        expected = p.literal(bytes.fromhex(row['current_sha256']))
        p.compare(observed, expected, label=role + ':complete-current-source-identity')
        p.drop(observed, expected)
        start = row['offset']
        end = start + row['current_function_bytes']
        prefix = p.slice(current, 0, start)
        function = p.literal(historical_function, label=role + ':historical-function-source')
        suffix = p.slice(current, end, len(raw)-end)
        predecessor = p.concat(prefix, function, suffix, label=role + ':source-predecessor-from-current')
        observed = p.sha256(predecessor)
        expected = p.literal(bytes.fromhex(row['historical_sha256']))
        p.compare(observed, expected, label=role + ':complete-historical-source-identity')
        p.drop(prefix, function, suffix, observed, expected)
        core = call(p, self.A, predecessor, argv=('hia-seed-assembly', '--agent-compact'),
                    label=role + ':historical-source-to-Core')
        p.drop(predecessor)
        projected = self.projected(core)
        original = call(p, self.seed(profile), projected,
                        label=role + ':independent-' + profile + '-machine-emission')
        p.drop(core, projected)
        current_core = self.core(role)
        current_projected = self.projected(current_core)
        cached = call(p, self.seed('cold-bulk-word'), current_projected,
                      label=role + ':derived-current-frontend-machine-emission')
        p.drop(current_core, current_projected)
        self.flats[(role, profile)] = original
        return original, cached

    def frontend_pair(self, role, profile):
        """Emit bootstrap and derived frontends from explicitly admitted source views.

        Reviewed source successors reconstruct a completely pinned predecessor
        for the historical root, then independently project the current source
        for the derived frontend. Other roles retain their original single
        projection. Every native emission keeps its receipt and full journal.
        """
        if role not in (*FRONT, PROJECTOR_FRONT) or any(key[0] == role for key in self.flats):
            raise ValueError("dual frontend emission requires one fresh frontend source")
        if role in FRONTEND_SOURCE_HISTORY:
            return self.frontend_history_pair(role, profile)
        core = self.core(role)
        projected = self.projected(core)
        original = call(self.p, self.seed(profile), projected,
                        label=role + ":independent-" + profile + "-machine-emission")
        cached = call(self.p, self.seed("cold-bulk-word"), projected,
                      label=role + ":derived-cold-frontend-machine-emission")
        self.p.drop(core, projected)
        self.flats[(role, profile)] = original
        return original, cached

    def framed(self, image, magic, pieces, label, extra=()):
        prefix = self.p.literal(magic)
        lengths = [self.p.length(h) for h in pieces]
        wire = self.p.concat(prefix, *lengths, *extra, *pieces, label=label + ":actual-lengths")
        result = call(self.p, image, wire, label=label)
        self.p.drop(prefix, *lengths, wire)
        return result

    def wrap(self, flat, label):
        return self.framed(self.G, b"HIAFLT01", [flat], label)

    def tool(self, role, profile=None):
        if role not in self.tools:
            self.tools[role] = self.wrap(self.flat(role, profile), role + ":native-filter-pack")
        return self.tools[role]

    def packed(self, role, packer, magic, companions=(), profile=None):
        body = self.flat(role, profile)
        parts = [body, *companions]
        return self.framed(self.tool(packer), magic, parts, role + ":native-product-pack")

    def publish(self, handle, name, path=None, executable=True, maximum=64 << 20):
        if name in self.build.by_publication or len(name.encode("ascii")) > 63:
            raise ValueError("publication name must be globally unique and bounded")
        if path is not None and (len(path.encode("ascii")) > 191 or path.startswith("/")
                                or any(x in ("", ".", "..") for x in path.split("/"))):
            raise ValueError("publication relative install path")
        row = {"name": name, "path": "" if path is None else path,
               "mode": 0o500 if executable else 0o400,
               "flags": 0 if path is None else 1, "max_bytes": maximum}
        if path and any(x["path"] == path for x in self.build.publications):
            raise ValueError("duplicate installed target")
        self.p.publish(handle, name)
        self.build.by_publication[name] = len(self.build.publications)
        self.build.publications.append(row)
        self.publications.append(row)

    def publish_root(self, handle, index, name, executable=True):
        target = root_path(index, name)
        pub = TOP_ROOTS.get(index, artifact(index, name))
        self.publish(handle, pub, target, executable=executable)

    def generic_root(self, index, name, role):
        if role in ("cold_export_linker", "elf_shared_linker"):
            image = self.framed(self.tool("direct_shared_linker_filter_packer"),
                                 b"HIADSL01", [self.flat(role)],
                                 role + ":qualified-64MiB-linker-transport")
            self.tools[role] = image
        else:
            image = self.tool(role)
        self.publish_root(image, index, name)
        return image


def stage_semantic(build):
    s = build.stage("semantic-roots").semantic_roots()
    p = s.p
    generic = s.wrap(s.flat("native_filter_packer", "v1"), "self-rebuild-generic-filter")
    p.compare(generic, s.G, label="bootstrap-generic-filter-entire-image-equality")
    s.G = generic
    seedpack = s.tool("seed_backend_filter_packer", "v1")
    for profile, source in PROFILE_SOURCE.items():
        body = s.flat(source, "v1")
        image = s.framed(seedpack, b"HIAFLT01", [body], "rebuild-seed-" + profile)
        if profile == "v1":
            p.compare(image, s.boot(2), label="bootstrap-v1-entire-image-equality")
            s.seeds["v1"] = image
            s.publish(image, BOOTSTRAP[2], BOOTSTRAP[2])
        elif profile == "owned":
            s.seeds[profile] = image
            s.publish_root(image, 43, "general_backend")
            s.publish(image, "tmp-seed-owned")
        else:
            s.seeds[profile] = image
            s.publish(image, "tmp-seed-" + profile)
    s.publish(generic, BOOTSTRAP[3], BOOTSTRAP[3])
    pairs = [s.frontend_pair(role, "word" if role.startswith("seed_front_bulk/") else "v1")
             for role in FRONT]
    front = [pair[0] for pair in pairs]
    cached_front = [pair[1] for pair in pairs]
    offset_words = []
    for i in range(6):
        prefix = p.concat(*front[3:3+i]) if i else p.literal(b"")
        n = p.length(prefix)
        offset_words.append(p.number(n, 48, maximum=64 << 20))
        p.drop(prefix, n)
    inner = p.concat(*offset_words, *front[3:])
    sections = [*front[:3], inner]
    assembler = s.framed(s.tool("seed_backend_assembly_packer", "v1"),
                         b"HIASBA01", sections, "self-rebuild-assembly")
    p.compare(assembler, s.boot(0), label="bootstrap-assembly-entire-image-equality")
    s.publish(assembler, BOOTSTRAP[0], BOOTSTRAP[0])
    projector_front, qualification_projector_front = s.frontend_pair(PROJECTOR_FRONT, "word")
    projector_packer = s.tool("evaluate_reference_wire_filter_packer", "v1")
    projector = s.framed(projector_packer, b"HIAEPF01", [projector_front],
                         "self-rebuild-projector")
    p.compare(projector, s.boot(1), label="bootstrap-projector-entire-image-equality")
    s.publish(projector, BOOTSTRAP[1], BOOTSTRAP[1])
    p.drop(*offset_words, inner)
    # All original root publications and byte equality checks remain above.
    # The separately named derived tools are construction/qualification helpers;
    # neither is installed under an original bootstrap root identity.
    cached_offsets = []
    for i in range(6):
        prefix = p.concat(*cached_front[3:3+i]) if i else p.literal(b"")
        n = p.length(prefix)
        cached_offsets.append(p.number(n, 48, maximum=64 << 20))
        p.drop(prefix, n)
    cached_inner = p.concat(*cached_offsets, *cached_front[3:])
    cached = s.framed(s.tool("seed_backend_assembly_packer", "v1"),
                      b"HIASBA01", [*cached_front[:3], cached_inner],
                      "derive-cached-construction-assembly")
    s.publish(cached, COLD_ASSEMBLY)
    s.publish_root(cached, 53, "qualification_assembly")
    qualification_projector = s.framed(
        projector_packer, b"HIAEPF01", [qualification_projector_front],
        "derive-qualification-projector")
    s.publish_root(qualification_projector, 54, "qualification_projector")
    p.drop(*cached_offsets, cached_inner, *cached_front, qualification_projector_front)


def cold_sha(s):
    fallback = s.flat("cold_sha256_stream", "word")
    # Preserve the complete original independent construction as a control.
    original_fast = s.flat("cold_sha256_nonalias_rolling", "cold-endian-shift")
    previous_fast = s.flat("cold_sha256_nonalias_rolling", "cold-sha")
    fast = s.flat("cold_sha256_nonalias_rolling", "cold-direct")
    image = s.framed(s.tool("cold_sha256_alias_packer", "word"),
                    b"HIASHA01", [fallback, fast],
                    "cold-SHA-exact-alias-dispatch-and-independent-policies")
    return image


def stage_orchestration(build, entry=True):
    s = build.stage("orchestration").semantic_roots()
    p = s.p
    sha = cold_sha(s)
    s.publish(sha, "tmp-cold-sha256-flat", executable=False)
    items = (
        ("cold_qualification_driver", "cold_qualification_driver_packer", b"HIAQDP01", 0, "driver"),
        ("subprocess", "subprocess_packer", b"HIASUPK1", 2, "fast"),
        ("cold_replay_owner", "cold_replay_owner_packer", b"HIACOP01", 3, "cold"),
        ("cold_master_archive", "cold_master_archive_packer", b"HIAQAP01", 1, "archive"),
    )
    for role, packer, magic, index, name in items:
        image = s.packed(role, packer, magic, () if index in (2,3) else (sha,))
        if index in (0,2,3):
            boot_index = {0:4, 2:5, 3:6}[index]
            p.compare(image, s.boot(boot_index), label="bootstrap-" + name + "-entire-image-equality")
        s.publish_root(image, index, name)
    master = s.packed("cold_master", "cold_master_packer", b"HIAQMP01", (sha,))
    s.publish(master, "hia-cold-master", "hia-cold-master")
    exporter = s.packed("cold_source_export", "cold_qualification_driver_packer", b"HIAQDP01", (sha,))
    s.publish(exporter, "hia-cold-source-export", "hia-cold-source-export")
    transport = s.tool("cold_descriptor_filter_packer")
    for role, pub in (("cold_plan_inventory","tmp-plan-inventory"),
                      ("cold_descriptor_compose","tmp-descriptor-compose"),
                      ("cold_cli_bind","tmp-cli-bind")):
        image = s.framed(transport, b"HIAQPF01", [s.flat(role)], role + ":bounded-transport")
        s.publish(image, pub)
    s.publish(s.flat("cold_cli"), "tmp-cold-cli-policy", executable=False)
    s.publish(s.tool("cold_cli_packer"), "tmp-cold-cli-packer")
    s.publish(s.tool("source_contract_generate"), "hia-source-contract", "hia-source-contract")
    s.publish(s.tool("source_contract_manifest", "v1"),
              "hia-source-contract-manifest", "hia-source-contract-manifest")
    refusal = s.flat("cold_build_refusal", "v1")
    gate = s.packed("source_release_cold_admit", "source_build_packer", b"HIASBL01",
                    (refusal, refusal))
    s.publish(gate, "hia-cold-report-admit", "hia-cold-report-admit")
    if entry:
        s.publish(s.flat("cold_build_entry"), "tmp-build-entry-policy", executable=False)
        s.publish(s.tool("cold_build_entry_packer"), "tmp-build-entry-packer")
        s.publish(s.flat("cold_source_bootstrap_entry", "cold-bulk-word"),
                  "tmp-source-bootstrap-entry-policy", executable=False)
        s.publish(s.tool("cold_source_bootstrap_entry_packer", "v1"),
                  "tmp-source-bootstrap-entry-packer")


def stage_tools(build):
    s = build.stage("native-tools").semantic_roots()
    p = s.p
    for index, name, role in GENERIC_ROOTS:
        s.generic_root(index, name, role)
    fault = s.packed("cold_cli_fault", "cold_replay_owner_packer", b"HIACOP01")
    s.publish_root(fault, 51, "fault")
    packet_packer = s.tool("cold_export_reference_filter_packer")
    for index, name, role in (
        (6, "reference_packet", "cold_export_reference_prepare"),
        (32, "reference_packet_30m", "cold_export_reference_prepare_30m"),
    ):
        image = s.framed(packet_packer, b"HIAVMP01", [s.flat(role)], name + ":pack")
        s.publish_root(image, index, name)
    empty = p.literal(b"")
    observer = call(p, s.tool("native_observer_packer"), empty, label="flat-observer-fixed-native-image")
    s.publish_root(observer, 9, "observer")
    object_packer = s.tool("linked_observer_packer")
    s.publish_root(object_packer, 31, "linked_packer_root")
    native_linker = s.tool("cold_observer_linker")
    for index, name, role, packer in (
        (11, "linked_observer", "linked_observer_policy", "linked_observer_packer"),
        (49, "allocator_observer", "cold_allocator_observer", "cold_allocator_observer_packer"),
        (52, "export_observer", "cold_export_observer", "cold_export_packer"),
    ):
        obj = call(p, s.tool(packer), s.flat(role), label=role + ":actual-ET_REL")
        image = call(p, native_linker, obj, label=role + ":native-ELF-link")
        p.drop(obj)
        s.publish_root(image, index, name)
    s.publish_root(s.flat("cold_allocator_witness"), 46, "allocator_policy", executable=False)
    p.drop(empty)


def stage_vms(build):
    s = build.stage("complete-vms").semantic_roots()
    p = s.p
    vm_backend = s.seed("vm")
    linker = s.tool("cold_reference_kernel_linker", "v1")
    packer = s.tool("owned_reference_cli_packer", "v1")
    for index, name, role in (
        (7, "vm", "owned_reference"),
        (33, "vm_30m", "cold_export_reference_vm"),
    ):
        core = s.core(role)
        flats = []
        for entry, mode in (("f0", 3), ("f3", 7)):
            projected = s.projected(core, entry)
            p.word(projected, 0, int.from_bytes(b"HIAERW02", "little"))
            p.word(projected, 56, 0)
            head = p.literal(b"HIAVMR01")
            fields = p.slice(projected, 8, 48)
            arity = p.literal(q(mode))
            body = p.slice(projected, 64)
            wire = p.concat(head, fields, arity, body)
            obj = call(p, vm_backend, wire, label=role + "-" + entry + ":independent-machine-object")
            link_head = p.literal(b"HIAVLK01" + q(mode))
            obj_n = p.length(obj)
            link_request = p.concat(link_head, obj_n, obj)
            linked = call(p, linker, link_request, label=role + "-" + entry + ":closed-native-link")
            flats.append(linked)
            p.drop(projected, head, fields, arity, body, wire, obj, link_head, obj_n, link_request)
        joined = p.concat(*flats)
        prefix = p.literal(b"HIAOPK01")
        size = p.length(joined)
        run_offset = p.length(flats[0])
        wire = p.concat(prefix, size, run_offset, joined)
        image = call(p, packer, wire, label=role + ":complete-native-VM-pack")
        s.publish_root(image, index, name)
        p.drop(core, *flats, joined, prefix, size, run_offset, wire)


def stage_inventories(build, sources):
    for group in range(2):
        s = build.stage("inventories-" + str(group))
        p = s.p
        inventory = s.prior("tmp-plan-inventory")
        records = []
        for path in sources[group * 30:group * 30 + 30]:
            plan = s.source(path)
            record = call(p, inventory, plan, label=path + ":actual-native-plan-inventory")
            records.extend((p.length(record), record))
        header = p.literal(b"HIAQPB01" + q(30))
        bundle = p.concat(header, *records)
        s.publish(bundle, "tmp-plan-inventory-" + str(group), executable=False)
        p.drop(header, *records, bundle)


def stage_binding(build, entry=True):
    s = build.stage("descriptor-and-entries")
    p = s.p
    first = s.prior("tmp-plan-inventory-0")
    last = s.prior("tmp-plan-inventory-1")
    header = p.literal(b"HIAQPB01" + q(60))
    tails = [p.slice(x, 16) for x in (first,last)]
    plans = p.concat(header, *tails)
    source_map = s.bind("captured-source-manifest", 3)
    tool_map = s.bind("installed-tool-manifest", 4)
    inventory = call(p, s.prior("hia-source-contract-manifest"), source_map,
                     label="actual-source-manifest-to-contract-inventory")
    metadata = s.source("docs/HIA_NATIVE_SELFHOST_METADATA.json")
    zero_contract = p.literal(bytes(8))
    contract = s.framed(s.prior("hia-source-contract"), b"HIASCG01",
                        [metadata, inventory], "native-frozen-source-contract",
                        extra=(zero_contract,))
    frozen_contract = s.source("docs/HIA_SELFHOST_CORE_SUPPORT.json")
    p.compare(contract, frozen_contract,
              label="frozen-source-contract-must-match-actual-captured-source")
    p.drop(inventory, zero_contract, contract)
    recipe = s.source(BUNDLE_RECIPE)
    inputs = [recipe, source_map, tool_map, plans]
    magic = p.literal(b"HIAQCA01")
    lengths = [p.length(x) for x in inputs]
    zero = p.literal(bytes(24))
    wire = p.concat(magic, *lengths, zero, *inputs)
    descriptor = call(p, s.prior("tmp-descriptor-compose"), wire, label="actual-source-tool-plan-descriptor")
    s.publish(descriptor, "cold-bundle.hiadat", "cold-bundle.hiadat", executable=False)
    p.drop(header, *tails, plans, magic, *lengths, zero, wire)
    master = s.prior("hia-cold-master")
    owner = s.prior(BOOTSTRAP[6])
    exporter = s.prior("hia-cold-source-export")
    policy = s.prior("tmp-cold-cli-policy")
    sha = s.prior("tmp-cold-sha256-flat")
    parts = [descriptor, master, owner, exporter, policy, sha]
    prefix = p.literal(b"HIAQBC01")
    lengths = [p.length(x) for x in parts]
    zero = p.literal(bytes(8))
    binding = p.concat(prefix, *lengths, zero, *parts)
    packet = call(p, s.prior("tmp-cli-bind"), binding, label="actual-four-pin-CLI-binding")
    cli = call(p, s.prior("tmp-cold-cli-packer"), packet, label="public-native-cold-CLI-pack")
    s.publish(cli, "hia-cold", "hia-cold")
    p.drop(prefix, *lengths, zero, binding, packet, cli)
    if entry:
        authority = s.source(AUTHORITY)
        build_recipe = s.source(RECIPE)
        pin_inputs = [authority, build_recipe, *[s.boot(i) for i in range(7)]]
        pins = [p.sha256(x) for x in pin_inputs]
        build_policy = s.prior("tmp-build-entry-policy")
        prefix = p.literal(b"HIAQBE01")
        lengths = [p.length(x) for x in (build_policy,sha)]
        packet = p.concat(prefix, *lengths, *pins, build_policy, sha)
        image = call(p, s.prior("tmp-build-entry-packer"), packet, label="actual-nine-pin-build-entry-pack")
        running = s.bind("captured-build-entry", 5)
        p.compare(image, running, label="public-build-entry-source-rebuild-entire-image")
        s.publish(image, "hia-cold-build", "hia-cold-build")
        p.drop(prefix, *lengths, *pins, packet, image)
        post_recipe = s.source(POST_RECIPE)
        post_pin_inputs = [authority, post_recipe, *[s.boot(i) for i in range(7)]]
        pins = [p.sha256(x) for x in post_pin_inputs]
        post_policy = s.prior("tmp-source-bootstrap-entry-policy")
        prefix = p.literal(b"HIASBP01")
        lengths = [p.length(x) for x in (post_policy,sha)]
        packet = p.concat(prefix, *lengths, *pins, post_policy, sha)
        image = call(p, s.prior("tmp-source-bootstrap-entry-packer"), packet,
                     label="actual-nine-pin-source-bootstrap-entry-pack")
        s.publish(image, "hia-source-bootstrap", "hia-source-bootstrap")
        p.drop(prefix, *lengths, *pins, packet, image)


def encode_metadata(root, result, sources, recipe_path=RECIPE):
    paths = sorted(set(sources) | set(result["source_paths"]))
    if not 1 <= len(paths) <= 4096:
        raise ValueError("source authority count")
    for path in paths:
        b = path.encode("ascii")
        if not 1 <= len(b) <= 4095 or path.startswith("/") or any(x in ("", ".", "..") for x in path.split("/")):
            raise ValueError(("source authority path",path))
        if path not in (AUTHORITY, RECIPE, POST_RECIPE) and not (root / path).is_file():
            raise ValueError(("authority input is absent",path))
    authority = bytearray(b"HIATBS01" + q(1, len(paths), 0))
    for path in paths:
        b = path.encode("ascii")
        authority += q(len(b)) + b + bytes((-len(b)) % 8)
    indices = {path: i for i,path in enumerate(paths)}
    bindings = []
    stages = []
    for stage in result["stages"]:
        start = len(bindings)
        for row in stage["bindings"]:
            index = indices[row["source"]] if row["kind"] == 1 else row["index"]
            alias = row["alias"].encode("ascii")
            bindings.append(q(len(alias),row["kind"],index,0)+alias.ljust(96,b"\0"))
        stages.append(q(stage["id"],indices[stage["plan"]],start,len(stage["bindings"]),
                        stage["publication_start"],stage["publication_count"],0,0))
    publications = []
    for row in result["publications"]:
        name, path = row["name"].encode("ascii"),row["path"].encode("ascii")
        publications.append(q(len(name),len(path),row["mode"],row["flags"],row["max_bytes"],0,0,0)+
                            name.ljust(64,b"\0")+path.ljust(192,b"\0"))
    stage_off = 128
    bind_off = stage_off + 64 * len(stages)
    pub_off = bind_off + 128 * len(bindings)
    size = pub_off + 320 * len(publications)
    header = b"HIATBR01"+q(1,len(stages),len(bindings),len(publications),len(paths),
                           stage_off,bind_off,pub_off,size)+bytes(48)
    if len(header) != 128:
        raise AssertionError("build recipe header")
    recipe = header+b"".join(stages+bindings+publications)
    if len(recipe) != size:
        raise AssertionError("build recipe extent")
    (root / AUTHORITY).write_bytes(authority)
    (root / recipe_path).write_bytes(recipe)
    return {"sources":len(paths),"authority_bytes":len(authority),
            "authority_sha256":sha256(authority).hexdigest(),
            "recipe_bytes":len(recipe),"recipe_sha256":sha256(recipe).hexdigest()}


def generate(root=ROOT, entry=True):
    root = Path(root)
    recipe = normalize_bundle_recipe(root / BUNDLE_RECIPE)
    build = Build(root)
    stage_semantic(build)
    stage_orchestration(build, entry=entry)
    stage_tools(build)
    stage_vms(build)
    stage_inventories(build, phase_sources(recipe))
    stage_binding(build, entry=entry)
    if len(build.stages) != 7:
        raise AssertionError("seven construction stages")
    return build.finish(root / PLANS)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,default=ROOT)
    ap.add_argument("--without-entry",action="store_true",
                    help="development component plans only; never a public build closure")
    ap.add_argument("--authority",type=Path,
                    help="final reviewed JSON path list; all listed files must actually exist")
    args = ap.parse_args()
    result = generate(args.source,entry=not args.without_entry)
    if args.authority:
        data = json.loads(args.authority.read_text())
        paths = data if isinstance(data,list) else data["paths"]
        result["metadata"] = encode_metadata(args.source,result,paths)
    print(json.dumps({key:result[key] for key in ("maximum_stage_imports","total_nodes")}))
    print(json.dumps([{"stage":x["name"],"imports":len(x["bindings"]),
                       "nodes":x["nodes"],"publications":x["publication_count"],
                       "bytes":x["plan_bytes"]} for x in result["stages"]]))

if __name__ == "__main__":
    main()
