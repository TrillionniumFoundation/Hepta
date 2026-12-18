"""The current1913 interface is registered but cannot borrow old qualifications."""
from __future__ import annotations

import ast
from hashlib import sha256
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_composition_ordinary_profile as current

ROOT = Path(__file__).resolve().parents[1]
ENTRY_INVERSES = json.loads("{\"tools/hia_native_final_proof_consumer_prepare.py\":{\"before\":{\"bytes\":60957,\"sha256\":\"74b8012ee9936412b9df869e406ec7fe9a6a92db55990ceeac41abe19ed8c96b\",\"git_blob\":\"5afc800a99def7d78993403328e908f37e578f57\"},\"edits\":[[\"\\ndef run_borrowed(root=ROOT, *, suite=\\\"borrowed\\\"):\",\"\\ndef prepare_current_composition(root=ROOT, *, write=False):\\n    \\\"\\\"\\\"Explicit registered current1913 entry; absent complete bindings refuse.\\\"\\\"\\\"\\n    from tools import hia_current_composition_ordinary_profile as composition\\n    return composition.prepare(root, write=write)\\n\\n\\ndef run_borrowed(root=ROOT, *, suite=\\\"borrowed\\\"):\"],[\"    parser.add_argument(\\\"--suite\\\", choices=(\\\"borrowed\\\",))\\n\",\"    parser.add_argument(\\\"--suite\\\", choices=(\\\"borrowed\\\",))\\n    parser.add_argument(\\\"--native-source-profile\\\",\\n                        choices=(\\\"native-current-composition-1913-v1\\\",))\\n\"],[\"    result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)\\n\",\"    require(not (args.native_source_profile and args.suite),\\n            \\\"current composition selection cannot run a historical suite\\\")\\n    if args.native_source_profile:\\n        result = prepare_current_composition(args.root, write=args.write)\\n    else:\\n        result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)\\n\"]]},\"tools/verify_hia_current_constructor_components.py\":{\"before\":{\"bytes\":9788,\"sha256\":\"32c1ceaf82777060bd2d5e28f6005464a9dbd619bea0328afebc41d53fad45de\",\"git_blob\":\"105a77a081f22436ad79f19a2a1aaff48fc6d6dc\"},\"edits\":[[\"    parser.add_argument(\\\"--native-input-profile\\\", choices=binding.NATIVE_INPUT_PROFILES,\\n\",\"    parser.add_argument(\\\"--native-input-profile\\\", choices=(*binding.NATIVE_INPUT_PROFILES,\\n                        \\\"current-composition-1913-post-release-and-publication-v1\\\"),\\n\"],[\"    run(args)\\n\",\"    if args.native_input_profile == \\\"current-composition-1913-post-release-and-publication-v1\\\":\\n        from tools import hia_current_composition_ordinary_profile as composition\\n        composition.component(args)\\n    else:\\n        run(args)\\n\"]]}}")
REGISTRATION_NAMES = (current.DOCUMENT, "tests/test_hia_current_composition_ordinary_profile.py", current.SELF)

# Complete original report and binary manifest from normal run 49470703658.
# Public custody: 89e53c08b0a8d448737a577cafcaa64cec15943d, native-df7-normal-prepare-actions-38b4.
NORMAL_MANIFEST_ORIGINALS_B64 = (
    b"H4sIAAAAAAACA+y92ZbiyLIt+i/7lXsPahCg84ZQgwSSUI/0BhKglh7U3J+/5qKNCCKCyKq1d1btXGvUiMhMkLwxN5tzurn5//df"
    b"u/lmvTv8n3i/Xv3X//2veb5ein0pcidKOiGU08zBN0FfbMPfJV4cpF6mR7LJZKppka5jtTxHSRSWK1xHy71YxmWCj7w4TJU4KVTH"
    b"DsUoH4r9XuQS/H42kCM1Ymb9qAfvYDrnn+g/KfSzgBDj9dKp33/9e/E0FeiDZ9Bl4FBHbyKeAoIupyW9CAT74Pfp9dThDp7gkqMJ"
    b"U3oTBp5jHYLMPgYRHU2d1skfpBg843hpx/XZ0chKolHvzbsOWiTu722C/yI8fv+9qYPnM1LCxIFC+WWB2pXPzUM1n8hHX+CxaZ/a"
    b"zFZK6q+0tdzPVyMihDG0Tv7KPs4yuxyRwcnP9idDsPNA4G4//YF08gZ2HPT9jUqiZ1P1mIzt/SoQ6BOM3XEqpOGEoMJASAnPpkvP"
    b"KdLzPOmpL9hHD/5ziTT1yyAYlsxMKrGDS4SpS+wPPkHjfqakI8fbzAS7knCsg9rkD5Ij+jkhcPT+vWcsf+F9/v78DCqEvtISTi9m"
    b"Dr+ZpfRCKpPoNqY89jC+0t51pHR2tq3bs0cT5RRMpNgz8ATmM51lOvynbLyJ/DhfERovl7ArH6fBJigYb2U9nfSQfXXezGEGf+8U"
    b"yYQAm3Dw1M9gjhywB7A1MZNOMH+J52jL+nklo1lcysHcxq7T6ogCjFXG70XhAN+joK0M2DzYE3xetxTRsAr4rJT6E3vjZ3by3lZc"
    b"AvrkULiP+jjYP/5bbfPBAPo2YTB4P2o3BmOYvrXJuv0n+Mzem+gpanMwkHDPyN8/C/rAJzMhPcI8pXNBST1HTz30XsELZwPlyXPt"
    b"vTthKvjcYrZC67LXUtkEk1mfePLZ0s/o0i/hefwh+PjvqJ9gEymyET7/uj905BN2CWsUzUkMNrav2znQYS1Zb9cfmufMPsCYH6cO"
    b"tQK7Q+McBzx9/h6M/Sz6pE0rBXMnEvbQP1KurEIxOfjZy5VHPzPA9u9sZg/9OAYTZgFtjWcEldR9Z+V3n7u1JwQ7XcAYwDqGcf/Q"
    b"vndz/8EWUHuZ1bQet16psH75oT9oLIQ0QTYgxxopl/mzZ+TfPoN4eEb07BnncZuQ+sYlDhX6rFLJhay9fdbi8c/8+/GzCc+hsAlB"
    b"E95EymYCTaLneLCWfMJ6+tmzbb0wTtkB1mTdxwjWXQg2n00dBfmoE/ibKhD4EmLD+7V4+S5+mmU0BvO5cXH6eJ5Tv5JNLldYMVfi"
    b"Jf7tuOfvxuH9WvymzTMyOCKbBL8Mfhhsk5AqGCMCrZln756Br5qROrQ7jcG/3ufD7GFKleBKJb5fM8gf5N6388xs6nXHivAc+ekz"
    b"3vT7ua08PONpO87zwdPgM5Xdw3i/G7N39tN/58PPz9qBD6jbI6543HWKjQdj4k70DcznwpuEG3jPya1jr4d837P2HOCzJ4hv4E+U"
    b"936BUMEGVOOXxqqa2jT4ibOPlo3nYzUh0drS8fM49P7aGGQ0Oat96CW+kRLET+bH/VbNJaWYMvWJP/mu34C5oD8Zde97/z/mU1rT"
    b"yeN6gTWU2RlgsRqPgO/dw9h8FiMj8Mdgi4AdwVfMeBqwhRKD30nc2k+lxxozwr/P63kEjCfYmGd8Fj+lTR2TAU/MVvrN90wFrlRM"
    b"t17ncuVSCuvmKivB7zKmOC78Z6dyJpaq4BZevCxk+LwcJ5WSaQV8LlTMJeESGviiHiabFuYJXiSzfCQTUqKYSii/x6cZtFuA2LxC"
    b"GBJsgYT1iDDYBWdP3o0B4NOy9svk47z23j5zxQAu0NG4Hs52VgCetVvvsY2PcA8877r+XII++EKR1r73kzl44q8f41X1boyLwOFh"
    b"Tj2wmTNmg/4BlqWPXt2/XiHH79v+0S/4pB76qwsWeoYxVrBuCMBvAx1ifRjKsVXzEDEWSTdmEkXQYH24uRzbEcxR5lZLyjV7sG5E"
    b"yjM1EtqWyDFXurCWgAOVSpXGcuZFSia2PBPmPnNJhZBJpWJC1RHf+Xi0fngcbBHmRFm7pogrCC/0RZj/BPcysCKTieUqTGXHxd0K"
    b"vQuwaSXnCmFhqiMT8P8C8S2wJ7A9BjiaWLoxcDDWpxTHC2suViG7tKoPc5jZGGBtwPCwHozaJ70bGwVwDOAvo8boa8DjmGtQiHMd"
    b"ARftvSw8+aR2uGHxEj9j8YgiZEN8/6y77+tLYxujeJ2nNSuhWd1WzAmmjE2bkXVb5/X+h+/i7urs3wBjAh/go9lXdkbaOfIRU+AS"
    b"/lsbe4eJID6hZ668DfCjEvnQYGCXwDdOnmCh7+TvPo/Bcw/gZ8J6vSEeRCiIo4TgB6on/i8COz/UGJS0sU8x0ApxwsMC+FToCbDe"
    b"Mvvqo5GdtZRKA2zuY/L7GHv53s3G+RumKdHnVXZJKqxc3r7zJsZ847thvjzkW6IP3CVyVymG+NiT8XnjAz1TiWQBfB8rUqrgxbIj"
    b"Fwqbhl4mZYogt1QzIbxMpABflArBpwqL/nPBruHvKj12TbT2Ekp2RFJlLbDrJa4Y4vAp9qrbS+NB/8v2Fkqc4OBz39vX49qj3NgO"
    b"FeSXBRh7AXwkq5VytSRVQc9cM8llNqFQu6FHhFt5Maw1QjW9yK2CUHZs6LcNPgD+PYPvwdjK8Pfi8jpODP3IYwOki/Bg0wKfw5pK"
    b"bhgv9gmYbwr5gYtecvve/I5BI4irq+Ajx4g+0x0gBgPn7J0Qtx85eqaUeA5+IIfnAPf2IJ65JxfiyohkqECAZ3zURKSPWor4QUtx"
    b"yw+xCuIDXQZ9Bmkl+4v20PHJtBqtGFhPS8TxUGzHhuCHpJJeQxxOR6SEzzLkUwDvkNJuhIUp+Orw9pNkSrBf3CW11fCiw9RjEuMz"
    b"CeFmoqhGWZCiMQD/A1gh3LiPWgbCZE6Q1viJSMFvyKuJsV86L+gjHmEfob3IFyxqrQSeAX4phHms16SHfgI/nCIf8/dqJHWbR5Nb"
    b"m/9oI/9ZbYSSWZFQTA37t2ojCmAa4AOEAvhB7f3W2gj2HUdXjG+1Eew7bUR5mceAj//3aiMYwrZyvKxU0ye/HXftd9BGYD5MsQI+"
    b"D5zK/1YbeT7Pj/zI+lYb+cRWHp6hvaqNoPH+rbSRq1+QzV5L/rWx+kdqI6jfKgvMvQLuF/1Sv/+CNvJjn/JHG/l3ayP476WNwPjH"
    b"YQZ235LZNPViHmzMhee7gG844D1e4pkMYDyZqnmeA1jYlEklQzp7msqOksmOlXsZcCMHeBf6r+Je1UZabmZVbv1dPkL42I2Bj5kW"
    b"6Qlc4VZSBrGK8FiN8hw7UdikAk4WQrsIz0zgey7hxlaB9BmwR2BvTAx9SP5oI+8x0T9BG9Fy2dRwhV22lPex/nNtBJNZDgMs31JZ"
    b"jfyjjdzaC+NifaWL5G4mpQqhJKrZIxRHJmHNUaojRW4G/SIkpH1kCsvh4MOhX9CeGHy3wIdKJsUKK5OqIGIoP0QmRPAVSoY0k5/q"
    b"IoBDKpUVazx6jZG3vj72LQN/TroP+SZX/eITXQGngQ/h+QjpAyj3IPYPVz/uGTjC4cSIgNgW0fl8osMzWh80D8P4oJX0P2gljhw9"
    b"iZcnfwU8G2khsGZnK4a65IDk4BfWI4hlNS/sL/NR3/8sJ0Y8+6Dbzxx4aRI4CiaVF53lPCa0UwaA8+k9PH8F/ap5P3Bj8F38YoY0"
    b"gImXTmq96IB8SgXrs0Q+TMKxHfCQ1cjAjyiGBJn1kFfC40gv8rMUmxv+XvyFdo4I/eSS8sngUmaCUYzNpY5u06aJ24aG2QvNti2D"
    b"ow3D1r1RtqlgDlajfq9ujzewal8L8W3v1e8PYvDfdUwfObVOcAJ+V8fKEWCbAOZUNoJAJc/jPVrBz5Q+IC1pJljrL7SjS9/tRd0f"
    b"mBeIT+eclYm8qucvhc8A/hkbwWJC4CH4xMWk9DcPtv7IycFf85Hn5LVfuD5z5Fzybgw8DJC9kdImGCR/dJ7/tM5jiqRcacW/VOcp"
    b"IPah/d4C6TxytXwYwzf+F41njLRMwLf5O2z5fp8umSIdkkQaDwX9gTkgGeyBx8N4tD764ecc7i03/5Z3+d9z82/zFtxXuTkux/J7"
    b"Xvo4fu/GH/AS4k3Au+Fn6WXFKSg/5Uznz77Jj/x1vv+A63/Ad8VKiWUCMEWhfJsD4f+9/Jy4r4cfaFNoPgjAFQXCA8+1qeC7eX7E"
    b"v8/1rQHzra08PIN4+ozzfCzAn8dT8j7e78aMfv/def7xWVPg4955P+AjByTe6wCv62ZyvadtVcCtCdVc5t9qfeUnOg5x4wfFJxpr"
    b"bZ/AJc7v7f29miH4xtD/kcbJ5WiPTWV70PekkH/N5/wFrccqP+SU/dF6/jdrPeTvpfUEEcp5QfMDnLPw2AD4nxR6ZtIC24vliiuQ"
    b"DqMKeiIDlwX7S1QHaTMWqaA82yrJPTbBXUKPFHRmoLIT4JQvaj0SeHik7/CJIrgtT5CA98oIoxWeuYSx4kg54zA5BpshwLaqJXB6"
    b"F96B9H/EP11cNl3Kc1zAeBz8mckU08//aD3v49Q/QeuxcsCt4Cc0wLDaq1oPLrMQ02KUT9XD/mg9d60HMFPxVZsVQU9VUwMfDTzB"
    b"hPWcgfc2ZUJ1PPhdI2TTjiByZC7aH6xk+Bz45eqcH6MQLtKAU5VNY/DpuFsl0EcXdz9tcwD+sFh4ThH6EGPu8ycCFpFbyMeoLFf9"
    b"yYP52/NgwObR/thFv7DBRwh8hX7OBP74eI7oqvNIZb78lTZNzMP5rJRBoZ8LwKBJ4BTpsP+5FgX+eA+2cNWfFr4QnnNrhAL8zF/X"
    b"Wm7a1eR9vGwdLu96mzO5Qv1RUp8E3oRw5wStmTRHPuMtVpfO3Bzplyv7cM4RSk+zc0wDzFqfnUrEAXqevLR4RtLBHiC+H9WSyZBf"
    b"nfWZHXwPsG2+DAh+EyDszdmswaUyfLaOl4h3f+B4t/yMJzpQvU70Wuf8Ap+cuf8j9vtEl3j0094kjNF+y0X3yGA8qyfP/aDnqiZX"
    b"KAgjRh8/668kWLdPMVydG4X0HhijO+b/vD/3vW+YkzNX+EKfgRhb52bB+vdw+q5vvNMznrTplmPxwKsg9kDMMmVMrrT8cQzfcZ27"
    b"VgY27yHNMrvE0rdcC8Y9hTYAVgJ7gf7AHNBn3Hvh0zAex49nKZ/zyQeOjLDS1xzZ5L7jyJ89o3p4xqscGeK8WCjLf2tuDfDOGPAr"
    b"22vVGd1fn7+Acf0dNJdrmzkcYn7rE668+naubzqCVSjfnWP77BnEwzNePMcGaxGwjPs75dcgLFug89Ny1YM51n5t/RHp4s5duM9y"
    b"cJCNAs8549W/qD3V/OaWy8ffNe8f6E3ILxIyKxPI/n/NTr7jKX+rb/mju/ybdZcPa+t/WHfJuBy4FeFWbu6xGvC+JSYLaE6XpFLB"
    b"nDkWzFkP+GFSqIKVw5ySsgPz7YAtZm6uZHwG/465sYZ7ZlIqjhTBnL+aY1OArSQuweGu6cHcL1sKAX4f7dtXGuBHrkK8zyUUwCxS"
    b"CtimUljg56jN4K/Bhkg541M39lE7KYhdhCIo2f963eVDLPvtdRfwDxylmmIB/J1QX86xqTV1Cn0XfHvrftb+bY7H1/OPsDT0byU+"
    b"2c+WgJPbT/v7dg1ZYKdMjM7vqGaYuRUfQ8yhXMeDtaDHKptQSuZF0D9MjoPQQ/omxCSFTeHvZAzsH1NRjovJR0q1xOU6Z8yKPtGR"
    b"UHuBR2tft9eEtVl+1WaupQga7hIyrrB64iLN1AyhbUgLAr8So/O6YEuCHqPsNVhVmFsF0B8pVggrdysJ2qpVsiClCiu3VIHP5Fj8"
    b"rM0k+Kv9hPiwDw44ycfqM1Cm/5/WXY7I17tO/pBvg8G4gw9h/RziGK72sWJE2MTUqWuBpCOIl/7ABux+zx2B3+taMPd8FOBPK710"
    b"4d8+0wJgHeXfzlfFtZCf/VIrI7jiPA9g8wLMg8ORiolOhyG7ApvKwAc64KNZiMEZzGmM8iPR+dI0PNueksnVMlccpFvrKTqH7kaf"
    b"aGVZEQLu2J9t5ZYjgs5hYH7Gx0Efv44J+MFHPyahv4/B11eA/REXKMHuNv4znfCylwaxGp859iXGtuq+uhmNo5osXp+pnyfyjGZY"
    b"2hL8UDiL9+Bf0iPM5RLlsMxQOwdBCLgJ4j3Da1gomRx8NrMhtiIO+x4v3nMOPmoqdU4XVtf9GXwRT+v2X7GA9UUOxh2zoX1TiB+p"
    b"d/HpT30k4t0f9MkEnc8EDOt//OxEKsGuaxtycOzDv89qX2uXD7npn/bnEXMC76/52xdaB4xrrYOBHw8Wd63gnTbwpE3P/DjCEDJr"
    b"lWC7+Zuc9N/tXJDJUd9wiPKT8wv5t8944JrP60M85Zqkaib/1nwR4E/LXGZ7uRKLxYfztB94q/h3881f5Np1mxHXLj/wjg/5R5/N"
    b"9YMmE/e+yT/61F4edJ3kxfwjDu2lUr9ZzkhLZoEvohjGativrb9/Zs4I8ouKCRgtTohvzpB9Zie/nDPyK75lLqTYo+Y3Ad7mZXTp"
    b"2fQ9b/IzrT8DnABz7yOf4RSIJ1QuOvss8MhfAT9H+2Xw76t08S72PtsHONfQgziOtICbD3qTcyATaq0NLUs3RtwS5ZVDfEb1NOIw"
    b"A57bkk0GPo8wsZfIJnzOtFpKpiS1PbIcrqCz+nGvcGMl8ljgAR9zDqDdiF9I+CX+VFMnOKL2Po2PK1RbsPbPj/vo7/kZ2jfD0LjO"
    b"zpwV4Qt8/oFPXmsVXtfgPb/1c53gid/+fG091ajf7ClU/0ntAtaFwIEvUWLgTaWcWaTCeqFchaES88BpUN6IlCkO4mMcrppLDNAy"
    b"zJEEn9FKt7Jjl3ArxQEelGmVUqWhG/uvahek4nhprVcB13IzsVIddN5Aq1wH1XDhkK4F7VLQXlUOtlQpBNhYzMcKqpsiyIB1UB0V"
    b"l5Iz4K6ZnMuC9qd2ygds9PvnjMiVTwKvAvuywF+IL2sXSuVXKmsBz14W8vKPdnHnwj74ZA3/igurrA9tRFrRsgUcF/iuHSkscOPM"
    b"IlBOmFsxkYfyWdgA1j/y7ai2kVZ5JvQV1QSLkQZtJ0qlZyoLa7ISSzn6ad6ITCnA2+vcn96fM0J/zgj9lTNCdTsP8O9riGc76Vfq"
    b"wtxr6NZ2VOcsXMbkb6gLc3mmeLjOy9txxlEciqflHy3oP6wFYcCFkV76b9WCoG8oj8VH9chw+Xeun2uKxbdcNPpOCxKLb7SgUn5d"
    b"C2oB7vw3a0EttF+s1DXqlt9pQeVvogWhNuMwN4D3uO+0oE/m+pHji99pQZ/Zy8MzuJe1IMBXxe+lBaH9KpTLt0R7hvivrb9/pBZU"
    b"+0VUr0+Jey9ohuLfrQX92Lf80YL+5VpQ9EMtyBTzF3JfLmeJP8ubRVhDSaeA1z/Ua6nCRBVQ/QgF5gHQu+niqmC1UH0YL0b3iMDf"
    b"CagGDDpDlBQK4aUyoaRIH1LRGQ6Uf5JxuOdIYAG15kw90WOgzXYV8O/yoAiOVAgLVxwLV80ghvdRSoz8J5OoDjobgvKjgNcCw4a2"
    b"Af8UWzJhZzCOqL46JTsy5gkyxIhlpTooXyqI1A/6zLfaR4Xu4Zg5XN2m6fnOj/p+jRHErpngrWcwvugOk3N+uXw455eLxyD+UBfn"
    b"MY8vMvFA1S19YfHSGPgPRDSaNTFcMznb0i3t43cd6ZyrBxwE1lzoZsUXdqbg4AvBR6TA76TFF7HsvW70nT+LUN7YzEkRR0Tr7U0+"
    b"3KUG2Lu2gJ07yFddzrY8x0I1F3rMx7vFJ5hXBc1t1ctVM8Gffo98dl5+SaD6dzLbo1TT+kSH+HL+EZZGeerlk3MC0Rz6/7y/b87B"
    b"wXqA9VNpmBwnLS+TC7fiMNXhMzdzMXQ+TzXRWZwE/JCI7uXBZPhPiTXKrevYKqHCJmD/CfhAwO/gO1XWwj+rvYLae9XcPm+v1vqw"
    b"d/W2XkwlC3zioToMmRcrqG6L4JLQphb4YJgHGBPTKhWIP57g5oojExBDIhViryyg81Fy5WbozFeaefAZt+rBWuXjH9eLiV005zAW"
    b"MozNpd7Bja/8uYPop3cQfax5ezs79HA/EMQWoeZzh+lEO9fTLWsN5ZaTM5pIpxmpnbWZn7fvosnc8l8u+pN1cCc2GusScCz1i2eV"
    b"YA3TsV/SomHxCzPhLcP2+AmujG1bYnWbZmxbF01ckmw+OU5X0Kfob9CIXhjHv+u802Od4ssZq9AT0D1ff7Si/yatiFAqdCeA+K/V"
    b"igC3Qf/q8y2E8jvXEzbdb2pdWIT8XT3hz55BPDzjZT6Hcgq0f69WhGpMs/753Mcn9XsexrX4LbSiS5uVOMnlWPtOKyK+qZML88t9"
    b"pxV9Zi8Pz+i9qhVVMI7Yb6YVtRS0NwvtUk2Z+LX198/UisAvtpA+Bni89Z1W9Imd/AWt6Oe+5Y9W9K/WigjZ+J20IsRLg9hzRMwD"
    b"Pus5XOmZdgY2E8qZTMqIBzpepjrAG2EuPcci3IwPFQf+Y8NYjoPYjdH5JOCeGapvp6H7U8iXtSIW/LujIyUI/D2TynUdYz6WWQba"
    b"hM5acC235pMBqo0BNtQjPUGPZQFpFzKpmj5wVhmHNiVuLCJtCVjn/3qtiPiQ5/Lba0UW+GeLUiq0P2RVL2tFlYUpYG+Kie4TlP9o"
    b"Rbf2Qpz/KtcpTiiZ4CFGKLHqoNpSPgnrqaWwbqvOsa2sSnFkGF8e1Z1C54xzBdXKqWQc1iAlx3JLJlCNcVT7G3y245Ieq/30zFN1"
    b"zhdz6/rCf2rN/KdqzaB8KRph1Ivm8HhXNQ3cRApdlBeZAZ/p/1qO0Fn3we75MPc7pR9r6f6i9kQn4HcrGAtJs2lVs3XJTuyFhdG2"
    b"lSj8BONtmwvHVpJajkFtfejTtT2Xu7j/Si0cFP9P6Cz736UJffLca1v/1Bv+T9cbrtwCMFXr31pvGGJMKZs9wOUu9hgTf796w4BT"
    b"yu/4mPY9by+/4+3yy7xdNXsfasQ+/vl9fQWvjiUoX9qDtePtZ6T/KZe6fLZ6tU7Ql1rAA97/gQZAySziaOgu62/ztd5qiP9Dd0vd"
    b"2wwYL/7svGHw3Vw/6lvYd/WUPrOXh2dUL9c8qYDf/MX7y5/www8awQ/0EMCoYiGzLvA0uVSMX1p//8T7pS5+EXhGheo/Wb9mJ9+d"
    b"Qflbfcu7Gkc8DRjCA6xkP5y9+GzfRAKcoGAId4HP2L87+7GAca1rccG/U4+axue1u9JaKwKOd0T89uKD3uw9KzHKx+215Ax4eKXh"
    b"HqqD4qDamWLLi1FtFFSrRCyR/uixHHyOw1UW3eWKzjtrwN+Ah2ViLjsicHoNlwmu/LgPS6EzLWUwOccfn0hXCLs8j9lSjfdRfx/r"
    b"aH/gxkIB6wqNK3b2W4AvgsmHui1X/nBdg/eaQZ9rLk/89hdr65lu9GZ/hnvpzNmtLtpn540AW3hOmr/XYhRzmcsCR3mAHVD9GJhH"
    b"3I3t+v5r2bQTz5TRPbzoXAnusT6aX0pBcaJK0D0zlWx6Edo/QPdheyzwXaTxPcnbgTan4Cvf64i5x4YRyltwqx7pEqjWDbpbKoxk"
    b"Qc9k1gPsh/IJYA2zTKY6OrSKK2Ron+JwBKqjhOrVonMtCqwNOeYj17SenF/7WveANbJGe3Jnn3PhXhk6ewKczSky4EXVpd5DvT87"
    b"cs77s6OVW3zQvB50cDGhJ2ZicxOcMUxM4cELLTSMViyu4G3O5j5+144uWneJML3roNqLn9rZu3NhX8Sy95rRt2fqwG9kOOIH9Xp7"
    b"oycPntbhBTvHka+6nm16ioVqPonTj3j+Wn8WfMKyUlGd6djC1effe1LzUW6prNwCu0X3rlN/6g7f2kso7PLLu7dVUwldpAVVaeSi"
    b"GuLgc1RWI+D96GwFLlc2rH+5cFFdKZQrBO2VUZ0p8AeqKcJcKQn8W+mhe74JPlMIDftxzlClteoYUImF+ueOqb/9/Bisc7Tnj+oM"
    b"o7WzOue8KBvwBY/nxy65KL90R9OX93v/5Tyaa/sN/Nx+A7+1/5oD9Kdu8H+6brAMsdetVOPfWjdYq1DtKMAVqP5U+TvXDVbib/M4"
    b"Wt/zXP87nku+ynMVdM7iX3snN+LMVgH2QaI7Fb+5IwvGdfk71A2+tBliOGCIT/IeVt/O9YMepH5by8klv8vJ+uQOoyd5Exqqf/Bb"
    b"1Q2GuUf3nwA3AhtgrV9bf//IusG1XyQQ3lM+5CK8aie/Xjf4F3zLn7rB/+q6we/X1v903WCRkAUNxssO6zuyhbq+DqwxHbgQzKuJ"
    b"+BGHqai2ZobmSKY804b58jJVQHU40N4/B59Dtd1sdD93ieqHvnhfU+KZHOJdKaxpVO8jV8DWPaTfwPOAf4KNoHvD+UhB8SBW4voO"
    b"J7BVVVBiN0M6MEe6lZ4iW0J5NKgu+p/aO+9j2e9fNxjVQkC5VwqbQOxfvlp7Bz4rF6rpY/XdQ70/tXeu7YX18GXdHVmQIg+db2QT"
    b"tG5RLWBYx2nkZlKIziy6JqxJxCegP9CvFtpTkM0wdE0vcitUYyuMFFYJUd4jOnfpxQnh/rjuToLufCPkKrndafhHN/n7dJPv7kO6"
    b"nbO65bv8tfyZvyFf5X/07qY/Wsx/nxYD0Rv7iLX/NVoMDvwP3f1a373we2sx39Xi9fPvtZjkOy2Gep0vyZja+xdrMZXWQjXvUEz9"
    b"9txP1fs9tJi6zUuI0xzx/R1O7nd1tcnv62q739XVJl6vqw1YhV3+ZloMyhPX0HlH4DTyr62/f6YWg/wihe6JAHsif81O/ooW82Pf"
    b"8keL+VdrMX7+e92d7VPAsVLgv8Bpw8hjZdJFNYcrt6Ugfom0EtNGZ4kI4JjwuTCW65o0LunV96OBXxFE3EN5JSafyIISySb3ah1k"
    b"zGO9RKmgbfWZCD6sfX7s554gZfBfinhtrfUILga8tt7/R2c9VNYGvojOXtU1WUk51jDXEVueIP/RYj7Esn+CFiOXSANUz/rK61pM"
    b"JVIq22uh/Q/5zx1OD3c4ce9r/r87z4TOCAInIrzMNYPMY110zrRE9c29GOWryKQXQ19iKVNYkVAcpMFahBKnsP5RnhusfcGOlVjM"
    b"Ua0lt7IqeMbP73CK/VKpLArwHvnnPNPffp7pnoPH0w/3Lz2eZ/p1/eTuGxFnvZ2L+jtzVx7vjPpT9+W/674oxBM/nuv/t9R9wRR0"
    b"ZpRFe04+pvzWNYL94lu+8m2NYP+7GsHk6zWCNcBd1r+27gtwZIi7XIXuD4B4/B1H/i1qBF/bDDE0f+G+KPK7GsFP6j29Pz9Gflcj"
    b"+JNaxc/OeGDABfHfq+4L4LJqiZ1rRfeoX1t//8i6L7VfBKyKzpa31P4v2clfqPvyc9/yp+7Lv7ruC/mb1QhG90pTiqnEnikC3+lh"
    b"iKu6lVhAvI+U+o6oHuWxQepWaYruhVJNPVYqtJ/NpDC3wLOWuWIibUVD57VIz7TjV+u+eOgcFgH/r4LQrWCdAr9Ta51GLjyWTxRW"
    b"yWRWD+VMj90M1Q/2SU+Qob0pqg2D6sa04NukCzwZ3e0qOxDn+v/r676Q/7wawS6OsIdsyphqJvmrdV+Q/o/OiqB6Q2Cnf+q+3NrL"
    b"ke/PTL3TdnDwz4lMII1Dq2RHT1wCrX+k0fg4OquJtG9Y74QHaxpppbDOwS+5LWg/Xp/tE0RUp4dUHHQPfRDD93+qk8C8cah+P9LI"
    b"yqtOgn5etG/Eb4F7BBcbhNgl0Hl99hQ4CeBg8LHAod9ia3ReNjz7aPl0vgMI1bvVK8Tj/f6lFgoh4efzw8webLoaXf4Maxz+3LrU"
    b"lkU5ONf4jHISeFQ7NrnVi528e+9D7VoNo2Wkj5ocr04whbE5XjYx//rc/bPvPNS75U3OE01csSYYzsN3Oc3WmcudSnefkT3cx/Tm"
    b"O8rYQnVRcFuzONqw++daKHefjDAGX8f+893d/MJFNV8GCtIk8tG19u3KPmOuc97ISWZ7B8AkB+QDpo58rhMzkGs/CXGoQuNxbxvw"
    b"9DN2qEZnzQa4MY2B7ZbupHe65KhEgXPd/0JneKz6WYBVsF9oK2Cc4n7WqNa5+cSdaD9tE8IFgB3rs04ohoP/xdP5oK7RUtVnQCFO"
    b"oxyXn7bxOo7oLDZwF6S9HMBW63rSflm3N0bnpvzywT5eseWrDZMIJ9pojwjV2/lrbf6+JvLxEiejx/UKeBN4SXHyhXpvbXGrCe1Q"
    b"q3c6SOQBdjnj2CsHkCJY3w81E3r3fc3Mw8F/11jn7N+W95w8lAdGovj4+O9uKd9rnAIn4luAZfEZmnP0Dpyuz3CDL0F7Alec9fB5"
    b"G4N+Ah6DcbmfoSwAvxLgq59+7i0uRlwLnWH1C5fQSvWcCwx+c0miWjUKIaM7LnMv9iLZTCrX4QjP7JUyIWWygHKEk9w10Vl5VBOL"
    b"QXfWU4CPHmz5dq/ZWT+87sve4rh0uQPOvt13NiEe7iaz3+13CihnUcwVwHyAp0rVkSEeSyG8H/NiKXJRPWFzSaI7BeUM3fHpl8j3"
    b"1rgdnRcHDKag3Gd0xwPrVzKKdXccFtW10VFezuT9Pl0KGA/WbFafUcnlDPofQ0xgUb1BBZ0DzxT46TouxJr6XklUSwBX0X0UqJ6A"
    b"U9esR7UKQxfFWwfG2nHv47Ri1lfbDcBv1fmc933HZ9gbnoGD30uvcfTOlVe3+lmv4UWE4QVUT8tGPoUardyHOgZfYM6HuX1et4si"
    b"HvaS77XFicf7Il10TuOeH7+6rWfESaDP9OqMA+wW+ADgESl2r+n+7Nn38QN7Leo9qWuMz3DgkMjX6uEbTPJm30ZDecn4Q3ve4CdF"
    b"EHOP7RGqAOgpXkLrgTfGCQ74P3VjdBctup9EDxWixiS5atZnqIFHSmGNnzIOkwUROEMAtuoB/0zIGj/d2vg4plft/a3vuWMnsOW4"
    b"h91rovx33bN5xXkPa/dS+wy4xuO+2OO5bqT3lnddQ6pzY+u5/UFO7wzxYOCUj/cooPxxWHNkXS/aXB5kg06BayTn+IK0BAaH+H+v"
    b"zzY4x6iHmm+PY/1gU4/rP0wUmGe0zwhjloMvBV+Xpmiv3q1k4KYB2IYFvkamVBZ8RWbB37voXhpKdbhCBl4P/jH14jBGzwH+25Kd"
    b"837dhQNEwKPxOnatFMSL42vuAuAXWPdFel4HwKVQ3uIK1V9Dugj4x0tOK/r+aHKr64B8WYVyMN/Hs2ueLXwfh+fUZ+4vvKquLTKr"
    b"64Xd9rJqXSAYBBuUo4vivEu+5+5SjvzIHdO8sdeHenrp2xgVo9rvt5oi0eO9DO+4P6FUTOLGHPjWAOWjgz0Cn89g7kyrBdwll03w"
    b"I7EGaxPpAeCP65wjpebeHro7OpMhPgF3QfVAKq3lCXr04OOuZ7Mf2wfff+Bfq0vf3sUjj9Uz4HZgdzrEQylBd8F4aF8W3StL6JkX"
    b"27GL8jLYNJTBXuQMWkXU+XWFZ+phfX5FsOB3dJ8RcBhTrJTyo1+7+ni5ro92W39oTxVpjfF0wqRvfdqbGPrIt4C7+vlD/H0zP+/2"
    b"qEkZxqk+o0Hw4LvA1wle5EJ7FJSrAjFVies6uIkc84CtEb9KkEqSw1ikKovq5CL/Z7VqLYYNE+Bi0ZMxfWgfqosqfjvusN4pBdVv"
    b"ibWW4qBxgbEkuArlyMDYYx6Mt4rO4VWIL0KLBCVTTRdirgVjHESKCfgdcAzE4BLVB4VYjXnRy+P+RPP2YF2c9cr7/bF1zLjfHztB"
    b"e+PaoeaCKAesvjv28s4nWhz4uuRii+ieKRjDCx74Il/GJVFNQOCd/Sd3607eaoQPNWBu/f3SH3++J36ZU+mWy/+4lj+PtSjvIimf"
    b"x1qIs6ZFyXEPB5uBeUW40sLljGspMaw1WPtgxwXEOMDxwPEzpK9IGVr7MovymHrwHR/sQMoUE8UHlN8iYm9i7R1rPMZUXGaRvbp3"
    b"n/gZtijf/zsezrI0Q3lWn/c5Aczof9pnGcV0QgP8akG/FcBRFrpbnpRjZM8J+L8Q7BjVpOJa4PPAf6L8L1SDOsHquvFmWmsl6G56"
    b"+C7mmX7rkz7nU6Gur3HzfZ/b7S1O7uHPq0BYHrwV4iTW4a4rSkjzWiHcXGt8JPg9lKuF8p3OWjRgVbQ3bVdPzg5EAcojEW53zdzW"
    b"11efvd0xTeiAZVOUCw5x47aO3tTZ7K+w4X/9P/+1Xx93/vz/zaaraDHfH/5PGE33RfZf//e/kDZh4aECtkMxee/yP6735H/i7TfB"
    b"5a+/7jZxX4nTQqu2+XFyDKxG5bSaznwRTYiyGnWk05Jt6/2qnFCK6xzSepy15PYoutpffuuvRvMoT9Q1y6plsaAmByL3uq4EOK7K"
    b"50utvXJVYat7Ad5IJV6zdEU3qIPHrG/Pmmqty2+MTiXecU3b853pk1OS6Wj7acZgXa0BgVTqOyt9ELV6LnEIncc7s/mBblEW/DQt"
    b"zFa0pPBGGZ6Iy+sb+ubg+uvgsNrs+niy0SjD7dgdOj1OyZMRieR8ymz6ud8PpIHblQpj9kZ3sgLeTPWFltqCntjGBCsk+Mk6liKf"
    b"+9O99Wdm3t472E2ZbtRnDcACy5bV2RZ866Ss7XjYd0M7z6ge35O6hdUws2f9wZk6XwRpTlzBmKl8nDna/D6zvn8bw9xoVFh71sQA"
    b"Yq+yE7nPV212Jq4bc5HBDL4VbNjp2CgkPn2s9cvomK3aPK1olmKYOK2Z0C8NT9B7drf3DO9zVYb+jHY6nJiHuDXtN6p9Z2wM6Jbq"
    b"mJOt2B5LNLHrTDnG4vhn77nVFtYwGv4sMRp+1vD1JEXjeK4tfLNnprvuyedf+UZMB5gTL9idyfYmJHhWQp9N++5YLvJyip1M190d"
    b"Pa67WT+bt7sGqI+hj/B+3tKsYqyX53cO7u9sK9ff2X0iL44tVQCnfzxhe5yDpcpZVYoPYqybuV2BrJbT6WZtTp+9E/XLxLyFldim"
    b"bRWWVYKdsNptLNPe1UD7baZpke2Gykz4xbgjSRy+zcwJZ5ETfrRtY73NUOY3zorXWOGNnRg2lwowd9YEZ9AYL0yLVw3L4y0YVw23"
    b"DXg3GndDt5B2qZsXrbN9a0Tfnvcvv062Gj2f6kGjqrpmSTv0acrNmJLzUlU4NHZ7l5YGFEPuIFo/zm0f3j/ScWlsWxQ3wTywV15+"
    b"uMce3l3wmo3qSCtjM1UsK7VZ+LexGZ3HXr6P/WmeX3wYw6V55AF5a+aT5eY4nNKtmJcWwTAbA2D3p37pTYkN1bNb/JuxT3jWwAKw"
    b"ZVvVH+ztNhe2zZgwZoaFtON7GwZ3X5HcpwXgOeW1g96h6+/YXYM3li4hiLOEae79eFS2xtt5Si7aEq6/aUOaWtDviZWAu+OQr+D7"
    b"xsW2b36ox+6k66/8AnNpih8cdtNDwq+WScK22HSzaw19fhiP6cRNZkvMN9pS84kW3retFP1ENmc4yBf13bvL33PM5X09aUGP2KhX"
    b"bku86lBbbbZq2zBYE0pwbDbfSzjLnJhdcCre2BjMGac/uzMOxrDgrQ/rpy/f5lMcBBa5tINVZ291gsPIWHWHU2+1iel8YK7mctUP"
    b"T/y0k5JJ/LrGf3N5PY+59pNppAGg/OGCSyIIvsNuqfeXcwDb3Wrndw1j1m2NCT5h7JntfOzbvc452Aium8gvWZ+M51C7rl9W6FNW"
    b"S2iEZrN7YqyVyiznLebUGp+2ikqvnKAPK1LJNJw13o2ndfV/XKraFoyrRau1jdi0I3+0x37vOp6cPN20J4SdNfRhN6/kfmhSY8ce"
    b"MZTV9fK2y3RSzRjaZmfgvBtPA+YLgmNq2e/t8TZvbNa//j5ojba+MGREfzjN+klytJwqJ4vGZlsF/cA5ZRa9pBVpt+9yT94jm3jA"
    b"W0mq6jjNaMn1PsE7DFktr7GSIccecxw4InawZvhq1ipiNWl2Ha+JswvFKMnZZMj5fkVRwpMxNDl6otsS+JsAfK4kTXC3vPi34+1l"
    b"Y8u7/jrvYxXbTKsk6uCjfLxZtfcLembP6bghD4p4MRKmUktszxjn8OjfWLB34xyPH/0XbVz+bJsW+Fkc5u4ypuLNxffX0vV3Ju51"
    b"lmnnqBLDvprqPTJR911CJPWZtW/NCE6S2TgMe/gxeeNLdC5FvhveLXkwd+Df6LHNQxvAtyCMc4+VbHDzW7LIFduiLQ7tzY5PqCFx"
    b"VANecBdpq91iyOFm1h2RmHjKT8IbjKPbIQ8x42KPdB+wlGEnD/ZpvPfXve0tnMkC1re3jQPvLRhxqa01N/F4IpSGvOR1GIIhsJBi"
    b"NWMgd4I37wRcAHN49sUpLemcjdaF5diX/XyMOuOud/Favq8PpdAuMUMS8IPUmOGuN+7nrXnaoRrKaNefjgsvXTGpEVVO5XfJPbec"
    b"fNEGWbd4E+y4PothpbQOa1SGmCqhNqCxuNhYcRsFhaBurpxLu2ZEyLJBSGWxtxhxu9tsc4Lyd2XhLEeqOgRuvz+2C/zRxkTDVix0"
    b"/ya8Q57gvA19BXyZsih+wRjU8QvimKpZFHvFSaPbGDAMd/1dOsaVEHNFVwuiTX9FmvRwQk3N3SgpI4g+m82S3e6C5Wasyo9jYCR0"
    b"/2zPuoHwkR3z9zHHad7hdZgHBdpy2cMNsVv3DeO6thk83VNjAlMGC0mb84fjfu0dhvtsKEa9sNMe91bVNG/IxvrtHiu2GWsw7poN"
    b"/cPCW6xB9j24rSVmdfOJY20YNwGFVf3hej84VsmpmjRyrMHu8NUy9U6Vb7Yoa3a0GP9DH3HF1hJcumNRC2Hd20j2VO1GogbjoWgO"
    b"BZxYNa2x1tqU681kkki91tC2DZUdzvRGIivBhJeVx7lEWBreR/FoDRnAEeBdD37wztFw9hrL+uGOmlDMacMnm72RRE6n7e2YEm+7"
    b"TXobynspdaoRFad4GLwZN5yFODU0MQkwhwRrJ+BvuKuOW9btXV3tOkf9oabYcqufjrnN3MLY47hDswQ7OxgzW1JOalc8yQzT4RR7"
    b"+uZdNzwH65KCdUDZV9tEvveyJjb3cRzeHP5wYC7bfJGpmTXNgs5UgfXod3Z7fz4/BAfWT8Vhp+p40n5GPb2HRE9tgG0SYA+JNzmb"
    b"Ab+EeBjKoz+Pady6vTZZYle8M5zhqaJ6gSytTtXebSrHedE4anJz7FL8dI2T9Kg/7RXK1nWe9lOwbVj6CDsCfgc8aWjwXui3pVuB"
    b"cVuXn+DJ8R3mA8m5zLksiWPaWyf+yeWMaDk+HIbSYupwUovkaMnYM/SyufZXCp0kT/MXMM+2eduoMbV9w2Hwuy5BG5U6Rn3wHZf1"
    b"Gt/5aTh22YstdAnp5IRRy/b6mH9qNAZB0NVgdaiiHE/45iLhJ4VyjGZpKjwdI8RTIdZfY4TCmAmtorEwedo0LJ0HH2J8Pm93XJVJ"
    b"+8u89TqlgzFxZzzrJtthgBejSa/j4OoG22nH3noQz/1ZtKAOo2zqvNImz0D2qiNu8mk75DtcuFkwuyxOgthbaARH5mspcyWmbIrt"
    b"AxbP57Q7FZaNiXVS5WNjgL80NhcO9Gkb7mvVU7ULJetrgtjqslxr2DkFRRk1WW3fFffOenUIMI6Zq3rhkgdRJBWHeKENOAO2wjAX"
    b"m77GuTN/6L+Pq+xaXl6WsEitxaXYOVg9zF6mK2m1aO16utRkuIUwb+H8wW7vE7IUWHPy3G6BDyf2fc3UGOaRF0o2ugPn4kPuAJ+T"
    b"bwai7uZp2Tzt58S8O5WqxdTKlgs9a0oHqhFsPcx06Xbf5fnWUH/qQ87xDXFhqdaG7rGzt5Kva1Vs2nmHFRdJPl90uw0xdzcnX7Ew"
    b"de57eqkTYTvbNazp3N7Sz/tZyHaCL2DMB7X//2yuwzuA6hbXLrLTAbutwm4Edk0SWDtl/Hy2DqStTk38wmDY0FClqUvNl9vn9qZo"
    b"OLOo8yJt8a1O1G9NbzFt6kydNMHErVwuo33Db8RxgxLyTXZaru1yW7XTfmYNeWciPR1H01I0lBNlpQgP1bHzLg4NZec2qJq5X7WP"
    b"QzavIlyYb6xJ0iyNrdRv79blMeO3VNmksGAXTT95T6LbMF8O+DIUZ8aAw97a6Z1H76XrXLKGdpLbXaq7V05WOKJPenfsy4ts2hLw"
    b"eTqX2sx2lqectnqLQe/zR3E28CTAvDLiZYDHPvXvwzvG396w1xDzPV4Mss2q27I58BTjpOeJLt6T1r1gxYqjzpw87rbrAsD8q+8H"
    b"/GDYDH9ZG/Gt2yNPuIFwK9zE+w6hUM3xprv2h8O+ZneG28OU48MVB4hv2WD51SRzvM/HGpfAdx/e2ml0H2W8f8V7rAmRp+cH00xw"
    b"2lrfnTepyo170bQ3dKdber0slzNebwB8EJ/7Z3S2mbOB05z94nXt44lyx7Pj0XWJjAbL5a5pl8vDYj7XG25PJpKJHuVeb7AYrUJy"
    b"dZqoewkTqEJ+nvOH7gOAeG3hwBcLx6z9nT6AmPmpDxzfFw61vsnns3BdYrhBBTHJRoVdxRnaqOSXbbkVpZ1VlTdFo7MJhSH2Yjs0"
    b"25KAVyjA8WzNxD9vj3T3VeHoiuNUI8eEuDlkK4CjGvCuU8AM552JlrQyd9o2h9OkX+Cd4tie/EIu5F3oHy5n11+tFsYvZqNekuhO"
    b"jK+kVDz4zcgcdnc6Pa2cuN+biwcj3an24ZP75KB/SThG2iRwZuAWOtgEh3xIeg/Ay8ZNa3bpbkZFqqOE43Tn7EZDnALXLGXkhvFP"
    b"nQa3bdFZQBynE++z9wF/TRFGMk2Otq4xuPb/txcy+m2fYIRT3t7jsKLaHUtjPR3Fm0zR4mywPGyO1LLsHmKn2S4rIuA/G9OzX0Tv"
    b"LlCMu84nC35Mvoxt595Xpbz+iiV9ZrYZBcemIx82y2A+pbwJXhBZVmzkhTfVVs7KwHdT8xT8qK/XmPcK7sDuGk00itShyR77LtN2"
    b"hTGjeXKD0XerWVvta+pg2bF7uMxxe2f4HHdAnyUHbBuNiYxs+/puiItmrecBPoSfgyuXVR7w8vHGZeezcLvY5fS00xuVy/mIwrOZ"
    b"xNEuoZH0Thmr4+bYdyx1Las/nI/PsMfdDlmW6V3axKbJcjIb91e8tQ2T7i6fCIPZbtSwy8Z+z2x744Fp0J5eDQ39x/coPuhvDfM6"
    b"BuOFGreTTuXb+sjfsy018B2p040NdjmkTmUWC3i6agvbxjH8pN9XbnD1IwePvetvDH8TuFem3swUR8T4lcQeLXHVVEZeSbkLSXa1"
    b"7kEgyyB0Fycp2D/35XV8RtriXR+gPvVjw/vg8vpNNzIctzNt+lwp0eV65MRzMdxUwbBsT2zTl+TDih6OpspQ3R6e99UDrmF/gavv"
    b"fDtMsetWx9rbNvDBejvyO2WhMKvhREzmx9kmkA+tNt1u8CIXMyPfannEl/1+5GGf6UR3Tsx0b1rkYjkpuoMG1zrkbBzS83DfmO0G"
    b"RElaxpQSQksjBydT68tFxTy1KRujDQPW/MNc37Wzej/yHrtH4ZX7sWU2O7AVoDJ+uZoOtpoXJWSOKY0JlmcW6zFpa9BOl1rLbz72"
    b"+xa7MOSr7/6L2dzweb9nCid87irWtJV7zeM63Ugdr8xlYqeGk5NGVO680banLe3NXaMICwyAnyhX7Gzxdh/wFjvBdN6q/djdp1w5"
    b"eL1XaMsXjHIPVYTlXjgko4yXfDuiRKUd0xa21/IKohgWLDrewOxWVcxO7JyQcG8lC+/7SQsfdF6kGZ3vFBpbF/w3uuO//KbBynxj"
    b"SqRdLi1yvUfLo3ljhMAZ2ZjNT4nYnixIc4Hr/Drj8Edbvvb5pqdgvAr9lE3uyh1vms6H/VH2+rs0Ioops4hP/FDP2bEcGE3Oi41t"
    b"u9BCcygdpnNO2jV41/WNZ+9+f87BTHUGcZhrf+9rtzd2bnh7RmzxaEUVnWQeaPuU3RBdarMdAH+ZMThtV5SnjVWtvW+xb96J8UKt"
    b"I8GafdzjRrjXqDFBjbMPXv9uw51Zzl/31LPTVIwj/XjoGw13vuidknRA+4rYCsbLouLWMxXHGkxR/vQcx11r7Jfq9fehQSbd05Fa"
    b"4N2D77Mx0M0WodOhHGuTbb4Lc9LdCvKGO4z4t30EH5jS9ftgHAfnd9Z86W6wfH5zyitquq7am6S7KBVhOBM8iu0nI04eU7tFogm6"
    b"xivCwj3lwu4NX7qtCbAZ7aINof0rHnAmjKmP3re669Qcef01lgO/vQUimzgUKS/He6/RzTiHOTUTa88OFk1n2OUngkJ13/gf07IK"
    b"qd6HwGjVTC77uCmNbBd4Ej24+Lw7YmX22+uv7V2c54YqZkIedahjuqApletuivW2P9H7B6/MusRs7J28TvHmnY6tWDrgZsThNVyX"
    b"32ic7N2/y/ltYcQB4Qle3uP0vbu0LGlALRvrGbeGrysTqZtmZTEI/Hmlxc4bG/EAm/KAzZGmCn0rFvCzxjLXtanD53SMQhhW0vA6"
    b"H2P/oB0H11/tjiKN2oAX2zKJybNt1+7GhZuRJL7bOcJ2F8VVRkuTvF1uvunr+32YR333PswNw7pF97A/Yk+wlhw6HEac6U740GY9"
    b"XCG2g3FXdiaD2MLX207VFL7uu4UpSLNhjbda+d1+uUS//joRTY6ICwlPy2POu6awmMlHfnhsDiKmO68Ohyw+9Odzj+m88f8T8AEj"
    b"GN87LuRsDu0HQExTNSt/q83385uOIR5tgp9sp5awO2XzPBAnrWa0drqjrD/RSjOeTE6moQ4HxVH/+n1v9nnvGqlHry+G1ad3416G"
    b"C5y8WA3abVdWTv7OFILwyA6SZDA4xauo28nxRu+NXo4HsN4PaP9I0SwK5QrBujzvacFY1vsriNtDe7jrHvpDTGGbV/DJ+MbKUSrS"
    b"kTbbcJhMA2fRAX7X8PAQ21J+tLEbo4Damstm9eh/bvgA/KuZpOBvkd/TeT3hbZPXP7z7vqfX1/zriIsdybIHWbzvSCvWKcxwLa5N"
    b"ZdprE0pD2MxdY22cjFY4w+fsN+epQo94d7aQR+clGFRnKx1d7gHU7ns9y8by8gdebCa74eLgRYP2VLbajYa2rbb7/mk023KGN9tL"
    b"neVaCF0SvPvP21DniaIzwS7Bl36WojpquesoO3QG+XJ25J4HJTRuWK6l+JKzOySrYJJrneP6cGwbp8mWE1bxsEWMmp7RnbGSti2J"
    b"zTdn2PjVuTashO4ALOfoXtTLeNy1WGZzc20StwjCceJ7c2rQPLSb29Vk5wdE75R52zXON3nFG1Gytt9p4Yvjge78hDFJCIWn6/qG"
    b"7u0MGn+P+nwgMpcpmS4Kj2HpMR00286RrQ5zzp7gx9aRa9gnwZmrEcbyMpn3NsyLfUdnCPR0PtAXdR1vAt3JqECbpE1dR1ngY/R3"
    b"13EZPWCR4Lq3osY7axJXc2dM6fPuYtXWdio4jPVRnrlrJ8Knc2FkDzt6NM9fHJf63M2EOOcTXGyhvLPUm8Pt8VZ5KrxBxFrSXpse"
    b"Wxscc2k39dYEE5+SMh9gLMkbPV2J+RfHo66fV04dVMOTP/pkgGoHnvOmrXu843sYe43s9EZy8cNpWfGqbHMb3KKYoOGO1lM6SDdY"
    b"5jbCprzInG0sfHNWE52jWF3uoUR322b2D+ekP2bzy9CMxbK5nGzHOCv4q4ZoRjtzsF9O+7FajPonZTnYJrvmZqgIMvnqnEwnSlzf"
    b"Bb5KrjZ6N9JR373mQKyiZtgx5utoqg2F5NhepN3JihirzZOj9iiBsNhY7KxXkb591Ub1jY/yqTMb1UJ9GDPmK99x50oKnl3b5kQO"
    b"TlNz7bQPxvmYEokGxWbmFDsdO+MpxTLt47DP6tFMOKS/0jbwqxLYDspdZkKXONxtx7hDFXyYX/RjZr5SSoOKNZY80rEkq8eiEhKt"
    b"4EKxEqwFY7Zzl/ADPNtvXrSdqaOjn5tgcJ2jO+7sSWJxHYd1SdCtqOp06AVPMJtWJhqu5zr8yu8MPZFlevzKmu8P+TiQXhyH9OgP"
    b"bOxLO73H2F2uXfiFQB36qo5P6CQet2DRUMY0HySRKKqVcVzlUd/DF4fOTKLi+Yt2upmtlNy7nJu9xbf7tk+qLi9rRD6NokBzkkbb"
    b"5XcTsSn0JKFatuenTt4W8PFoOC1pIlru7GD/K++e1PUND8g2P7eLB58y5LtX3NMvxJHa7Qxk+rTuahvWrqYjXpvYm+ZwMzEsTcWc"
    b"zSGwUn6YvWoXVOULt3Niz2Iv5jrp/jpew3uOD73ML1KD1LAT/MTvQr2ZEHoiWBOJbaTSsbKb+xX89YTSGtFRwYZy+uJ4bdEZEHTH"
    b"9fW9yp1f57dNtMEy29ATal9S0+7cmkzb2GiuDAijJbpUNI0ocZtuw2bFVf7ip+9F9Tc8GJMP82LeRdHd+Lo/zurGcT46pEaURX6e"
    b"ZrLTK09zRZ3H5nTuHcSoNxWGjYWEbYNX12uGzoNQqP4zWk8Qb+r7Qa5r9+40xg3xunYl8RSPxVUnsJSgTzl6fBi34vaqzGW83Syr"
    b"naObq92pxbRn+ItrF8VZCmJNWqIaA+f+P5w30PbXnAWeHB23bE42436o7GbleOiqVeK05FYwI5nlMfbAzNitemRf7P/9XEYRBg6F"
    b"zip9XCPmXT/txP417sb7I401iXnAEDKV5mxIVUUst4gyGmoB3Z2lYUVECtkC2/9pW+5nf2948O67DOXKD7hGT+xS00OzoPeNfdkm"
    b"9jlHBO4oPCy2WGza+ckgk0BX22PjRbvM3Um6nxE8qsdxObd1jR/3PBsvbLHX/VcqpLr0MnVDrXXcN0fGmvViq9CpRt48+HKaK50Z"
    b"I6iGunpxDC5nOq/nuK92eN9nluIpc7HDeRFyUnvkkbahAgMr5U4naDAEgSmztLGuCCKep0Z3Qfcnymt2SKK60xJ18wV3DC5ZV4LS"
    b"t2YeMXDXus751IERvb6y3gAHMKhOdVjiC6KkJElqkum48eKYo9pEyVdx68EnOaflxUVzraVZzP0uZxU71gNAOMKFZtqYLFv9Esc7"
    b"3mK3SwfxQp/O0p+144t1YNyDWH9701vLqJ1vSRZ4qbLBU2M/jePZfDVaYqyyaHgJO9IHwXwgb+YZ8aINZHaIaoagP99i952jSuk1"
    b"drMVNTaAv+j6ftG0U50024eTsRN6mTkaawTtW8bO5fbbwKV+NAaoNsDETn1S+4jlhjvz6gc3SbrLZ/tRzAG07pgW3z0yFmbRG8zg"
    b"qdES1/eM4MsuWAj9ov1JqIbTaZYV1Kv+KGC7FwzMHgcRPuHXetzKjj07s5wRU0QzHmOCyCzTKte6RMDt8mWbEl6eB4jZ9LG+54hA"
    b"dw/h4RO+Ljauf5D66SYfCH5/MCSbpBKuyf5qa4RsswE+qFPEWRAbfsTO93Tw6nzMiGLvAl+f4i/x9eadD+xX16SyVJxMdXqtWAsH"
    b"qwaqEOqrZdod751JX6VJyvCO06hUGlYzeNVPQFuFIkLvfo6x9HDq5Nc23feAxursyqMzOXBlXDLlpuO3PWbBDqeREYy1guUCtzjF"
    b"m1jckNawqfjhi21676/v0lkzF5mr84rGokMw04Y7OZl9fTLdtIw5l2apMhp2pXixHZEd01fBcb66VglU58L6qJdwmxstLLW8KWwa"
    b"/UNp+BrX2FTTRqLZy5VoNMsW403mttsg+yd1ZL66TpQjqnk1Fei7XnLfX2yT17OQXHWirVO7SgyNa09XejBYxXjotHqj0aDTE3Av"
    b"EifpwZ7K/vhFe6wgRuc+EZ4Qhqt1uw8+ut+8/S4edHWwwtRDa7xyO7aZrPhQHzvUbLY49ku6YVPjdNk85avZ8lff/9E3PJwDNZMb"
    b"bvQjwsfU/hDfpxG2Zdr25DjItpsoyDcWP5EXuzVxaBNUZ/tqnCb1BDgGqq9coTo0LrG82sDpznvnN9DQ1txUj8gGfmgLyrIY2Ef3"
    b"1D0V+noTHGnPDYfceGes+2pxlF61gU9w8wNuJNZXFyBXy5inaFPi7Wbld3cG5VfaVB30vaYTO1E4d1i+oMK8i2cv9x/WvXVCtfOm"
    b"Tn2eHvmlHNXEu2PY+xrs0jf7OJ7aXT4XdwnOacuZ0BzO5rusMRuXi0m7dzK4VjggVu32YjgjftgWdDeYUN8P9kFffcjtdG9JPX2n"
    b"3Z/u/bkmYadyq68snzEHhccw9vo0BmzVI5iiscSH3WT7qn2iWgGecalB1sfrul+XfSHiATzcthQPXplb+lGmzSO7Ggjqbiw2KHIR"
    b"byxvuVnvMsmY+huyMkdu+rJdoPtvUO25Wabv0dnxdzHiruPx2uEKpRuVEPs9u7/ZjJunKMJGQ3m2kgRt5Ow6/TY2xqmWZIzHi0A9"
    b"/LAdqF5Rkdb1Fm42evdWWtC94qjJibD7XsJhqowvMc6eT3Flv0xGGz5cuIxEx8PdYhOkpDz7qY2e6+3X7bhjuft+x6rvXnOOW0zo"
    b"t9csw2XVMRov1DU1GrNmNfbb00hcNSu9a7dpeZIvMeLHbchRbPyIH/qR2rvye7ohGWonDIRx2XPMjp3s9kFrjkc9u0kdJpbWKAFM"
    b"zXfr0emH9nirD3C5ny6ua8AQl7q+dz3x7jsZK77ahneg180wdns6s1mE5kLNpq2Ta2LMnC60aaMd5u1YsorjyfupjV7r45z1Ea+u"
    b"c6zU2HOGamB8iC1sX7tq3qJctHkD3/WWHc/otcthEHc4JSuJg4Qv13w5pkgZZ+iJZzO/PFaovimq52t8jC08e+WAjOq2d0cu0Gxy"
    b"Hew5NtlvlDaebNLsgEXpoDlIhjE43bY5kH5oM95KqvcGZpn2MbZImHrD4cdwzrM7u3c0psf1SS8WHDYau8NpnmZzNkl2WqtHStnc"
    b"PTI/nJ/rXagf+4+N86smsQ851aWUVrdLieFMalautB0cpCNBc43hRiczQ3Xj3LdG2Q/XbZ3jktLrwBGfxNZxcrXPVNz1jX6Iz1gj"
    b"HzmraL8fFQRGHjsj1XJob70Q9VmDn4+5bPPD/hfQJv0htt7T8+1h74opmUNkLihqKm01r9+bUbq7J/pOSazFsTbWRH+wynSZas91"
    b"RfhZ/wHrHLyJgvx3ivTdh/qIjTvOX46u43BaJ8MGrcw3LYY+LtcVR0W80TEaE7/DqsTebM+z3q4UtZPg/XAcKFTTEOEcVIsE3cGJ"
    b"fYU7CMW/4g5u3Aok9kRs0ul0v8OSeWd2mi+Z6fKYDLp6IzTmjjifL4pjh/grY0Pn9X0r0UetBh9eBd6+3FzM93zW4Zl8pE85Gl86"
    b"wfpIGhnToCelZGxGLI2Np/Jy99N5utRt/mijQAcuvmtAjfdkHJr+drdx0+J4PEVpxNtk6bXjyRQrsGiDicE07u/1n83NF/h32OSu"
    b"cY3dVkYZH/24tTq57aaZV5oe6JpGujSRLJrjtnnQigXPRfQP+/5QS+7a/3t9BXXhX21Tm1legzMOXW9NcQt6m9Nr1lfnuiBoKpF1"
    b"irHfDPKWT7jFD9foRbNC+6i3O8cI+r7ncdfRp3c9m5TGy57H0Y3olM+jFUnTtLUNNr3O2hkfxpo5KA0iikPa3/0wdpRgCxuv/xFj"
    b"kId7YY3+bpc3u9GAHJmNxNXsFZ2zhnBobNyTfOCTWZfJDtYkGog/9Jd+RpPgr7GPmmkvuBHTYaRb3S6RHMdqo8LNVDrOjr31yZuf"
    b"NG6JEn/nZDpu5tSk7P2w71V9b11dx+9j/0/rKxdhK14tTDG09N1xZobt2YlZq4pKRHLfYjb2xq+SQW8bNzS0X/Kz/pM6alP5UTPr"
    b"CeyVE4ui1t3PN02XVcPBLq/iTTbazap0M90no1myG6cFqRMbohckP+w/4O20CJybFnDH+73ymnvb28z0w3bUba/m5Nqe7onxjl+E"
    b"ZTfopq1Rqi8HQr/ipUNbrXL8h+vgglXs93kM3P2w8oi6+SN2kUo811Id9pCe8glxmk0Gs4mcFCzbJ810vUtiNlwNTC4Of7Udh/N9"
    b"6hcMd8e76faa+scRI6zDR/uTHc2ieboaUBs7X46O6Wo1ZDGK0qumi/NbJ2kefjgXBGBt8lqP+8E3YQ9aFH/Lce+SM9MfODQW5Jvm"
    b"ugiaYmVXPEFaXGZVPYPiu90ZkLRdxP9wLJA2pi9Q/ShU+/6JlivulxcuJHd9P7P5YD0eNZNeZZAaOyf2rc2wg/fMolv6/cPS4Wy+"
    b"6Cs/HIv/n7brWHATa9YPpAUiSWhJDgIkkWFHzhIii6e/0G4Fu/sf292+K/eMwynqVNWp+BW84Ap+Gv/RPnHPxzHEhmPYQxjdKKxW"
    b"K1IZ6C52ti3K4bs+O6TqRVgBSa6VXPBXPLAWXX2rfe5e/MinH8Wg+f2NMg7rTb7r0QlyDxdhbXq4BG1lpq/4s+cHZ73ntuvMVy/F"
    b"6g99hYUf3llechM/9mV8fKvAp4Woprs8JA28gRicd1WcRfdXhb44O54uxiQ9J7s9lDAQIdBGsmvQP32rf/DAftSl5fVC4/PNfhoq"
    b"gHxg1sgj1vIWobbcYWfVO0WTjkVQACnMFN1Ovqw2c3g8tU0WH80v8uPdXn705Z5zMa6b3/184uinTQZtMFhR+XODkqt9u82vAl5f"
    b"J4ZMQZsHz9vEL4Wm/Bo9wYJr+aInz1k0fMweM3GiTmEZrwwsjAEAtUaMcHWwxg5zzgW42bWn07bJbG4C6v0f6smPui/EPGrzP/Tl"
    b"Yx3q0ReNU1doON3pQTqqGEjbZ1JQQgoU3/oNqI5OphAIMnAys5FXieJN8Z/WIBdsvMpZsCn/o/6wf9qQxnv24G4ctpTirV8nPl2c"
    b"E5yfI6I17QisF+O1Hkgyi0o7enszf0eLX66Xnrjix36LonNuH3M3YUk/ehQsfnu9uoDdHyqdEGrpjCvr3jyCoKTQiR+Q66Fn4tk7"
    b"GX8nG5bQytnbPqrr+966JQZe9tl9Wv+BHoAzBOoHUG7CKLhfNcRWp2LZMlZotFpt5GhMFd8LGOrWQt2qhv6Mhredhixzs+Y4MJjl"
    b"YMGb/5hvJzXj/p6RE+rdWApktLoGAOt8wBxEza/7cZXgHL8irTy6RPBGcFPrD/k/2RDT2E9ZXH/sD6Hk1QMDppVOpAVUVKQRstiE"
    b"ViM30SFwCNUhC+TmUOxgT04DJGb62/OffaI/1SFf+niUB2bSoRVatx597No6in7qAZv0LwSB700nPwdoA2Blcs2ia0Hv/vbcV5xO"
    b"6yVfFLBv+35/7CGYf8+hXvq7Hm3TFEuMWx4Js6gF9NQUBUtMM/9wLJss8pRrea6kUWzJ2m/T38vlI88938X5zb8x0ZnWt/1Dsz0X"
    b"lm96w1pfagOHZz0mju+4brzZ4nkdKNbq0LlAAQ5bL9tL1F6V4kDJb+i1aqbD5Ebdtf8bPgXmsmfquT/7l3zvMximFPKR0wtPdD2B"
    b"vk/alnebhV3oTBqDuS26oYG1gaX0Tm0NQNlejd+9cbf53AXLdckJgHY5vuyPInqPLbJQ/dhrJWD3/BGOwsebypBhjFQR6AFMrunZ"
    b"hsgPZ80IffM0EMdD1TX2wTR/Fw8sdVIomGMwY8lxLnslK88sNm81U3PpnXyzr8u9LbY2v8u0+kx68vFddLhRW+sSBUVhjWQHYyjk"
    b"oWMSCLTEGtlLuhPHW6wmz4p1Fn5zV291UgcWFjzaZZfRsOx/dq1qqZnO7+4PnNofcr74C8rHd+fZ/+Ba9945ASn1Ai7XN9LfE7Fi"
    b"03PQWpMrQuBTh5vdiPHQdk7SAlfx+B36lt0APixXL33Az9yTkOL3HCQ68vLuGAk7KkMhPpY5KBU983xjSzzjCHgaEnxln5gYPP1O"
    b"noTFFzn7P/bMRh5MzLIEVmG59OAu9WXl/FbTmGML//4m6U9/pYPvviUBCHoH5YPmyLFEdGfeNPZc5hXbgyUa1e2mrk7FCo+RLWp9"
    b"R66WnhV2tlPwsq84mT74UsaTtgZD7nNcBL/JTrIBsHYwgEIIKDveqGnjvKuRRhmFIvPlQa0JYz9B36HNmN7eTVhefIlhqdEv/QT3"
    b"/kgfvMeKykt8wLwMy/rlvdeoUdGdq6C1iWw4Ij54lXQ8K5ckoIOJ1YgbG58bmmfZcF1U37lf0F92VS47ipceFE6InrtQ7r1QzDOr"
    b"Mcdl9/jlcKLY0xRoKty7F7HdCZoh30pOj092gAjUOOZiId38ZlWi/0/0MXOcx1Tea/3TeLIS8y53P1oXa4o7iYfac67omDhqZ+JB"
    b"G8lssKddwWDDW34QY05DcfOf3v0cQytve5Dmf2fBay5suMg89p6vYB6YGjinWo94hLgw9h4wj1ChZb6GDo5UZEGgVdy2aY/rNNDc"
    b"s5om9JZU/ilff7WByrPfBpTuMTN+yhgX9CJ4DjyK46o2KMywbl5bt2F8znkkz4gRkjejEkbfsIHLvonlz4FvNczibWYkf/UFtacv"
    b"GIWPWRXVwaTDniV8C5OOlQyb15LV0Sk7eqv1qbnAbQ0FFnRd9or8P9D2sc/5BWQA8e/5KH1ztfgxrnYin1abJuEux1nORJ3BWGbT"
    b"GBHutQnfdpqNf8dGQrvHLqUFb/zHHvV2+uRuq8PdV6LXIKvJQYEeWF5SADjwU7tUUQHQ26PkEJguQdXx2PI2RP5D/v2ge/5/H++W"
    b"qB75Y4E0bJO6GVRPuV50CVLluoxDgbwU2S7nAUQruJ3oTIcV9/9B28d4/dkeOu0Q8j6gXNCWRqbqcdMCKTi5VJF6p60b8jpRCMRl"
    b"o7X4GcZl6+SWX7/bZX+Ga736Bwz59Dcr9P5+HKE+wI9WhKYksD6vGLelTcXarbkkNeVDzm6q3WUrs3sh/o4dUZb9E9OPHQ93f+ox"
    b"zyW84Ac9+hnhSNqXx/Z0lLiWShXFsS6gGk/JHto31jad6hJSd/XVqXnnH9P10c97ia3aEn/3G2QBOGTWvudNOTxaNzM+g3DfWzHm"
    b"ZtkWA6j9SSvoDLFiSP+GrM3fZmTBfZeFyXRL7PWoY+hP+aLth39l74Pt6SKRxXBTU/eoE9EemCZCiOP9ljxvtv16GhlPZ1v3G+/Y"
    b"/E3zO2Wsf8e7ZwqNvND3IOeQMlDm7IzNTTzSYbyJLDe4kju50PRTcOP9eB/sEozroY30z3n3a1yWfuyJ2hYIfcc/Qx023DZ7DqxD"
    b"1hfOILDSzQzIut11XCeSekVTfaOkJ6T/jq7OsbMz0/yIe561sTN6b0gRFfB6K3ulBfntUQDoFoaj5rRKQ6Aerto5NC6Nvy7DKU+/"
    b"E1eUwduu2GWHBNO97daGmGaO72fflOkCC/+os8yxfSYDMUwbKyBINbNkwnEESqjqHURaR7WqZ41s8VfZx84d+R2ddcC3XrZlpsxE"
    b"3/aeL7uvl13gs++EfnwfcBu7y51wo3o1p5iquK7AqSo1GseGObT3xIOvpNw608KRR4/BqrT/PQ8fO75vz/joKXNWjtxn3+zY8YNa"
    b"3bFXdr9mJQ8JcQxoUEho9h16YQ/l5nIcqG0Fhd/R37Px1oe39PfPvOsWffDmPxNAL/m8F/qk271Xl/IZwE70k+/GcYTZ7RmOK/fk"
    b"kgKrWg5wEs/KQVnvdZK8fOv9etD3tC0Ljx1z2Tl8p+9Zrzj02KPvJywVEefIYp0MgWG4SL9J8bE+R3IDBCittGi2uvla4zDsP6Dv"
    b"nlsBn33WD//paftW8H12/EDDIkqwsAykWJUIUn1TXFqy1RBqzlXZbZA0mm7nAtkn+b+QQZ8z0iXX84kOP1NhdHu85wuQYS+v1Jt9"
    b"BZFjNhb6sQz3Onp0cwZxLyFn49PpYO2SwIx3/0KH77Z41pWxmPUZ9Jlf82QM9aSzdO51UsV2HESodDMvdo4T+UJ99VOcdlkn37eF"
    b"mxm9P53hDpvF+5/SuexSfNiYp53eFI+7Bj2hqHBMWJGjLWiSWkRutaos5exH+zpYUVJ5PYlDIWXlv73fF/sC/lzjffrxuOk/MJdl"
    b"UW+vRaf4+aiStxsXYIAK5bgrhfom2e4jdYtLEHLUxPCf0rnEGy+0vfjxyQOXnhtvW2Pd++7tdjxsK/aM3wx55UeE1wKw1TDaqkML"
    b"lN+aTvz/Qdt/xWjljXzH+yAmazS18zXbrpQ9hWsXi7X8HX5i2XjF7VoiojB7SsUbZhHfsINzzLhe9gguc6guN8fgb3ubTo/dyU8k"
    b"EsKzH2Ri0IjfTnLoegdCsO1dAJtatz4d8cGWs+RaSxTnIqJFK9M3+Hf1IGHJYZRv8vZr7vbZV0A/sDvILDGTUF8J7KnJ4O2mwBxp"
    b"f9ozoAHuRIt33e2VBy7ctJKzf03Xx9js6dS7+zsGG9VbQ02ugu2GOgCcm4uTzc4yejNOWNpV1DQ/vkBgrCxp03zj7XDLWVfBX9/a"
    b"Z+UqsO6lAarP3aOdyV2o4kl08kY0ayQS7B1JiRyfpqAslifRiIvD8V/R87FO8dLTmMT3d8KGk4DXWKQ8KEbStbfNrVCh65o7FCCP"
    b"V9fozLJaHa8LDZC/YX9/zN9+mF94pm7xaPPoU0dmgdjbenQ6nIZmrw8SaoFb8lK6V3Mir3CwV8DhRsjddvcNv2n+O/lbbf5jHPtc"
    b"oyM7j6mKkyzSxIW1xcA4h1G6JndeUQitjqinXS7E+w1oXATRyyDvO/n3sVhy3Usu8X/Ku/6yL4aO7zybDmun3FA13MKXfnaIQrLd"
    b"cZxyPMLiiJrCIT8NdbjG7W34Dfl6zg8/Zh/mtxR9feOfUB38+nSXMU0fmgupovh1s1Zdkq9RY8uPcV72CFdAasv3bb4mg9RxvpM7"
    b"ftkVvPTF/M/5jJf8CVM94p/OduCBG8AmaNtsxQKIwuEbR880MbskFAwfBU0BDvY61IV/QWO54OLMb9Xmha7ncIA8P1TvdvcMHLwg"
    b"LjpNtaOaOAU7IhVontpeqtw9+AkwoFuxz2C2noh/QddT7t4wgz7J7ewvyiMMS8BEzBj12gBIENiX+a+f1g7O0lFpuEfgHIwQW+D5"
    b"dN4E/4K2WTar4scc1DPfeX+nXkxJ7N/fLHbY7aDE2pIyBNYMyfldA8yhP4NV68ahaObmOUYR5dq6c7/xTj32Pv/cU/G+t/ijH/z0"
    b"14/Eo220ioRL0xRrRDvJo62X0qjvAA8PZA8D0jTg4Ng/+6x99YDqn/Jyqa+47C6f341f6Xw+ZPvukZqVve1kZbuwbQh656dVopPA"
    b"ZZvUZwIa9VUNXnOMvF0rlmP/7Z3/6AH/pG7x7NOY9eRe/y7NZl1b6ODoazaU9AO4rXRnX++qY8PTdVL50FYu4mEdS//03me7M//+"
    b"y/v20g7JPvon/LDUm7hIz6zgrzlR3uK0sRbP63Q7UXxKAaPLr7fRUTUU6F/Y6l06x+/Z2+z5TO+bn/xrXvQloRzc6wMC1+Hg5kQx"
    b"gFDmbYnot3WvQNYJC9oNd5ITXsVkONts2F3xL3n4zKk8eZfGdywAshVCY7NBpNLio3QF3QSdFOVkQ55hKs4zYFBWQOpJ2zAK/sk7"
    b"96D13vux1PguHqQ86hfHp/sZSw/5Y0K4v7CcgAPgCjueJI3jCm4Iyam/le2EO8wWx8zGVaz2X/DuHvd81AnilD72GsX6ieTiVl81"
    b"9SbwHAdEYvoMSxHseAqe1V4nlF4zGIelTvjvaProvzwZ5jT0I9cthrJS1xhNOJvt0G+Vola13ToabCjYsSnFUyGK+nWo5eU/uFdY"
    b"mH2+9u0dWeTkExv9AuF+Eu9+TANmTZb2N0PCzsczxjiHqpgQOu4q3EluRMitrN4nN7S8+yc2eulprd/w2tjdC47dJ34qrT+wc65R"
    b"EeRzvG1qpMdcqQ4Ly0a2CBQTOZjr6r2stBtXU8AD/m9odExmeOPte17+ec/PtqjTY6EFYZ7W3G1XE1cWtLrQ5SB6F1tCjI8pi1uM"
    b"IOqaEl+HsOUK85/cc2FbxKs//Qk+1dPOVNYjN7oVce7gd87kQMJ+QI7kCkiuZwKEdNc3lIqflFhSqS6h1+w/pfORn/rf7xwZWfdZ"
    b"C9maLgGwE9Goz3WEYLwdT1/3F7yJ911fRdeCdLdhGa3G3eqf6HRpJP4bXohyecNQIT/ycIs+dnkgqmSbp+a0GnUBhkkDIs26dj1X"
    b"NXATk/bZVbEh396TOfRvefiWX7E/q/896+Dr3aOPYDjiRere+hoDygg7s9drAlz2lZQHtzHfAYeTutKS+Stq9h/x8Oxai2+Yf+wH"
    b"OlQPLLvUsOwTJsQnDNl4Lbk1LbKFJV9CeZvNoRZb2RVcmabirv6VHgfLrPKC8ferLeRfVpY8dhFq7ERUZ5riGx7K/ARtkgnkt7cN"
    b"zaUjeRHOh90GPJg9c06Sf0Of9dzV/gt9L0PDR/0BXTVMBC/bQgtmgZ0IehokgEyUW1dkbkDK1FQUNDe5wB2t+Dp9LzWDn3oJHrbl"
    b"2TObWA8F9okNIRAuQ5/2MpspWKzwN0LypOzkZ2hllxwFkEtncWZ9w/97qRc8YxF295/4fLR+NyxEVCVUpqjqtXcwcgQmdqeK48bQ"
    b"ggzqjVsEG5NZ3tyz6m++8R4vfVNzrP6GSeos+e7ymXd8qbm4jxQfRY3mxTpExDrCKgORGOnIsO4K0SPMaU9U0u0cjhL8Bg+Cb+jq"
    b"LGsLRp3yU635f+YQ6Opyf3vrVtRsTisjubLxFPCDW7U5n5RVPkKinipnwdprbNfVlf6N2AiWL4Gl5Es89J89GDT0oDGyb5bRXOnU"
    b"Yw7RXj8Jw7VVxNixa88Iw1JKKp0IhqZpJeIf0/WJDX76piFw338kUEc20OjR86V6fUlEEiXsHnRqOt941zwxDXVKcCVVU+g78dor"
    b"ts1/5LkJ7BHssleDtimUycBmxLo6Bd3Sgo6OBiQQsF2fMn48qBgw+jcp+Nd0fcxzP22J3w3vd0uUokchmpI6hU7Asy9C481guwdk"
    b"kw9Isz45EGTXhm5W6HfyfvdcyyveywtUmxg/dlSEOpfXwapzz3y44ytku4ZsUmtXuzEguBa1efNylEG6EcDv8Gv2keaf5d/2+7zc"
    b"qcOc3vOmzAXpfS/YXC/owbQKWRXJfF8MWqx1bHS1fF3DkUhEzjpT/zsaf4kjH3f69JHRy933JMRp53poOJmNsaOg83kFsaqcjuvc"
    b"zyEdj+GogcCNv1oH6DfuNCiZJjCNDz0rT7uLh+V97kU8Y/gpHKMzcK0BLAEPvg3dmOSEolvn1NwEKXU9deILKv5OPx5kmyO45Ebn"
    b"d6CYbcrS+1Y6b1ghp4+5M6J81JOBQw3j2lrrMBsGk/MGhXHD1hVyxCg4xrujhLcHaTglPP6N3jfYSTzOKCzImekxNjOduWMuWNHC"
    b"Z+/DM5fLss/Z5P6kUSjoNtzId4drRien/BofJTZxIuZKVEDH8+JmUjJ59y/p/JU24pmjP7p3f+kqk/Vq2CFEHd6uiURJh+3t6pzV"
    b"wnEVCAdX200SXUp67RPt92mD3/2Rn2pBzx44IELucRjrpzjbVg4rX5iNRV5RGVJPXDhI2tYrkJ162+HpmJcg9Z28wF0XXu3cZz7J"
    b"s3xMyI85FolD9gdPvoC6QDLR5lrggLs7Z1TGD2mPhokCVttQZ29TC/8D3bj7mG/17qd+/GesQ+zubt2h1q4Sb2oHQ9E8QElP+Ohx"
    b"oIkPm63mbyXQz2Bc3DYyPaT/gNZP8H6Z56ofuvHuflMwDWNwRjuUhoskEoizQGH4GSVpnKHP9n4MooBNNq3Xw8w/kL2XeWnmRYfv"
    b"sazx9IeBy2P3OAKskFgnqFU7lLW0G3b63gyt0Ty7YX8ViZi/MrrIY3pkmN+Xw/e53Q++8Uff/dnXpfIPWk8Yg43ELHDhpRD2YWRM"
    b"BdrzTb6CFfh8ZtksmOQzBW2F/F/T+oG+Z1Fme5Tu8xkyZE94jGkBdUOvCIwLeH7F1E3JmYc8xwoqQVfsJRN4qP6WTi/zpA4603Tz"
    b"5j9jm+uPPjJBw8SjZbmLcJW2R7GuI0jXsq47Eh0bkJxnkcipIxu9qbZAqzbjd2Sw8MuiXGLs+ffnP8O0/x37EFP43Hle9Le1BOW5"
    b"u2U3B7KC6ZDGje7UaVVPnLR9c/Aj3qXOw/gd3X3MRi+z/Eue9CO+3RN05JCv7+9H1Rq7SPLG68XQZ5M0WbGLni9IQjtxf47qLbd1"
    b"Ykjb1a1A/Av+zffvf8RU433nTg+v92fZrtvyYDGuVa92m6uSHQ9cd+CI8dxfnPwKOCIOusF34v8HNuuHeOIlflWLuy0+XGx26zsG"
    b"6psukwrlCkBTYpzjw1DYwFjb2yJtdcbmnKWXb9zhA8f2P+LXJ89k7LFXmSmuLdnnsOmluSBe9WwJuaitu0sItblYvNHPntQFcVHr"
    b"7+zw8g644G6xs/2bb8wy8xv7Mcf5MtObrR5zKnxyuJC7XAvZFmQUjDS3hhahqwgSpzWk1y1R53V1HVrz7/os32sAi5x7kLO8pbMN"
    b"+2Q3DUU/9kIB1fUCJGzSW6xXusBwSRhHvQwADAg32OyhTu+8iIAW/JCv8GexCb1TzG+SRfQ/dhgpyWuf4hMfYXYr7xjVhzUZ9KnS"
    b"M6azhnc1Q7ElB9i3XFpP4hVGg3ob5qwOuxX5u9006Sw3C77SIi+ZUwaz/OzywBzffEkPWvrX0PwjZiDObh94uNQ6yIZyCC3KpaIL"
    b"qB5OuVBEMlgcWn9bB9fQBd1xAKuG+zotY+WV7aeYcfjev/f767W14gKkwOB9ctm2EJmFNdTZ7WVzqiVpg1kp7DTH7U38LWZcubst"
    b"uE+Lj2VDznmONxeMk+ZZm37gAI3PATDjgQNEQDGwtlqfOaOuMxyvRBKDK0P3pbbscxWj5UDb7TrpXO9+G5v0i/4Eb70ZBvLuv8Du"
    b"S0z+xACiMBa/Y5hj4xrX4oEfOHKdUz6zIxUKlYGIPlO1JZlRTQ2C3HeK0v/FnbQepIAzz6JPMBSnp20B6rs9BohcP/stfjpsFHu3"
    b"2ehEfKDbwG8KosJmGzxeCcFcpxdMM/6CD4+7+KUP6YUGKtve7+I28Otttw17upC6o0/X8bbwr4jT6aEL1+xe4sA0b1XhwBBfoeFX"
    b"eWifTffuo0CyvYJ0yXvhek+BlXitYFMSRWYLszoOxgYdHxRczfPjVZX+Qh7gYNkVNHy6GwjnH73WBWpAFcmaCGYlft3Spjju5pA9"
    b"52p9s+UVgU+cpHWcPXpq/+ps11KKFz7M8ftbXbV7+NQv2IXkYbi7XI07ndEdYAMuu9mEQlHa7A08rCcrww7jVksjuTxZvFvoKfTn"
    b"OvqOcfMf9uJJi4Pf54Pw2j/WICQqZa0YDYyZXq1AUXjJC6LbdCoB7fzMK4gWqwT2O7S892KQH3cmDePDraIQsj4TCoBi6hAZUbTf"
    b"DWsP9w9x6cCkYiPrlUaZZ7QUh9/672/vy5u+Oib4gkP7ghkvZMljD0zF3HqiQrXqMmu5QFilt3JuYC6BInMrIVPN9J6QRewE/7ZP"
    b"7+2NfYtLX+uEL7hHh/AxI3u4jdPEbxMAuYkBBHL7Vt5f3XS43Ex+5SsEubta1pSiJ6X84+8FvfMbHvGPvmtLWPAznljVLztulfs+"
    b"sf2W1VEzrHHIqcM9eahJsZRa0HCr2dg1IDAOB37qulW1pX5vJ2fZZxfdMLpZFhrvbe+DXLgzDz7iZePZ6d43wmyg0V8RdrPja1cE"
    b"5m/gsbbUQBnmi9vN3MbNWq+oCReL/gs0TB40Qp9ic+030F0pE4jBBCmPAaZOM/1Y0z5NrWzesTSepf1stbYP3lRnQ8wlfywD869v"
    b"exbusbcz64inftxDhG3vfT4UupFh290J6gbyJtdzECxbwWOoalubNARDlgYjTormAMbm38vEj51zTuPB/kdbzZrKYw+RsGUN1uY9"
    b"/Cg27BH042BDlGQqzsZB3CGjvmqyVe5EOP1bfxhd7MBsDxKfW2rU2DBHwx/Pph30fjZkxRxwqJtC3DFbrzYdM8aibSmsEeBcHiKW"
    b"DGwoLTcxF8pfOJv+eLYc7O5n67Ih1XIiBFcRb9phw9P9nolrOAEiue8xS4q7jYS0rgQYXzib/3j2YRa/97P5S4DCfqNfih0+e8ku"
    b"4HuH9RABt0gmtS1mbofbuZL1btw4Xzhb+ng2zm7uZyv1foTQinfNVokHE+3FgyQnRDWibIU2Yo5vea2So1H77R6Jz87+xC/gUvh+"
    b"dsroGQ5LQL6WtqG1hQdXps6zn5btvQRdeSPQSTCnYoMqCV84W/94Nnlc3c9mzh3IdzzoMxytnRuXD4512K+C0xrn1/sNimU87Es5"
    b"xIZfuW/749kiQtz9QoPdnM5q7K8KxGkGmOF2kICpJ/yCpywwrIv2VDM3KeVtkPjC2Q/97l7uG3yqeulkw9Xo2eQYhRWNBK3jGtS0"
    b"7lQgx/luaA1A4i4R1RR/efZumG3QY+fbS8LpAdyMc+p2oqqObEhTbKSYATT7ZnECi12OOnYMQ9ozrdB2tIP62368cPa/fNhoP+4h"
    b"JMz0UZtDyDNRU5lUFJfB3+rDzRqw4QT11M1a8+UujkuA3+/3E/w7LI9lXjd33zBZjAUHZZmj+GRPCqE+AmfSOBAysgV4BFrNthyu"
    b"6e3U0lVeKhCbY6q/3xture63Kqb/9myLSOyyaGafE116fhac6s9x43AWu7+xB2lkEiK+gKaDqdLmqhkHc2gZnSWRI7rZIFmuhgbD"
    b"kjLv/v789x08kFwsb8kchy39WuhHTGDqUj96jJjDqYShc8ztDGmjeiwlDNPAw/sNqZJ9F2zCWj2MFGXY+z8/v2jf8Nt+xQDTnvMh"
    b"lwc+MLG/RRO2iQB+iiJtqgul7DdDpJ2ZrM7E8oAHiEIcxvR0RH7n30Jj4s3xuA3tZn0oFn9/lgXm7JVLXqfIHv27LxiC5XRi7jso"
    b"Uqj2QAUrEdXoZNCsOmuz0lsAa52AWuWH3anIbv4Z8gzor+n44GO97Mxh6Xs8TK5tUyRc9ToUt7UyMxoeSU6fdDnhRJHfVDYCEtwo"
    b"HPZr5nd3seweccBlJ6azYObN/nURLfWYBYPlra+U/IjpyB4f+A7R/kD32QHadRlK2lsqIttWi4ggag8BXYph4SPENS6aBP9DXjzn"
    b"D4ouKI1u6fd5ysWzRw++Pvgiu0xxXZMy3mrkqoix5Gxf0j4J7TpSb1xxzcQpHTHj3N/KP6Rhjnmc+XwLWnLaux97fbn3OXpTaV8w"
    b"9ncv/md2//E6XW5EeiNh2Iiv1FDiaSywuWUfECTMdLW9YsgcpDEYHfzO/5Qbe8HpWXw9M6i84pF/fOyumWm7LPjFj17up90U7LtP"
    b"foTbU6YVQLwyNoYxHI8qsfGLszWpVaI6qrMBcHbkY5wFwj+Ul94vi/Nssx6y8piLM36ZJdSwlwE56YlHmRSXlZ4WlryeX8qh16/I"
    b"GLo4TSdkXJyAbbZOzwIHwKt/cGc/sL+Z83NHx8tel9uDYZ2fDv6NjyAUk49H9oDsahdDbjAKU/b+vOtosfR1pQAvPPtPaFr6jtun"
    b"rXnmAI/9nSYq0mdzIys1TLjZ0c4u02zxscEQqg4H9XBcd3tbuRiXHWubX6XJQGZ9A4MHxtcLFiR+eMTYVasVLS97iXTomRWkRDd4"
    b"JSGC7k0WZZkXVxilQ6USEfPbfe7/U6arOdab9b1YP/X9aX+nh+qT+5MUJGfBwdescwICWQyyg4m7ET0NuHFcpX0Fle7N2Z9z6G95"
    b"MvZ3XMpP8pHRo5dE2J0vumEfVNycPAq6QQHBQUPTn/eoBl+rNYKtwiMTJIFY/K0+LblyC3KSWadnOdE/5gIP3IOijVPjttGe25vT"
    b"hJO2FXiemZyYvm2LKcPNwFLiC0xkG04M/vZOGg8KIpfd9S4sfcRFx8lHEmQLHmuCKQrziuqR5XajjZ4r02hu5ZVPxuFoiIwEjKv+"
    b"bLRfomHWlfVP+eHnnp/VgynS7EbkehB2kgTDOTP4zgkvGCqMCck+Z43ljFZzgHV9syG+dB+f4ZO/7A85nE73vidN3qBRdbEcHqgQ"
    b"5Qoot3B+tFvdj89S4jRQAXpR3MrnOSb/M9lc8Lft8q1+UT1x+Gj0+e5Ej5+FVrh2iCmFmOxAriPp7L7VfH8EA3FDo+zOzqG+EyPu"
    b"0hd/dhePPhy5n+189r4vu/JKpQ8+kwteMu8xUSqlu80RHeIN22jF9nZojlt0lMohdMz9lnRcUzU4UlBD2flLWozEf9v9+cN+fdxD"
    b"S8LDY7agwEvNBLenvLS30erYGa3Cs+y2wcU1GgRIeCacwgcTR9j+oVzc+0LuNuvHDrcXPPInHTjl3vEtpMHe6bOn1prpcSxpZVJW"
    b"Buqps2N0vRR5u92stG1i0NnNvXyRjg+77F7oIB5OCoWG/EXE+QaajADQDEeS0abdw/ngG43InNoLLhyPDW8U7VfpmOU58c7G8In/"
    b"6j/w2amOSe3jxllJPiPaBnIEj5CaNKQL5/6+QALJg7EjAXvMmfsiHeVsPwunHPvg9hFT67i5xxfUgEEZvJ6GPTabix6CTnv2Ju1P"
    b"5Hicr8e67qHNpdvfMs5x/9APefQkvvtFsw2BFnz/+Wf0Y40YJ54rXyK9zmrSmW2rKWXQifWSHAr21zCqrFWW+JtJyiMV1Tc08kWe"
    b"TPM738+6m7zk0J/7Rw7aY27DP0f4AIRZUcNpq9+yvTPio1CfPGOifHFMUj3MJTBoGuZv7ci7zwHL89vmJC87UZ/2TJDTuw0hhxrk"
    b"clouibgrUdofSrqj6TGGAza6EH2TH2/WlmHn+EP5WzoQG1rOLZa5gve7+mT/h0Q+6GLLVbCzm/0YrFILoSio2Xd84ALdkZdKnkGh"
    b"I7gji5Vf7Zm/pGXs57v6gBf6sgsFG58xeAtEF2xdjVFwKyN6p4xSEaN50dUnasxo/1hsdBWVuN/ODvwqI29YyZ/Y9pcKuRLecXQT"
    b"DE7U67E6QSBrXhW7vQURZ/jgpB4IuU9im7Y0ti3h5FD9HS8+nv9sqBTr4vHMqJJAnB0DVpsaB+vzSsrhxnS2+FbWcN+hWslSGJBL"
    b"WeJP35Zg/j35gQP0bPCjYOKOlSVX8ialGuM6brgInio0a3Sm68dY5KNj5Pb7FBHErZY3Tv173hfRY9/kJ3ugNtx9qJQgaUWrSJ60"
    b"rUtzCPHdWrlWFZfmGgtMVA6obCvXFGJP5h/kGioLUip/wRIvjWVG6qfdvMLTTkf8HT+czt2YnPZhH8cNjo3ZwZZdCw82rG1UAtg7"
    b"Y4+RonIzLgbyJ9/8VjMxmfVHPpNmMtxjQzY3Wbv1m0smXLEtlMimCjqxEEj6UUzRlAlEohQPu5Dk/uRM981ve61XPo0vNOr3+VNQ"
    b"sbvbhuhuQsrcWtbyQlPoPDcZrwCN0txG8pSMANxVGP3Wb0PLT/YtA/Vdn4Vbu62nINTQzAfg2veGaBc7UEQdad6RwYFZXU49X2u6"
    b"qv72+6AxtyCmmX3Upc/mge37yT5bx3v0wRMtK6WYQtk0fritAKBATXlL4EpB+Y1S3q7RfNuJkeqM/ZXzl3rZi5/6Ykud8wPjSI40"
    b"9+Ra8fU627wk57tVHOemgmpDQF+3yGqLMPxGTQDyt/aj91glmm3YHCssGJpLPPvEHvuIjf+G6PIuZlGHjrro85AXD/U5Dc7HWovD"
    b"6SKRrVxuWkmFYVHoJEL+yj309lme313nMwyjF3/ZePBE3O3Feg4pUyXNAp6zNicFU0HNEvlC0C/nzEcIwvTUnD2Df8+Txb6yRT7T"
    b"9kn9GH9iYh31wBUEDhyvp2vW7LUjbEMmXpyB8nSudfBY6FtHtcjzHGN+gSewaylv+N0fc/x4ngzvPhl/oJG2vKRGOh3WyNBnsyrK"
    b"sWFfVVoij6pb7jvHDU8Y5gd/RsOP/V7WsjeHe/pg8tP2AI8cP3HcbuWrvKPB+hrrOYphMdmeNagaeW6diTd27ISLLJ8uUvmVsz/2"
    b"Fj/zG/pJv+ND9ETW06QusYgSh6fTIAZ9MknCDswO7pEzfeeMknovs+pv5xahXeMw7zEKs3vbM+3fsEEiwWnZE+Sdlcq+gbe3vzP7"
    b"ybMszXc1y+362T9O4fd6NlGhprHyKH6r4VhwM7ScFIMjAM3/7qXCc8HbFNUYEluyhc0v0qWCc9wtX5Y9Ln75yMNUs/4ks05PT3Eh"
    b"W+6Ri7msmrWgSDUmQRy809PbRTQcASahONlsL9Ct0IgTgp0hD/yrO4OJxTeYxAm/ieb7DK8Krpea2M+8emlDffCNwGoVA7HW22P7"
    b"c4A05G6cWFjTAR4MwNSgRiwRMNVt++Nv95X8L17dwJnet7+3numCvPe9MjbETDP/nvMxQvu4zAMByOcUWe+LSUYkb3Pubc676FPk"
    b"n1Y4pB6oYUU6w8mwMOHPbMzZqJZf5z83y5LUS9SpfYl3qpnP7exCfypX5frp4O4cwF41ELlLWEnFJq4gxiZWLOBQkqCcHsbdtEtE"
    b"ZQsSX+SVrILP+kZZzN+0Hl/l6gXjWHhoJDcRR1A8GyJ09UhpQ9TWcZ3Ct4SdauVyopJej/i6XvP9Lf+iXEHisjcYkm9LvWeOP5b+"
    b"61w032xF5fx0n9JzXyxNPUqxvmDUDm9WzByhDqGiQ25cyPLEUsciPZfo1nQR8nyThG2++7v7LBe8dqL4wSMlCcinbxrGj9y0vSak"
    b"Ebgw5Dm8GJoYWqRvEXwOkKUeXY49d1GEIWHPBSNBf3VvN8d0QH9+Oz6px16ge08168uNE2yqPj52GGr3A1M6+DqpRcSxMVzc0AA1"
    b"vyH6yMPe393P+4z+O/8XXMuX8+PrfafbIbopx6Nc4rhDKUiyCkCet9pR1qPR9Wd/UcIMTS8hqiaZPz3/HettqQFW/psP9eP8FyCX"
    b"3Lx/P6FG9a1LpGyMsGmtI1jmHVy8v0zCTmfcyEqKHW7XRqaGyp+d/0MXLChIXmoBxTPP2Fr3+I/PXW2zG6tTYbgqZLv8AaXhnQIz"
    b"lRufV0a6Zy/N8VZ1m7D9M7mbY5OPO8tINb/vTBPnx1Nm4uwGWtaqLNamG2wSjI44/rBdBasGpF3XDymNOU5/+K2Na/zsKz935RHO"
    b"c0busL96NzMDMCu9jGHYYD1iq8AUK0DXXDd775xeUBUmLHj4i3NL2zKaZzwyfLYrD9lbuZPcGhM4IhJrlEHDGRPblNTUn/LtOrpo"
    b"EL8W0SA//5luvcVCv84qvPhAbXmfYxePOyFgspQQIlyKpU044UyU1ztmQlqTq84p70HhStfJWv+zb361ccJ7rXs3PWtxzxC/mx51"
    b"5RRtU6+VrnzX76jTlquctdEdDKZrVjuOK2sjyQBkneV2+GffP9toOZtt//AjRnAqj1M+882fe0/Z8vGyt65iESJUDWePEaOt31+K"
    b"23oy/QurqkVj+JxTn2ygvTrbP3s3Z769z8V9UuN+yQOoq/ueTxK5qHFh8xRRyXUQMgnYlxro9ZVlblqAJ6GZ/44ukOs8/jN+FCH3"
    b"jg/BFt2rTLz0fvjhU/fpZnvDUFfO5kiixMyY7oIBoy51SK1vfAQecbSpTPMEIH8mE4/e/2eclH78/vXlfgVExgu3oYaboOE1djLW"
    b"plUdBj8wlTo9Vp1yZFfkagfRum+Xf/f9/4Ejd3zkrg/pysopKCvjHjSPZ0sbQ3KluGuhGhP1CPe4keLMbjyDcfiX3397m92cZcCG"
    b"jMcO4P/a3dLsH68RjV9Obi8rxI3UuNYziL21C7dZ0LP5zZDibbrOMLelkd9jzP7Kk/JtJnfZ67n05ixYIslLLfIFg1d99DyAUHlp"
    b"zJahbIZILPDArJtM1w9yyO9DWh19GCP2uVFpzjX5Ox2BhbfZwred4W8zh8ZgL30PkzQ8+2+fPdkQeKHvzYHqOl51OiQ5qJ0x280R"
    b"NbVoE7Bw0mtaRFPySiHA6QglNvsd/jjtR3uKr+tnCpFvs+P+itDbzDwZ9sTHE8IWMONfT4Z6RvJde0F0dLWh138pO8uM3NNfUT/u"
    b"uUP2D2fBP8VAx6Xi4SriQq+7/MrlSM72LnhGFavDut4QfUU1W3T8M/35MR/B7CqvXGYTjGj+rhc/bskBGR/9SFp6oQ27zzmB0ulK"
    b"pNjYOYaL++4q6eoqHC8trYUULMYXj/OLCG40STT/irYf/IGk24t/2zmz3L3hbEHFsPBslr/ctk5PBcN76D5rgnbocAUSyYyp0zrg"
    b"yZDSy+OuV9izjPjwlMRiIaJCf8FQ9I9k2jOZ6XV38Ut+sNfv+U8Ccy760YHXp4O9Gs3mAu5awGTdqzMkWgoeD2U2R0IWK/Dcn8kL"
    b"uOwafdvTuMTWC87YJ7W5wnh2HGYsYyDzla26SONmH8PF+SPRbZ3NNRN1y8OYhjCoE80lXz3/g317sfkX44GzJ5fbSA3Q0AeBTbi/"
    b"+pvOOeVJPdvoW+P2x4mWK2v2MFe68Wdy0b7tgP0Ef/WZJyUs9J5XOCJ953LhcX9K5LaIbTcZggZtOBa42Y2GYzfipFKBEq4s6s/4"
    b"8MAB+wRT4GXujiseeBabw1qALhtvWx6deMTRsZ71xNPkNoAsGYfwjY5lAyjBWhz8mfxBwuwfC9AP7PCf3/2XPpfggSt33MGsQnhg"
    b"TYqmpzEJXiTeDcV2x9tBQ8FzRV9y/spalNCOf8aDWSfLt9m/xileew7zj/Um3h7vfGAbeoi9tLKbvEPzzPIgGq3YrL86XUZEaqMq"
    b"Vu/fbNQ7/pkevuUrPj//GWdTDnifoAX9lL1qRDEMhYZFBSTV3VTP/ihjG1gDlQgy+WZOWL0nBX9+/llaZv+ndxv0Iz9yW78iQN/f"
    b"1mmwN6voBJTSOWhmHxYZLrKA9QQJ3S4IWcJHCd9mNbyeI/8/0oP3vMhip8f6YZupZ27G8a/37soDi1bKTaQODWa2VNfjzsHdLgu8"
    b"6YIfE7/DDsWJuHnFcV/+1dk/eqChH71e7zb4OUgmXYd7kgOTZfemdNLBsOTYsSUm5opeg3eoD+cjQaf6+lyqV3QMJefveA855+e3"
    b"P9menofiXrNBSkVi3C1wXZNwuNeTA78Dox49wKKsQxptNj0c2BMm38y/+vbZn1n2airT8/xn7x/2sEbEydVrPy8nRifxFQXZJkel"
    b"lAef5/hlzayRYJj2ox2i+wML/d35sx+z9HtXAQm+8eY9n7ncwfCCQ7i//5fo2+g6FC43ZDAAwi/NXld5tZelYru6uJfrBrAJew2w"
    b"MkH81R3M9gdd5pgc8nH+yyyPJt3XtkutTrAx5TMerFm3aTBJlmbSG9ocCzZcx9rF3eVy6UZwwfzV+R67SxYcq/eznw1dHLu/5zqI"
    b"vpBWaD1sPDLL4VUA3kruiuS9TtHabtoAkdZ4OqwSlAL+3dnm0nPuVI55ame/pHFfc8rT8JLxevw04r58tBPJOlyhZHfihn2/jWMZ"
    b"mzzWqoiQ0c6XcTV5Vtn8nTwuc9DVHHsUDgn+qpfv9Pgvo2UPfFndw/exXyH1tThnTnG0TnPMxPEsr/JYcxzALD2STjaG+3X5dXqc"
    b"0n/Ngz77ROQ+5Yc70q2LHFNduO3XmLa67oluOjhrZKUIyFmX+lJtZUVaBXEey1+/IyhJXBN5pQV+pk/2jwlAPz8dNjyKCU1PkdIt"
    b"hjs0q1e+GKH1urMOcjpQkNXgbLsXvkHLW77skb9+qW/2FG7fV/AcgyQwz1xbtd55swVAPbNoZTcgiLO1Iprc7Qq+Y82AN/7o7b7n"
    b"rZcZabYoXdNYctWls8wCc9LnfNnvH/l0ZzXw5KYjUXyPLVuur4Vaipi/3rKYLwYO1665FDtDlwH9uh455lj+VC96tnxd1/fZCeIq"
    b"l2xeKmYLGzpbhQHjC2F2SGm1jM6lrRToHHUS3mwNkm/wZY7Rlh33xVq0Fhknps/vi8qT4V23yJRAuT4diM63tZgCMoPynZ71lR5X"
    b"K/hWic6FbU8HuAiR79E1x44/39f2BZDjMUeYSEh76nAr6Pm2n8O4RutDHVcnBOtUchwqPSxUzMb5Hiu+fF+/2P93W/O8tBS579HD"
    b"ecYfGqOQSyoU5U0AxeTZJszsAhwu/qCKtX2VnOBab5uI/bKtaTyI+ane+MQqITfkeE9+n9k9dAo4UwHRcz9kYCLOgSnPXVWxzBI5"
    b"m1ZdvNpmRwCfvn5PIOhxSvU5LTgdpPdHIay1Si0Mxx/lTXUWWXTrrvGoEn2wM7r44ocwdLvZ3OH2DZlBE880pv9BiyreQ2duc2Ko"
    b"TDjg6zr3u47Q8xK4WpPbb5HpEKzsvQJn6IpXh07+Oi0/4odXWo5PI7xbPXo7evs8hNNljuGKcSNUUl3sFEc+jmCs4vmtjOBopWQG"
    b"hPX1l2mxlv1nO3COaYvPa9TUxN5lhqjF00g5h4urdWYoLiri70+20TNhStu62rYs39I6gl6Ir9MjL7tHEz9d3nD553r+9ExvGJvh"
    b"HtbUfIK4UInLq4SYokQSrttJ9uwcgQ1v6pz26PM9hGUZCX7dn5hmm/yOJ/KwN5unn0VH94jP2a9bRkM8L7yhFccBANXv0tkWD/g0"
    b"cWu+dNAzzBmjXO6cL9sbHyrOv8rPsxeXjMVHbbOALC9lEcUWCRg7ToVWJhDt02sdog8Ih1582kWcs5rTxdfvS5n9ieGVL8/5Xm7X"
    b"3XWM9iaREAnwtFsLQQ9YYIdyneneVHW9ldqMjrS+n47eSJ7/0p9YalBs/qgxvoCSjum9/w/3UO3YudihHC6oDJwDv0o2nSCC+EgD"
    b"/qqH5+cblNfxaR38HR/eZzxKphFNAfTY5pUPLwNj7hMv+MRRGsRrzHRtL5FOYGS9QngqkqCx2JysREc30gIqi9Z/GQO8z/7Y5tAu"
    b"M2z2Ehdx+ef+DFE8epNBdiAv3D7cbyoHgRwNnEP3abwRKZ0eRQqTbSQbShuz0lb4Bj33GPVXu0t5SHrHziqQDbUZWF4XUCnoqEm/"
    b"MvucBS94qBY2BC/rFI4w7Fhw+/U7ki+2Wfz0Nr7kDofmnrZgY2idE4Zh8SsAYf3KRLspcKrbRXRBc09bMFxJajieLs32G7Q07k+x"
    b"yTNtIA4De98tOsG2ZVTj1vVMdNUBO4MHRzryDwc2BOER7yNHFZPirDJ/Z9vuc0GJR4K/xPEf+JKm6qPXsCHxro67E9kvFdZ9pVcp"
    b"wMmHsedI2FS2AYH0wu4qHb6hR0bjpK+9NvxL6R6/+1Fu5iSVkBt1ABrE1TorFmldpktCV2cULWknDG4Bbs7WgP8GX/5HfuHDfaG8"
    b"f++/vcShskUa3Dsv84cAAp5g1hvPtDfQ1wC7qpBL1DrVolbHfouupX7zP3xxIj/E7zzjtYOoizEDezfRA22oprdwgdPN6ijmcePv"
    b"Da7SexYnRUD4+n21RWgt2Is/vY3PHATfHe91CJKwJJFxNCeG0yk8Bxe8gnDjsjlOV06i0w20z1jLva623PhlW/OSC3m/pyfGVBc3"
    b"+r0/akzbnFPAPAidLcbvbHUiwZTY5PNfRTQbA+rLsUMmYJCgL99TG5jj+mcdf9JCcPZ7bpKyULMdkTVxc7zL6sL0zZY1d6rO6Y6L"
    b"GuzOC9yhmCMncy1+XWZm3oDFz/L7pIVO1+8t7MQqJ07ITYvlPcqJdWwIQr8pMKheraTpHJVkHiCrKKUbMfu6Xr3NVf8cK70E/tGd"
    b"LqKGBIxrNtRKRP0wdbU9GummpmGBTceCVJ13MJDbYNCLm6/f0XOXifp5LyQ23mUGd29r6QRpVzbfFucUnFWEI3OW8UbrkrAMXXtK"
    b"KirM4eDiX+fNtOy1ty1+ecOnX+Lbp7/JhM09r7e/8SHbVjEVXU4+jGik22GTCQkHGTSxbelpMCnueh4ZWuPLOuUvdY4f+x2f9uZZ"
    b"axq58f0NZ9VWVPQVC8GzI6SMADBsAbsKAwyXsHFHCmXo7EbQ15ze/LK9seSZrl/l5xlrX8gHjpwQFBCSdLRJDgFAYaiOXoKEI2RG"
    b"TqiOWLkcwXass64I4ev3tZ79ieanOO7Jl+h8/1m8gk3Hgl6lXggEDbtNl5IQNLbq8SrAFbBJBps1R3CnIn8Xa7/2FKhg4rE/5r5/"
    b"zIB9kmvEgezeUCuDYrWCmhTlCE2CwWanmPt842NMPocw2moqouLgS/xVRP/OD33tKfjEJ969hLlPD8MSM2UnUAx4sYuVCXDj2Gga"
    b"NdHRdAxvvMLiRt7FvWxau2/QMt/PUi+1FPTzuInqw8dsCUInVBs7mzSlKlDZFUXo6b4QQSwQi03FDBuHCSr9EvL0N+7r15zwU78J"
    b"93TX70BY2T1xy5EOyfehzR81kYdASNhtsxJDpKqnwpWONjWJF9/hzQe/+CWO4iT1Pbd3BOCetKXtxUgEgOvoDCjhvCZdWnZ3p4hV"
    b"CsL1Q1wLvAj5Dl88Nv9cfo/nR0wVcnumiHcrrZVxZ9gnQdCpkSXpyvW00/d1fwwRfDUyNwsQvsOX/ke/0Ccx3QERyXcJ5gdjqHva"
    b"C1JTwRBINsOmCzo5uXb0URDcrQScSA4X8Q6Rv0HLZzlq+VnxIwf4HtPptoJh9KY7cisLLGrrmq9PRVVjvh3JDHVl2XKdUHq4XVPj"
    b"d+j5z9zwM5+F2zFx16uNSN6uHM7kAHTsyHrTKKYU7vVbWAeJ2gN930US2bUqrX9Dfj71j1/o2Q7Du+9+5DdaZGAHFS1cBuBJ2MHK"
    b"5BJJngwCTGhcKsIlESKLEn78Bj21YxVvPTz/Iydra3f86L29aV2493yeQ8Lct0ZopTrhrk65nUavmKhDrhHI9Nh6AL9Bz8f88Av+"
    b"JZ6835V0bsJ4DByX0vJi3Wv+TU1Dc4w2eLm1wiKZDbY3rfIrihvfoOUTH/mZ4/PGk3rH2SHa1YVCb9HKCQFMYNFzxaZSLhoFddym"
    b"87OQTt7+Gu6ly9/5yC99i3q74Jf9Mq/w7BEU1pe7Ta4PYE5Ex6tEUTslAnmf0rLD5mjfsNEWQ4odfQ9ICqvZSt/R9+f83//KgWoK"
    b"fd/jEIJFyeyHSwx1JJVjE68WkuOkxy3FnFwrtQFL2l9uUDtY0Df4s+x9Nk+fv+e0+3i/UFVjVWClBSuXGmwP1uXxFrSEuyJ4i3FG"
    b"Eoix2RLtShAGv86f/5W3fuJGGVJyzx2oFou69glyPKKTD9xAD9Sklp7Mwlsh2ecGkSUzKYO16b8hy//luz9rU1yTEe/6ZsO2I6nA"
    b"tM0tosj42S2UAfrK8zQy/7tm3S5jaYy5FeXsG36PtWDj/Zgb/ix3MUT2+1NPOvgpvexTlWKgVAyx294YGgtSMbrY8D1/cy/iIcoA"
    b"0F1H39CxT3PXT1sIhPdZif3xuEbT6yrcbKuLFOA0pAIYBaV7bSga9OYaq34d5DtTJItv3NkH//3ZN04A0r2Lnmr1CteSCNy1kVjZ"
    b"K80EL5h30vVDuin78BqpHUJzGJ/x6N/S8rMMLz00z77X1ZDc+5fyIm0TJd/c9vuTZrFUOuZQSNgrUjoYEHZV9ieFX0FJv/b+Lpb5"
    b"VGbfZnWe3nnZ3PkgcgNARlcS7YZ9SqDbjZGTC0pVjWiGzXaZKTU1PTs8DrL+Oz78JKNLD0v/Mo1ohe/6sudUb1eKl629Kvd+aIpp"
    b"yGLK2XJt2hC7xoDb9V4Snd7q/tKv+UkmlzmxZwIgwLH77FDf+adUibfXYKI9lnAvO8tjT4fdRiemtT7U5vnsibm5k6a/u4MXGfz5"
    b"/qVAf0DwaHhouOqgbwfr2kvJxii6BB1i3QlbZb0xwha8uJfjrKF/Zt/HwGSapZ50xwlbZpx9Nkk+wXbBoYd/IFFAWZbyCZr9qz2x"
    b"dqGtHY5U6mkEeEDVw3hhHdHRYyj4s1lCmAFtc1xqbMtsdeVB6DJXkzumHHnc5SO2C35A72/w2rjmZ9CGqb180oZzl+Ixl5hGnmiY"
    b"cxTNS6SARlhR0an/w15Ky1hmy0vXlO/75fM5zn/F6H7BSGyfuGHD8XrkuwI87ledcjrq0AFZ9/t+o2NyQXX5ptbP415aBUT1TTqE"
    b"/5h7ooLV/Y7kSqut3UFtqaxkXHJr0z4qTjBRtBNaoxGxtdZOSoI3nvC+ekdOOSZPPM0nximKr+8z1oq8WqV7HMqHFUdcVixaFKJ/"
    b"UIARLa+xtOkna7zijr6zAvOr8vpjl8ATz/4FF+m5i0uEWW3SV6yQIElXS2fn4B+RSb/uhZNBRr1G7psLNOyySPkyHSC47ND5CWvv"
    b"GTufH8IrkIHbuy1Vn/bpuldT5KJcKTPDwcDWKBKwoRaMwXLI68n46r0Ey6+f7HmIgQf2bH3tIlRNEOG6qZMxJMH1Kqlkz2OTK1N4"
    b"6ekI+HE/WhrO/Nkb/9PczyKbsx1tPux50J+0TNA9yUIR5S3bNqvUsMl+16dU2Ce8HmE0uyLc4uSX2ZWX2RTxqgP097T86Mf57zml"
    b"oFx/3DEkOfk9R8b9H2vXsaA4tmQ/iIW8W8obkARCfifvhUAGSV8/kFVAVmf2q8zsWcybmlfdoyDi3nA34hxa5mSOrrKyqaShO/fN"
    b"vAV2F3jxjdM2PFybAxgkMsL3yRd7L3/s27y9mUy/cuo//+6JK/E60sjusdfIckgsuEpxuCJpQAd97swiOuGbhI9caMEXUPZMhHN2"
    b"5/0Xe1O3HOQWB5MPeKevOGSCT/uhDNvrNlpZBaXlduwkjQid2cjJsnykY9vDRqckR/4MAl89Pzf5PLdO3/TwmY975WPyY06SlqQK"
    b"FHcld7vp2giGcS3U8iquiEBfqw5k524ZB9ku1NZEvqYD7eSZMqTV1N335hH0YZ8Sescx/dwl7qBK8CzcdFIoR3IhDJwmKAMP32ar"
    b"D9TrtnIgc+OKo6V9sfcO57laWvA9Ft/+mfVtZ+3ma5LnnX7NtmfUUzGkMTmhLyF141Ez7rv00ekNFqjMoubgS1I1FO/kmgCp6Nds"
    b"sgYiv2imn4YNNd59jOeqn+A1Sk+uEnO18dYMmeMZREWshwx6Mx73t0yksHxbs+GLdZT8jNx3Z+abesCme8//ly7e+CJufiX6uOPA"
    b"9Omj9wWOCIzLxeUqXjp49HQU3vDxAqUN2EDbijsgAs/6wQLUNvU9We48qc0tNh8/xhsNA3+/17MmlcG0kFQXHbnoVsSZ3WrvZBg+"
    b"xzil2uoqQ9BJixJ6P3zNp60hYi93X/Vetn9iwOxfc5jb56SJsmFOF2bDnouoXtyWu9TtPEdB3+ANnpjOsS3YfpH6mNh+cT709zvZ"
    b"H3Iy6R0j4461/c97a7570lsfLl/GsNaCrLPia9dTzphqF8aX6+HAIWhln5qh8i5Xdi9k+333X2R64XjQw7O+ct7/+5/3U7InHCxn"
    b"UYJvkTtQDpNZUCkAWnJQOfloP+MHUKrOOKhLDUqFhfZf7Phxf296d7/OjzPtTX5lgohBh9ASxPr1YJuNvD+ULLEjMalHNgp/SS42"
    b"1GLDF8/0L5084yL7Eae4bp6tbrJo6G7JZq2d2XgUFE5MsuPJ6CwPJCtuAeOQI/PtbqP64vd08RmX+Qu/jbvVVA9/N5b7S8ZurR0X"
    b"dKQHQWGE5KNwCPTaOFl7ra0BgJRJ+wJ9oW98k+8W58Jf/eF/1DqM4T/mq3edtDMCOu1RdoSgWoHzWW1WrJ9p8RoT1USLFxVAyZtV"
    b"rl/6JqK98U/d8fIev/uOI/Ar7skf/esuN55Xma9IoPVieZ2OQAdi2FUcs9Nmt8dNmCw36DnU9b7fqdb2C/Z3mXu9C97uzE0u7MFh"
    b"fMe1uvdEqk9jnrBfHvPUwHGc8oKHB9A9QCaaHaSaOSCHMT6QQIxEx64vUwDGlDKDviNLEztY+bveyX0R6uJP8vpsAR/9Tj+zlmDX"
    b"bAYiDxbOPQCwa/LAxTEdfTqiWYgf+M4/Riqu/P1MvuE4/OJN86Fb/vWoh6u4Ee554ic8i0zTZY+5tYZCVFreT7Aa0yCVnPl+uVYY"
    b"C0Qgvq1TGZvTgRSqMj233zknfnvLUZFfef19//j+fvDCWH/VXPFc/ebu4lQREcbNZZsh3F7v6p2KTnv+4GHCGMSzfiEKGjGjA+lV"
    b"1k918sbxYXyaI9LQY8adk7LeygUTLopV84d0U1PHqIih4jA0fjZL6OkcHboqAiAD/qkcNxkaaP1k77XFn5jJ4JRf0UJQanUG9lvo"
    b"sAuclhMEA8zIluyICdXwGWCx9oJ+xy433/W2e/uPe/vCNVeBZ/MoZHCRAGm7csTxXCYX1CUJCInODpfsh+yAdVecHcr2PETfuiu3"
    b"mPe2h/zP+/pq6m778NFjFsIz4FEHDzjqu2VViZOZBHQDLaejw1VijOsB4c5TeT2GyndkABOXqV/n8V3PKnuMfjGmsGvnXSgfrI3G"
    b"9JshrOmIYsytJgIJw0W1nmmqXu5jj/v7XtUdT3+81d6/72YMee59J147+bc8/RM/3j83vTTGdbzLHDeltqC9THS7o5W7p0TejMWt"
    b"sgHRziiv3q0ivpR/PwfY7fsY9OyDIHcMb+MTTl8ef9fEe+5Ez/v0KnqojOLy7B8nMXIseU868djTm4QZD8K847aMKCTzF+rJ9iZD"
    b"az96RLc/37m1b/kM8pHL98WlwW2jx593sOcMHk0ErUQU5jhFCwriXVoqpxmCkYFF+QXs6O0CRfB39XL7850/t7xjJD535GsKVp9+"
    b"4+U2Dk+udE7NSxra4M0GU+j13G4U/XY+0CO3F+xjojbYuDsxoNmTayF+87x8wCF5fR99jhRwjrlH7H2PQJM7k/6yREdV4GpLx/cU"
    b"LG9oKNy0u548i7jQfPv7/+AFeseMhD5xAiqTBKyLqeUQfkUr5xAnBuCbSrrrJZ8ZI2Kx9QgIbfNiiT/8vv3OBu+wChRSFZ7tbrfj"
    b"PQAE5fPYHfArcawhU1+loXa2x2a+ln1hSqQ6baivyCC91Wx329/OpwbesTw/wbnv7Sc3FJJAaxGC25reIsIwQRqv6kyinCc2E3ct"
    b"XDv7oQjb3vTar5zJN65F8Y2f6Z5z5b84ov68G+/4uW4O9PdZFEMjp7dcmzIuu3amHFJcucn2UuZskEDaTAIEEFLOt9Wu/JYcyP2O"
    b"vnLdd1hdNpr9jul7ZgeKsEFw2sHgKqDdcrm7PRY7kwZx/JQjiUle5dSV9oT6128jd14doQqder357SksPuYPUxk9d8N0YTKmyzGq"
    b"xKRsLkdKURWJRNNzzEGNs9UiHwZQSVyRL8TtO3/OWx5380e/+/pz9/EevvoZqHd67OPOBFn44Jj56KiWnaUUpCDZLKnuhmg4ykrp"
    b"sntpRrBgTZsvyVEGonDn4XjjYo/eZLA+vi0opvDMcVFFW+kDmTSUrvssjC6lBZfa6Bf4NrJv/2mOXMSkiQv8vZ/xxrX0tnOL/eK6"
    b"RLR7rLjZpVtDGP2IRaQAm8e8NNogjUdFrZxjMoMEIZpzVbWp0kK9XpKz09aj24QXhDoz/0UO6M4dtwT3vvads/5pm/5d3n1lH7gi"
    b"Z9d12g0k0rsRiZb5WhwOe7E9V0zJ7niZ3nMgqfPkSn8BO/VfbGO/8cC/cfOKn/Fi0Mv4qAtl7Xw6qwAUD2YSiomQbNnz1RhTkXNn"
    b"2ts24gxOHXrdNiv4tbty38m447vEUHjHr7zHdbe+z8s8a4B376IM8eDF2ANj3uyR1gXYsdHHPXjhrQbm/WHAz6cuhJoaA48nqgnj"
    b"5kdySOrHPvXOQB85HiqYeGPuFoxeNcoH/bydpzX2IWtkYEb1tEoAOW8wAoaav3hO5m4HCzefYQ/eG0eJ0Xm3NOWWA9/iiXavR94w"
    b"rT72aGnv+UcxjlESY4BK54SlcSK2jGkUDxIRozfE9sDv+U7d9bUKg8i3dHJ/K3aU/hbL/vk+945Dl3n2UdTwUraOmJHSmpz3ZdiJ"
    b"Bj3ffrbm9e0xPF5cf9UBvblE5g9184YrZrzjerLetYoftRl7wamdutlB6AzORDa5aDXk0wIuApK5Csgk2iY6C/Y+Ouy/eG9CsZq8"
    b"W37lO1ARSvXdJuMf/C0vm8z+Y6Zib5wQq7FFeE+BF2h3HuPOQfhUZJusNDbe3lW9BjFGazwLP7TJmjgY6LnZ47y+8Hv3yPzwr7ok"
    b"b1tDuJCirc+marIWjG01dhSphusOigcIIuHnJ3GrCT+0iYbd8uM8Ef6ND/GVfwk5LT56fqxm51ZoIQBwVmMrWPJA7/ulltqxNFCn"
    b"qE0+I6HY7Lzv2Og3Fq3XvOUd73jYXzLsJu8hAzupQ3+0pJ0X5lJwtBM8mVVFhcBo5vXdnEJoKJ5DUdn+SIa3t/W4fuUBr35ff3me"
    b"W75pl+QS8thgUf2xkEH/IkwKwjXMvFJJPo9VLoyDgE65+A0Z3nYSlZsc9c2H2OvHNy6OTx/7mgwj72Q8vFyyg1t5kcBsQCem5XFz"
    b"NVl2c7pW4Vgsqw/WUPSNc1oFrnbnBymDJ2Yp+K7daj040PmJCgDITi+8jt5+pQtUS++ttBNuQrkn44pVMEG1dY3kmq///g/8De9y"
    b"sKF5vK+x8XY29KKI5jzKqRioEEgvOiBPNtkGu15j0zihDDgPRZ9/w/7hL76Kt/j+wV+9473Hn+GFEzcbWl1AqJa8BWD8GijkYySW"
    b"2uBn5cHhkb3j6U3MnhcT/roct9wb9ODsI3/A9gmWRgsHP/ctAAeKEAqK9njMtnvHX4Lp5r1TVwPaYHVNuze2yTf89X3mC67XX5iU"
    b"Sh2KAvYJPw3sP2I7S3DcepA04HI2/CneXi2OwdPdCmEJgMPBHj1rMScfNsA6f+P8LW875O495zLqtxmKFz7xaz5QU15chVeBOK8G"
    b"vi1ROKRAAkJb1hISd3T9ierUfBXWqsvDmF7tb+nizm0V/cLpRO9vz7ez2dx0Ar6wbF/v9dqm+u2bGJgwIpVVgrODjHR48fBBGJ1K"
    b"2znHlM+gHY9tjfMFR8P69J0zcd8tavLp9nfpHzVj8ZGTnhoOjzx0HF3KidzOyUd5ztvdCa2RHD7k+66EkOOKuXnIHnE56BPnZ7L8"
    b"eteqPnJJ7o/P+U30uN0uosJoB97zF+xYnXEvpEgjQ+rTVj0XEgnNQ08bEKh9wz73WTj/dM+13MdcnPi+dnslwq4oP/ZOV6NATyUZ"
    b"XE82iXXp9uS6sRWuAb9RKHpDOuKasrp+KFxQ/Jk+3mKrc+/zvHgvXtwbzMI98F9Uki8tbUBrrlQkYEKjMxtaXdiswGoXfm4FmW7b"
    b"TMEuK/uNu3PHX2gC8RbHhTv/xquGfjc7ehUfmEG6Oh7zgQwYRMnunIoyUtWZe62yy4B7qYQIW7aZL+44T8N3ZLjVKsv9vrzDl/8j"
    b"D371oenr8MDBFFpsw1uyoYNRrNM2SfnCFbrQGt0sWIHuQxfkJ1ERmaldvyPL4w3t3muLXzy+L2fOnKFHvqWScqyIJo841SwOZX8G"
    b"1GM3O5uMQLH5isdGjQQokvKp9h2fep+jqZvPeloa/DSK4RdHOoQtdvUJTkJqzqGt8yVhCLJO+0qQUHBaNMLH1+Eb9/Q+Ex84/sfc"
    b"+/jyW3L6MAYDFQFXg1Sq8KBQtqoD+hOrEMm+xZPudjaFKFYIhKMujPrVuwFDb9i9zzP4ymFC/jGAvg3tDbTU8lDy0K2E75JcYQ9Z"
    b"NTBzVbolUvUnZi8FG6wv+K/Z3b7lL4fpPiMa/cL8Bv03WW9+29VS7xMc8hN3eryX6UF4ZE+9LzXY1i3PBAEDi0WBzNnYM2cbipt0"
    b"wTwSS03/a7679m953C3nru58jff3kFtsvZ+bey9hdeFP3iQkkWd++4v9aIRQVdXGMdzOg4Zm4EEMXF9YDr1iZxgFMUdxKc/qUf9a"
    b"XLvdyS5mb3WIxPSfce5ywsNPcmI5X/msCGihtKJtjwuuWLGu3vq2hgCsM+roXk2zYUka8Tt6UG6/Wzu5txz3Jutn3Dz8M7VStsYW"
    b"IwCCDMiRwlgEmeJbpeLsNUZioBC8wjGuWCLKn+jjt85Fc8+t8hd/9Scc9OBWfeBKuIWWkt40NwR5ph16jzpiBQb7AI1b1POtWz2o"
    b"j4Iu4jDt/EQP2M0u933UGvc/sQc2PuWIl1C+nEN7ORLLUhGOFgABCjWAVQ5SZ3lFOBtyTdE7iPiJPRABup1N7GOvl/Wcx/utNBsO"
    b"c8aUy4mQNzxvUxVcp7uNx1I784TwTmVv9tWILD5bfccewU1W79fO9D9xaTnzgc+g8HRQ+y44xFto4M90FMgVl8I0AiLbrnWhLBRl"
    b"v+f4+rT+5Nu/eoz39xjy4zslZxqPWep045VKwzabYMk0dT61yqQQCgX7KMYjDY/VlXNti0Japfg797EL7xiMyBs2/fu8/zXjoJLZ"
    b"o9cJlNVZok17g1CrN/QRsjA9RNDBQpnSzFxHVj7SkRBfpWD4jgzjzVe/7Y27L19180/8R1kEhn7yggx+6PcJQZxMyySul/JILmJH"
    b"ExgR3Nzo4KyijTMSt/X+zsv4BVk+mf3QgP6hl7U5JFWuXAqNBkhdSrBobOp5Y5jXJE9kmsmblEuAEvH1+v9Blk/m/HjEeOQRDKqq"
    b"G40TLxemnCeGkJiDdxnQFURJotTd3WRjVdjpzrET/h9kOXyUZa8+SLxoaJn21G4Pq4iznYEKvJq+AVijkw2+fkUzgLgWzKW4Mpur"
    b"8f8gyyec8vz1SSthdnshls8To/IYu4WPE9TayAlKxlzokBOVnQKgBkYNcdKfyqK81Wv3/virDngN2F18/sEVQG4Te8KFnVezWUCm"
    b"m/hoZt1ZyKLQuDR6qjodcGWX4ZAjzXf8KTaFzh0LYn7mvs885BMOOEqTH3Xalb75OpWCCtAmFVeDbNiMa0s5RtFZsDI1wxb92NyE"
    b"siD4h/L8Y57qg1zvejysdHrWKwKYItrUlYO5728CufNGdapGHniGyDYKUs+5CNfWZdK+o6cP71uv2nXNrcfce5Mm+d4mHHMi9S5u"
    b"zAN66Qf8kMHcvBynlY0z5ogY2C4nvvntXzHvPlduvPf5r97Crjo/7o8q7DlYUkkP0tqJQXBlhvSyjC5To5LqvtzHkotrrcMJBPOd"
    b"M3uNHaV/t7vy6g0/84DXu3O/eI/6Vb+SqQVutyMGgVPrZT1i2RG4YQ0dURTY0apLMBPUOpDftAfkNfO7XY1HXvCP9/h3Y0zaID/6"
    b"HfZMS5Cnlgk6+263YhjuwMUl3JCwywxLJnsh37Tu5Voi8P+HTPdZULuLpMPHN0GuODx6DhsqIbZwekwWdA44QON0ATxMeeQ7PddI"
    b"ubghW3ZCt7bbQ//Fbm+yfpxbeKXzx+ujb84IU1Pue9w36Y5r7fVilMkJdC9Vl2lk2fobcN1cbFRJ/dz5L3ryl/tbuv+O6+pd7V8f"
    b"H3UXfwSxlr4FzACKEaHUVkCQZ0JduypEMU1StWWLZAg0VgDxnZwqkuzirovXjAv0R+3/Dl+AUh4coOpJbS3a8+rpsCsEO8FQ6iqe"
    b"QTgzDatUjJLXy4mttKKO/5ssrXa3GRw4NvJxFoqd80euK8K0NZfIJXKcxWSUFeuFSRj48ditHdaJo7lE+0pVwF5H/os8/8j3gJf/"
    b"ieBHDUgKfXi+Fb/Tsh2FTX25QP1En8YjtSHGZsW2yu2mjTGxv1DUfznHv/r9911L+HaWkOpjTiFSTyzE8Zb/s06TGBU0O6WJR8Nl"
    b"BwSge/JTXTme8/nKjg5TNLjb/SeZ/lUWFns2MOYACiyRR1oOKwwpcGRtWo0SBjG6RU9j28fd7IfAaaRr7T/Jcvs78BdO5D/m1rh2"
    b"/9DLaTkdebrf7QrU4bWNJ23a+HLUlUXxErSWiZSX/TEwCd/s/qMsVHv754aP95vryAdfoYB7mpPsLGMFh0vgW4f1NFR8dAAawlGS"
    b"ZFtRbHIF7Nbbnv/TGf7He+o7XKc4y373OncYV0nE4EyhoO2vaADhF8nKOiSSD3rBC8ly2Tm24w/NtPtPssD16MPz4+8/9la4ffqo"
    b"XSas5ZBiTza5XkNw1+05h6ZDsmBlB72WdkKq2ExmcWhG2HdsNceO/eJ2e99jesZzxp99E+szpj7JZ4WPU5UlN/Nx1Ru+5oQeMy5y"
    b"hRylYQ5336nlXzseZQgbtQf9D647bnjmOntIrCmBy92gqDHn6LiygTdSnR4PUUuIQrGL9hc2gbsS/Gp+Mzc3m93y8ZtNmjiN4frV"
    b"Y3mXY5L66ZH7spldMA1AZhKSNSRVlPvBl60a1xpJdKa+UVSNBdVYdw5fzB9uOS/49oa10lf1kzfMAQYf3247SwOQagfZt4CX0opF"
    b"S2PmxFM/W2NBE8fYpZoC29qQ9ZNvf/K7Kdt7zKEzM3bxZjs6UOQ2Vf2zRvQSZmRhzx3OeEtNNhmLtEuJnNz84Nuf5PXTVn283QI8"
    b"OGzD8Jj60BU0zqdj2MVEU6c7UfeSLMLbcGbQwK+mzU++vXz8Nr1/vEnRbL+0xZIw0+ja6XA2j9fFyooSTDVQIQVxTVIvuF2RM1z/"
    b"4NvaJ/auRfShc69VRNI1L/Du1ISNF0R5e0t82OMxpvdJeAlglW2DrvKdL/bZ//z2J/ZmEPrxu6HputWkdjOZZ4jR9TwKDshYnEQH"
    b"2tJNCyj5tNs3Tgh215/87k/s7eLPb1OOYxJkggsKEUdGYDl2sF2K5SJugFApN+04wNIxvKjcVfzBt5/2Rt+5mGedyzuAtpy7oD4f"
    b"mmNLlG7PAcLEgunExGev4JsYm3U7OJ1P371j97wbvn7kkhIX/RGTUTe9lSGlQo0XF6Y8m95JVU8lG8L3eoOAJEzHa4HdV53+Vf+G"
    b"QaH96Yzka65qRxSPXlB5mPvJy6HNXmR1r98CsnId3XgkSNBr69bLVykguPLMkz/9vv0rr33W0i/7L3n/4AMcRi5LdnQ5+0Mq4wBP"
    b"tx1/kY8yKp7xnbcWp+AaCry1a+Kv2qC1h1819LDeZ4Vv/93g3fctmvpXP/sVdy6vXpDxTP+9HiB4dO8VzpmYMjV0ryCSEpNlJypN"
    b"xuw55310Z+O5qH2xPnPz8v77P8cXYMtniiRbfF6fZ2x/MW+BElmGTs7xwoo3nmJPykAXuDCXJXJwJelruch9Zpq540J/Prv77k6g"
    b"1QOHiivj0cv8wVcBGFd1HQ/WFHI9RlH3Zp7WZz9suZgYC6S2v3Yf73PjV//Zy37Oy3YvFYTbJyYgdoJjAqV1V+z69GQCsTmU/AGj"
    b"+0BxpX0MUgCaHVAgd7/Wtw2ce70Zv/vNr6uoso95IXY8Uyq+h5YYkSVne7HBzAx5rWrrijxqoINgQ8fiLg2L56/95nMEv/UFsPtb"
    b"2kc+W2Y5Pv6sDL7GgPug6Pgqw12tO+KD6lgwqkKXLknJitU2rR2yFIJ+zea/3gs+t/erb5N15OO302iL6gBAF4C3lEfsItGieAVS"
    b"gBhGm7nUIGwghRPoO+TSfOe3f6z1X3NiLE89djT1KEGiYQcqAM632znvOT8LQguwmTOkyICcLW4teYqhM198P5mnm59YbnZv/8yx"
    b"XmedDLJH7OnwkDFhFsIk3dvQhjK5fuTxVNC1HnUFfcwidwkmaYwTfi3m9iES3/3M6EPkVeWebxQvPgW9ix7+FzeT1Olpy7xQOu6g"
    b"J3h7bgsK6AH3erA3ro2qycLrZyXmlC+d9VCkbjW/8pbbqhy9fKL3Qni8W6naap0VFDEQ/pzi+saE1wuUSA6aO7l1Rq4Ct6uMFopM"
    b"Qf2R3j+Ju9LpmVdnG+FaaudmFCaS9HX9CsE6uxYWxpTXFSEi3bWxVodwvP+R3g8f9S6U0kPvkbHAFe4F1tIQsCZ3vYzj/Njx46Qa"
    b"tkJKeLeJrkvR7vr6J3qHPuqdiefH/C4tErewlomHOY5Kp2ZOSCcOVyY5OXFsJsKGInCrdinK6fCf6F37xLd7VfS46wc2KwTCrpVT"
    b"EBDBevLUW3gqp9bXTkTm1ClcqufpmrrFF+ci/6H36BO9F+xD74Kql0MYN42jdgcQNFREWyMqIDZqdwoPlR42bQ0B2Fop0E/0jn4y"
    b"jyp6j30gZTqp43lnnIFrA2LROjdiaQwZJ9q3f6MQdgRxKLxyX6vX5id6148f9X5WHvUU0yWyLg96VZVF0YGWpNsnOyNTed/SNek6"
    b"bu9evU6E9r70k/Nu0h/1zoTNQ+9w3FI0jO1TCu471l2mMzMzo3TezKqoFMmq2vn2yvNxYA0/0Ds/f6J3cnj4GRZkXKK2gnkKZiau"
    b"t/JUlgvq4Ws+i6M3HOddf0uk9tpiiT/Q+6x+ct5D7aF3emvd4vftjguAYkWmfwHkQbQgtHZV9iT4LS3SFLSfN/ohEH+id/Wj3pXz"
    b"k7cMP21r6awDF2UrxsjM9sbgMTB0hFndbZ2dnpykq+taxeozP9E7+Ine1etjn4ULOVRLj2dNUaahBtuICUVDPWgq3lU1p3aXtbzE"
    b"MTBBOfYTvWufnPcQf/h3uoTE3IG0a+MkIcNgc7mAvdFyzdG5/XpYsnRbhzwQPx2rH+nd+6j3/W566N2vjJh3D5i4q0liy2xdWM+I"
    b"BdW78cDp4iXdBZETY3ARSdpP9I58NveOPPw7iwQ7dLGstGmugivqTCepQ8bsxot36nuK76tzEUsBvneXn+hd/ySfAfbPnhFUW3O4"
    b"L7LgEBpsJkr2yelJcrxuMvAibh1f9rNjGrjTV/ZPP9F79VHvrL4+9H6iWmsPwCZrsuA27zadf9ohwPnMzemiUae90LJQz+sQiP7k"
    b"vMvXT/Tub55+Rq6GHYMB64LRlzLkqdJjoe0t2AGRWLDMJqPmqqtHTijnH+h9UT8573n/nGW2j+dg1Xh/KbwjvJ6OQiCkueTjU65U"
    b"bRqIlJTqp12bLclP/Hspf5JHSs86fsuxYkdME0xHHahCNeGUdWZwaQQpfqw4l4Q/tlf42iRF/hO9f7LnwezLZx7pwbl9RUR5Gxru"
    b"lF+2yy4D59lnz1hTU5wcbpL2pJEbVIp/onftk/NO0Q8MEZq9+XeB3Z6D7XmRxqVYkm1zYrxLglwuN2eryhdd0joiFT34J3q3PvEz"
    b"JvHQ+4xUnHRcsQHL7cw+Wdhmc/OBg4MhPRMtuy25uMx8abYM0P1E7/AnGHIO8tC7OBI822ac2QxDeAzPoEBtejKCkciPDskybrNs"
    b"a+UzNRmXH+n9k/xd3D16duwW2SrLAuvl2MUJ2EEG1xFclGnFyW1ppjWjzNiqS0vi5x/pPfskrrq7h973Y+ABmGdAeeoGGtCNOxOa"
    b"5gCv27gN5n5jYuW+7EQQ3P7Iz2Cf6P2CPzGN53AzW5E370/21mCJRGxuriFy0Incrbq0KcdztJoKNcP6D/S+flavJq/dIqEKJoKR"
    b"Yv56sECNSUJtt6aj5GKGdujygp96rAaBbFCkn+TvK/8Rl00Tn7hs866+kptc7dWZ2h6oq7Y/yB0LNpCXMiGXOLh6NezlyjaO8W29"
    b"RyI1hZ9g5K37R5+QrpV1kXxJUQd2d2Uqf2ZS4bTCxlK68CaGBB7EMplii/D7OQUFq/W9fnnm0fOrflnzx7kj7GvKeeHlENTzwY8F"
    b"gNlfg14vyOGiwYLJO02+cgczCYbv141xqdxrmPljr4glq+fupwbT8jYSNyaB6tws4vc3kcYk5QrPRxIKSB9d2s7VzxTx7bOHeH++"
    b"zbyzwWj1j3sfX4SmZ4VIz7OpAhRtTR2UJnrE7dMVmVgdO1eaYs+ARsA/tYH60QYc8awhvemyGbbRwOyNCU8Px8oozyBxhd1y9DrD"
    b"P8N8ISKBxtqi8FMbgB9twJ3oJ6aYWlDKfE4UtcWrnDqNhhJhTSG3/UFFlMvJ2QR6M3UYx/E/tcEzt35ng/jw5M0LbR7j42MWp9q1"
    b"jTD27vzWGWIaP9plQ7GTGf+YdvvsVDY/tYH30QZ8TT1sUDBHzbJ3DoHkeJCNJDJAEwwTLuyMNSZZ0MTisyML0wWDfmoD5KMNaHN8"
    b"xD5hv00O+2JbahRKKu1QITTG+htzFQu0THFcXgdgcvCTSUU/tYH+iS/quui5X7pphHLLWanTizOFWJci2fWSu7TigYARhF0SVmvP"
    b"YoJUP74H1Ucb6KH+7GGp4dnbTtnFUzW02QFBoAUNypYSExlsc7iuCTvSwK7p6uGHNuCvn9gAkR/3YHvq+evlTEDcyQQRN7Ya2ci4"
    b"KDydEpE90KBR4axsG67iVT+0wax+cg9u0eiRc2NJlPfCrNECJmbUtINjdR7RnExDgRC8xem61VCPPiQHP7WBKX+0wV59ciFKlWkz"
    b"qYZ2AYfh5cIoljrO/v6s8PVJLI48rxWrGYKVrfo/tcEnbwfsjnzEA0mLrZ0Q2mpPW9L5wF6N6KwLbhdJNKcna3naM27AIrN38X9q"
    b"A+2Te0ADz3gA7YdturcucXEQNGszb3mVj9fUxdMjetQSzKshCcHXmUp/6otM66MNWKR81j5AS2htkIPocTU3GSB1JUpqZoBAo+lb"
    b"9QHcZ6QmQ06D/DQe8PAn7zf49jGPtwcw8BTigB32t1gYUgf6CNs0MjNz70tM1V9M8EAWxSAbP7fB8tEGjVFxjzkRLwPwOVVGUY4F"
    b"G+7gIDc2l0sZNxGxgNagxJhzNWDcF52f2iD7aINdjz7uAaSZuDv7OTWHpygihKwxDosYFCC2wC24HCnK3hRV0TXET+MBj31igwPx"
    b"6O3SapUROopfWp/MN8f9GcIHQZ3cW8JEmMW5p6XDnLsgy2ybH9pgUT+5B+1qPWKyG4UQYbTNzuct8NyPXbPZECJL6DllSRLfSoul"
    b"AMx2Zvuf3oOS/2gDdX3G5PPhIu3cU13wZhxI3cW8KufM2yLT1ZvcZJ127jwacgbvmfmHNpCXT/KiWHrGA5HWD8TK8CF29Tc6M6is"
    b"pgnhILJw6bl6Q5j2gKiuC/Dxj23wyT0oyEevlz1uidTo8VBuiRN4FUjncsw4zk8Bagi6w8TuxnRIZ6Rm0J/Gg/LwSX1gKI97QMFV"
    b"seSXNJv9RJKmFVdHwkGPpUWMZ4wnySEfN0Wmpqb0U18kQ5/YYKc9fBELer0gHtjZmmotHE61mImgcY28cmBNTCaC+XAmmbDVvR/f"
    b"A+2T+kCes8eOalxl8GRuwSmB5vWy3fvj2ZmYhjcLJlHNsSpSAc2vRTbKP7ZB9ElM3p3oJ3fGueB2mw25tRcCkEk1tvlDdbDFA43O"
    b"Z9k8OHgNMVB1yJif2gD9JC+KmAf/226/H8JoibCz20qn0rbBqbsKAC+flqXCNsmmvp6KuKDGdPypDfRP8iKLffgiZolKwR9PKV22"
    b"cwRqh6wKNcQ9z+UZ2TfY6GgQck2iedhYP62T10/qZG6vPmwAVe5+5mmQH1HwCjIJWQAWQnu0gZwIpL0w4HWXiRvWK1PjhzZQP6uT"
    b"1+ZZJxe8HTGsNGJBh+pBTDeDYd2ig04bhNvjg3PVK5o14l5yfmiD9bM6+bh9YEXR4OFEEuMVmQS99kG5RrqO2YMbb2c4YU3rsj9e"
    b"tbEn06v103uwflIna3vsWSfXWzSuTXFBZ8wDzwf1Ihz6IZlPnSuLTT+ehsFICohf/J/6IhX8rD6gH/dAAZqgplCMP+/NcjOQgnVu"
    b"/dB3e2mczirrAX7oSSvs7MrtT23wWZ0cKM+3EBjKtvFsbDDXbM8xMaVI4d5qJRlMz+qJFPwJYHur9hQ4+WlMXj+pkwXi2af0xyav"
    b"Fj8U8eUonDTJ0M3ugjnMqbf5EmotshIKQ+nMJftpv0hFPpstyh550XaDIXApxadKPcKnWzgYa7u6stZ2krwLzEM7z13kBSt3Tv5T"
    b"G+if4M5nh8d8DRP0hQBbqsTdJI4sX957p1oosflop4i2leeCpL2O4+SV+ZEvuu9hUP0n/VqRuD4hYZGOZU282F78zbWdDdYx+s0B"
    b"KcQ+W1hfZvP+mFeBrRhf3NWHJl+y+5ss9z2H6xOH6t2e4A545OascwboEAmSmhhL1OXrROLqZORzSdEFzOu9fX/Kuo5ziflrZ/D9"
    b"PikUOHdenDyPXns67/De++eeDlznjo4zgJnqmziJb6HBW7dgl1nckYVTW0hZlo5kZZSwL8bE5pZR3bmzf3G/3Hla/zHn+cIr6J57"
    b"eazPjuhG3YubDObSk2O2oY8s7e66Zesdt0mY0GAVVbzlKAr8RV0gynDnNkl+45n8L2xSueYfeSKuUgLaEfNm1SFgNBEj27Dx5ZDQ"
    b"7diOPimLNH672KcKSr9WL033HTf/seOGxN0vvuE3e7Sv3k0pP/LEDrxkljZdsXNYZDgJG4TBn1JS9TpM4sBgosBtc1QXkPti/+wf"
    b"u1qvXQrxhbgJeD1Cj0bXIVfTaZdGwUUcPECFGOVUo57Sgrf21bAhasD4xjfzf9H7C8OlR573oi34IyXcXOIZ4HfNkAP70hLKeooS"
    b"mR/IM2ZEBCwYRozyX/MFj72w2xnUoFD6txnX18zxKbIe3GZq4Ep740pNq4rXESO7rR3cqobBSVvI294OgMmcQFoGx+BrZ+D3Dlb9"
    b"5z14N2+Jmgfh8VYcMRtpWIZ28DNdXcf97NTDddg4RjWbXe27RAl0ei6RbPPVb1OTX1Nr7Chn/x1exQvThu2eVtiWBZcjG4RjSgsC"
    b"TNE2+S3sCD4qXNEVE5rNKNfasKVE4/olf/iGh0w1LqJBXtP9j1nj19wtlIG/dcFVTV8A1KrrycrGuOFdTylaDB4Fw7CWnKuLCmiB"
    b"25zwHha/pYs/8KW0dzyYTz3sCSjVBTybRRe4eunCe/oZZccLUmu+v132u7q77PYOXIb89/Rwv///5o9eAWo4gc+ZzDEMNqioh2Xk"
    b"TDAw4EE0XeZWdbfrtA1Sa+yNY6Zg5xb84nn4vZP32CktQ/Ejt8/LMzCw/pzFZXeYoDHsQfUkQxrMRVGSBRhdOY5z0LlEVJ1EeykZ"
    b"jwD3RZ382v+F/n0m+B0fx+4J9yQzWdo3QgL1C5ghUEQDpxYupEGTqV21NqfOjppqd3Yjq/ymHC/8vg+2iV5p9PmJueRwi5WPoBAW"
    b"uLqwSr8vKnS2mwzfZpHhVHkAYUu3UMcU/aZt3uOy/YOH4rUzri/X5+zkDsCIlEX5IM1MoeMBHp6VEpG6dYLZscOqc9eOdbsX0K/1"
    b"dx77ie57rDqYQsLmbXflH7p5Ldc3++w5M68dS90MaHQpck5D9rjtRVAvTSf/prQ5C3U4CvmbFvL1a3f3wWMDRff8BjGmWLzjXRqv"
    b"3t+r2Dw+dzm30BkvJNeJEVdZ0C1wTKnyOKiyufHwSzVaPCjrWExRvfZFf6ZBv7hKjC76jcfwyfwL7z4cibRRcPcKwCvGtnOCDsn5"
    b"xIN0qKY2SWB9fc5N1L/0+oQr+re+/z9s0PEvDhuta44QKlFgka7wuBVlVGH9laP63j5hO4O4brtR2WUj9LU4BoZvGPs1mNif+413"
    b"dYaVPzjBpOaA7HzncNhlyjHChxykwg1TOIPOk1ZxNNBgA/Or2gLu12ZREAOLRLv6Y4fnEywsO3zsztEVaFEWCDto7AaRcAGIfF9c"
    b"C2xOgMsBPNi47FGsiNooPnwtt3zjRvGF/7XL9A5GZnzw5jChdU+vtMWlN4vUT1kl++pKOVbVnE+263UKsHSh4QWK5vxcjtC548Up"
    b"3e/c92kb/RXnuCfX5M7GGP3AREt5vtYY37WWuKXRUxZoFxbew1GShHnFSzcjgD+2za+4+5Z7hMjTj70WjDXm8pghmRjN2Xgqwzb7"
    b"NRa5yJgM43QyFR9cJRaX8T7v4U4zpZP3tTez2MHedok/4aTwj8+eoFJkY96VywIkNngkS3GETqItVJs12wVQtY9Olu7ypF18DTP7"
    b"z9/+l3tCZ8BjJlemo9qJAI4R5d7sE35Xdeb+nGzXFpfUUd3ap2sqwVf+lJx+IEdzxwt74WO/co2Zi56bjx1BLtBiVqo0uSWuuS00"
    b"NNfcRbEGozx8U9XJ1eEwG9W/Fs/+OJd+I5Q3+3zUxctvn5nHQdjNgraPutNAMxh5qwBdnMldujGbUlF5ZS4LH6qzheLU8fIDXbzl"
    b"Gx9zDE56/lmxUMeZOovY5uk6moVMHu7QNQNyzC6FNjbTxC2jxkr6z7//v3KMwIsecIKEeg3ExQ8mE9q4NBDO52CvoQXD8huI3DqS"
    b"wKa1GlMJ0orft8mfvuITrOJt/uRCFQfE4tD9VOU8cQ6uu4K/6NnV2wKoFe6ok4TJg5/Pe9TwvjZT8AdHBcJ0N79xy32wj7Ht+Dqr"
    b"fPQCzDndUj0gXemCZktQgFqyBoKxF8hpj0+d6fY9kXXALhG/4NPvmLO97xjtuzzr/FpMOlCPY1nJJD8TBNTk5Q7yr7i1iaixha7N"
    b"haOs7dhWTTWP16YFmb9hmhh1BGtL4Nx7Rvee3eHjbN1O3Ty+a8PnFD/RfcHNAXwiFmt78td4li/BRVqhFTzrhMPVtLZ3/5bfGff6"
    b"o7z93vLO1fO/6uHrjnxASeGmKUTJOfelWvLwicp5yyzoIe2KtNIOZrPMUq3XPCXofzmDvlgvv3Y95zvO6S8ez+IjbtT64qyReL9u"
    b"LTYW1Sg87MR1WcH5iPv4Altt1cUq5jSayga9ATpf/PadC/hW/93i5v28Xe7Ypn5T97/3sv91JzI8P+eKtQ1qXlIqlkXEzrcuTZx2"
    b"VEywuj5zCe9JTuWQBhCeNkDT/FWm9Xb+7tzvmAsLSyzWzXtMyRc+Cl2dn33b0E2OtpSjvb5v+0rBQT7o8nXjrFcY8bARxZidikxC"
    b"6U1/8U13vPybf/LrO7/rn/yzT66F+hO+iQA4PMNoXV4o78LYM69dgs2Mss7Ft49AJQIsNN4S78rAGNI5HbEfy4Iwvec894KHV/9K"
    b"rB/3g+hIr7kdmxmqR3TyD+kVpkkLuJlIqmgcXqlUXTM4YWI1/vv9uPmnO/5wcscnafzaQz7BYxFi7lmr543vDIyNF2vId9Rwlk5m"
    b"tshpfwY3tdyRDdRnxLC7lSB/u5u3mq++YwS8nc3u5ptb/xPOEUeQn3xiyuFQ6uLFhvfXrhEmn0std89NXVWpclENqL45qByRNX+b"
    b"K/iFffKb072mmsCZwc+4ut/VONXmkd8LC+1zSLaFios4ZTRwQEi6OJ5jSjOgM60BjITLkUbVY/s3jJx7rfnGx3zzUdUHjvl3M88W"
    b"9oSJxNYiKMgNl19pigTTDdYQeZ+DeF2e7TPmLdsYU7wxwg8u/AUd3OrcOyaPBz18g/wJRoP2xE3Su4skUkKg92rKyjl/vYhbkJOG"
    b"2J+pwYIEdpOnlTW5yV95sd9sf/cD3c0XvfNNz+/Xr9096cluZ43aqSzgqQ6zCJ4Ort5641GpkHN7ihhXPkH2iqUniZbNv/WK7eF2"
    b"/9b3GATvuBZVO/ttazEn4LGYx7VVSwMH/NI7eRE3HBhUCRjCLm8mpjkxwrTF+5ut41sdf+evu3M7x2+x10hDWFlvOoB/4SKhH/HF"
    b"NBp5jvwHjXKRqNBhEe08HJntpjKFHU6W1QHUJMmGVlXOixGV+L/1rG34Fgvv3Ib3WAz5Ylzf4uPktdrNF/kvnLF/wyRSjk98gqYr"
    b"5SRMh2NXl5yjOPVlC7VBsrkV2yaQAAO2neeRSDFQwX4i03rny/qMw2F+xksurlkwPFDeJtjYGc3boC5aG8dxrWjvpOuQJy6lBrVM"
    b"G3/Dy/BdPw+lO/+kfccErXzYvsdO8HfP7F/fUtQgEx57IDVoqz12nW7FpDsLsymWN7MY5C29ZXYV7AVuW/Gd7rVD8w1ZPs/X4HcN"
    b"uudjI1MHNTydSbJgzPyCAQHW73XM6Rs9OypqOS74kdvmXFHtqG/YQ/vVlxPfdLK4sN+HyHPuhHrlb1fuieUSEgG6yCqr1lhu9yoX"
    b"FBVC7vlw2vC2CCNnKpIvO0U+ZPF/lCP+4LPf3WPi8PDfPGPoLAX1wriSttxpmnjeII0uD9v2eDlaSofbm7lu+5wZvnGPy199wrm+"
    b"n9fof90Z8bg88Mz2ZxBwS1nc7odsTS7ERoahXoMPI3hzqYfrdpCyQh6A3VH5jm6gex8XusWR4Y3nY/l4Z67Peou7xR2gDC7MVISQ"
    b"qbHwJR4xRNF1ZjMxF3Mz7fKUYAC3FuVv3JnQsfMIsW85J/TGRf7xzrwqX+f8wNvgCnmHrlqsFOnWGEzY73DNuFXBWo0qfiYecO6c"
    b"tKR/OgUn5xuyNAIYuH59xyD9kw/+1YZZnvpgSgZbm6BaCziSEVvfxS7U7V1Bt4YlO8NH36Su3Ck9UyTyX2QQ/tf5YK4PPNS6Sqpo"
    b"YFQyQS9Xi4vwnA9JcPVtNrYSxJZTk0twqKeR8zf8/M0Wwa8aoPiDL+rd+VjH10w1LB7yTX7nMb2lc/TB2x/hHXRpt6AduzuOLMc4"
    b"Ow5aWtfi1/Vxu6fdrzzniVn7rz4VL/rf+Q5rF/hOEk9Hgxy3Ao44TXWwO644BL0GOAKsFACp5U4PkMfvyPIHHiH6EQtbPTzjbhzR"
    b"3UZrUUiV4+txgfv+RMIT3yVrdTHyojRDwebApdwY2nfs8ScW7P/ob7Mq+txnvv0/muu47+ERypElveZOjbvzfl9SJ58JyBYAIc7j"
    b"Kpf8Rny52aS55SB12Nx5nJQ/evzvMGC5+ZkLI1DZ5MkW9it1taZOYiydHCxAd7fXvetshDUBW+nSmD7/DV968xt3/hX7zk+fPrgf"
    b"/v2dji2y628d6SKe202htLHQHhXjvDNYyIwjvLnUlya/hZ/EndzKps4b+qfy/JMX5x3/tPDsofFzojr7ZE9A8yhrfgofTFWNSR6y"
    b"Qq0hqDAnEdhruNJKrf8qh/s/cLndGX2+rctEPKXmHtaPp0QroJ4sccSKLubKkzmfYElenPogzcHC+eF5+WO+Q2Bf9wd83h99q4K2"
    b"aNDqoHCIDOcaRXqdQl0aVgI3boplrr1PLpGMNsw37s/NlzX3WIPd+4tv79u3fKALf/HI/NPPvtvbCqTH3Im3N9kr2pxjfEs7XXHO"
    b"Q32iRnS334nUlKqp5onCFecU9K8YsH/K9dvXN/f5tI85CYdDz/Oi7iQiog4IZwzCZakWNT6j7ZbgqHTcr0fFKZqkI/F8d5+C+MZ5"
    b"+T2D5DfzFH/EFn3tEEvx+igqwfR8tgJdQVnX22WnaTAI5XS+wtZWRaaCZylt6F2M5kWR+o4uoDdsYFEYP+EMWY7PekLvaCrqdpG4"
    b"n9Mh4OrrZmh9s9cDapgwg1Istl+2vCH8lc/+Dz3EDvar3/bxPLwDPbtlfL//L3wTyxGRAFvWhfwEaOl1Q8CCJGQoMlJub2ycaYOn"
    b"I3c0v1HLIFodS0b/Kyd69lWQV85MPv/cYbSriuSK46QBjjnU5BiKA1rhrX5gqDzcHWkUC/S1wOIfft/44E+Vd7MgEf07/u5Xhdbi"
    b"K0eQMI/NOWqz9LGbNltwkcelujmVKJhwWk+TRfiqPd7X2e+Y4q3i8X0ZbATRLk9heKBLEbJ9xkGQ0LR4BxmBKtOSQ9/JML9R7L/N"
    b"Wtx0Y5fuO07Af39/YQTu0dORrzAgCki/PQEnVsTkPsqWiM+3RujFLhBlcF0PE4zOl+QH37/3NjTsI98yB4/Zsz7YwR3pmhttJdwI"
    b"1y9nghuEFrAIfRJVazZ3NQ2sjHmVo698P3aN/N7LvNVMd+4I6N0M3qufqGu7R71GbbgNxdrQxcv3O3uMaiPEovEqgYcZcqljvkaR"
    b"dtjrS9z/NedEfUeDfvcQfvc5nuf+1VzWXvEh55nLFtuckCxRdgOAkAcf3GdCpkcCRAxTH2vRZm6bRQHsH3z7jefvF1f8Rz/w0oWA"
    b"PZPPcp3AJgkRTGVj18LsTMyko29zQ1ia6HotK43J7Kx28Hj+jjz/Xr8LOfCYa1l8uMyImOktV8wzuIXDWjYMziV8SVEwYDXMPPCz"
    b"YViO9Xe+/Y/ezh+7/S85ZKx7yCG3ZgJyQHJUIaQ9pmW+Va6jDZT6Udag5SJanVL3UmWmevcf5eA/4a2Pn7z1QTdaYeo0OJl7xNSb"
    b"siqvF61PY3s2aKPdBGbae0UMDbP/H+X4xC67JXzIMcjxYXsS4qN6hA+quNkSKNkQ0zmi9ZbfhszG0VJqoGz4yPxHOdSPcrC2/JDj"
    b"uAjJxfGVkuZMfUtFEqgsLuifrlCIHiBXP9zKWPVylFfY+I9yHD7KwWTPfYpGYfB8U21pDB92qRZUjtdcJEmp4UxbREoJrL6RKcbn"
    b"9f9qF+ujHLT/9CPVtpymSIhhEW8Hodkx0e4gZydS3a79cN6U03I4kYmSVQX1H+XwPsZu6ficZ/YRC+N7kIEBx5OTDsbqAjqp6IBm"
    b"B5bK92q3G09UWENA/F/k+HO+X3nhPrHhI68SM42rM2Sf06ARnTHmAA/2XhrGUazcXT4cAWhvNmcf5pi/4ac28f299K3ndviID8xM"
    b"4hPXDaS57OIddBcfbF60eQC305HSdxCpp7EWZoVCu67Bl/XffrsP3WqK3/Xw/c2SqT/iAzME8oifAmRZ46mjRzA1bCylwwusVcls"
    b"cEHpzNEhrvpzdqTJmpXlv/5W9x4j771Wob/lq0V477t+4IN6B5EeRg9+qvNmUkSggc/WhKmgoVoqOu+YoJiYVpwkH47FyXVm45wb"
    b"f+tPtDYY3+uYew0BUzd5tLf4HTbUeOeUCAWqvdU7t1pQeD9X9IqpoosyT7q1o0/MayAqI3NLoC7dYusXc1rNGhCuJNcgAh9kGk8I"
    b"MfRXm7xxL77VFS/eAs/BprCp72/q/5zXfM1SCKr35MLjZYonkr27NZRlLy7FSZ2hq3C0oKt0oItbVNUIHz7jx1D4z/LEsNC9+n0v"
    b"oxH756xcRRUeJpLdZra52seGABBC9KR1icwdKTwPDAB3HGtvCZjzA5s9uLmlF0/ju/ovlp/nN41LsTB7htoTq59vV+6qDjWzgRRG"
    b"CCXguo29E6KK7RHYf/X83v7nyaP7poePPcfXTox+fF4rpt8At4xbczwfYa2kCbGSaPRNTOSrmkJ46gLnuT/srlcr/qp93mqQ3/Xo"
    b"JzO07+inweox/04fQAJo7SGalEQuR7Ac4LQYkIJqRUBsx4N1vML6wdse4C/fpbe+xS/7SPf33TfdjLHwwuH+hEuTcB58R5JVOovF"
    b"2bAS0QuZ425wnecNC9f+KWhCjtP6OMxWd+G6v+2vPu5u/3anxTvPG9Y8vr19x6s60b/PrLrJCLLYB7h5TAkLyXvxipE9IguS7IJS"
    b"LfgXLKHkxB8O/De+PfpPf/bqGaWY95jZBChoX7QY4dvgshvtPjnALnYx1TNUocEFgN3BPgyCsWLx3+7GTc++qzxiV/F2DhFlutXl"
    b"1S+/dp+1np9/H7ybg9+/5uDn4fkWW0qMjoSnM9gqrpqgGpZvN2lZp+we5q757VAQtTwahIu0X9THk6/sdjbbqKFu8cdIffHeY/tY"
    b"K7/4cmg0eMymsEXLXbGDS6LHehszer1vrQNf66eYXgOIz0nY0TdnUyGx5HsyadPtn735tLezWt17Ovc3wBAWqtddftdvo4H0iQdY"
    b"h2eW4Bo/uSQbE8pRvalyhhGu6GiyFJ9noxx6zDlKl7/NrcX1ff79wdnjwdTtn6XG+/uSC9fV/X/f59HvtrzPpofw401QEN7NjayP"
    b"d69yi2VWHi7YVRGKQRXsvetBeELh+9Jaw1tiuySFvK10c52/Jdfzrv+6V2/nzL35oX+p+V58sdIQP+ITOejX8mip19JRMiKMpm1T"
    b"787mgsg9RHQRQmIZVIKAVXjxt2R79AD+ESNfMVvB3SdXl34YuYsjcDK3kN7GyuBa0w/NLOqGemgxzw+ul8YkjENV/wcZ7nySyhrC"
    b"8y3HfPZtuVdMqJ/zeP4UJlKbnBoIX23luvEFlBXy69atJCYfcgXZ1zHWBRo/YP9P8nzs1bzrs7fu4/6xUA/vXYI9koCwW4Yyp+CV"
    b"TNtIzYFhx5grUVzg7UW/VgrwvTv3exfmsfdx7yc3952L7l0O+PKZVpM99ucyGTmiR6lKivWCFFu02ziplc5X3a1jqdB9qVZPxl4J"
    b"o7D5ls/sfUdY7zuV8a2iiOoPPqK/5T3tx3l3bpM+sMEkUCV6mhvaPEmV+LKEpI7PwGoSGEu3KNgCrliWuqRRXvjfdHX7dxvj/u9+"
    b"5F3byvbjjB+2lsS1jCLRF2pLHLGdGdXl/7F2XY2JI832B/GgDOgR5YxyelNEWSCh+OsveBbwjH13bO/3tLNez3arurq64jnp9Yhu"
    b"V880KI/iLiIGSo7o2v9Jp+48F55z/YzP/gA98EGkRGIS8YiY5qpnPZwLhCKIQkDrTtIILGSY+6bebtwrwtj/STYffJ9X+jktH+/u"
    b"4ZybI8CF0M0IHbzTcp37qBoSaM3JlJ4zPJJsyN5vUMpM2P+kQ/fZBDhw3sc1rzY/4TlMQ+YQ5MZwLG2cs6z4sR3i1GFO2JDSFcGd"
    b"Hd5bmR21M0Necf5H+6lufrxLrLe482O/jfWac/H8J+6qcIJOArJuictlgM4Vn8uH6kTNyQIA1yXb8lEvbc/sZr8h/qPMHnNqfnP3"
    b"87M7V2bmP/mEmFdKWSiBx5tShLFGdx5EX2dJNLOmxgJNXKY929kEAamQY3ReJe329Eb5T7r+nF374/f+tKXay385tE987iT327YV"
    b"is73JCQLccPjQKk87c4uedwCYQyO41RCxGSI//EOPGYO77PBk/duHtV4+d2A8qhBiGa0xS4SHoe+HYmppmFowI8X9VyzkqQw40g2"
    b"cnNzxkNk+Z/s68XJ+tHm2y/dw4EHts9hsGcTFg5wLao9qMxyKYb0MWd9C7kw1bnT+34siyM2lEn9P9G995yS95ne23ffY77f/bKH"
    b"TPXXXBrTPs5dpibPQqdDaMBHCKf1i9cxErtzrci3No4gshyXBnvfMJL9/1Sm91lgJMM+6iGl0dM/561wnZmonaIQUzSaegj6eSIz"
    b"fo4AyI7V0Q1XBRhGYOZOyv7b3gQobG73w/lYl3k3L6bjDz1kN2eumTfoSWTSYNydksMA7cWZvgUJhxOGJrR2ATBHzq7n5L/tS69u"
    b"f7cMXr498QoJde6Zor/OMtxPZ5JORrU+L3mgiv0WhODD7M0tPOwRzTuYAOOo2X+yKTdf7PZ39fPdJr9xVC4fOdFJ7PluIAWEtsop"
    b"GVxTMPpjKoD4aGlXfSOZjjXr+HrROzPfhhvqv70VoH/7u/e5hn/LJ9wU+pnn2dciPEzEsmDgRAHrQSm6ekeQThTqM+/59si4qK1y"
    b"q/ezO/p8F272t/ZvuuTBr/mB1x0k1WeihRHBa2nnyh4sFN/qOBFV66paI9NqGIiNIdpyOKhL5sl1fqRPLzt729e9l78qwk/86ne+"
    b"IjAcHtzO67FP1ivLZmw5OwTj9DMAdFxf3h76orUBTeFEX2oGdGl+trd/ZiVhu/bvMzncJ74iE7+60GJ07bKgDI0o5W1waRnFpuKU"
    b"ddGTtbs5iFf5vMiqquD0+Ue6HnPV5L/N5PxuB15xPmlaj1nFIxLnZNheO8u4RUgRIHNNZxK3l3cAjhkG5DJpxyYzpfCm/5ZsXud1"
    b"u2fQFNx9n1uMf/ODwE/7VyjnqUqsJjT0xVI60Myxiz5e+7o3E2PQY1CsD9v+egW2zZDZpKt/Sz537I632P49P9/LZhf+w2ZLlrsg"
    b"RXQ2xCStkRI7aRQSQyms4BvVHhs+kCfN3ZWEmB++J5OXjb7tc7m9d8jHePCgPsfkZCmzTpoEctN+GeaeBY24VvVOxfxTimVCKjJk"
    b"mursYGDhf93HR7/01T95UaJHPEj0Jj5NkCqVMWBvUxrecTPNI5G4Hw9o0CamLMsFMk7Y32b1/rA7956W296ge66jChsFiiD86jnV"
    b"cLPXg/erF6oJ2Xuu7cG1yQiv+gDiE09ukn6C9/i1bUCzlkHA7PJBLjR8OVTT0T5eFVKM5W0EXDbQ93SnsW97qa6/uI2x23v29vN7"
    b"7eJmh/AigB4zRvoTy1eb3rFxPvNqe3dkGhDKt7yhdbzGwecip/IcaW1kT+QemExcFBgcYvU/PlP45jOx1dvP73WDgGVu/37/zsfZ"
    b"vtI0u4lnHz11MIDr4MJhlkeF/HVXrM1gLmKR7cWzwus7gQ/q2eVZ1HJ+fLbjnZP57edvOdvfe7vv/x6z2eg/7SfDvc7Yxh75NuEc"
    b"nm8RB+/Srog4rdq0kamhqjcRvexB2aq5M+Fnyt4TiP/VGT/m89/ea/9Rg7FebzMMPy4wFfqAylcY2tZes8I8G+IzG4jWbtmvSA6J"
    b"zAT67DHnkMsK/4/k+Hx/3nyu8uNdfoVxfdM++o836jEBMrwZ+EMw8XNNz21g6f5Zdeh43cSDzoIjt/P3uP5f9tncZN3c3kQWX277"
    b"m95+p5E/5ufEjH7El+A1hpoZiAdKs4DI5taxwjAbRQG06/baQYJKNpWXJgAZ5afnW977Km93dbzPKN4xrgJ2Pt85fZ939xVnQO7p"
    b"H79LLY/T2KKxqeRRAm3mmnTwWvWLCtG3JcU6mJt5okU6wKj99O4+ZltDRMDuPai3cx5jRP44kyJAxXPE/hwKLVvtIDnFpYmABb0t"
    b"WZg4Fqc8x8c53EuHluhMBdj+2Oa9zbL+2tPvMc+7dysWHz1nEsee1xzB/dDc+DMB5EdO7TxFOwTHpiNRr1hOretL9gg1P5ZTc/u9"
    b"5hZb1PrtG6rhdSdfc8+88sxjtkBg3p4uF1AlJAhxn8h9WTpHZHHVRmvod7ggjfWFCWjlx7r+wjz6pAZ0r8mB9zntjz70wR4ffodg"
    b"Zk2DACt+qXK/FRMHc8Zjg/mzXO3LVNKYrRVz6IXBj5v/idxu3xeyH+tB72Lsw/HhJ7LsYFNVaFPNDLPwdmwuEMCui2pVqXXkRwRs"
    b"QJI+gtewrP8Xe/v/alXv0tSe/6ifCV3lUSo6qkspbsh1KrfGwB9DFBoGSTqsHIUJ1ZlisR7sfrq30GHOv/bGvPWr+/e5939qnhGn"
    b"QJ/FIsYrLcXYT8wr4wIUqDrjUXnegQesObdT4U2rC867+URC0DJvO+wcRAL4v9rrM5/2Z97sVYvEJM16UGlC9elqtltQYpCoPqpp"
    b"xedEJDIHYST7fUFKEVyPWBS36I/3d9/PLT7xG3v9dEbkXd428x98KFTCUP3E4/DNTpnsYbQtE4u23oksGsY78RfcF7kVdTrAAdkf"
    b"3uF3MUvsCsvbvBl3+ybY/4V5cnvDksfMpvWatwLnJ3cRIh0SZ5ufiLUttvvlAl9F3rwoIBUOoOyixMJYWo3iAaj99z3eZ7urCKnW"
    b"e07DRZThnmMOWPz5hpkv/aNp7Z9YmK0mLwaFKSD3Tob3BEaBdndz2YudbLV7ZD5VCb6dz9JoAj893xfm2KNHQTnf7nMTO8zy8KGi"
    b"TzBEN+sTt1HSLT0vXBsgz5nWQL0VU5KfQi4L7EMbPur8UFtyitFh9mM53mdPqvp1ni9h9cP08JH07HTzRneHY3D1M57XR5ZSRSxL"
    b"t1d7jYutppihYB0ytE2d/7gP+95DptzP7d3c1jv/lzCf3Ehzg9ZiH4+GbdKnY070UZTpyO7M7og9xF6tzblz2oAgS+179cvorfZ9"
    b"s2fV731Hr56TP+/pO1zy59mRW7fnXAmFD0aiCMama8sShidIFikdLxJANgTrmlIZlKTfO7v1XkvxYObmR+r3WRTwF97KxzfiHcxM"
    b"yz5wqg8MJJVlul43xkWl4VOmXVpgOwyEmxRmnPhTdaEZibqWnvk9vX/T7cK7Y48893v3dW9yZJn8dkfPd7zQ3+vkzEtwAvZ0zhdH"
    b"xKNI7Ggawl3bnQYSuQ5irYd8wzR7ciWmYKnPaNLT+E/Pdbh9x9m/+byvGc4/zzT6LKZBY8S/yaUGylmeNz3IYySWUMzkGmOiQjlL"
    b"D9tNXQTqJqt/eqZ4Ht3O8I7XcYv9h/ve4/rjm/p6/slr/PBNDhWNGWk0mHKBb0XNFI4ljvQJy+0HxGlW0W1XEx2t7DgWPz3b3+cq"
    b"sd99znc5WtF7vAVkoNTiIfAXo97gh+xEba+IORh2s6ecfIlTnBiKVJPTMPrme/XoP/szP/Jbn9E7H240Hn65WljGuJxoLbURo9lu"
    b"THc3yzhwMRnrZBq3D0ZvkaBvoDH/vdrTw87DUHavT/t3zOhfM5ef3k/x5Xckz2IAn23j/LStUIt1wawXemqsg2aLu1nRrDur9YgY"
    b"VnRgVKG/zYz9ug8w3t/emtt7ePvz7Q56rjxY60t79s9bR95e7FtQudel88GaZpHw7Z2E0d3Y3t4mwVoLm59N+gqT/d/q07dvX6P7"
    b"jMo/ufR3GOa3WOCTPmsyWJ64AkgUA77lAK1butquROCUmhJI7qoBKxE9cwwRPuVZ7Gt/q39UQ4QQ99j2n5zwC0v+5l9nt/d5/QQH"
    b"yGMeOsLW6Zz7lNHZJHk+Hn3HObntPO8viB64aF9NJd+vLFh0+t/wBJ4xz1suurYftYU/50XWd/AkT5yFbL+G1wKX2+RimpcRD7os"
    b"IqhKOmtGxw5oqMMkqXXyJUeUL8jjjnU5P/EV33Ci7r5dU37M0yvJs6VVMwynNgS0aLm1VdeumtzOAbg4y3bjgmnXpVtPbIDsuL/y"
    b"2P/bHj5iCr6bo9qVjxiHmSa+rc/Ljtl7adjShGvJoVwhKuNpI+hxXH/pLEiGMMX7yrn8ysk8eu9v9wMpP2KZE+DxkXODMON4VPcg"
    b"ym7hxObGDWBfoaVRGQBSnAXOG7H3Nqvr6PLfzuM8er/8i8J/5nLf80zj9rPzL7zU6uDx4VYbsVowOqNemczy2/OKk7Z8DBwDu5bs"
    b"eos6v7Hm/HFW8FUXSc/Pe4AfAP/IDIrmVK246zQvyOCzStsX63LeKRKH+2TQRTzh53+R9yWEP+jbaz5LfPe9F/7k3qIEQ2/5mdsC"
    b"vJ/L+qwEuNnDXdxKSKER2yisZuJLMr7PRd6xr/7sE3ydr5BJj/NtqkUjU/yoTWaT1AQdb0l7ACqrVZktpeHhXmVyosmIhtC/snbv"
    b"ufe57tNHvC1ef2LhHY3rJgMRhqLThFfK+Xj1r/Rs9MNIy6dLM+xVOORydD8M2DfWzP7AZn+9zSj0yA0RrbHaJLo9LCCQIK4Vdida"
    b"9ZkSzYqFZzjL0QQnHaZVhoa/5IOCGs9deM5u/vwdo/5PWb++m4LbR41CylBwx+InJ6TSjJGAw2igFwE4X+luG5LEPvNc+FRLR9T5"
    b"0nf/PkvzCeZE/hyfIGc91Ti52skXLtypNLTRN+K0746gJN9eiHJIM0XcgyfpqH3pux8+26Meel7fYU687PpxfoaiC48DCAFQQruf"
    b"mFJdyPEkUIx49iG/XrMoFg2X98YhT8vs+9/+sSf2FaQfOvahd0jXn87lauyN7d67YMC8sxd4m+rWzhIVJbzkAhInQE+eAvsre7jn"
    b"a6vgJvOP9puInj0qx+myI7vmKuYm3YYr1qRcxm5xbhPzzFYLXRllrpXg5NJe+4o9uWM/+k41fTIH8brfnNI9/Ct24hc92RiuXEUr"
    b"Y8zEtHLLEaJXmiUsbu/1hWFQ4F5WuC/d7zsHwTVwtX+93zt+kI9i5yk5uFOBq3Y+AUcAlTw0p/aZSVo9u7m6hVOPCP6NNfX/934P"
    b"CfqoJzTG1SX9ETqLs5doZhxc9qTPpMEeAhq3N3IFzYGSQzqGrr+g52+cB9B95uRPu/Z6t6Q4f9oZ2CCHZU2Rxd27fDSIEpyWxlYg"
    b"VxWrWCGdrG3nQIcW+usM4e/f/f/70QdmfdQolMR1A+pi1gW5j06qrtjFHvV9vE+gftpPUscYGnS57C6j9yU9Q+zpjuMWuMr4ytm8"
    b"emUM6OlEIid+cKLr1oSM6MjQR81nb14br63n47a6OY4HdF/EIouFf+OnfMj8PtMS19V685f+BXeZmvtHT5OyXpTJjQ5skaxbTr3D"
    b"gBekwHoz4hrgya5D/trFayfAF/8r337HEQ1vMdY9B/K8b0/e9pfKe9IzX3QynFTuq72LCBTr3N4yfFtXkLghJMJC7IO5cXdxNjXs"
    b"VP5N7/7hdHjlYaaPNo1l4sddk2tt3p0uQd80QBUY/UkHN1oigKM6iHZ8YRAHCzZDJTPz33pK7jYcu+ff3/qjPtE1afPMZasjPF03"
    b"14Mg0C3rhHpbVsN6aMrDNaZ9lThUJ2V2NwAH/Q0T/4GjfMeE6QMnbl9yfiVzsOqpd5d8YQ/L7FipQDps5RhRybWst19a2uc1I/WO"
    b"c7jND1vzAH9Jzv/wujz9s/plQ7Hdw0cKtfHayj2pXZRqAVBqh2zaiuVUnS+6VFwh2N7E89Fl27/O5P6ScQxX7zAAXzVa/JlOPpwL"
    b"XslU7hB4gkMKS6o1K0qYvW1p7jiuu8UljhdXZNf0b5iYIVsNt/tTvs+z/BuOme88ZE2NwFHD2VCj3dIiF05QvfjqLpVmF/C+3V3r"
    b"hALJIW33eFP/aA/3nxfPPOw73OLyORhBIFu+UgI+D5KYi6vdfYLYmYGGbqMQkPWsiFJwy8pDLpV/idFD52ZHbvu4xaF3nJ87bu/g"
    b"f8I3ejKmx1tiBEqQnxA/UA8pjV+PY0Zfi7im8u2q+8IJ1XBvd7pJ8djCX1779xjsWQ9/hxnNqc2TA3wndOi+5/us3gejf8rOeAPS"
    b"8D6X93u1oez9wklnZxNk8t/mZ6DsreZ35/aCf3EI3TnQn5y37zCSlye/HkUEF91XWUAHgOGwy5a4QQZ3OPGauUmgfb+/PYjqkQPP"
    b"R/vr3z8+OIRuEf/80W86UOqjX4ZDzAjx6MCF7IOghTDJLJN6SfIAgUAT1rmOjMLOxdWrm/7FxlxvflL7hkt+07/gDTv7N3yEl+wV"
    b"Un3IXkVEDfcL8EI55TWiRGTBd6y5OQXzSKibGBSpfGL1adsW0M9kv3yU/cV58M+TVxy/W2Em2whO7fhHEmPFLBSQ3Ie5mBtOB+J6"
    b"rWACu27ZH8n+E5/1UJUP2cvmJBY1q1OAnQr1oedRulAgZ4hrIcQQeh5pZsNeoXbbWj+TvfVR9gfJesheOOkVEjaNyNsJo2aimx4a"
    b"WI03oKFv8+a4IUIds6FG1xP/R7JXPsEGl4QHzzBB49lunLEi4hwluDlTgdFiS6BZB5fFDoZSp82Alr5foNDP9B75JN8Tg4+cNhcT"
    b"/Al0jL66bMbNZtiYdGPuVBdCoLHifGmLL3gQbVbVUH8m+9Mnsm+e3K4FTxFntDqw4OkaGOZ23OPXdE5ZAOyP8gzMJ5YtwV6OOY34"
    b"keyf3LbvZO+PT86hDaD6raZtiBNO+iG+x9zKTSwa6OIT0/MGzG+TrZbvo/zk/ET29PSJ3tfdw49kwqRNiyN+OJpBHIONalIpR283"
    b"jkjAF9RVePTgQGGIwtfTj2Rv0h/xutTt06+T9bNETTjTzdfpyF26PUtXJVcMHTLxw4h2A0VgkGmLka18X/b39xZ++pLn19kXl8fZ"
    b"73klVrRj3OWJZTSZNir4cApc8Rhd5q2VFxM1D0zOxzmPf3n93/gBjJcLa1zax5k3yuIdRBjw2WbZrZCwS7pKV3YBr5onqRHA0ymv"
    b"OYSHuG/ctzVmGfDpY71b1xQe3F9EOl2ZKekijSuwAWVhaXVqv44UXcw4Du/5nVacz9AxOWt/1bVb9PEe14L86NNsjceMFyHR5Y42"
    b"m03qECmFF6OtHpMIlQtyybbtXMxjdCaQ3XLwUPZr6/6aVY5/9yvfxSkBxzPPPBAhrkpdMAaCMzRInA6SzuEyZk5DNHT+8UD7ITRE"
    b"sinBX1r7FqNg/9Qc0I92hYXNR29fB3CqOJTFWuT0gZl3OblLkoDrZWBOAKsN7QIPT7AuielfdauIGLyNOf3OcVDe4rRfWFif6BjG"
    b"P+MGD8u4sL0Eus2wMthuQM5YnBXTNhVxnXhjb/OVnp2ujAt/6buzW8xA/F4LfLfukX3ybozruSTJDacCeoZexMRa4lxpdvsYWgBj"
    b"WIocruG1qKdFdb6zLl4mn9hRFaL/WZeyI5yZMKw4ByDEMIO3Oy5LoikdsfeGATw6UXmG8FMfk0T9rXVf5/ABx+YQ8Y8ZXZEUXXes"
    b"M9EgGWI8xz0zUCcubKhNgpiLJOBnutsRK6yV2V/tKEKkAaeD0Z3vxL3XUvDm32KH+FlWJxj6ulPhDKivFENQjEzFmLEzjeNmV5wJ"
    b"CkaVO7A838obmf2GDOAMunMa+J/c8UR9oZYXI1pgXAs4KHHhqnMhRA5iyym1bh1Pma0OoxYDJEMf/9ba+L3ui36G/YwHT6gcPNv3"
    b"4FoNYGl6rEpXfrk7hcnVMv2gBuaeTuezilMip2XwN9e+90Td72X12+99zInxjPDIT5A1yMMj47F1ytSQc4twVX3E9+CwucVv6HL2"
    b"A/BycZd6Rs7fuPd6dTv/N86VT7ih8XJ6JEfQg42ZuATjHSMD0FHSQS5X7Z0AGYQsLYjKXeIQbzl9e/qGHt55TqbfMKffcZ/i7TN+"
    b"okuOWJEiOQA7MutaiIL7ZqW5Icwt1m91SUGa3Bei2ra/cfd913/DIv+I8UKQyqNmKAf0/tJedoAGhbo47XCHYWO7OaBaZgKhtcpa"
    b"ADMUK8mE+43vrm/ncOeFbj7Bl9G612xf6V5ufxFTrSt4TMew4yWwtxXsJGGsGu6yiKsgFTSbgf3G2q3v3HFChPUjvgyBWc8+B8PF"
    b"UdTtymxs3W1+7QMbd5O2le5zUXtLO6gnp4UBWabHb6x9Dp95gpexO24e/CUksOrbFDc3F1EwVpknI1/ZBKDfFWcpLGIwtO2+J8j5"
    b"NPXfsLX/5KeqqBHGz7iMAORx94nGUg54XojU3jnK1mqc51XNge1w7i/nwhJi+WB1G2qTfSFeea3/2fzfuztmnh+YA8TkyI3R8iA+"
    b"EnoAS9NJS068cnYdJwlkBr8IliPALAXM1DdkfvVvtt6/c1AbH+9YiJevLioO9rYOwyfUTqoigqnImx8FNYEu7lx04OWihhlhs8j5"
    b"N+7Yh3z7a1bMOjznuVd48DZOnRebujkbCXvMjpGAIKW0vyKGh+MO6W7rY4q6yDe+e7rzL3wi79MT70ENIM3k85AnwNBVDCq9GgAo"
    b"RVm8A7nJxTYlXByQhDXZvfyNdRffic93WTzf1He5fpl/+OoUHq77XWTDKwFZa8Mwsk4KJoEEqwfBno6cw4whxEuumt95W94wwLnq"
    b"I67sqz6PPvNCvCfT56AtczisTv2xqaSTtN1qmU1N/Hyl/YShCf7MebTSfev7bzY9hLHV/8SvgvhHjyPFsRRrZOaJANBS2wpUlOHF"
    b"LqnpZryGtEzBJ1hob0++l67f0TdYudk3/d5Lvny0rQe5eNi34+KkhKCKW1rKWTqE2KzZSSqAec5W7FJfddOpIEC+rIv+G9+++n/w"
    b"Br18OkpAHm8pxzWWfnYvBlnqnmjSWFeBIjBN1mFHq/yl7G9hk77dhs6l/snaH326V/zia4/4hTqXl+iK6sYuUMqAVUJx6PSpYIe9"
    b"BYdIdwVP3VBcixpY6O/oH3zvcz18rGmq7NPQZKY6mEN+ObSGKir29hpTVTJfiNCM9OuMhR4Ps4TemFu7+rofg9x/Zmeh8TEPHdvt"
    b"P/N51FCfp2av1gVfMYW1d4cOXxmvoCWmLE4yybqXVkehCPe0L/mS1RBxNnjnP/aceLjbm8CRP87lKvvLw4fb8yAKeZx3GMfLgsY2"
    b"HKt8RV1vkfoO1S2+XyBeirwiMcf4K9/+VmPzGuF855i5xXDQfWbxEzx14lnhVRnt0K2IfW2pkz4m23A7Ohof8bl2lufJbBdEyA2K"
    b"FbpV/JLuvfUwCEtw70ezP/VlXzwm1PDk7SqDEapn4hArF5cfxKs/YiRIbXpoUGStqxkRxJ0SNcadmP1ADm/4aNnLt3/pQkY96oxU"
    b"e60beiACbi5I4RRKC+soZL6Bg2B3wG7qt2P2uXmgu6vzJfvzVmfOo7q68w+l/hsng/WJLlycZ8GZDcDBSkeaXvijFwQXVNxiJJLT"
    b"y1lvTjJep9R8PMqhWuM/kIF/ftvvR15Z7jmjzYjkprtELN2dN/V5d7KaMqDdrBCUyZmb64Jc6GtxizEbxvqBLvzGKyu/uPKw00Mv"
    b"Ve72GJqZknZxfAx35hDCKnxdnXCfdUaxX/2lAVa7nzr08oP1/3+eB+Xw7JFcqLPJlSPDxFcWuA7Ocjln9X69QrkaSFtcVnGo59mw"
    b"TP+KOfXJGSBEdtOF1xm8elqM5xt8GEoFPDGSow7MdkhOcaL7nIbxlKLsoBQajrbZwc5Qe4r+ExlENV7c34VPcgzM5oHzI+99M0lC"
    b"22pgKQC6Ky00Cxd7WrWUzA5RvHSz9kgv9nQ//XAPv2NKveMj4Tz0OfeTn078stsg4lloDbvDimoAWr63ofISXw/bi4EU8L6moMMP"
    b"7uPtbWhuseb7/sGXXWKiZ4wdY44kR07ZXThAakLybIP2CdsX3riZMVbSmbgnj8wJmrj5B/pw5/+Ys8/8QgSUH7XS1dCPLdPXeTr2"
    b"k9u2B47c78XbDhy98A1m5wE13l/5dOp/Joc7hhb48V6Suf/QB4Lzy8kHL8BaCDuV2RZr2BqjNHc0ZCfJ5uAGTqlcMM6WqR/ow1s+"
    b"OX5hwb2ajw7LUz3v2ZwohCR7ZJXyYowFASOyKob7OSQleBZtXJ92JWOEo/+Dc7jJx8HW+zzu3V968aG9Bphs8oHXcEjpmApQlT0d"
    b"9mpgQ7F1cd10hMn2VC/KJPJB7ZBEXxLA/IPzuMvpjjX7G3/QKx6vp6fPyHob6DTANHE4YmrPGA4qrq2H1UiWD5e9IisId3UYMoTj"
    b"r55JBOGwbONZ7Oj3vqwsqpX21zzLzY94lw964Xscqic/u7JQV87PaWQFKGiLcO5pg6ZJqneXAuj62evOgK5A1116hX+4n3tP4BjV"
    b"r/zMO34n2X/YT8k6aUdnijtMR8F+pctTjVGNjgl0wAJJbjLb7RYCgHDHVj/cxwef/sVDTIC7p01XrHyKemEkN16GHynI4i5B2BB8"
    b"c+hnyFuQ3EjwumVW87vn89SVT3PGr1BeBx9zWvyxZQ1y6hJS3ukDY4zHDdP2/B6Mu3a3uUVYHgqwHEXLavLTvdxnOr07d8bz7ryU"
    b"JIHpB8cUinnDrhsk2m3HI12nt+hspwqXE8kJA5XX6vnQn3E5iuMG/uLdaZQ0LpjfbOqfeNrv8Ggi7mHYCf/oc9FhN5Y20O55eolA"
    b"YD8lSBc7xHbIFtL2RnIX76Hz+mOZ/GFb3+HSm+gDDIGxdv6yJ1L5pMWaIV/6aMUQDO/4EF2lcpBSmp+MqVJP1Xf1ZPXZ630Pc+zc"
    b"9vEJh58CPXBKyOW2PHCwNPRaM6ayHBlUIFgp3OlmS2iwPGnKsZW3Jzxune+dy6+epKr4hQ/xR273PUcrSD/yIH0kSf4V4WD53Ene"
    b"heBwnb7ynksetuhYO4nbk8XKTMhW/vlePslJvC5OvpUfWMkBeBFnAeiUIMwU7nxlGHDG4/ACesgRlTwtTb1brFjAOPOlvWA33cRv"
    b"b8zvHEevPkDyAD0x7sKNRiQWABXrzeGeHdGpIVfsVIcl16J2i46tZEVwLCj7Un79kQf6vT/uNSc8hxr5xE7YxFeL8mGCnq06aY3t"
    b"lpjs2CMpNoCKOPCj1l4rURjpr8TEdx/n5ivfuVg9177jv9z+KdxryfBrHy/ZH70nV0IWbwELvmzmLZWqMZ6tMN9ChWyFFw3zwFYu"
    b"wiTPvJXp8/+6Dxu/35F3+bmXP6pv5Ud8OIupgRbwbqgTQIHBQlaAZKeLugmqNOZil02GqGcZAFbip/t54zF89pC8il/sZvtCYAMq"
    b"TUrOMZYDroxV8OzyaTSuUd9Y+MKssA7RFqofRJ/4ih90uwf3t/3OS/srV/BnnPjurde4R35WqmkvU1owcvaID2gIsYDTodDDW1Bg"
    b"W+rJE1aLYnpmXlL/i7r5y0Yxzze2vfvmd2yUT/JmGvXwS9Vj7HdEfEicqqFhXwE82WUOW+QmOrckFFZh2BoRvbgqyR/u4z5rWSWf"
    b"2CvVnp4c64fl2Gr95BwtbL1cjixHz20KrxW3866nNpLVUqXztb1YP9SL+wzqbf9337D6jPMeZvpHvwcJCnwQbdqymTVUmpzwaEZw"
    b"KKME2Ox7BzvSxZWBczC4nH6+F/A9dugrhqXEZx5BUWwOLlG8TwVysrZDrMANfFkNLNbFg8aaKJQUeGNKBGL88Fx+yyW8m7kUy4eO"
    b"krJEIzcftgcJ2TvFagmiq+IH6Q7KxlaOSuTsdXs07ZD+8sM99J5bjfFrXuMdVwb/vK82dNBL1LBt+yDI7C4U5EsMoBQhC8NaopdY"
    b"Ra92Uzt+1+I/vK+/8BJfftdr1px0H6E0lRvnQIy2gSm28UUFNC5GTxECaTIXZ/1xndtWqmXc3+0X+Gd6ETo2eOfAudeqP86gwk/u"
    b"gZTKvZn3o4ohDmYPnQ9j22ln/CCLl3CTnjJTUyf8SihcwfxQHvjkO+jHM5GyJ9dM5yjWFVK38HDiGJOkWX+/WI0BJ3nuIJhPuMbt"
    b"rfFVBcT8n+3hQw/4OzwO+dGrRGX26TJJF7YK+YMhbK1m6Pojr46diwT9vAUDA1uMieU46Ydncp+vuNnQ8jPdmOgnZ3KwYpf0VLdd"
    b"zCZteA3Fsxs0hzaQkL6/KHHFgHo3kLdApqr/yz786l2u5TWvTe+euTdmrrHgsgzpluUEx+RyxwkUgDIby4loaWWgHe75lsVMl+yH"
    b"53Lb270W0ijVR66dw8F72C+CXAkKOPSO7/EAtYhiwFJ1o4C26aE2UVChRHr5aVRKE/+h7bjjMVdv2C6fzfap4fO5ixJZlo8TFZQ7"
    b"x77uNvti7fEjgFrdpgrAWEboc19wgbE/6z+VyW2/2id7OISPc3GhbVfhe+Vo2EzvY6fU2Z1Y1Nnq6+3KA4eJZefb39SZQvihz4Eo"
    b"hfe6s++4Dvfto38yP4I2CRHVxdlikZPlOYQ2nmzCKBVp1MFLIiHCNhRg7ouf6sbNhiLK+/N4+V+M8qxTiJXcw+CY4kptgrNG7uZy"
    b"OCC+iqG7shcjIUCYI9dumCz46T7i5XZnPukLIEfj0QN2jDZayvc1iyynRgmsaa9YIROKqHGeJjFKha0cQl6bp0XyTf1cQsR+19v5"
    b"EoGfPed8e4Hvp8vFzF2hTWaRqgYaOFulOMzgtsv24u6ybqfLFT21X7VbTy4sewk+icd2yiMmIBBP4rEIN4BMHQ7bk8NuiqLYngPI"
    b"TDf06st+GMpDMc/D5SvxGKKUAfQ6g09qExY//ZNDOZr2CdrxGFqE7c1zcc+yLSWZaJT6ld/hTBZmQRcC3hmCvtT38y4WzXwWOv+h"
    b"e+g7iqcnv6U4CdVN2aBznJLniCFSar806u5sOMAEIxiR0sLWqNJAob50D9e3GURHqV669ysP+sZJTX7MSYvYoweSnMaLUVLQADgH"
    b"bDNZJAeTCpIeggoeDa062oq7EWJ4UAfhS37m27zx2ft/clrvZn9H+pE3kRt0E+OwkG42RrWVBEnXgR227ffEMUW07eRyRlCXq8Xv"
    b"0G+exx2ntA6c6JM6Eew+nP4oUhX1DBNktDV7LO3YsCYD+6x7ysQcRaFstOXcpKNCldk3z0K/6QJx86OU9pNelQ5+/Jl2FYO2wPG6"
    b"hfabdUZISBQjxXDU2Q8iPPb864GYYqLYWMY3v/8XBtry0QbM7DMHjugQYFLmAXOvGDx4XWMO4CnPJtGvDSYXNmZ5jrJqO0pN/b3z"
    b"/30O+dUngjyb0siZEQYkZdeNHCp0l/PHrs3VjVjiC6IijseakpHXFeYvwjfX/oAZ8i6/XD85MKpxkPxzKZC8nhQiZztm7Dbdfor3"
    b"DB93gZx0HSIzJzohvin3O/ddn3zSr0Cg+2c/XDoWRmB46DjM3nG7F1lTcMdtjUfitOta7XpGPTXo5Ex0vvnttX2/90P0qlG/6mHK"
    b"7f3759ptag6q/HLIL+oRiqMj7ltDKi4yxuBhsVqto8Bm7B0j4PRNvb/5ALd1yzufy8tvfvlmhrt/BHbT5RAkcrtcMjeNy0M9ODi7"
    b"m2Uh3I6efkXV8dKap+gW9vLfPf8H9/Mnc/Dv+mSgPU1Z/Lq5esRectceE4oOjTQQPoqBxZTTVjNEB7NNTGS/vf77XplXz68QPWeS"
    b"J5i8eJkkm5tLNceQ6hw9Lb8MjZZQMBPpjEIbEms2hBYo35U/6L33O15xfeK/xsgIu46YJcUn2kwHydgAPDWkwUYUd0Cgg5qSZH2O"
    b"e24wfVP37z+vPAf8qHu0+cR18cusD6w6Ac/z7cVRoHDCz6QnlxxlrTlPHE6r0uVYw3FW9c1v/+Tde2f30rP2qF/ETbHNAGIOXLkO"
    b"KyLc+VvnSAbO6QpbY7rlvRU+QmXum9rX7h94e3fHf5sZLliLehiegp6b6Gxn190VJNyT7EsXpNhXWO9O5+tWMlZa2XlcEsFfWluv"
    b"oho6/8IM/2zW4/X9YGc9G5CvS1VZYilYnYXsgqg37VRW89HnMwmLnWXfbGUWIdMI/5vv59p9/KvP/FePGszkwSf54BfDHOH1SXtc"
    b"XFRxmy1Pewge7giY90YBQZQLO275uh8EULd97ttr/87peHsHsJC9+WWfzAKI7qM3+TDv5BSNTnYt85bszRsAOBqdqrLF0VkvJzVF"
    b"ysnQnJ2J/w3b/a/7ucXTsWN95Ho5Qs+7kV/HHX2OXAe8iAqj2c0Bho+kvCp8i/ux2Gm+vk2kmQSbv+HfQFDIveEELv9wIv7OxflW"
    b"C7Y/Yhy+s5Wj4D39ZzOjnURapD3V55KM9YCmq7XW+mV5JS/cYQPgZ3M9Iv7MfldGd/7G58wd8LKVPPLEZzl7ExxhB4kkDiuzsUkM"
    b"ygt5JdKaMzdaJpBXj5f7CzD9FfP8g0w+x/K88yy89vRSYg5FHvab93IDTwVuqQUIPeBJZHagfdLPIdUq+mHg7bWfL0HiyZb93T39"
    b"w+trfVxfFJ4+7Em90E4cX9MVYkZzsbxG3R87FvcQP+WKDesRSXnAOzqv4u+uf8dHzoKX//Didpb36eNMbLu2j4GgwMk4sDjHC7TG"
    b"CeRBrCtzRGr4RGebqgRIGv4rfs2H9a93LLz7OYTOGw/qH5i4r9bTQXrUusiAyJfEyb0NLCXbvnEFbWOetKumMFCyrVTxys+HbWVA"
    b"B+Xbd/gPHoZ/+AQ+cuoQlPDMm5uno8pL7GEBu7G1Zs4Bg+HcORYWAStHX64YwB+jC8hhf8MRvt7rzvfejahRfuGVcvdeI2b5PN58"
    b"xw1LBU/MHTmYzG2W0PlRodjabuUDd9Fp0LrzldUxv9juuCopr3f77Ltn9eR1++3t+Yg1hb1rlNcfcTBsjGw26cFS8xkGiH0P80dk"
    b"y1SosJSetRSEyMww3jbOgv+Hfd0xyH+7T6+cJSP1j70sIhQI1rkdM3KqYq/Z82m+t/XLCaT21GK03b4aSiZOVkr/D3uprp4Tf5Kz"
    b"JAjyiWVoZVCfFQzkUf3p0ughFACsAaNo0G7N3ABDiDeAjCvtYP8fdOfPO/6SiZwGz5lYJ92q9bLns2oYmeS8t0Ak6ZzzTaFguCCP"
    b"xHS5tgNdIbb/H2TyiwvtYw8OFW+e2EXt6XRFQXGIN8pw7RVwiUw3ckjYEPojo6Ll8TCYEpOddsJ/kMmHnsp3eLrx03c+rvm2SFeY"
    b"OF9taNvMZoCo8HSB5GFXQsIG7+kj4ihautrn/8VePvqUr9z/Su4f971CTKNXNUnVke68izOeICOIG/YsC/qGKpUjIgGO1Tkc+V2f"
    b"6o475BLZG8/8G96797EmI6xPX2bkNQ/Ljti460QfycKANFzkCBibSelSZlMpZ1DUtqhJjD/RGTx/8sJ9Elt6/NO/C6HMR9duE/lQ"
    b"LshQhSjLDgWnLT+JENQwaLKXrzlhovD5B/IIYeFdne4V38Mq/5ADb5YAkQvbaADTBuOyURwdd8H4DTscZ0vM9oTRT6hWr6Lzk/Xv"
    b"tX3r4zmwOPqYJafjjmoAGlwwGiAxSUwLZLTs8Xw1526XspkWQgti3Bwp7Ce29Y2Lsrn/91cP0Ou2DOdHTYpCieOOAZe92+IkQ3TE"
    b"AjAYQmiybgIj4EV8xSdnaVcJQ/RdvxERqviNDwaqwkb7yLHNnJ6zGQRm2tEht2en3W9NSmOnAFnoEq6ITFd9VlHLbTzQgTZurt+V"
    b"xTuOk/e44ujHd0/y6sdbY4wrce3MwKUTswY8K78EVr/uM10Td67kxPjVsi9+BlRk9R/28y/czJTIPGRzCwT6CD4ZithNTbVPrPZi"
    b"nAZdJFuWm0kjaCz36BiQw8HKf9jLizf+IzcO0euPt09ELNMnSwThaR2z4Jv/VjOVthmNWAGboNrQdVOBIorhJvxt2/ri67nFyv54"
    b"i5l/xwS1Xn0Ytzv90N8OSZTzlsBma2anrQLOxZZKyJzF8Rbq0qbmaeFw6lfP17+vv09OiMDB6hARrk/8dJiZYs5+19/1Shyr9CNu"
    b"pYa+j88iCimz221MUbGYwtlI1wp15iRAscQASaUfOG9r/Ye9/YNL9tn7TANP37ciZXwTtxoT14eEJpm6m/a4jybHFBDAfGloN2O3"
    b"ihi3/H84tyF2oPz9fPOLs5Eo9BeuQuXj1xSMkXkj2Am4OyMFAMwSOq/kAM+TzeCUqY+B4l//w16eHKB37Or4ZYvf8Z/TzAPT1h7G"
    b"6+35i3s1lexK4p2EOkXgQVSMaRfQYAvIB8Y8bHN9T/z8jn3CcfKOcxcDDvKDbWd3zuJhByJyKpHdrM7upj3VYLww4HE92nsT1cFK"
    b"90Tb+Q/yWcPbfiM4G+M3TAriLa7+yB9G4vxDh5ReVNjzbK5uvA3PjdOZe01yeqQbLqUkdXXb+o5cX3PzrP+P9vWPPvEf42ya7x/2"
    b"MRl5h4C2uXXw+yAoCt9wmo3Lybf/U2xqgIWL+XUS4jQ4M989u19cBS/7/PLBD/gr5q6qKet9cVOAI9UZpRdsVWF1DlekEcyTd+lM"
    b"ZlXC+nAWlR+ur3zED33FtOIT+14B2Sjy5eJ07J0Vj72BXvRNu4HLLVBwF2cHjZibafgmWP9WN33yV3iN/cax5Tn6NfhzvvZ1t1vq"
    b"oTDsRMUDtI+31kbjefJyCPkkoTzx3BeQBPX7VPCojVPRVO19eQ8w0//DU7n+yv3EN5tItJ/0pO2fc+3ckt6smcPjVY3LerIi6i7d"
    b"VCfL11c60NGD1GwCTltP5gb/5j5++VTMfcYbex8/v3w83n5iGK/uIiTKZlvewp4d68RNHyQXKy7pBKd2CLJxbSdKeoAjmr/52lgW"
    b"/+qfvefB+l8+Jl5/jD1ebySCoOwDh3N76tqwVajcjSRVQ7ExRVuQdHfy2cWrUa0VyK3SYhD+iu3w4F15ywnO6YNf6s+Z93f994Hz"
    b"0BOKJ1puggjqGnEtV9UQA+JaePt/bvmNncLz5lIBp+S08eH9t86EZfI7f9lNV+/8xctnPViy9PD7SVcp6R2QJGw3CqasZCQjNZiF"
    b"T7yIbgAXFXWfRDJ9C2J79luyyLx6fpt/9Vn7D76cdz0GtPp8fy4eiaxNOV0m2wrTFuvIiZCIckd1UywRjbPTB74AbqrAVd/SDe/2"
    b"7v2qrevVv+lHPu6fPA1aD8FGfqYKjMd9EwVPPOnzAMY1ckZYAynMrA1AFnh14B/I5JM5kXd4L0n6+DOHn9ny1FJeaSNb275m2oos"
    b"qQUNmG8qgeslY5NvpShVM+fr+jFnEaKkoSuMH+d2SAZ61po9cjqd2Q01kKFnYUGyL1n7YsCendodcdZoeW7H7njJgvrra/+GNXTz"
    b"r+c32558UnuZqYeukn13RK7zwoNXeK2OY5KgM+euXoifF2bwzmVtAeFo1XLLOV8+izsv4c1ezP0bb0dd9Xds6H/rnSzmB+gYMTCD"
    b"NI7Vqdl0Rxb0AncndNxkeYZS2mO7K4WdzpznMG/ML98X/Q2jI3AE6B/c+19cD8bH/PHx6D3n6K+zJFN5B+E+RxhtQxj60hZFwXAT"
    b"0K6bpVpifmVwoAPh/7iPP7iI3sVBnPc4Mi6Vbi9i0tKRY0ynihNtRaEGp3DdHBTk0+0tLg/FFRlP5+yr+uKzb3fkfLNj//AR2Hf9"
    b"wT6e0yufMTxtHFHsuDq9Lb4hhenidxPoEku2c3pSIqS6g8bN6FQmVF9l6ct6459v/shdd//MFXcv8/5yiahMxA/JLvR4hr7wUXTs"
    b"E5ZSe+NKLY3ase6AHVSZwk9nB/qqPbvFW8T0G1bTq1Zu5E8sGcBLnAud7ZoYJPVkKKSm3mE6Om86ke1tq/T9nPeVLMrPXz2LF96k"
    b"XiXcJz2bvPIcFT0la97q1rSk/Fliyww8wTF5ALaIZhTeMLSHGLxyF8NH4C+/8Q9eiM9k//I7eXp+Ys1q9G7dnRijdJeKj5k4JpXr"
    b"YsitsE1N5ZKdei4dTOrih8yX9/DGFc38zjV8x1HyHAyKyI+5vUl41HqIU5s7ilbYA1Jcp0tJhDuJ3O/tsok84Biua3RaaC8/qyb3"
    b"VZvx1qeVvfXO3OwY/NlcFZI+8H0OiTJvNnsw8qPdgGJBf85yrzakM16yUDfkBbpmW44M2wD+6fr2H1za73wNA36+q/tRwiAYuw5Q"
    b"V1zwcjEYb80ORqun3L6q6vJIh+nqkRnKwz/ex5/68fJDqflpuZjrgacOfXQSY8vdmlXv8sfNppmsaO3zjTaDFes3ZcAv3vmr+nGf"
    b"L2x/Yb+8cYS9+Rve8rFG7c3PGiBO7hOT9hsfawZquq5S7bTnEYAgdgTNSCvM0OJdduM7zjfPJa6Z/lW3f9dPTF/JR8LXqtU1MoDF"
    b"VU3dqUg5tfNiENeSyE726ITMcErmSfcDFhC+KYMHf9zN96zx5WNcQkLrk0dF6bhRwkWTZfhhr49wdAy7rNmAtjB4h4BPSE9is0jK"
    b"uuKrtuqN/5t58ur9qQ+vHm+6lR4xc3tlWM5HVS/lQYIqGjrL+NPB27NurQBYuGr9XOe1gJeu/mVZhIhyTph/ZAL72S+bUX7k/mbd"
    b"p+2s0ENXicuh1GphMTnNlUB5e/Pu9MHO7Y21jcdmpwTKinXn/7iPjzxl7951fH3wy4pSfNrTp/UCJ/lq4pZdiNgyxdCCX/KeZLK4"
    b"rgfzyHFHBf7y+Tz4ZP+Mmf7k5Hjnm5fwk/Oo77CqPGJkfok9rfAEWWr2hVAsHLW4MJrtRG3bTUmxJ8z6y3fmwcH7qBP8NuP1ruZJ"
    b"Tw+58CoREBW7zB5BNumQZwnXSIGAGTgT3lwwMcmsfb3fjh5Qf1suz1j29s7A9jniPpnzUkvh8dbFxqnI9oQ2L0If5kpZ+DXgeLtY"
    b"BhnwnvbAmkKsmHPTJl/W3cV3mHuf1j2fOsaunv6GT2q9+rJH82HbSWmnAaIZ0AcP65JRczhkH9YYv++w4rBvCR2T+uvAbYxg+rJt"
    b"f8cl/uAPv9t5xF7e+rVh5s5HOL74Ht75ycQTl9nmx+CoBgdz3d3euaonxEsieaf96aIp+8FdtKvSGsftcbP/3+zrEz5GQjw/7B3T"
    b"IirZAkoAusPFYB0148qgi5x4X8rLDhfhwg6YgN3HrPhlvXm7R8zy1Bs4y6LXLO/LIVX8Jw+KTO54w8/0aLqQNICGu+u658CjvN0R"
    b"oyHM54bUT9c9UYztl2Pt9Z57+MWt+siB/G5f3sWZUvy4R7JnSjWmCHrlkOw8uIkkzsKkbkvy1FzLMcPIxekcEde8/Y/l8QGD7lVy"
    b"G+Bnv9i19qET3BySszPvt4G1mPt5m+ZxgNQAIO1rnZXPs13wDvXlt/g+WzTfeXrv9ejlE+yQNnjoCKNC7QWUV5POGs/LbCpW+5Wg"
    b"5katO3GQZL0agpAQVXk+fF8Owm1d4d94KWXo2ctx4S/K5B9FoEGcrbLePPYIbBnmeIYbeXOu4IWzyjw9uoPw5X28xZRY82sf/Cc9"
    b"xqfkmYNRNjayU8iNbDToBtd0uxwpd6PdjNqR6TB8c2LrCQUN8a84ZE+9vMWyHvqnL/LimzpY7ANHRgQBUYAnfOsere0JFc5lyrPO"
    b"BeR93fWNZdROaufxslrkp69+ewxn1Z2j8iPuwCtOEMDHZshdkvtJSSGDRsN1eNTnkxwkxnDO414vBkv27Q1knWfFGL+sg3HrO3Z/"
    b"2x8UOPM9hj97rgL61EsApyx64D2ZhyzF5XLErgtesS23oqBzzYoLcyEoRjdolZZhR7VPtON8d33lLe/zB6b8K3aToBf4a0YAZMsU"
    b"EZVSVGeW3ipxdeuQeUYEQbunz3WZ75Pi2M5f1gHktl71ljO/53z+wVr62Ef6cpONunz0/G/qE4nS5QJXnVzTAnAgjh7Hmdu8Jf1O"
    b"IUxtd4vk0ekokt8+Ez3zP+GLATH6wWVQ4+zNV96BoQtQW4WsXL2hZn842NGg7q5wl5ZG0K87gDl+e+1fuZRPMA52z7bnY5fwxiHa"
    b"mwqL8ldsLCnY0qv1UqJeC7dC4xfeAZD4zlis796HB1fu77zbr9i1hR5vOREOZ+U0m0BvbHtm9bpAPMKFax/oXoviHdyKdscbTJuh"
    b"V/hnMviYT3rdzdp5+jdlxI3zDnNrdQMvrQUZUCLvDcFFRUAmFvoyGj1M5SGmT/V39+Evt99/N/f00gUPPTCPUURCdjXKmOmJ908V"
    b"j5UJDbbFHPSNA92n8lTXrlJcQfjw23L4vZ/t3fvU28+Zr7yOe1i21P2Bo0z2nHp0gp8YsYQyXBudEnfQkONTtpvW7+rCr9rAJ5yA"
    b"r162xX3mGbtdZB+cCQSPysUp5LJAdw0iW/sYQ/GtzB0gkZhpQbPp7Xf38f9zEh4y54nVu+Wn8ZBFonLuGj+obcfaMnZPdumSAZcW"
    b"2dPQRRtH9MJh317/wan9SQ/F3mqfM2icXettPF0wmCMAlQ/zC+Dsqzsw4s1925x303wa/H7fM9/Vw9v7fPvdm+9o/xs/Y8o+7cOC"
    b"ltn1LF4grNQIsqRYCQVoA1OZTkhF5NjqiwsJl1ZzpB/I4g/sqOhd697TcZGR3S5lPE0A+0JAW0O5CBpcH1LHybGhp8kNXMi1lV53"
    b"wLdl8WsW+l6niOp7n8nTb7m81BKOHlyCsmYImQnrqFxeBhE8+duDaLS7rmF6bHPmwHKQ3CrHGDT+a76xjG28+pW/YcAQ+azWv5iP"
    b"2M9Z8t2pW7vYtXvTBPatDy1cvgdx58oA0aCtoU4MICWFIfHNdYV7bJPHn82isnzyjD0TVDBQ1JavIOD4pXtMOFtdV7MNR1je6gvL"
    b"c/tGgsMoqr69ftjYV6/+VAex6CENvjkeILeTx0ijBgyfGeOQtvEuLxG6EhRrE9bKRT20vr/7q9/sc/adh+Geu7r5Dfgn9aCXQQj5"
    b"Z9+kiVQ0TOlJjkLjoLZ2cRSslvNgSzsQpYs7yjAXbJ/pG+qvPpMO3d6kt7zV7T6MN927y2a440ZEzSc5d+n0vBTLgTWHeqZMhYP6"
    b"o0iQCtn5aT3m/aXfigeGFlZr6aRw2mLfPofYwc4ejJd3u3T7/dJztfegWU8woiswWzpfkVivHVoyMNC5PCsrSaM76niTpxISJt9j"
    b"55WXvnQH3vJ2997z+zxD6Nxih095Fb3k0T/qexsP6GIaZfOUbDJw7dFEVhpwC/ZYXVkafWXt6FpQ++xLMrjP5XV/m0/L9P3DV7Ou"
    b"WQYNBL2vA+20sPoqArV/LjhciYcSllCcXsgVspbD39/nmx4gQhbW11/+0XtOy/f8arb1yCPD9XjdK0VSTezsg3CE0jsX3KiIEdod"
    b"gTrm8SSv9mbak8B31oaZIYTvZ8/0n+ATHJ7XgTUMF0g3tj7mirGSs3WhKdOQY8Cjz3ScesxBlSPb1WL1+JU7eNf5AHrrbylu/7zZ"
    b"IL3x3U/6ZQXomc+ATjY7OZOSa8Q4wBMMDeTMpBmqRdhZ6wP8tBWZQCxWjDp/4+zf6sRVwr2by2P+pb5AbtBHPtkM55WNvZzZpOZM"
    b"OcJejZh+OkKyeRYVY6hNEtKtaxJuL/jP9vMBX+d1JX3xWQ+13C29g08mjiBVIzAVLuwVE5eOa6OCKrTNsQzIWIe8Jn/FSvhNL/7h"
    b"K3qHi/oxlnrNLSLOYz/E/9F2ZVtuYsn2g3hATAIeBYgZBIj5jUECJJCYp6+/KJ0a7MwqZ2bX7dW9yu2yF5Fx4sR0duwYE/C274/H"
    b"TYAjI4luQTBuY0hDt82MDYC1R68EzkeZlRXfkuclT3hmjSWXPPY462dMLxv+RkkAauREWFW+HsILQRzYGeLniwKJ20Ed1v03vrvU"
    b"MJe3XYD/8rNjwYPDD+jB3iarQjqUro8f5YsBchPGgDuDjLHWz4X4sAFk2NrU37ijv3MWPL9bls19ZnxAAFVqeSZYLK2aToR9qg56"
    b"LTXtVIeCu9X1M9BkheYxsvP174YOW4af7A+H0gcf3HoVpJq4tcaD0q5jfFUR66RHz5eaEKo23gX4irUsWqyh3Td0/nyL/2MG53kJ"
    b"Sf+xwwYEZcSoTJG7Sg1GjO41Zvpb7KhRLt9u8kuYZ/jUVQZkf8MvPd/E3+uW5X/TS572nAdlV4+y+jB0Y7RlOxyIV/yGb0l5IAxY"
    b"yFiPlQ8i1TPXC2WG0QFw2G/4g9/fpqP7XqF/eyPfyf09XtprUz3QcHsi6z72KmM1clBUT+uMg8vpWq5ElbDrkayJXfy/yFQueeQN"
    b"y7p64lmeufyGu97vB+wH7ul4Ic6SiPm7U1Sve9kyarBOIIiQA+CaSym2BLeN9D/Yi/u2q/uTWQdx//DjDhJlrZcdiB01Y65IyF6j"
    b"A+XVdNXJrqZVxc9n2PRrLBXG/0Uvf57RCy+ZY93jCC+Hm+uM7+fiSobV3ofywsKwC97Me3bVESs0h7OCTBjOtv8nWeJFn59g0Sbm"
    b"3hvVDG1rsHjTIY2h1dsyIYEmyX3Z26sHvMYsj1lE1EEOqcZv3KWPOwGe30b0O682W/HjegycK2NNBnhiAqiKKijFMZryJ5SpZ3Yp"
    b"uxRIU4H4J99e4iq03JvXmZwXPn59fa/x6iZah1zEKmEINxuOy5P8GONNQpfGFRj6HJa5MzKuy/PwjbN4vNn4Swxhz8/a//yyP554"
    b"YAOTA0NilNg3XnPxNMfRe3WyNLqK/DOyJ6al8HDMVEHZ+Ru+/P5e4xfsyXM+wUi+8GEde29739mzM4WWalkmMKlJ5stdvVtqvDqx"
    b"dkPTXQWhq8wznkgpv/9GbvHGFfzCP/+yz1c43fmwNiQ/KgSbL/m0xxPqWZFSm6MROxBKVU3MJjLYemWwqHm0vmEPs+986E8/QRu7"
    b"6wNfn3TrODuceVC8StKVarfxQPrYRuwi3g+9urIuct7spVhcfyO3Q9Sr9+AigW5nssSY1123T1Gm42MXJoNlCpRzSrSloqDRPeUS"
    b"IcxBhCoBc8w8b+Ru1EAgR0fqO/aw+IeIV68v3HxP3ySWj1nbfhrPe0nyhcAG0xgtxVGqdvIGSM6QKNVBleoOmdFDTjbf0kMfu+KN"
    b"l6V+42/8c2fb882qz+5vVoIQr5J9Mp2QvgZNEkAY7Up3Z06dd5rZp9W59UhHH9Ww9b5hDyvPVetnfv3MK6/YfW8YXW71XTNPOMNe"
    b"HJoppJNJrxupZEYxdw7csYENH9lg7AmZvhGzYo6dA0Q9esjtzWqJnZ/ktvpW0O753bhhVOZIUWR+zoAiaKVaYZGKKYLaj1iIP+hY"
    b"MMtxvgG578iQ3njKryE8nm/7vd/ejW4cq8xnMlBo3SIAr6/lzMxZwXFz1LmsoXxtFUiyLnCyUQMYpvaIn/5chvHfZWBwELnSKpw6"
    b"8N5SVuPi4GOduOqDuuRqCT0eD7CvduRRzWb4xzJM/y4DjYGX1bHGLZgRddM4DttTH4+DkuMurVk1wHJzF5QarV2y4scyzH+RYQ/q"
    b"jsRUgkOcAiQAtTyX9oJ1mFEHa1m1OMIUfu1KSbCnn+th9e8ybBDCQM5lPMIR3IYHvTwJaybC/I2wO6AX6bJ2BvOyWsPElDk/lgH6"
    b"iz24NXvuFZcKh404opNrb3kHgsItvKJo1TT2plzbVyQu6svP9QD/5V6UfLVD9Hk1l6S+G/RDh2zqMxpDIwp1i5s1YHpjzFh5HPOf"
    b"3wvkLzJYcXGU8QyOOk0H2NUwRJWXYBB5JHyn6wbZuCJQBUUznv5cD+hfzsJLKlbi0TBJhELjyaO4I4zGMG6EVTVMW2faHQVt7E+b"
    b"7ud6wD6TgUPv9QV9SgniKEmhJxyZ+eSQsG2Zc0hqaOWyCWud5ggioekCo+CP9bB9+kn62aZS9/fZXApeTW5OGOBxV00MlZ7KS15t"
    b"OgnMVyFfgGckhNKNLdH0WvmOHhzsFHBs58NPjhfjibU8wPccXuGS2QsGjjxmMXSclSuIHZV0XLWdEPbphVmnNRHWV2E8/I07vwvh"
    b"O3/XrSd122Vln9575r+wdDD7jtm/9Yup1esM7Ev3OKvvM570hYL1K3lgcb7gQHHArat2uZaXA0rskuUKhQKFKSSyvRrez2V74Vpj"
    b"b1w07HCb+3jG+OeZpdJ9BxZTtyh0Jc6AMxgWfsRBShUwmRVzxVIOssie1lYM7LCOUv7K+1qQtz3L6S8cAnaTF3rDYv7W579h7dgy"
    b"fHDBPeuAozjc8dzhflN3inBQuimSDrrgZwkmq8jpYO06aFdZdW9vTKi2ZL34sky/78h7YrXC/rEjb1tJbZZIXrCibKYsNkhJukJw"
    b"wefotN5mJ9Oy4EtzQxCfvnxG77XG63l8kutJ27sN0wfJ7SaPlIdwkyxJTyjIV8L20P4AykBUNaJ2oURNKeq/ztu/yGD0S4753L31"
    b"Uu+s8uud/9egigin9klbIfBc5PVKcYoY7XIULzh32p/17Fim4TVq/9pDvPWNnLcebuHfOKOKJyf4yw4lzXpgBhNrjTSoybHBGGkg"
    b"mLEkUph47ybBYB4serjuyWIN6ehf92TeZxgm3/Hz6G0v5NtMWPlvnC3s5tFPnoiuO5jHENwFrYtjMY5CR7g8Z15hMKxc6itNskUP"
    b"LLg1930dPPEY6ip2hI/z6but+JgVjEzlLPdzwE4rfz4iyNVR5VTi9hbEpvoV1rESyexxC5d/mzF56wud32byCnvRC3arPe5zT8jt"
    b"z0SvNvl8g/Qr/TFXMMCensgkF3ntCWRJhlirtKPYzqgdgjOQNPZ1k47a2vnbG+SvHUW33R/uch7IJ/0Imtre+3fcGWC2VxWp8Ug7"
    b"txFFsW0e9tlSf4g1pDKbeVz+butJp7/NWb/1IOIbBuUYciMc2mR6uxcHVy0/mx1l7XtPm26dvQdzB5CPwqYVLF3diAeq3ELrITE4"
    b"RFPjK3akeDM6RX/xjbcehH+LZzbZhLzf3vBqt51ai184394Y/CdfwRO/LySPd3ALRaoVmO+umcDumMDdAGvRbSItbVbBfszt1fEE"
    b"0AJbzn/rk33Uxfv7k3G8yRdxycd3H3Z1uZ+Jp688TeBTpqOAPDnsIsZd7+J6SGw0EMKYojOtBokeYUrqx3IEN4zGJ5gplXjM2ZhH"
    b"RSQqzumnvLcoqreFAtbW0T5JLIiP27U4rPMkP4h7F/7xufzBafS0j6p54LD3UbmmEVU+r4ZxdeAVjnJ3RKPWWVrii1UWMiwko6N6"
    b"qvVz+/jnPqqWyPdzcS+O518wT3B8VtQqI1GC3dHcWLISUFMAL4lbuTXWGGTG6o/P5c/e1dOXM61172VuUzMAASXDxGHuO0K28JB1"
    b"Zw1Xw+nKqzFdlY3du0RAUX/bL3/rX95m7xddjE1cQLd579vut9V9/uZ5d5+9ozGyHlwoQlvkmTVead52j+wIU2IdoSPqr0lIBHli"
    b"cNd0h3dy1BY/Ppt/5Gt48ltT0GMPuiDyoO1YG+5ShosvwU6wU2G5xnk5MeQssfEPO3O+wpY7tj/QTRNMH/F9TH73ZRt3V2Tk8bI/"
    b"GddDkskEhOaaEcfgAJfe+SgnSmYlcbblIYj7rj6M/I6f+PX9J36AVh73l2qpowFm/HY5vItaatVaSHC/Mw7OiosTq47CHallXqR8"
    b"//v2Uhvk3W0GftFV88kbNvDEUwxPXPYxxKQeEuttYaw3sTTy7PbinuErL20U1XDyaVLYqdHkofzunVnifbzkXs/5iQ+zHC/9zp1z"
    b"5yDfzBbkVs6FGLZo4mQG3u+lpZoZdoUCeyuTw2d7Eld6cCjAb+vIb0Ik+oS/VFbvfV9bAmJsX7mg0VcXM9OZOk63e/yKlyy1W6No"
    b"mzHSYetRY99+Vx+t70D9p/uAae74eBY6XzhcGjKQpeW9pCDI0FeylmTR/qxJLp/zfXcm45O4Gtjvf981bvn3ovePd0RBhXvdAUwR"
    b"JKEzCJpy3qxpZeqikwgnkqpayYq1bd1ZuaUhcuTm2/qHep+3G/8TDvpt/XAWkXMJL8WaPEmnA4jg5xzhwAGME0C1J7ArmzFMBIFV"
    b"FQv/9vdvcwLjYpPWR4yRwDp3Gwgac11srHDk3IDbROecpfGdPYI873cQPjSZ4NaGj+mXo/HdM/gjnr5gP9PH3iY4T3Ycrox1FIRC"
    b"26Hnq7v4KivAWo2M8VrWrsqJDhM6B77rs58zcEs884vXev1l/u3UPHB3eutdEQcNXEC3WQjBV5R/wMiZctB2GJo+chJwRc+7paz8"
    b"rq9+mQ+84WG7F176Z4G+3Xj32M4a26PtGfOEyyo5XAorSmBlr/rJUfFPSUBadQvq00SZ0bf91IMz6+Gn3vh/9E/4sFfa/Z3Q8QEX"
    b"c4/6psz1PYseNCw4kkLYIJtrTSQGPQHu1VzxO6bz/3d5YLK97U54w9N/ggWCDZR9cFi0rdbpIgH3F7GgVhtlcsU1deau62zdNhsj"
    b"qnKJ0vsr7vzYds7L9/uPueEz3u2se7BntGHTzD6FgA1X0TcamhUrmZ7HXwyEy+SLuhR79ET3/FzB/7M8/xzvNCi63210AyRSAe/A"
    b"dpsdph3EmG7WU3AFYsdWhYKSbqf1ITVhnbR/fG6Bg71hRj7yBjzPzDYed3/uNZVVT5aGz1mMmmwRgN7RjQTKY8rW7DTTtRxgk16L"
    b"hPuxjhaf94YB+P3MrKf/xaw7jmrjUEa/v8B0u4Z6VSAH3utA0KDQAPP44JocVnhjb1ylsuGfy9Msuju+crUstn56+KInPxwj3fsS"
    b"2o7TZ3UcxHWGa6DHQs55rA422zhdflBOI9r0EGrtevB/8UVLbgL9c83D+3euhSUVYBqyyY1sq+P6/nDQuD3Apo1YsDaQq7WtDDLG"
    b"UrLYNT+/Z7eZ3OFl/+MLn5Jh3+1Zire4vDp7sobItRdBc2+I+80RIQB5aymtjOwqQilNdRulP7bnB//vJzMLzIPbltZP5kimXgZA"
    b"iqEn0obDpxa30jCA9xxD4aSr0hwqKXJB/Vwnv2Ryn7uLtBfOvsc+crXAKNLbSAwAJS4JUfuiPJKpL4PrNYb0mwsycddkSZHRxcf+"
    b"1Fbe5rbJacmzi9tccPBJrV63D2yiIgwCJPBBj0KreF9JfbCy/eQ0g6lPGEY1HibkZKCQBxU/j+mr5c81z/jwxAkaj7vNZNRlG+D4"
    b"GAAm2pv4tUGgw6ab1nqi1xtZ7QzfOMt0u1vjP/fHn+HZX2oP+JHr7gKidsd5I2ax1Jl1KjgcnV4KbMbVit8jpN/wYktCUl7/3Bf/"
    b"wrh/xpP2zH2R4bEb/HiRWz1FjmfX6DCnWGPXgpI0fCXomWeUe9vq8+jkx9pB/rYNv88JfzJ/Fq0fb0csneipta/BmRIz69r7O8Nu"
    b"1kcT0Kk58q7VeOoUQcRY5Nv1OuL/4rP5BEdqdPc3B6qyB9M5QqAITkBLgQKXME3CcaU+UjgxXvko3nXgiY6F+es//xxw7OB/ggtM"
    b"yMflJYzeCX0eyQuPHNe+u9k7jUGDZzPLGbg+nAty66QqCynoF2LODee03M1bDbx8ezuppr/EGrJb9F96T17LF9QR/ig+baANldCj"
    b"qSkg5zC6rrLqSofqbla0zCFohmrN9DBSXdn+tbf3J99EseQn6UuP89nDkphH/jao0tqBlVPRw/MhLwuaDkbQvg6XtRfBiFVvFczW"
    b"mUJAaPuH37f/ZUacFuTHPXXs6ya7FsuxwZqdZBf6mqlFyTQhhYFtZu3s1AA3yTHS/4a/eo0jb2cT8/ngO/rHc1Ax7R7Xsq3crC92"
    b"Ppz7wV9fJba++Gu+0Zs9s8uPBKpONIoMDZxz0Hf18Ce/6ZOjZWs9avLaUuglnEJiZV89jJ8nJ+sweah3PNHVKsXOqGmR8yRnUPu1"
    b"7z/eStX09g5y4wm8868tldjtbn7ydkoz4Z2rjz3wY0fkLoYH7lGzUjNcNUke5PXVxQHFHsarAU4xvlSIxy+ex/37t10zJ//GofjO"
    b"83z3mW/vzdzLrr4XTpDVY/czfYZ3IQqDhAeiCFQpE6Aed3kT25cdsG6cwPYKxWrjyV8Vf40pv2LrC9/07e3qxnX5Psv9zjl01+n0"
    b"cWYr8JInN5xBlNHiNaZd7wqnvkWzUvEAlbVqUCbTqtj5hegcDvnJ+Z5coWOnEWL/yfH+tGPKjh589xXuiF3Bhp5aG+7coVwX66eZ"
    b"1tCWb2duR6gc0lH+3GR/u8/Puc07P+2v+erzJ7wx06OGBtmULYoQlT0FaVb7I2SM1xnYrUpTbFUyhmh06PzTqM/l+MPv/znf/fTv"
    b"JfuY7965AhuLyeQEIWbtuKgzwKtYOUMBHrtdp1VNKxLxDpOv+7/ZyH1+9q0n/9bnvL/j/fPMjmo//Iok0xGoHc4RBZx6gJ11YkT4"
    b"eIn59DnrwuIsnyBt4srwQvhf18cSa5Zfn97v09v+myePzkueEXqPO7PaaPKhdRdzRBAinHR1hfoxl7LxaO4k0kuaIWeqHR78bf/A"
    b"iz5+5z248TwWvzARH3XDPoWirMcOZOvSruOtiG52zLyJYSDcJcf1QMjG1khxDDdaYSTlYB2Nhv1T3fzGq/cnf+7Lrmzbv+OARYgS"
    b"NIOIS2OTS5137ZNmOw9HyZ8OCgJj69V1DppGSpqO/Yvfm96wv66a/85Tgd24Qd9yg8OzL/jMV5XzY18DTpiHDbgvBwnp7foIOrnl"
    b"zn3bVKqdmNhQEidou7pgY5H+2HbKG5blnev4j7f6Z/mH9feZQGpi+CuTN4Lka5FHgFtex9cmSCfxaY/Qw3GTcPtWYmn/8jfe1H+2"
    b"o7y7ccm/cXj9I98xjamPOr1g+4NDzKZ82IKQNrjnzQprrFk9UHBCUFGJgM4EnDFEvv70vEKHrZ/55NP31/Pq8c6j6Dkru40a5hda"
    b"MHm+BkVnNvakIyD7mtQAi1gfqaNl1MUP9YJQzctO8WcyrcSP2RtrqYEPp+YMUF2Q5uNY07uMXh84apw9V3TCSPNsO+kqTf+6vfgc"
    b"e/lkjmJz0R+xh5Jd/cpRyfZ8HJlDookGAqbzAQ3t+kwS/dG6cJFkHXn86/r/N1/y+kbuPvKnpiPsCEudS5IKeAPu0q006zvJjtul"
    b"2KiOPWsk87DZo2kifuNnv+1VUW/zythHvqeX97b+Pp9GNSd4tJsVK++FDQk43OjPF4abkFYZ5zHvwUNI4sNqqj3z63ZQvGGpuHz9"
    b"mQ2y1YPDTtudNFFphjliyZSq3YaT7DV68ZsG4E8Ndq3LAzHksAqOzg++/fEcXmbGh4fPOrWTjjiWX1NCaiLapQpIFdp0GaEMXTzC"
    b"V9+O8dQyy3FQv3wOiwzzEkNuvPD/LIO04+8yeHBpal51XK+P3DnT/ROm2iXTnrTMpmETOlzQNgjHsvdM7EcyLPey9JDzJ/u028e9"
    b"nAdx2AJs5fBJGvPQcD6bhYaJBSzv2lxjNgisXKAEj4Xg6/a45IFv3AWPeYalplj+HCw9uVXQ450DTfaXsD7bZb0tdUPihquhja1m"
    b"I0jbh17ohMEqK8uN4drn9uv38vf5yCd3An15cLrQjT9cphniARkZsi0jMcwFINTjvAtYXACHiI8Lui+RdNS++91/41m/uvrdF+uD"
    b"lV9LM5Y5RZORY5qTvp7NrgDgXXLiQYEw+ctx12UH+Ou538scD/aRg+6pB0q8P0WwUAUIJ33Cgb0f+sYhc1XJpmZ3Olk+wAzyCIBk"
    b"lLqrKDW+rAfkVsc9YvefdviCYcIfqU3P8mo2pibli4C47qascect3Sluj2VnpK6OJFyyXD+lCPVlO7zFZ/+WSzjGkl+96SS9YUuD"
    b"275KTn/OP3LEozmp0b2s2JLsTMMVhnmVYwFrk2hXnVJqsmiOR6UsIslubMn4gRzxLSe/YZia6B17+y7Lc0aVL+B73jmUsEbAm6Cq"
    b"rtngCIku0JCWXiykwIdK10zvACxetXdRUvy+LMXNNuIpROzOv2Fykbd9L+/8aE8uySt5x5MzbGOOXLEp8vy03luqW+2nlVcc+7XX"
    b"a/12LRR7BrGSVhKmr+fmN191udUsv++6vWG7m+5mY8vfOWvPpLyh7zYsl4EeDJYZx9OlyK1Wni8BIFQd6KRjZhyPBGBw3Jk5U730"
    b"Dbtd/eLcUNPoIpa/eJnecrvyV1/klzwvu064B/k5rZ061eQ2lzhJD8dIPq/XZ+yYKQpZB9dgUnR3jtoDAPf0+AN5/uCPe5fjufdF"
    b"eGCW5TVe0lp1QDWAITpib4XFvtFYukCv0Cn2EnJx8CO/DQh59SM5XjDlT3t59vad8e7fGEnJ1nDnw0qDDQTR7LGiKkPc4DMhVPKd"
    b"k/hW7AIT0Urr4tv2csOQL7b9ViO8yPGCbeKIx9zBRT1Z1cCZl06toclnoIjJ+1INDBwl8ItlOBOsXqdLHTk/kOMf7g0xPAKNjFRT"
    b"DtiRerLXGVNGeNGqIU+K16OBG7EGyY1x6TAxorwffv/tXFxquTOLv7087fTJV0JL5AO7MBBXT+45QRE9jWjTXanHdH3sj2g6Fet4"
    b"B+sMaYfb8oRx37cPH7rvQXv3a08+gN3+wVfSbQBR25CgTQfr2gtTxtaJZJ0AAbbfzwVqUiTLbCHRg/jx237Nv+G9XPHewysWG7nx"
    b"dbz1Yd5leuIodqpxz8V0KYoCvjkPKwEOQy8/0VF2yXCEZAGWiNMR2a5NdgdToGj/rzI9eM7e5XnW1DvugT9rpgmQVUemkStW4uDK"
    b"FyUIIwpo2rh5lA/7NVC45korucj4X+V57Hb9zI5H6X6fqQCUZ2aNi7xFTRPo1D0rO0F+yuu2d43Wq5wYwt3awXfg9/3/xXewPCru"
    b"/cybnelP//9891Yf+62UncSMqXMisyxDISwBLYiB4W147qNVgXuZil1Wod90Ju99345fd0MuedTbPkT17Y3q/cxeeuPRw/ldjK7V"
    b"hDDsVIABCoZHJQmB9K7M8pgsAS1QW4U29C5Rle+f2T1nuGGWb/b8xsn0ctef2ABKCu49B4ZHrEzXmEOHHQ5AyWG0quyQbS10ncDE"
    b"3G4jh6ckXVN4ZH5fR0tdkj/9sIt449N+XnYtQY/5/bOxO8EKcmg5Pb0M4ZrpQFrawL1Rl9JlE+ebQ9KgF9XeVN/3g79jb593/fmW"
    b"RI8P/7MlfHfv6rtN1pMF5BBWsl6VLukJR1NVs9WVv9KFx53RdfF9//M7xtP6JFZvzof77DYnbn04Sw87BKiW9CHI6QMVmXtNkTYu"
    b"lg4WJAXjfOn2faV8/3x+f5d/ns0ToyDxD37PrqGO8DHsllhwpQpSQW02i0ObtrbgzF5BVNwZBjsIw8h/P1b/wW84PG322R5YPXDQ"
    b"DD46tF6HgFRFZXlqML9bqaQ1WCvsFNXXUtlPPTppyVK2fV8nn/ELvsfKZ220Xt3PSgn57WXqLltd9tX96SjIAj3TJXSNGmjrb4Wo"
    b"cexzWm516vs55jv3xWc+t3oADak1IB/J1XpnlyqpR0aJkxjUgBJCBJxHanrs+bjaFIeAOcPfPpfn+yO8/Lsi7aMXn/uyN5R4BHGa"
    b"HgINkiJqJ3sJrG8VyDIOJnL2gd7c9G5NN8eBmqwuLbbf18eN++Ftt+Bt//uN765/57Yyn3sxNyvwLtfuqDTe1O+h+ixSktXPKx47"
    b"rDdhSGGRYgoX6GR0en71keT8X8iy6C/1aejGP7bEqbc60tSed9p9yEWROwcNLCyDh91GQFO3iMBGPqNp6CMwiWmG5psnbKQv6vAf"
    b"yjXf8vElpzCf50ahz+Exqoxmuw2G+LzjrZpggyK0gXPT7Yo91/DWYJoEntRxCuP/nUyY+TJHiTz8H2/Nszi6JMVisw1THlzB/do2"
    b"qbZjLcBRbRrjCcngxsBUfyDL+26Cp999TkNviEf/Q8u0bEAU3qWs1CCdq4xupHFbIEgLmfOUcrPrZ2u/L2X/+3ERUVP/xe8/a1cG"
    b"eoxWMqG/kqrkAtdHUyKYNovGrBUjyRiTQRov1z15zlqbUy+99oPv33n3kaU2qKO3XpT1SS5Fbcq7PhT1umJWeAePuJfG05xWh5Ah"
    b"VhUe7AEATMWphlYUZtuGEv1AntvuqvI2axnB4w2P+kf+azzBlpz66A0dzSjVAJSQXYaR6o0Or1HmNJ1CVcigrPB3NkNRncqCQ6B+"
    b"O0Yvv57iIj+97ZflyJUL3/t3D17wD/Wktntwno5dqG1o/LzPbjxA/JKWu+G4ojTqEpRKEKu2QgqX/XwAr9/3yc89GpdFp+cXLNTu"
    b"3sen8vLoV9C+nJXTUTqxV/liIjfymNlCsdxC23PTlPPRx2fi+3n46uBS+Vs/6Ibh4/LunYsVVp+577OPzKqPd42kNbO9x7maMSrh"
    b"Ut/rZzQDz3UDArsdnjkTEnaGaR83MYJ9+7ye+5zeY9Oz74GfH3vfimifbU8zzWgrd11knS8J0ckg11BXryBQRyBu4wzmSQAO37fh"
    b"x06nZ+791Mezt6/swruR7IEUKiOZMZVECIzposUMLmFbCB0QkeVsBJ1saXBNbJ3kf9VHhNhN/Nzp9Nzr+cDqvGDx1ekhzxkyNyey"
    b"04gYZ3nKX/ORMMiXBGShQ3kgfPNM0IOjBIV8GH8gwys2Bh3VX3sS0+hyhtXHG/8zcB+JB29Te1YZUNA6cbNaoYZbcz10kSDdUzVU"
    b"8+QAXZOSCNiA2q7+fn/m2+7o5/n8gSE6baHlbG9z7tPB9JZ7/r5H/pNdPkB7T8qpYFh5o0+ELoRH2xzeb3mipgTswMEncjXrvrtJ"
    b"GF8GqV1S/BfyPXejfoYnipDH+12q7Ldbfp9dtcy7rB2XN8UBX1935ObAoNE2nXkhoiXYAcH/RG/qcrY3fjhoCqePmI2yvN45Nlk/"
    b"TenVvr/k7rlrSHCoELvoT0EuW62+EcBOWVXbMAfOWPHfyfUpTo0n9PscCs9utuvJPphrr7W0ElunHODwehLmqDBPVc1J7DnHBDwN"
    b"sP/C9u99wF/8I88Y2z7qGqqHCJvZbXFHbY5ETlls54IUz5oRhTYWIq/88+AIU8SHxF/9k6vedoM/Mbx/4MEU8+1N+LTIXN44Jd58"
    b"ePaR58NU71xezDAhdp0NGngtLs3BrCR9e0ZbXpnQfp/5PhxUYn0Emb6/Ov/FGdroGw8J/VGm7fx4oyZyc3BlwCphYVJbeXEKZnVG"
    b"jETbIQekNzoSF4NFCAm2uP9Cprz9TSbrWZxy4/nO60pg3Sk9Uk5G0/6uW8qL4xquPInoQKtD413oZDlR171MG/+JnvIuLsg7vm7+"
    b"hN8G9O6z1bKinA7+Eluacw6oR4nWciye6LNJIDOk6bl5CZ2yGzQclv8L+3rj3r1hJBddxe7T9p/5JR2o+rvD0PTtWjTca0km56s8"
    b"pFxQdc28AyPaN/yIo69OLV5YquwE87+Q7fd92yz9Auqa7m9r2yqcKYgb1QLJmaqdTGZv5PjUMMnRDVNn3DiAOQwUOxzL/8I/3DC2"
    b"q/DWp+eVj1gzYRCod7l2FXZNs5GdHVOwPHFgNXji/M0x9zeDpDHtvoABDBBPxNX+L+R6cFg/MLbP88u85L21uTVPFhPWKLGRd9yZ"
    b"RUJHSfa+gTAIJpu4U0vrwceBWN5do//i/D7bJ/ey/2AbbN7tSlS2RSPU8eXAn67VDqx2DjmBflhts3Ct+2nlQ3Y7hCuBqb8v19uu"
    b"8PxTDhB0c8+3wobmd8VUOPtY1Nce1cUJlu2LKD8pJn9s7bitSWJfio327dhnlB5iHN/2cBS/7cJ44opk+DGba0gnzNtVXm2DNOgg"
    b"5fqwN/Npc3toavVMXATlTwdF0PeF/127KcOL399x2k99PIsT+bkGgRGYaBVX+66fXGlPgk0D7eCLNfJ10Qt+RqCC7ddkhGKXb+vj"
    b"nbfXXPziB3yF8ELRuWLvu5Maq5p08zDjG1vYthLslyrjkaGwx8CNY+CyYknGBSG4+bvx44Zxc41iifntA6P57LusxXv/nUelk0F1"
    b"e0wHnZKJ6CR10f2mDtCwBOsdM82JKHPbul8H++/aZ/QWJ97y2Y/7ap59Kdq74+Q3yga1cRbqJ2ArcxW5zbitMqDjWgoGKgimpWgc"
    b"m2G8Okz1bVl4sY+5NxzgJ/d10wKDdcfBtfy1hI/byxHcr7gVORyjdUnMgy54JVzPoBhAREv3BPp9GT7sBHh2fojz+X1tD3MqaQgS"
    b"93q4c3FYAPaYIWKQ48sB4JaK7MGWAVAdDO9G4Ns2sdwbmISi4tVnPOGPSf/c38INSlz1+Xwm0N7NCClcEtWu7c+2PMeJMVc9qUFB"
    b"cmUm+H+QAfqAQXviXRglpt5tBJ6VYiXbaeHRZ592ezq5wmIQRta5ZJPQ3kOWjsNtpDHS32vEN+62G5/UcjcPbnyLK8f4tO1/7y+/"
    b"ydK+4OG65x5iuUGtfLKmOJFKtPaqNafJs8BABUdzZ3plaoJwGUzKEL8gS/4+h2C89RFi7pN90Pz4yA3YuDmfr3vuoBA9W0X2NTWt"
    b"re22pKv3a2/TKcVJ4WYNMTd/08Ot//eGX54W37nUw0Z545Ze/CkSvORJT57xjT49dolUUCol01mRR73dxyUaYtvqjI5F7RYWSlat"
    b"xWVWTIQpDv3lfsye82t+OLrJ8rZH5QUH9nQPsfPgWWPAUT3QgZb4/vXkV90BI3Oao/fHwVQ5b59B9MaecQ/ZRT/59r/tE4qbh89W"
    b"WLxAhaBpUrXcrspNLcO5x8tdd4JYRWQCqMvwLcTJ9t92pEcwWzzxEYv9vWHI/Zs9vHKNPHFXzPB4h6d5a5VzAwzYV9+KktY1N4Je"
    b"ua1TAjJCe66gYviEdGSh2d+xhSa8cZzfdiYUeRN/qhPvhfe8uXcfGxzsLzqANee0iHh4PYTH055zSgct0irHG7yipbr21fqvvCO/"
    b"6QRavp2+8dCEsLjU0yL8Gf8IFDya1t2J4E4kL43HdNzbbc3KS44kSzXmSEksYvPRUopd0orkXzkUfpODvL1PXt5z0o8z3TQUPvgc"
    b"UDhvjj3Xx9W1BwsAPUwswsxdJZTK6NH8FhqjUTQuEkx951z628yUf59D+3Amzziy/O17jJ9hTVAccFIOFQO4xLWlD7sqvrgQPW84"
    b"FvMsbz774ob2Se57uvjVm/4z13qeh8Nt7rEMsrfMhM0m45UJNR0hXvdQOpoHTztylBnuUnSOtLXvlvh3ZEASWP3IO/d8SuKV8I7j"
    b"n6JhhOk8iLEslI/jvooREtBbE1ADLYSWsiqia5+MRMn/G97h8WZxXeqT4XZHQoc8L7HthimabhgD38HOn+w7kbf6ux/ZSbjfra8D"
    b"iNm84WMupNbYOo/pzJ/AKmIAfAfyF8jrl0D8V//1vsv5ibl45+d5s5Uyf+EmfPLkbM1HL3wIQ9Fr5hOkEADPnHGE8mdfF0QDyoGS"
    b"IBVZ9NMCYzXNKb+ql1ufvnjkwJ/cU45M7pytDqsaorYqAN4aeIE4dO62vIKTn4VtaiuAswTPg66lWEv9LQe/71D+55+/fhaxKXCP"
    b"4xePx/cgvPbRTXveOwi3CaLzVCjJdUtyOq7ixLVGKm6Gh/yrP/+tfi6CxR4+iZ9X/J7jbk2vX1w2sGJjlQ4HmCaXvD8boWjd81oN"
    b"i+uNM9V6DxGF/1Ub+Iyn9MX+3Id7VA5CRE9bToGBXDsagY+aK7kBwlXGMOBSIQNVUiCKkFY4/5Nv3/qewcfZhidoQL76d/3L/YVK"
    b"zUzQPTv2C5/D2CyvhSZziFgR4gt/1GklPV6wTSt+Vf/zwYGyNxz39JHXRqLub2NU5lFr9Ij1Op1r/CXa76WlBpWy68nNJGXFSZui"
    b"D/bW2qjxr9oecssj2/lW49wwC4FL5SH3xuf2L9yHG/reB4YDt8jqPJHQrGHbdhvFqhlyQFD6XIKj2/VWXK+uuzWfr9qv6uLlXfVX"
    b"7RMUDzzsHzyp9Bke3u+oRNjCOGDzXK0TRT2MvAhjQdub09G+OAAWHDm2X0V4nvvh3+zDd245tvgWp8JC/5jfq+KD14enYrRUVmzQ"
    b"YG55xo90C+dLml+y5zN4VOcgg9YA5KIHroj/9vPnN87aX7jxN8z4W38kdMTm8G9noXiPX5NUpYjpescAqJ0hkymurPMF3pecPq1P"
    b"A1MLRdCgtBOJJ/W7stx8w+qzPbovXIve+v7EI5qOGQlycCynfJvS1hU4Xsxtd+LQ8148t1cl75gi2DNALn/xLKCQa5/yfLKzAtfu"
    b"XBb0hnQg3ks7G9+pxAwGPV/1M8avSCZduxurNHxuIENH9/469wHb72+147/I8HyD02v9Xu/M0YRX3vYAl1kWT/EFna10u4FBKklC"
    b"sb46zgFiqrYLVqTzfRniX/wvvzD9L3H7ZS7PWd/fRWgH26zOwhHjUCvEkPzcle1uKV/Vk+qX1VAOlMhtAeJkYenXzuKGlX+bwT4v"
    b"dtN9ck+eOb/GIfd+sIqcncvJdS5QKTcCT+Yhsy4urbn8NwM9S/O3+WYiIa5x/K/Z5i+ejeW7Ruk5NwxpWvoX4+P5vO5dB+59RYbd"
    b"8KyJNeyci2nGyckWOm/4SjuZSLffIxtdkfbJcZV4esF96XzOget/YhvPvhkIPObzcnUEAvhqbYJhiUTVUoKKfu+KXm0dFEEcGvyU"
    b"hs5lqcSN73z7xkEKfbSJl52aKXr3ldtJM8hkkx/KmpxWBOhJROBfRPhQCG05gSG5GlT+3NPhX3nO323CKONffvszv/nslilyeveb"
    b"XKeCCLInU8k5sH1CeVUJcNEqV5GhynQJvcDQLPsYyrvsl+zhS/YoXq17XybYldiSUR646Gqkpie4gF4saiHQI4QdmN4sx3KHm8W4"
    b"8cavff8i3vZnvnPB3uuNT/a72s+MTs8a/t0m1DIcmN4Q530CSCMIaKkAYfmF9Xat26ldCKUmYrhtr1tf81m/cPnsjatgXGr8917B"
    b"kl/IMLvIc5sfHLG3HrgTdyFymy1WP3AMP9/BGPzwoLfIEF3hqxMHklunMhhFVQDGwazEGKJGyc7ni9CKfBEoKfE12/lVf/zybU3/"
    b"XjOeQu7cv71D3/IiPn/jAot54zED/nw+pDzwzt/PBFPq76Oa0/d6OJqZM7WdUkib4OBcCSZb21ZuwTUCnO3gP5UNybuYY9E/9Pno"
    b"1b6uOGMec5n11vLRLJgZC+wooif0IKviwkySi37ZzyZxjlNuJ0rgKvsfZM19Ll995IL5WPPtn/oc7eH+f2AkBw1YqtYEVtcbkm9i"
    b"taPPzpaonUvuXzditdL54Oii7H8v4z+/Fzf0nXeSyoERGETFH65E0azjjTyg5gCU+oUcxzQ1QON6rUydXVJ+7if35rEvO/+Dw/+3"
    b"XuMLXura398mWOVA64tPxBqsnGTAp4NDzvsTMZuba4ID4MSuUdxcJ6td/BPdPd6HHawPi3z55/Bx/nOrP+rHQlnySdoQN6rCNGxl"
    b"8Pm8GQ+rzl5R5V4zoSjT+KIBLmiD/cTf3d8TbxwJg1zc9mBiT3Qfb+/vfhcpdowoNUTSCMiqtsYTyKlkpB5UmMG3QQksxZ0GYUu5"
    b"LX5PjsDBml/7ct/wsvPD5zlGGyx39WZT9/NyXhr12n3NuTZz9PKXyqOJXLd4chZFzm7OZp5XmiEXdOACOdGOUHc4CN87r7x7r6cW"
    b"22HP0SM2LPXm/rcc/xa/LmFxwwr+4vn73f6feczpARSiV8alLOEqaaVjIJ7Hq8iG2207AXoqApkJx3HXU0ZmrQPU+Zb9l2ExvvUu"
    b"37DGvPJlv+w8Y8ZKvu/KZcL16VKsILq5bqyzy7k+2OiEZnrivCMpKpRL/azAOwdy8/8n3S71Nbby3PSG20l9GOuXn7v0kAdWwHzh"
    b"pYHuWAEygVqDUCq28bmrLQTXYnF318hDysiis945gAZIi5Wg8eV/YqvLnynjjzxZv83Y/cohnn0p5bK6A6AOuo4etkh8PgDnnUuI"
    b"xroU0m7OcaZHy6klPFXz9nv8FFj/jS180W8/g1/CD3dMW5rJ++xSUsbuumehMM9bXWYQOEeKkyplAWyeGiCncD+puf9NVt99e7tb"
    b"dGn/3u9B4jJ68O6wT1+l1vt7jmqJ8o402kzrdMjuKPTkAHi8FC82Lc8xcGRKYrsFw/NaoOz/8fzf/OUbVmP5502XzSccedKUCPej"
    b"HraHyV9Sn63IX2l1S7Q1N6LnAsR6cFzJrIM0raSFaQN+7T6976n5mDs3L63g9F7LwbvL9twABqDkGcfNSk8WbZPGqFVdqSYFLF0L"
    b"HX9ni0T+tdz9bYfCh7rt+UTRtffaiYnNIVH22/h4XUJbEObiOSSZpnAKR1KgDSZuYPjcWHFqSl+z8X+qWfJn36/k77GLArCWxHmQ"
    b"b9FTl6mMaShnQkVLpDHSthJ3I14T1oA0BEL+9ecOOf96yxM/5hCMeXpgriFxdqp0ZVMjlMCc57WYKjYVD4ZJYWNI5FXbNDgpgzlX"
    b"fz/nsQi4JbawZO27+f3nhpb6ufmk1/fcEaD0p7s/1Fx5T1PZ1YVg6iyB2NHwd1c0SxgoO0LB9pyAeGsPZz+Eyi///K9v2W9+Zf+x"
    b"t+NRdxzlRoyjdV2K+T4vkBlAXVbswYaheCI0wxHO0WIPWdQeGI+Xv9dJ72/my32Ebey9p7J6w33vP3Jfqd49/tJzDIZ9rZ3NnRcQ"
    b"rLG41SKV9mtylLnmmlqeAclA3l+l3nd+JAOs5Lf8EzuHn3BmPns8jLEZovuaE1rMDaRfXU67eY1d573nAeJ1dJX8IHPSdLrspwnf"
    b"MRX8MztBvOnXe/Mne5J2w/XuL9kqL2R3bDmsbhvTVi9tZpm8lSMgpNDFWsdFod+trJI4Qz+yj/gk3vbXZeHz3eyJc9jljz7ovLOg"
    b"8ULKDD1fqatP6ed8feg2Xs9t45OQHnYBepiWqs0E/+6377M1nisu8c1/3Zv13GXCXR79YDVL8wPKmIzQaT5gsMg2Mo6Q21unZKf1"
    b"fcx0G9bnWnHUoK9/+/X3P2CQmI10x6gqxwRM4C2pe/Xm2B95DiYCRrwSwRjpp0MUkOXI9FWfLf/5qx24IrzkIPlvv//uLx+x6dnK"
    b"wB973JhrSiJOCA4BRp9QSLJoYVyZJyRuRScFcvRQqN1OaIGTX31dhhsvhpEf+M96jET1MAGsyHt/uMQ8vCSnjQK0lDQNQqms/Iix"
    b"EtzYE6JcmCw2il/XPfyWe6Ex+zqL/ecO85dY5V8fe5kGqqJrZV/bkqz6DRlvD6ttR/QjTQWxkO3AOtt4W8gdwb/nOPd5qvNSyyw5"
    b"rp+/YCyeb6Qy2t/tUPHWBnTsaaKu6aJgdMmK9rjno/Vs7PlqvUO3M7nF0UHx2i/rInjbb/nOO/QJnzOo3fudNFw3crIFV+sZmgZJ"
    b"2jlHbPkR1nsq7MYpoXzc1PxtQJ64A/zln/0x1/bn7krFt54QhoNEsqOYnUCNrXVLFRGyyvJcDI9JXNEV0x7ylIbLfP66zt9qi49v"
    b"T1TeJo/HYX/dsV6H4YN78jvRV6BqXcRlbWzkORAwvT8vJbYpLlnSl20eUZuXHenPGYzNcXc/40nHS/pwBDaX4mQ1wbBOYTDGLyBF"
    b"dgiOs2sC2+fTymwOl/LLZ/zbDKH92NfywNR85L9n2Mfs6ZYL6kIg8oFtBEsQmyWTL4OObcidJ+JbhV2EaPj5LEB59D09GMcXDtg3"
    b"PvV/wzt5hnB3RqfMD5Qta5jpWIzI6uSClbltyznxA5uYVkJZEAdRNnss/7od/jHTeHtHHT76Jbl6xAfUVflE6VnLpArKuaCgGuSH"
    b"MXeuh1QNLmxJNLs6rMkQ5IyfntPpc+7OJ6YaN+67ijfxdQNdAGDc7QMSXR8ppYUttTbmrd1lZFPpKw6G0A2gxYbzc51EvAq9xOmn"
    b"/WrsgxMX3Veb8Vic9oN+rIGzM7E5j5fm4VT6R9KAYWEV8TIALdpKf64Xl5p/4VzUq7/kuI/e9rMH5D3sdwkU/L5sjWPFHisVE2R5"
    b"XJKfRr7ODTRUnmvKYKrL0MXPjR/bL8wON/z3r31p9imA/oXXcss9b5kTu6GioKjExFO1hzcAhwJatrpsAFUgKDlXl4qapHi5ZH+q"
    b"q198xvuPO2O464NjJOs2zNrBUcCFwg1I7hNW7voG02e7QoVs8IpM9QwbQkuj+Knt3Pe0/jN2T+juC2RowTkIzIzv6dWa8blu0Uhe"
    b"R+2u1E32xAVdgbl2HHCI7O5+bMt+Gd7m7j/xM7K7fceKbQ6Y0mvHM5i5Tkkll0PbdqiDx0G8/NZWCo4RhEQR5ee8yf1Yjtcdci98"
    b"duADl2Lu5MN8rMEpCODRDLfX7WETZkMqVGLPCjW5ugzGmj31MvpjP1MsMiEfz+aFqIHz7jst5pVCEy0yV0ckQycoRKYKAk4FBwU6"
    b"yUAUMcVb4dwd9HH+8dk8OYJ/4wK3lBfik7sPpFXtkOWhvyaOvkaiWaUiYBauOOA4OUcCzDKAm2YhMcLA/K/k+chT+vSDdOne+ylu"
    b"sxm2ql1mLNFbOz5fF/wEWucc7dFUwS5T18C4ez2fjQ3203N7mzEJbtxUX4njotesKwhDALsLtLyrqxnnLyXMQqeJnvaQlgqJyKfN"
    b"XB6zn/rBJZeEw8WGPtrSE0+Bew9eZf9Q22nDGytbYbm6CGTPudb0RZ6yOk1CIfB6D/c6T5H6H8fxMf216/5FNy/7srd3DJzgcTQf"
    b"zITGFO3o4a18vrQYtqlDmgjCot1u19DmmJRu3bk/1U3IsVBYLPHqE7zNk+9is88enISwqdIQKlX1LjgoeE3O/FoKFTxzpxZfn0UD"
    b"nFb6LkkpOfmpTNGNO7342I/QXnZGsPd+P8ftNXy0WPPAWqTInvi96oVyvD4FBlHkZ/3qiFy83TT+HP+v8tz+XHhRf3u3fu6xoHjv"
    b"wRsTZ4clZzeszQlO0MORUaXazzw3G13LEE8oAlwuSH2A0bT6qUy/9osY/4I/f/btL4bC3HffbMVY1AI239a6uDFSuDjG0m7xneJQ"
    b"MVIZn88M7G4B5lJ9PabCi4ylX9x3Rzxw36dn3Cgf+5DOQL4eEMBYcuMEKEWQ63djjoMzj7soHksgtItYv0doTfgr7vvqmQKkflIb"
    b"Evy9lUxvkJkVsHhSAalVdMA18JhbUYsyZxALqEY9OSCeHi4H3f5rrExT5WTBNx6JW78/fNSGTx8yBXcfwuDwLlZyy2FVxVtKq3B3"
    b"VkHqqrVcriOzfzVqKVIv9FX1u7/6/7tvve1m/gQrKlbre0yGLsO4qaftqAxF0KIUVbVUxgcIg8BsvD8LlGC5k1HuzO6vPYlftoZQ"
    b"Dx6/z2YFj050j79gnq6J0uVncL+hgM0aoyOW0GiN6oBECjVmw46XIMMGa/yrXf2aeXJh9sYjuPjMNA956rbXr/UcbLEze44/2UPW"
    b"KfcZC3pfUhYqhE7EcmPEDF6PylIMJ/50VfhV4gTVENGZeCSzv86a/7MsvzhWHjbwnHkfk8eaJV6NPM4LqhFO1gF+Nkksnml6aOVV"
    b"LRAyP5H8ZWh5F6Tw7+pksUGfy/tP3m1A7h47OAHek5c08fkWDXW5EVU2OBYuZaC+xw1rLr+oYKtvqlV/+psPur+33zmPf/nDT+YJ"
    b"tkvEeLfFXmjKeYlyOQ2UTEgPmFQd42kG5XaXBDqhiFNWGHHFOdNfsaq/eMd/n78afnHAQTee1MJ3n28bz5lnalHLuw9UY6HOtukS"
    b"QfNRvg5Db4K6eq77HYTrbLriudG6akPjWn7+ZV08erTGLU7d+Hae9smSp0XmG37jIdczS6Ttx5wWv5QMac16J6yQUN8qyHmQuQjc"
    b"+lKFtGs8CKLVfiCNxTbKL8v1vrfmwxzp89F5jO7YPLlhw1EbTUQ3LgDklLaykgUSWY9EP+A8xjDmIHfxKRxXx+9///c9GtIzvyGY"
    b"+/cZQ4JPuCo3li7zjiVy0txB+hViD+66JC9ddT1uSxk0EGj75e8vNe+dt/ZPXCQG330XIwHlWthl26ysG87gjnoIi06zsbebbl+0"
    b"tXLmkHaFeyrGf9lH3PoQBvRZ3vLyjpLSd6ystgISPGWHKpfbHkn3h70F7U80Z1tDV4FKFqwS3DkK6+6sfP1nv+3QzZtfMzdst9hn"
    b"/jKn+az1Oe58v6davurqTXyg6zQYMuA6G/1hOXcpP7n6EjolEDiFiU2x3pH86j19712/3dMHF+zzPJ7EM+pjd9JGM/F+Bmn0uNGP"
    b"aeS2QmWXWnHYXU7EcQlbpG6RwnwNJNOHv3wetz7+tNREq8/8xHNukmK8x9xRakpIT6d7kzocFLc8nTfAIjaQneB0BRPM6rQyLq3g"
    b"1lX2jTP5NTvKU0+cxSe9/MtFeeKE0AsQXBowl0CKIkoQMqS8kslwWuXgCjacASODDYNt4eLruviFybzNgikf312lHX6fsYjM0lTo"
    b"g0Xi2GlVsRSVriC9leCmz4Np03DUXPtRkXOVlX/dHn7Nbd54+483DE0wfYzfa6i5Y5Yp5mqyJ3bJX8Ytt6dnD2SPCnnsA4bbr1RQ"
    b"vwa4lJwxdm198+d/v5dn9xcu9bln+gU0GV8euG0XvVYxuVLkGDKBTLbsa9JrUAOg8eViaMIkSEhCXTQ9l+HvypF3n3BhuLvNe/+A"
    b"9fjrcU/2EjXLwhRNKbZhJ7p1tyd74nb7XKyS3jZZWwP8r9rho06AoRtO6aVOuL7Mqd7nzijPk4RQ3bmMv5bsCHUTj8DkiqgBqcus"
    b"PtUbLIyaIqx26ZfP4JE7vfFuLnXULz7mN14465P9LkR+71nUekbthe1J6iAVlQOkRzZnNRsoGtad5nSNmJN7ava1honQV23yZTbx"
    b"g598GsNWyB/7XfaRt+l0wtOyfRgc2dieAE4ukRVAXBMR3GkY2eyQLMP+jmm8y9AtesuffRv9k/fu7t7z2+QDpqKoSDacsjfO7D45"
    b"znZpUxyHn7Q1viTgJGAchpNvevnXv//O5ft7Ddl83DEjRo/37hUkoD0+YHYMWU6QrZpAohititW8LCtNvGBM4zoIP/H4l+NF5/OL"
    b"DA/sFPnJrhcKeeRMshlunTaapFUrIhf05AbWILWtxltdO5wgbA5i+9g7WWCTX70bYWFAv/ZUtL98xPSxP3S+PrjT7TUIMFVHqiHP"
    b"7jMmXOO7akV7IGmkCJ8DPtfsvQM0I9H+y7nDG5fxEqtu1I8v+3/gfPXJG/wJfKwjqMAw8fZSUrXbET1tEc5gqXUsXikpiKLcm2gL"
    b"sCS+xQ7dl3Vx41tyjE9nJV9yWCm453BazEotxJ/tMCsrppqFAPd3KYyPV+dqg6rLcMa5ZLfCbsN/VYY3PB17e08Rp8B5yaOe3PFS"
    b"fuchkUPSqA6DttQ97G1Y+EKscWJqAlTZRTN8AbCgJmOF2Hqs8I3vv+5DO7/PVqw+qbf09F5jKEdYZSjYOu+009o8QDZUsf2Kytp2"
    b"1SJWgZwLEujAPS969Q/kqIOnf3jO41HIgwddJrPUmQfSWvXqBV4VAWRJdORR7ojpxsxuDvbsbRlOnI0v+6eXXUjvMeO2/4dju0/O"
    b"Q90nd14YysOSKnftMIhX2EFmM0VAhOMJl+Z4h1zsw87XrOxk8FzzAz08+K5f5XjOBTLd5j6foRSXlqJ6RtnzCL6yYSas7KyaiXPA"
    b"7EXAmxo+KOAAWZeX4cty/Jqt/7VjN/tY+y/V5L2waSL3kALCMYn38l4qsUHbxJrGyAfkcBR0AyMu8CBYO2O9+2rugKjjkjutlu9D"
    b"Sy77WV25xR49dYqyBowFqxSBlXnlB4O6L8ltMcNB35vl4KjQ+ip1zZh+ufb/xfc+3vrF2PJ7q4/8iJtqd9c9b+bbo325OlGT9+D+"
    b"qkdbPdgOI54eUQ+NA74HpG2adwnXf/375HSrqZ7vvbd8Ns09uP0/1q6jzU0tif4gFkRJsCSLDEKAYEcQApFFFL9+ULsV7O733N1v"
    b"VuPxfGNKdevWrXhO/Dp365V2G3yCWXo5Q3csQjCfpInweUeOB6CXRNxXr0XEnObsaLnhZRuukLw68Jvi772Z+9m87TXf7seHHvDh"
    b"da8DedvdefI6fi6faTXxyHbBudf6fYRMEFWmijVs0lT0c20dakccMlwcIEfk/yzf2x7AlDz7sk/bVlPsjpsY1NfNnJxxWkGA2kCA"
    b"foWDKGAzHeRJpHIkw+yoUzKB6sj/Rb4/cRKeuwmbyHrM/yOjBMaJchX0SxTz+2RblzNQagM+aw6R71BCXHznWbyoxf9BprdZauMj"
    b"Xq90GR/zMrBWxjBSSonNQug2KDBc3AiUZR7zsjAhSmZV/3BwoCjmvuqP33bVbzHrJ339t7mhJZ5uP+upu9CDx6ljzwOQDrAGDCbo"
    b"55vaq7ZUc62SCs+Opl5qSJJdq7A/bX6gp1ve7zsr+MG18lss9bQlz3rEUnyrDcdKM2BWa1sbg2SQ1CEU5pWTtYOdcTQKC0aujuYD"
    b"/y95YAJRPplZ2V7Z+75AfRIWD3FdNyrqq2Zw7VA16DgthfzdfgTl9bFw9yq8Tybv+/b95L59wzL+ZMaQr6JHbWbEMBd0g3BI8ZWS"
    b"pfrsazmYZINRU22rd1quMpAZ8nQTfduGXrgla4+3F7+UQ8dP5qF30X0emhaRCcaUM2WQxoHJIkcT+dgOVwScTS0Gi80ZKfSSb1V3"
    b"/P5ZfVLbf7Y4rAe2LSmF9BVh0cjcd4sSjkWNdKtZwtW23Q3snvLIi42YHa0aO/4/yPCGmeMlNzy2x8z801Vbj/n5reNrlzmSGiCe"
    b"5AHtUoTQE105gOzBJjariihP5O7oOuDw193m0Jlu+L6PGvtrffm277LYzOB9giE0hY9d7/28SN9eigT3rmlZrrvB9D1318rBKnZd"
    b"mNBSqqv3pIiXf3vXUK71396re9/jVrdabAUJP8agtPPYX1A3isui+spO1xGxvK7SBHsyxcfwVHqUvsIsjz2VdSXCxl9j0Husc8OM"
    b"79/mYW/z2beZg4P9W07yjEFp+rF/To3BkBQkBG6HeL1bs/5AC8IRmHzX81RtE+S84WLkKBqG8N1z8W96Q8XbbuSiE7X6pJ4IHh4w"
    b"W2AiHk4ULyF6thbskmaSlX2KSqvKWIfw58vQ0LrQdo3XfleOJQZFP+w/vdRWGRHn7rhwadO4Tj4jZsZecxuIqTnenv3URC+otoZ2"
    b"ndHUB9vJjin/Tbu4/f3iR9x3vuiPZ0KuT49+VOz3TAIbw2lSBIkFtzaAwqTbm5MChbFo+b2Py3qr0cbhy7p4q3cT/S8b5bIbfvHi"
    b"2+ZP8oKrNN53oYO+s1LdlkCCFeZxz3VlfWIpdIWUuZUVcL+7kMeg2uMK8w05+qD4c1b56b+O3ANrjDyiyOXEdgJ32MipsO+lIRR2"
    b"YsrwtsYKFsIeI8yy0SvtIl89C7j2UPEVE/FZPyJ39N1xLrftEumMJUoqsbb9qliizLbYxldNILZtmrnYxljrPJKVxFfvZuc70YNX"
    b"7YUz5mN9Wfb9Rylpy/aORnPaBt3BUNd322E95YSfM644B7OaB3kZCelG/zvO2Kdy3OLX4JP5nl37iBtXGaflZ9vyLz113JMqARjN"
    b"UePPaYy1iWefLwahwvTI4Ltvn8Gdg49ovD/vxLPOe33cUtFElbUOihTUmNMwZWZuHgJ4hw3M/rSDxqQ5EfCu2IFCKH7VFgMnL5/c"
    b"e7/2JUPk9LG+KnDRA3QL8AhmyU2ILSArIh0g53qzqUKQh0tiy1SIqXvhCV6haTj97Ex+r/E+7UK0rXuNt1uxNVf2suK4lwjNy6Nc"
    b"KyzsxrI5EiRW4EscjRzL40Ycxa/K8NYjXt71xOO5MXrn6P1zrnJfPnDzKR+RVQ1lG511eZwHoVEFzL1HblzKdzVnK05reWbIPD5+"
    b"1S5Q6vZ+Xd8xK297mJ/vvUlhdMfh8ylfIoxNqepO019P3J6/7PklKiomgIhlgfUhFKy59CAB+Xf1cPUOu+S2C/rEjHl6CpZ5zHXA"
    b"e8j0Dg1feUkPRBSM26f1qKxpoQETH3MPpr7plp+lb/86d/unHv6cnXmJY9zH7CSp6BuHJa1UWtL7QpouZdpml8v+JDGrgk4jmw9x"
    b"ozzhmmx++RyWfO3XvlvrHvIlFjY+3gcSm+++Egb0HY+BPbZdJxi3vUQCzs54iSxHE+SHS+60ubPJ6qvofDmOuQbI1L7tncIfOLSf"
    b"iZpwfuwGG1q8ukDnTmaS4JKdt75t0B5+xjfdDitjKEAi0M7tcRutxa/LgEb1TQeLji7Rgbx/v35Z8C7u9zElXEHMfArOmhjbXAjE"
    b"SgUNo9N8lTbF5rg/94NNst4Ya/ZXv3/nNfvQ+5T5u0ekaDGhQbKvMALADTE2gCu31v3l8vAdTQTtKCdZHh3Qowh8+ex3b3wsS5yf"
    b"BHz7UeeM9BgQQAp7nSqXsefWUHjVN6O/PyF5lEz7ANeODarPqlx43Pqidl/9zegSt8chsrrVrKqXHZvmGT9357vOj/vKBnws7EXs"
    b"ckJPmFVeWM/pJPN80pVjoOBHrrUGSboCf92xgW6+d4n50+htbuwTe+eX+PDdDZr1Iu+GUDHdTcQEIyZo5qr1Fdvq6qmqZxQV06E5"
    b"rYHJ/CteFvSORXRd3sLirff+xo3o1S/7GcMLovl0/+0SRK9Yt59P2+vy+he+JsDM1lbbPkWS40UfQ08mQyKcnL9iV99luH3zk3mQ"
    b"l15v1zx67rOD7Qo07kirV9L1uqQpGj8gQcFZCMgk+HaQCHXAXOD0d7v7NSu6nH+xxAArF3nBuXzhY2juf9YKFoWalQ7mYdLXvMfi"
    b"kiJQA5Pw5nFPN97yupPRUAv8/Deu8V/3yyZueuhDhPsjHn3WOtj4gV9XjG642m65DeXsV7kzGucleV2hbLJoAo9PfoxBbLGyeuD0"
    b"15zRTm/4iTeeh+c7+5y90cF7X52aEFCJ6q1J16EzSg7fh42BeilfVR4rRoS0Ph2LqcCXFIb/xjfht15N+2fc9aLz4wN3iLEN7eQN"
    b"MhvNB1MuBQFurOZkH2VE0xDeijvmoKadz8Ic8FedO+It3jt7N36lD7uaz1ol/9A5dVhLgb0eJRtHVwmH1xXEXTMkQ0Z3nudRJ8Wr"
    b"A2ZFiVKl863fjy73K3/Uvl9inJrNHn27kk6zTCKSHchpJKCfBFL0jrNX0sGKoAJV6sjpjBpZcS5+8G3uX/aLxIS77/a7G5Uzj1Xo"
    b"JGw+cPkAe6EStosdbpKwoIidzHBgfBiP2/1f/Sz8a67Gzg6/40D/3qN5qYVumkcudihcV2sO+mrFpWtjyMfsxK2XV/5yMqXonACL"
    b"Uzgdu80edf565+1xkbF+65v+hr/8ixf23zguhhK/z9DGjn3adEjozamd7SdVbiZaPONOEmZcDsOrxtbC64k698Jf7SJffIHdvfE6"
    b"F4s/5D5y+zyx+kjGvM/SCyh5nveD3U8ERkdBg8vyWsWMkRDorRkq1w2WxrJfiPr+r/OAxxvnogPHfkGkLrpr7/NYATJ+nBulZ+s+"
    b"f2SBZr2mAww/4IKP1pwxhMl5J18yt/ZpI+OKqnHmTinl8K9v4GrRRx7YRBMg4uILp9/xeGCiCZGnn3jpox3ix6xBaBzlgp93ioGL"
    b"2KQc4W1E7MCVQp8uXWp0/FYg/YtFBnnyfX08+Cn/6CmTqnXvrW9Ryg7FzDxDOT6nY6/hxCxrNTbX/krb8kfTvEBLvjJlev79799w"
    b"YLCPNQPaO97Pwo0KY58gKHFo9D6cWVru1M15nfk+7vmrJSWS2zXDcmR6nr59Fnec+j92Bl74KPVHX+W0gUIGZmuJprrlH6tWTS6L"
    b"gp5KWZD15hqEkdxeBTE5hcS35fgwJ/t8L6jtvbcvscke4RyiU7Y8CLBxpAcKB47R2ecHbGSuCYmb+3ZlGZvLt8/hzUeoeYh+Ujeh"
    b"ifQeo0E6we8BOODORHySt6Ifdry87efLFYrE7gh1nBNwyT7ks+/fi3de8dmnP+ZllObe82ON7qdI5LjUdgSWznuZva7gJUgsV+2A"
    b"tyiRhONaOYnmafN9//TOXWV8ggmz6x77DSdhsOZEEtIT4Lo1ltSoWEjJcJnwaw2reaspsO4cz6nlfV8HhT1Fzmv/4emjyzC7K2Ra"
    b"d8OUgtjEg2Hb6QMC6FXcC6prwkPIn4ZT1Ue7MJcjBfm2DmYX/b2m/MI3vAvvM6oKaiqJnhXwVJ5ThNMLAebEvTezJ26bxAQpcP0R"
    b"FFSza0/ft0X1fKsducgbdtntTG6x9OojVjo5Avc3g14rOQdLO7us29EYyRY8H3WvD2JWaMt9URKInK32IAT443+SBxWHl5z16S1J"
    b"bn3PIaB47+kaUbaOhpHHSKpTLiQjonGIS1dZRny6mLUOUM0+Eb9vH8sbHj391DOH4ZzHTqxggf4Kkll4CYFG0ksquJkCgeBoYhBm"
    b"01qfDrMV7lo3ibiffD9/4rU/f/0sYI+aAXDhStNxPemSqgBbtGuqQu0e1XrBguQZNaumOdthJP4Vj+IT24x47tM+w5BC9++Lg6Ff"
    b"6ZEn+Kt0ou2rlXSD2fOMnjUZnMOIu0IoeoXQzc75wfcP1Nu+6fJmf7JPSq6GBx/4FFlbbC8GRLmujxu5m6k03eGieY2JbXsQl7ey"
    b"H9M0tHf0D+wRvnFIREU+L/cijt6x4j/jqSJW97iOwmqMSqQgTrjSaVerdB+RonVYycYl9TqgxyVP4+3N9agk3z+XW7+ju3H1Bp/U"
    b"9NqCvfNI8CxYSMQKUiiu8XRKHkZ1CwuXEWt3l7hb9935PPFLBN1oxbdl+MUt9wlWSnFU7m8HcEityLno5hnmYagNXNABw+UhXxn4"
    b"ypjxMRG2tpk7jPK3WerFDmcffszvzh+5KpmxfsRPKbgpnZGQugyRW1fLWyHad1AxeLwLrfS62Z23k1r1Nfc3DqY7l/ZjZnbJM244"
    b"UTc+4puP/GyO+GV4RizvPgIgaJJ2kF0LrABpK8MIzSAOy5eH2TbUQxgJl0gdBK6Z8L/hUOxWiy1mj/kY+wPP95+52DMZVahHMcAe"
    b"lrjY645AvJ8RIEsL8nChZOtEsYAg2gPrHCkM7Bl60/8Nx/+NS7v8he23y10k7261r3dOtycn5ZNP4frc/hh66kAdQHbU1aDYS8aK"
    b"Celrhl0G78hIaWIx7aVVgxIk/sb3cuc5/G3G/E9eygMS5Yuc1yeO7Quv6JJO3t+T6TiCFeojbJHE0HUF0naKEIKasFzMO+NRUn3I"
    b"OMtDbml/080nnOP5nxyeq8WGbOjWR7vhfX3gFVVh5y5XsD6eLyY5XbTDoS7OJ5U0JNCcL+2NLkdt21IgKlvJds6U/F/k+jNGfu7Y"
    b"MYfzvb8r9q6QgznDU7xydiKoIuytd2B7hI7ltWay4maa2AZFwcz6v5zhLW5Gdzd80PbjfjhD4vf5YClY/Igl0QVkKcptRAI/C2QV"
    b"u7uhC4MUJ3Kxmwi8PB928f9Hrrd7OX+CeXDZ3zE1ZefIpOhquaGXbaqzTb62TJALo4tWj0cVxExNrBRONr2k/ZlMxCLPez86/4XX"
    b"83yjnnV3f/vA0ELVgQaLNDiLO84o6ihdoa3Z1mG20VlxYNJWbvwET8f4b9hFdw7HRe4b5vf8677deBymfHlD3+Rb/PZyduJnPoF4"
    b"xpicBiyny6R8YzR1sToIzEgRcFVc8nwbJrrJV2RgQb2jhv8HHdW32oT/Ju8jDwOed28a7jkxPejtlj87nq1vgK5P1xypncnVXPEz"
    b"4ef+fpxO29r3i3QQf3T3XmuYNzzCsFg9a3ovnO3S5R53MQeuqKd0JNkqK5V2vMa2Rmo4evbpZprN88gRmbRb3hNKLP772T35QceP"
    b"79ySId7fOSSoojToD8Apg88OcDx6tNtlpmRBAcVsKVvlk7zeZ5dVSv13PaFqHj24mF/45sRRvtccveboqbqyY/fqPmrWvNaJfRpT"
    b"S0JZqPkJOSfBRkFHTxBG+z/L87xrzwPbGI+Zxwtx5SzCzhGeia8oo2xzjEhm5mBG/mRKOTavA4JRvEn62/zx5+eVZ7d5GP/wxMl+"
    b"5pH0EpTe4YzWrteUbEjpZBOZIIRFSrJhaDqbiDSJqXlDqavY8QNBKn5yv3zn9uclVrrhdv8zjke9u+NJ6hyWGKUxyc71UCt2dcVW"
    b"u8YkMlSf6YKeGVY6UIrvcUaG/ESeXzzi4gd//QmfDd88dkvmCM8HBIxWMMUwkXPuC6zV6u4iw5CfhLN0PI9wg4no1PxEpifvL/QR"
    b"10HykrvPiQ9LSBi3wxoTHfSibzCd7og5jtDBw7Q1jwrdDhJLkB6jv8Yhiz/Ji1/18vee+Gf8RsQDA3mT9cjZrnEz7hiUwPp8WKwF"
    b"HJ0gxjRqK21MaroQTHnFub/6Fnvxr957jfzORUekb3xbn/QsKga771Kkp81qwiVuOjJ7RtIb/QBf8PEIVmBa812T45vD0WjFAP1b"
    b"XvupDEtO9wcPHvwSJ28feLMBAQeCPqMFEx/NtbWPTVC7EPNGARALvQKOtZd2qwklz+I3zmCxgxu/0MHDlPx9lvsTjnL2MedOQnuH"
    b"2I6ubRHwhTYSr6Ou8e6Eh1OIWqSD8APdquUqueoi8h1d5N2NAywqT7CyF9/3KtqPtQ4V5e5zKgl7JUUWiYvClQAOH2Klspt9JjFW"
    b"BWUjkiC9Gl9EZULm+vv6+A2b+elDTe1+PSglNQ3bzvpwDXEN1q7iCj1W7eWY5nG6qyxvdkK8voJ65H9fD3OIWNc/MfyeM42UTd+5"
    b"xyhNGTg3gRluolXQU/MRsbzlZh5KxLt09UE/rw9atuvw6G+7b3cMnVuOufhx+KaL2VvOIkDEt1myTziWdg+Z9DD0GPVATvGqA03E"
    b"FturxuMHJVjBA7+pIHzc+isv9/jd/Dc5gjf8rl3+a26Juy7vSHXLS17ioicWsUI+MH6UCBozRfQ3m0zeHXgI8xl/PeBMjxlLTGtY"
    b"qbIDA2vv/7325XW/9mTs8g0LdMltw8LuPunnrh7ugq/3zOTfsLILTdgmEIpeuPxsFGGgWzMQQ0tcyUCEG2k88K3ff+cJ/ARjqPHv"
    b"f6Zjoyl8ny9r2t2VpStErTKceFNX9i4qsnZ8sdddvTmWOvc3//S+Y7XEocXtfXrWVJ6pO2E9duZXjITECeiVCAuXYAp0mH6dxcGc"
    b"rpeq3lnqcOpscp8M9sH52nfvvOuHW631k1pjt328ER7gQgzKYtu0Wp9UTCVbwed1UZ994niaet6pz8mlO1jcofjat49FPt44jcL3"
    b"mtrxk3kNbvfY9wEh3hf0odHkHh27qMJmHDkJ3jpqDW3IE3BIjs0FvaSxinzn+9PwyofwsnO76e/1bukEarQ6QRZBZDW1YXjj0B+a"
    b"IwhooueiJ7QQWH+H+h2oXf9ia899Hmc3LN9b3oHlni2//TV2e77KDPHA3qYv+pXdHEiC104GBqTN+mBBUY5n89rAVcVtDcdRsKJI"
    b"6O7bMiBTsvif+RN8guny6EGceRCcAUxyUA8pLTYfPKGP8ArQEztsJTztC9FWFW5moW9/H7VvcyzZcxflhYvplN25mOLTYTpsqKOa"
    b"IG6xAokTL4wgFbLaRNoQCgTBNc32FOtLxl9t/75XyGUBSkG/82p94vMYsbg3Jmvdz6WybTdD37Za3m17y++D2F1hk8Vxx32QDh6Y"
    b"XPNL+bdZzccOSuLxxBhxv7AvP4lNgfpeb1EB0MOh0ZgUQIWHiwlR60jK8Ig8ZlzdisMshmyxXMqR+7YNeMU0RB+xYp+9WV5K77Wo"
    b"qIhPStFQXnUkQc4QoIuSz55fKvtRN1yPvEQyzhJ71jbh7+qgue1+BsXzPj5rKXRaP+anupoXrDpc2cbkuFNW5csf4c5cH1WxwxLR"
    b"bEQec43a2X9bD35x2xFaJQFHDG75hnf5O37LCxaa/Siv0s3ABHo2ZD1aZlasN7wrd80B8aABK86yT2z1ttlW19QX+e/aZn3b4+rd"
    b"F1/9xDB5puH7WrgXDhtuanGSPzMI4DewfS5PAF673GpLyFkFM4ANa8DmSiRMX3xTlvfZlk92wVcb8t1rsQcFRv2tNHaXjTGQ26Mh"
    b"C6hZFHCiWrgL+51InSC8RFEN/PLZvO5FfeIv1edzMVp3bjnWz2e1Sni1qMfRQ6hwyA97rXVPCLleS9b1BKQMc7nkq/X1J3L8Nlfy"
    b"yY6W7in3GR/UyIGIwLcMKcjTMLMrhkj3EOqcjzgbpi5gBnrcbgk43Xzdbz1nLX/H7X3WQTjzfM9jNDy88Num4dlMsduIOyRHorgA"
    b"JDNEppOuxLkrzlEHVMN2+vJ9fcFl+wfM3hcfrp/us4caQlBzL3SX+XRid6uaLI54slu51zorFvePg252RhhHOTb8T3Rxvyvjx/6H"
    b"DBl3/7VbGZsVuo1VSFnNZjMNJ0hOxEproQpWxZ1ECc3BiZOqx4if6GOxp1tvSf1kX5+coPs9Yaa69bQjbHHqoham21PKboediaAS"
    b"JT0y5EOSQ1u6wKvT9GX7LG6xTPdhX/8lf8DP9zxGYnTIk0/HAdqcjqCfBR2/CrGZHDRIFytpRRZKvK26cQz3X//+Uzd/2OWT21rb"
    b"qne7pEBV4MpzOsMmaTidqINOsda2Dh6ULI6GBALu2HKJiLdR9NVzeLER6p/etKcs+viYM+GI80ikgAte60JJMHoWgSWNtSvTURUk"
    b"Eg61NPtA218MHf66LOit5h3d8rs0cvIbn/BiG9QQlsbH91Vl78OiJJ/VO18OGeOg90c9lCkW3WtrBdJ8GIG0wc1bzKVYj+C23Jdl"
    b"ef/+OVrsMkCevvMFO/E4k3c8jz2wEfbwYao3e20ophMpz0vw18MHAOegC8VurPOS8aw4iP+ybSBcv/jM7Bcmwgtvbf47L+HHuRMG"
    b"Iu84IwJ9EFI82WBwBQWFJO3yS7LrhayTeviIZXZ3jsGzRxpxG/1Mrk/jwKcPYa/Ag18YFVusEnlDvDqTTRlTQFybaU1ExGGL+BCW"
    b"bnoJbCxxu6q/eka3Htyii90vTIsbL8bnNYD2MRe0TdcAOSnRyBPwZFlTlsgJmLIHPOqYaWVZMqc0503OQnbzM338wx0WNg9OJlsv"
    b"TBOetlQX7oQIDTm4yYbLbl32eESthYDKkHMWGgSRUD/Tw+d3+Fmv23r2Y5dibYeEMrVGljmssK5DYTrZhpGrONvvr6Baq0Jz0qNx"
    b"rHY/kuURGz56M8/3XpMeZtJBdj0B3cgX/hzMvjUeQs6JAZvjy5Plthmn96m2klxU+HL8pSY3HnLvVh+wnzHyrZb6C5P597r2S//x"
    b"8BiD1mK0EOU287CQq0dDclqbrLNAzTbwYLG67ZbOBhcHKUi0n9nKv8SpL3hzm/GBtXcUtkzbttC5BQEqsePOxAlzd4CBJhylLIYy"
    b"gib01bQrOOdnerrN+t7qSt4N4+Q5a/m0HWmL3Wub5AnZZJaTwnLOrRbnuvwr9nG2lkgkXms1g7k1dpqIPhHin9nOx1nDZ1TQdncc"
    b"Y9K5MpQrH80rp6OUcIBYKWIcDTTWlenv0tzbrBl1mFj2wP5MJ79mWuiPuUzEhPfeYh/1obft060sXmeJWa2wpJLcAow8TQ2tKzrx"
    b"DbEr0E0Hfl2GIbi9e0j+Zqc3G3EL7hoW+ae4/FXxWKbf6sAFZ3nYHAqU7pEhyYaQnPpiVHHa28sAq4qYyG1A0eB/LssbL/kSM32C"
    b"+7CpH/37WkEqvlf7BC56wj8Xrp5utaiuCjcNYYq54mrkbEpiwLmv35+3XfbZ/zVzccs5Z/+2N3rYvezwPHM8c0kY7quTcz8YO5p0"
    b"nEzZtMrexip2faCpxDh4SbKmW/ukWvQequLiG3opvNqDidR/4e1+yfGAB/euDEWcdJZnqy48vGvDwU43aLTBEFvd63YvX+RyLams"
    b"j5fbb+ii94q8/IWR8hHL+HVWfrzXxEQrEoutziNyWUqpmnOnbQ0QnXbgyjZnhnMnDFIzHs70xH5fjt9m5Z9f1yL8/t44OR1BtdLQ"
    b"oa/G6n72qj1D+/gF3ay8DgJnaxTb5nItxL/OJv+OX3Pr7b7hhqKf8dHJ8t1nXfL04mzI826dUp4nxMhh5OC8OXckPfUNSHslaKgg"
    b"Hbre6off/6c894nhCrrtHXMiMNnCbCA6PUyujMwZ75lmvuox8UCz03GSDcKUln+rSYzv+I03Xr5/kuM5rz3L1SOOFQOjyLpLNXvw"
    b"qSKnKZNpjZ4rKZ8kjXRThM0mqyzLnuF/IMefcdlziEyCx/f/ptMY35H7pFnBG22M0qw4Y0HTuyw4uQo9eUIQbo+TwhBp8R27fOcJ"
    b"/L1O+Ar5dM/tmHAzlEDGn5XIkqIklRX+ejp1NCWninzGB4GXCBQ5CPsy+un3P+b7L5ros/tsXdf6dnYAaM3Ps1locTsM2ytTrXNA"
    b"cUNbbsRq4EsrHegN8v2z+BCPveBN4U32INzmVf4UH+XEwxCcIeG62iXmqOmbiXG6oEjZMRolAcGEpPgPMvxjvfDZ3qeyu3wMcl0B"
    b"IhbJxqGyCN+9aBnhQSIr8MZlvY3Ms2o56HCKElxH/pNM7zsWu/mTXZfGHx95cI7uG9KzWDhAqcu6kusVtQ+vTDdO9mkIDwpBbH0W"
    b"s6LND+zlzz2P5z4y3Td3Xxbby62ZvQBxeiQ5gbuK5btNJhysvIGClF/zNGcUiGAQ4+77vuwW/x3s1zndZ969HR5GcymuFtIbArfl"
    b"3WlLnAYviyqLASfBpfYdWluYaKVVOYMM/AMZfu0of8QOIkXtHmOo4LnoBEehrBN6mVgRBdwLY2c9InmgFjkJ6GsdYLppe+Pu+fY5"
    b"vP3dcneTJwf2M7UNtg/DgBO2SjW3pRjYLlZZ4qmX86ZesW14Ka9nLD03fn8WS18MvnFf3t6SWy73CR7HCr7zZ9BcOVvaCgxnOIdD"
    b"0zcMtIgkpOPOhxHbs5HlkycpLklUuv7k2//W31DFR720Px0c5bDZeZpphABsYu4K2A5NK0T8PqxObX2gosgxgW748ruaeYfbXkue"
    b"3jnOPqlzkOwdSpTHKL+vJL+1EmfcO1JstZ5MsKARSSq9+FLO81XLa7dQEH/VDrxFTy4q1m7xjzn1y6x4/agj18BGwijAv+Z5pwfB"
    b"mW9MIc+JDrLifa+gy792OVSosNuY0U90ccMwPL/iP79garnw/T0TpUjou7ke5ALrRQ6p2sZpOB41z4aFMgUA82qdHcxTcm5/oo9/"
    b"2wNjkgfWWn4cwP2uuaSSjqBnuaxSVCAbj6A2VsQvYdlVCTiVPSGE9OW4YleHi33e5lGOf9rFs+9VnB8Qs8cJlEOmDnYqwUzxur3i"
    b"4JadCFD1x8BWmzWR6omAKrA1fF0P+bz4iNssyupXvSf6EHs/8yEaaR7YXsVW8hVhvlIlTgxYu/HNIGZTb3dqJdOXe7o8AOnaUfvg"
    b"8mVZHLiOnrXSf3hPX/LmvcvfMS59zPU4DJzFSylVQTYMuSGNsgsK6CUGkWre80m5PoZX5Mvvqd3duAs+jTtfcrKd8bAP7FwDU30K"
    b"zbisQ/5oiT4L28fjoZ/jS7QK87ArHC7XhgvIf1OGP2JO+Vnf0aV7v4ub8R6/Xplz708nwfFquIoZagDOZZfsaDzYFActV3Iat5Nv"
    b"nsfv8eZLL+ORG3NJ31/224nAFHOYNKUgcgeR+tLTfQcXasGsvMGCxeGUDT/59sdY80UItb1j1HJLiorI6iWoeZU9q6i09TtRtTcC"
    b"tVWydtpRQX8iWg2oL9/U/8c48xl0U+sHjo1RaY3ScLgcxJnvYx65X0VEv7GQC3A5IZhL2+1EHeIZJH76/X+8E8+CxeGRqlI9kGYD"
    b"73DbwLXLrJlQKlIrCOGaHXkQyvS0qJ4EmjGLhuLH8nyIL1/mFlrkbh9kFAZ7NbU2QWIH69PFHPOGSQ/xtvIi3jybmXPaXkQB2hTG"
    b"N+3jhvmQRR/7oM8YU+S9+0wtBOFzXY2uKWHHPOnzw6owWy+R8601bN0UOlTqpvLP7Qb8cr6e3zDiH5gPv8vwgjc0P3abS/PEe0fo"
    b"epWB0uiFUbwGjqyXYqXklK8lYU7Bzj419YqhvinDbbbXrsPtJ5wWov/Yb8ISEBcUEOiODI/hbSZOEUFfeb6yuV50TE/kdrWxitWA"
    b"6L79/T9i7GedlSzvRC/kGEi5e9xvV10pHnW1v7STZJHicUCbvg9da7/cZ6LsdnMKf/P795nSP/h2XnryMVfda5xibzbrrdlCTHbu"
    b"9CqDmsUudiF/wPTqGnpJwirGhfcWX/blWsUr5reahE/suydu6lbg7/kOR+7CHRMEWdQ0kMW2GzjIpXUxUAFjG1UqlbZSsQgUcbuv"
    b"28Gv3YC3Ou854Lk6+DOmeNbyzo8hZ8nCR+Z8nabVdZfyZw7eGXN4dW6Ix1inN1q7z5qcic7ABfjy3XzBZneR6cYbOUSHP+L/l94J"
    b"3t13RklL3faC0guok4lBMHL1RrJ6IbDyzYY/FUHSb1wyIsKTKRY/Opflfqr5rTf+T7HOSz2l3NzfVrkBmvh6Xe0jsB5cHmm06UwA"
    b"lRONZrXbbtMS1t2huTanOfiJjj6vbT17Jm11n58g6RrArxd+vY+cWR3XEtRW20m6YJ6wRNEzWGomZK/hZIWHP7Lb3eCidvcLW/XV"
    b"l73gnevn/aP359gBvoRZJY0FGM65qBRfoAQ7VPJ5Y2fChZ5D/ICQ3hzUP7HhLEBUOHDesID/IQ549i8CULj3lRDtejkeJ408pTJT"
    b"1+mS/9ZXXasEJlCVdm1JvYJfw4jmtvxPdOTBb/zLdzx28+N5TbBwj0v9JOavk7ErgDDOgyA+zpvThRNaSIk6ce12I7Hv3d011APn"
    b"57I8+XyFjzg7stHf3z9PwJOqsaFTTQ3wxNDrSaho+qKnE05Z62Yn7hPFXNKII+T95LzqoKTgW/zuv/W9VuXD7zx3fwTkntMp3Qo6"
    b"xZudIse0VEkA6mZt48N7ml+yXroDjuvlQSzPejZ2P7lTy/ch1+nyJ3eE9XFGigzo+7tY7K251QyKnS8GzDB+n3vl5nLcFWUXMew6"
    b"OrptmW0QZS1xP9TNLvnFj/1aA3nmEX708IHoKU3BxpToLCDiBr6N78WFzpKRbfp7RytaMQpYWzC9+Uc+8J2P4gtc6yvxnnhSZka7"
    b"1pSaLHuFRIz3FAufg2NJ9Ndq3hhjuym94mh0JLBF/pNMrXuw+9suymdzZGIj3GN9S5WoKeimS4r2Fa7sVtNamOQiC1ZIeRgIQhC0"
    b"1Bwq0wB/pKM/58hedrJF5/J4t9LzAGrCno+rdgwSKtv4VX5INN/FM6PhLlfTvpqC3uyO4k9s5u99/pfew+PY1L4RNKjdU2jSKQ6x"
    b"aRLFtpMsI9pRlc8Htc8gbCYGoc6tH92rf4n9X+oE5+70fm4qDXtCrYIQ2ewvFhDiA7QIWO9cASp1DzB5mx0QRdZ5aPUTeW67qQHi"
    b"fTJD/tylQnXlEfclvubUjBbg0kbaFlLTKvS18rFiv+t2hm1zydCue5bYuT+x48/zAOBlV7Z6zFCfzB13qFsMp0P+TNUb21xF5wrr"
    b"fWa/uMQN5p3i1dY3pfJHtvMLCy//+7vpiPe5YbpaQcZq0xtDpMuirEShBSgoGwYJrVgF6ekm5a8TiFgzVvEfdPOBb+bZH0nV6u4D"
    b"HYkNGcipL/ma0ShucAVMIeIau66gtZGowTbWg/Nui7roj87pXQb7yfPysR5LC979rSJ50jI2G+60wvxNiWGV1GdXHVhXkxMAaS7p"
    b"CQ1y3EUmxflHNvw+f/CH3YDPWd7iwd1ajZc9ZQOOBjD+pgO6ziNnkAwyeoI7a3C7gwahDWvCXjP9xG5u84k3vOR/qhG/4JtMq/th"
    b"zXYVIVGtG2NKt7bF27kIKERGg/lRT2CqXHfQan+YGcze/SeZPolznjVrPQLvd+sszmdQ8nwS32ldcj4LSJoYiYK3mw1NeuuNrkGj"
    b"42uz54g/lOf3+d4XnHcAejyZ3Pm8XefXWYQu1I6sGmaz1/SkBqjcT6ODJV2zAWrX6mwhP7KZ0u7/sJeXs4mTB85vuutBsN9iusWo"
    b"E+lqYqCOA4HNVOfFfOeAt768eMrM9Gf2Ejmrf7KV58wCczDveW+ANAA5HKMglpA1YM4T5XTkVM0nINyDjabs9ootpro2Fqsfy7PE"
    b"fuOHfPPF543SeK/ZotxVcEBvj25HrHM2q5I7Byx5Si4l3+eSr+FNWVZuaAXrn8TnqN0vf7e67Zn+nvu+IJA/4j6aIdZrPINLfJoU"
    b"O+KbtCNNQ5VG8qw5agwQ6iTyMbI4JYb/P8jy8bxe6lUFdT+v4XowYcoyIWbSiYMGMutACdcbXiaUAzAdEaUkKKnullj5y/WaYjmf"
    b"Xxwabzhvp0+4R4Ps/v2Dgs09nAtRwwwcmi+3BV91SdZx/dXLd7kKXiYMQ1YFr3z/+x5/4//JP+M2hB5YdwpLbnKIGRDWChi35FwC"
    b"U7qegACjHc160225a19iUkxCX5518oq8/8Uh8Xlc99IDI9N7HCVvKUkL3YyI5+sIueVKSyw569T9AfCrDJtqCvHLaYA5Gv+2HMt7"
    b"6BX2jbv+/NkOdgTcU6bFdxXYQUSvMMVtQT1kHGIU+UjGY0Oo1oxdTtl6p01rEvl6jd2rb9yGTwxr9eov3/+4+/vCIa9q1gpPRkyz"
    b"IpdB2IDTdttoHY5rlCtGJ8yaEeIOMDg6wOGruvjcZzx1cHXv9QUK224PpeOssbBWBt1QgGjOM93PMzNDoWhHXWOjSdzo2Epf9hl5"
    b"H27/uSb10gscpLs9sAdx5LN1ipCKCG/6FN6aSns4+FIUswyIZJeNGnMM51YT8Q0dzOETH+fTufznW0dj4GMnnu+MMWpHyuFCitHQ"
    b"Y2LAmqsOhRafjkoBKHilbQMMPNPAD2VZ7NN7xWt41vfV4DFD4sMW7u5O20C/OvWSWZzazYgPipgDkHLUDWPqx4t+MZcA8stv3Y27"
    b"bXxi8/z23j5rLOTGfWDgYPC86EP09olb1SlMB3vBAqUETLix6Y7r+qT4qx3S7w7ef5Dhk7rlcz/gat85OVm7tEAh2Z/6CQarjNFr"
    b"wOe6MxdaJgECNw7pAwtrfYpOxg/P5cO+5gtOGNzcbUUE8TRUM2KWPDPYtzlt79e7NSmteVzPc4u8yiAhJxexYZX/Ksc/5spPPyI+"
    b"cmWaqSdhPqZ4E18Xq+BCs4wdQRkDoVnnEmSU5BbiPUHgjvh/luuOvfLELHrBX9a9R+wKV2ISJUVLjvtoAKyOpgd0PLGenaNtLdAd"
    b"Sx4mx+Bxqv6Z/Xzs0zz3OkTr0atACLk6nFmOBNPr2T/NBTJTsT4ME3NcO27Kzg3llPOe71fcd+S48yCubu9vhC66u/HDL3np8v9b"
    b"/IzxqSwRp2ZKe5rFlTa5wMEfwUQ7dltYszZbrwyQpOVXrkOQWGP/QBb1jbvhrZ9447J6yvK831T6yDMO21VeK2Uri3iOOBQuCIR6"
    b"PW4cw+PAwVMHfWjxyZL1MF/9WJZbzn7DBgmKm6/Jk+W9yF74p8stGd77Eq0EgYrUgjLBSEs+63vMtFdrC9cva4DOG9OJ4qPNWjL/"
    b"Hft954jMXCf8GJux5fHub7UMCmgMvrFcJwDcEZvoaNh60lpteGQQU5EKroJEHqq53Q908TtW+gt2/c56zKFvDzwlBepBafaSv6bD"
    b"oUbbS9d6oRmEOLDCJZW6cWWmq9MPfv8Ny+oNk+LdHp73VV8/ci3QP094yxuWORTmrkAZLtWlDIvkuJltJNteeHLSUaenGPXHOviD"
    b"NxR7wYsKHn8kVjM+EavUm4JtSDDcPJ5pDi8xTOCTBKMlOyFUus+2++jncnyoIz17Hv1o3GuznS0GveGCwuZArZiMxQ7XHaTvDKg8"
    b"ZC4fsPzaCKWeonbpd+IjdJfceh2f8T6/n88z/5VB5f4eM+DIivUYBIjqF4Ok7G370h6Ao3/2eb+DI2S/pYqEX1Obn/ixz3meP8qD"
    b"PPYGc6YmIAiv4qhyikmNoXOAtGuvSSUasIF9TF5rY5ewZB55/02elzrbL3l2T7xTkXz05oNaWKfOEOUkObNJ0dn7zg7L1FJzSDih"
    b"ZLw728V0JpR4/NEdxpZ3B35/Cz/Mrrzr6VnDIc2H/2fWNL87kgIMiiCATKtcs+W8tk9xyO3X+BJZsjIG7HpHLfIfyJXkwe3deeMt"
    b"/OVfn3Et2VzveHnyMGxlpo4bEglXtZX03pYrTpyIDFzK2E7Nb2pwXLmHtbT+gX/5jYP3XRcvex5n8m4zPt9jW6FkWqAP5P16ZYmh"
    b"xJO5DVwTV92iVthsww7MhlD9ic08sQNv9zvik1s9v3ZvONjMszYrP3jL6eq6i45lBpmC4l0MMJCveJz0e3EJUSg8EDthn3B1c00u"
    b"7A/ud+AscS2f90s+ODwx2n6d0RObh9Lbey7Ik8DO2huLjWbEZJ5PQVIQxKwbVWnknhrss5UwyXVanAXmB2f0jv1sPWV41vpO7YNf"
    b"1HcOF4iF4LO831WyFe1QbclH6Yo0jN5y9x1JxIWvreMB+IEMi55Wn+7JXfLHHo7RQ4d2pQNoXrSaBbtQOB8DNKV3fE3iAo1KoITu"
    b"/APW0sgPzuQdR/FDzvEMkCLhsbLn4AMmFnu5D4gzO8FipM6rrMkTLbX5jur9zUUu+7BuiPkHurj1NQr/V73+3UafcyRG9tBHFUqa"
    b"6tEjym+hxUu0Rsjn+5Wg5oR9ZTiGOMgwXCJkySM/0MeNz9B7vjsvfEfTI0YQYWE1oOvzSbuSJ6ycxNC2YBw5lIaKDV2bTnlkn+t1"
    b"jjA/eI/fuOh3Q1BMq6celBfoD/bRwzhI4SaaN8fFsS5PAIi687RjT2G9guGZVpgLlW3OY2Q308/08MaL/JQBf+lIPrWyFtZbAF9H"
    b"RqB4dOEhvRnt2GDEYyYhdzhxPnZ1XOukXPI/kOEt18tvPOfzEjdDB2TKF1le7OPZB0yk9rH7QmGZ6ZRqTyj4CLmQPVcgFYn4sEMu"
    b"iseWKVMSuRHueOLLPuy5//wPPDfPmoW2erSZWpOSiCiN6SzoMHSjuz1zTjcScknHSvWdMhdI0InxxRN+Od/7t5zzGcfT9Z3khWwd"
    b"tqEkWo8QNxZR6rrFW8aOcZWPQ6oPlWZbhMrVPc7U6ss11mcfP/+nfQeaZu/zoXp3QY5x6tEdQaduRqs2N+XYZa1Ka3CzF/eqCcd7"
    b"LhJJQf2qz3j2isR/qnc/+Wb07fGui8AZMaxki9YqJBQlFndOw5mOBleSyrONuOcAXKbTLaDMX57L65bvVjcO1o+9z5e10vjO3U0W"
    b"Z0W7LeOru9MNnkh2A1Nq6ZOO24dG2WjwWdxO/pAcWPDLdxZOgiIvbj2rG06/Vyy62e7ixaemwS/c8ve78gyCeOj+wFLbIrJmDxVJ"
    b"ILXXrsh3ZEFtaA7JbUGHffgSbPLjOFajSDk/kOedq/OGFfDuT5/3RFfde10E8FeTE2o0JvcFi7QZ5Qtn9iCeYooHALqo59xCQQWV"
    b"Be/L9+TJ6/DAdfqEi4gpD/c4bB1LwE7O/TTjNzHIXmgYWU3BVcVCkwYvF3LVi57vxbvFyr4vw4d5sudZUMXjqu6tgW9AWOZhiGI2"
    b"+FlVsCUCPEp5zipCgl6O53RvBfxaO3zZl77j8XK398W75bxDWD54ai9PgygfQhT0PHr1WBXz5Lc8zJft1dQvSoeeakDTQgC8XgY3"
    b"hgKd/nLOO97eEvfw2X4cY0r3vVoJxH10qiRAMwmgMqoJGmPeEFj95ByRTYKflMnwUcmUef2rfuI2P+IVebu8H4+5tc/w1dz2secM"
    b"A6IyyLjnOigkTMTZv8DgsLeMIshNdLPeF7J3cSYAxOSv3s/HbIR6DlAq/zg3x/TGPSfhHbINcaEjOi4l5exUHmd5fQoFvQqPEorZ"
    b"tMjJG//kY9Xh6zp44wI7PzgpPn+/ns6KdR6BFiO3ikMYuxlCGW7lmPu1yArHcAIcHoaLQA0ONdIZV5Vxv1wPu+2EZZ/M7T3rLzLF"
    b"3++kY6Xn+WIql1V3aNZZuD8moLM/rRTOcz1rDemb9Wmu5nPY1d/8/hvW+3tN+be6P/HsPUgPPl2c1k5r/KobR3qH6TBKTtpqT3RK"
    b"qU2uxebb82XcO0kvOODqP8rxsfb/3AeiLqe729bTPIopw0M9Ce7ccgDQ7EDMBodpyoEuULiRtgnFrSHB+fJOzlvc+4/7QHTD3G1U"
    b"TeIprxSQx6l0R8wTapaKvB+gnNL9hPS8Chs4rbscuhX8k29/rEM9Yzwfvse+TGQGvnwu0EPoQ0DO0Mv/QBx7nUd3dSasSJXaA3LO"
    b"4FQ8f9VX/oq7b7K0y9nMv3jWf4spXvpSTxuNm4Ndwish2WK5om1OzsBS3ZEQOxSJrHTciN7mMjBMgkPq92zjyXv8eV+Kd6i7DHNf"
    b"a/rWP9BpA3vNySwa+7LpzR5E4qsgCoqQb1ZiFbikm/wHGaJ/yRGZArzPxkhXq1LOetqwmmSHTBDPo6YwjQHNnX7xN8NohihYMQC+"
    b"0r9lHzzRB9v8k7f0ZWeQuuPJMvAVzJXJDvYHj6kI1YEnJEf4sO+46yx4UIIyG56JIX8bfMM+POSNK2t5V5c4zyHgT/nTwgfez1m5"
    b"XMVJCCMsOB9W+/x02u6hOiuXSEb0r/h4SndH2VLb4Mtzta8yLO/JYhPZ63yb9JzRLIx7L1lIXXYyglQTGfdibbKo5OY1hnp7pbYC"
    b"Tt6CPCBdgw49blffOI97bvjru8/+hcUZ788Hg8Ma2AN0BqyZSzAGA3fFxhBujiV1VQ6UXAfVicxkfIf33/juH7u8z7kf7JmflvB5"
    b"XxkZEx2PQJCAcgQfz2YWMqFzsc6rbrDgmrqamIN8Of979NVuMwR5+0v//8wBPGf3eJ/ObV9WZpzFsauHyzK5DmFNZ/bz4iGR3mtL"
    b"f5udnRIkJ6P4uizRbf/njZdLhH1neuD5yC+B7faOq8eusZ0c7Sp9+efndU9TPt3yCSyXdGyAm0admNQSk+5IWeHXz+HGtSMmL5wC"
    b"zz0osaXusWR0CDLrml6BNdrrsidctB1obkBFzvadkYDH3AyvIRmOjf9lLM7rjZfFLRY/BH8+w/BSwyORu4NkJ0yClaGerFMGpK3R"
    b"eDC/thAFt+NVFezrZk+vLHuygnX1fR10f8yVPGt4YRTe578ycY5zJB42KbPzt9xuMsKU3nQn2mycORGM6MIZi41O/vh1m7zx+KS3"
    b"N+rv/pnePOYGOP7QRYrbJ9thtkCjqhz8ivjXY9yvMmRME71Zr3t/pcph8hNdfMTRe3YA8keNhmmu55U/q1eR3ygyBjLxStqR47Rz"
    b"qsq8Inp8oXIh25AtuOJ/oo+/1muewb+o6k9wP163tBsOt32sJAbnpBg+dQknspTo7GCqudj7yNufOs37ib3+W+3mhSP4KRpJoGIP"
    b"SwpyLolziy43JTOqa6aPTLM1wRPqj8Xe0nUVyL4sz4OX4hd+CbzkZUteXKpDcH7mpAWU3d+wNGEQuilxdycdryyl7WSSOTqN5M0R"
    b"eiTMWGNuk1EyMnx5bvx9l/P4ugP21MMzxuLI7L7bVJ1Tcdx78t6WxT4Au6INWcxSj0YUmxmDDylv0Gy6r3km/54eyvzWc3zr1bjP"
    b"nc6X2tGTx/yohyPu6YRqkFVMh/TRTa8uDAtrBCuGdDuS6FUZBl9GD8n3ZSjyG9Zi732GwVXcuYqZ2BhwaG0SE3UwN6ZHQWBi76vS"
    b"PPDBZZfR4EbeCtowbeqJ//ZZPOcmX33ZS45sT/ddAgqDuRWIhz3HAGvlPAk0ZpwurBkDsnhwM+oMptsrUQox1Tnfl+O3/ONl7umB"
    b"k89fDoy19bW0P1VaK1RbYIPRh3gI1mQyVW6anfcCFOJxQo1f9V/vnDH/iJHxgqu0Eu+zo9pZk9bGgcCorQfoLMlNy21YAZuAljvr"
    b"RCsu23hrrr9iIft9OT5gXT/3TFjg0ZjfieI2WTcrY4fEc8bVx5Ppt/rAl0xuhMrpWrRa1TU56iTit23y77gEz/kAOcMe8V/EjMZl"
    b"L5xsQz4n1Ik1+EzSxppoY3azMbihiWVljfqk+31/8W/+85kX6eFj2e56yjdlcFoTyhXcuS2Wi5g9VwkQB9q64qmS4uOpvyiqxX3f"
    b"b7z0Mot/3olkqOJut/q5QFDwTABMFeIKfVLhyE7PID+OlOwIY11fT6Jx8UW4179tLygFu8VUL7nRZ7OMT3/Gwo+37hhpOHW84rtV"
    b"36cML3lGJJO0FvKHNTNxWdA550Y8HrcpSH1bNzeMWM/Jx+gT/vlOGu/Y+bs+Y8ai8eHLFps3FaxzOEXUBMfvQB5KkTMxxXhdMvCK"
    b"Qb5tK+97JdknPj2Z7zNOjdwuQfnBZ5SLVxbMFYnLLQnWcX5BN93FcCP4nKLoeqqA7ic6+CNXeT7rOPYg7QvPtb7FjxszLMoJMIkj"
    b"WA9i4giRqG7q+oRoy++JBOYGOvhtHdywf8bP8uTyev8ztfgZJCbOuu955nYeBrgRUpSJjwg3O7WottpRMON1NYvNR19+69eWy+/v"
    b"5Fs9j+fSJRd54wdcdHNd/jf0gHBnF7Hnz2qu2/Exdz5P8nAETcU9QPRVg4GNmmJihWuQFzrS2ir0ofLSwAGt4BsyBHx+w9VZuchL"
    b"fvyscl6iu09fwkUnolanwt8gmIA1POsdIR5PqFl3GLnvA+uKQJS1ZbyPs9Zvtd3o6jrQ8MYfveSF95r/G6/143c/c0PwjjtAUp1y"
    b"yUlDggxFg4MZ3mCUMgXO9WqjiRFCGNHrR1g7VzL0CXbh6+8eIueGQ/eoU3XP+475j731VcqxO6bx/E6o2E21NvuNdsHIkEuHBAw2"
    b"apydlKNySOWPs1JvdXRUTAKTKD1ndbOv8wFZ/NBbDrrEb86D77B+4oizyWNHU+q3XBdtU1TvfaBAjoSjXq0gUeZdCTjxuQ+2vspU"
    b"SEPm//btwSu8JZZ/45MbF/tGVPMjj1dNPeZaRnqLH7KdtPLbTUFjm7Xg5+vUk1V5XajCuiB7NLiw+7rN/tWu3u50e+McCBzixsuN"
    b"KJ/ww6vXxxmPcJ0C7CQdFcCKZrqq9/r6GIWTINV0cBmuoKnKG9vCeZP/l++iVHL7z+X3vvVcA4R7m++NtssbuPgZjf7Izw4+aMDp"
    b"sJzO120JnaR1OdfwBLZnFNrmWrONEy89XrewAadpZNtn5y8ylDfc/Cfu98e9BTJA7rU/hZe6/bhm6LaYoqZVCGRXauGamntr4tf1"
    b"AVMuhoZphWDv/u0uLd+CbvHPbZ/phmkYlGrsLvldiKq3e3X1EBs6oC72sUZOXvmHnwcZLIgvwKC3tEHHtS1VmRxbisyR2wRB6s4P"
    b"VqzToJFC/qss6O4mT/bGJeasPujhObtLWePpQQ0tlyPhrslIbSV9s51VoT83aUjsNLEcq4FDMdhrJZtC7I/fXmKbJc4JkV8c8P6t"
    b"1pP+ytUCVH2L0aPz4643L3OrD0kuhKysov0+9XQBX1zhWriMx2IJankgb0fAO1EAeCFcZTh9jAvf+NoO4uwfvBu+QvW2Q/U+uxyd"
    b"w4/3nGujB7ikUQfQyAiZSm0KCy5Ol+x8NUqfiXOtJDe5cyK45NhhQtl99t0/zlwZ3mI8+8XWX3oBUm08YqxdDRSswYFtoB3oyN8o"
    b"u/koSSyht+gWHOA0iQaDtYTwk/moJU7Y3eLcG4/H2x1b5Hn9u/7Wx/61V5fnAf8J/pKK7x6/vyB2kBRW7LraQfAmwXl5JXrZtD9K"
    b"M15mpAwXl/OeB8/bj/l6iHDFG7bPDUcUiWD3IGa370YH6g2DXy5uZ2B97N3q2QPAALINy97vi61GbgmSz6cpc1mzLToiELZ0HVeQ"
    b"4w2bo1sa0b9//70X4pb5jbPw/Ipt+qwxUpcHcIxkIuTabLrA7TP5ZGQ1c13V8MyqagtTqbyyCC8JrwzPIR/nwlA18d565DeO0FvM"
    b"wi2+9o2z63+lvceW4mzMLjrfl7GnDMAJzNA5G5zDDAdsnLCxwWGtfe/HpqpsqK+q/v7XGTXdVavFmyQ90iMp/bbmZW6pcD3P/uSa"
    b"Kw/HR82UwxFwsyMej7sMKUZ4OKS+gVLb+IivXZ0A7f/e9ddZoZPvNNqzevzZk3sUjj/zgD2w6NmFL7nuZlrrEdynzG2dZiaiJu02"
    b"znI2OUgJPH5ftmS2VnXdKd0g0b72Xxv+OiN08ufHu98Nz7c2+i+BHv2Qm41m9RYm+0O4UyBCOu+uuFuQm8q7cHbWcDtQtoiV7nud"
    b"Ig0oTfzzupvA6jan8WxG2xq7y11fdAyPzv6EA9yDjdsld/4hnFe8FtO7gfMknGiLm1oSwlZa30yeq+Fd/K/yh8ACXte96BhqGZJJ"
    b"qnbNnAXttFYc8SDxe7ksbvcETY6unhpnYKtJA5+i1OoO5OO9bUYMPfWoes7y/pgJ+/TLJ27uhG0BaeDub/NptcWmrxRp5oOe0p2s"
    b"dsPlgNNYo275K7dBdk2OFYcqjNmLqBXQ2tyTegBO85+B2CP2w3ie05z16XxHOdMMpWx8Bu/v6cUnVZb3VDDJKuHsGAQc/mFpLNww"
    b"8RrT2A2mZY2xckDAl+zghCKKO/raIxatxan31bM2aZq7awzS1Iv1mWPuJpvRT7GEt3Wqiy8eYbNPKvOnjOuV+AQNVD5CWnDEzN6h"
    b"1Jti42G9at99oNhcrfLWWp/64AuLQObdZT7nUE+6w+JLMX/22T8vtoIi56u0Vy8XA/ESP5X5sPVHp3Ibeoy8prtbDK23cJ5GnJn7"
    b"x1P2eS6fuOvDJnzGLqfc5Ojza8hzHgi75KGQmRBPdaE0XikNEUacw+xYXmCaE95cHg4HchnbmowWNoV3ERDlS898YO4Pmzf1GnKt"
    b"4DkHzMnTj1hpvJRpaNGXTSJTinPRckQr1A6L69pG0JbOiRurENtudCIECK0HQjUe0f197573YarhfsadgBc5yRIH5OKvz+SVDwA3"
    b"7YnH8ajvgmAVrs9MTq/WEdVJdM6k5oFKs50EYVzBZ+O+jLZM/q8/bY72jnWbOXYATL17RzxIT30zJv7lvnhyx6YZJy88S35DzXOT"
    b"W2gP+QM5CJZ9LmhIauGWRmV3lZ3ulQatgMeqaMCjnNOTDwupo25zy5CdbOusA19nq422QX7OvBc/a8h8aJoT/GYDkJfhsXPOCQpP"
    b"qKUgupD37KmL7qWaDAFm55XkASTJMOUNPq9Jby3V+Gay5+Ne5Cc7nvyNBc+/zP/zJ8w6za+6fHEA1HP47GP89l0Wg3CYe5tgEYX3"
    b"yTkXHSWoFJgoNuEdjh4I5QkucUisRAA3hwvBxMk+/vW7nJhRFz578ARTzuLxNdvc/2GW+HH46puEKepBOJTXqwNU+JU9rnzgHAFw"
    b"vlX7k1uCN0wzb5krgrpg/H4e45vKJj9oyi1OuDIVR/zsjjg+/PIN3vegWNyBen5yzAMXQFI2V7t6a12DqPZTDAk0pD6TqoNu5e01"
    b"L+D6Vjz6cuOB+3o+g/GdeYX6PhMSpNsJ83z2k07FTFrA3oE6LOkCvw7PDC8K6yxoy6MmUnDT3iO67U7tRa6pbSCG953Z4s3/RubE"
    b"Te8DAtEX3YKLzKwuXW8jZMcKxc+IYQJ7Jgag3bqLTwEA8zDzOITrzr8Dg+WLAbN/eOxXPI8uPvrwvcxVgtT0ZKF3o19iZadZtxAw"
    b"GVJOk2Rlh/kZYCAiKkGJrKp5SpN3Bt0WhmCbZwH2alZ9eGA3vy8XfPbY++Rz4NPfX2QtyblmmPnTZ+viSLGyTUmbA0+4k2nbylPV"
    b"xpWAEUycNKtS9zpz3GYH+0dZU6+m/tkXLZ96d8rIx/0dfy97qfTjyNkulKd82JqSf10zTO919u3REgDqJKZ16r0Ekw1vR64PNXhW"
    b"zB/P7hOjjX9mT/9x3OdxbUvpUTPXuhArF8OPZYl0TQOlhXMHu35j+ohFpdKaQQY8d0zaES5+O96Dn9b22ceA/qoBnu7Hc675b7LD"
    b"bp4r7q617Yao+QqT0KLKRo2V3AYFoeyaFZod4HY3ywvY2+4isf8kG/Kn3gr/kb3EAzjjSzYprHUvLH1q69XkuWLGPaYjqpESi5O1"
    b"B1NJPVEyqWIzlPBN9ot+bgOLr+cerOPaQ/s5T308D0Rf5pJhw/xRCKv0cnOcamOLKcyvz8q+1TlIrh8KAG8Ko8lW2u3YcWqIvr+P"
    b"Zy658PM9MM0LmubTniygnHzyqS/i59v8+j5TH9LR50AAn95fxj1JXdC4G8Oinsm5VzFOrW07FPuDsgEjwqouWg9UOtgjZ6o/m0Hl"
    b"oDinhKK1L4/v+/DMK7vQh060wVE2kzUnu3xy4IMnXjRnrqUNqf34b9dxHaOfqxajz6Xzi/7AZio2pQAeiHL1iktHHa30CiyLnFM4"
    b"GZmv7CMA6ARKhah28t3b+/5M/MkPmV+97se/P/xvZ7JEHYmGnutq2z1u6ScjN6UDVHm5s98aj5xoeLYpm4so2rFriKbvysDmm8x6"
    b"3OPiVbZTjPiFCbLxXb/g4eusk3FvQ2ZottV4tekgvF91l6tjucczQfI1g1hFxUCScNjeXff9XYNd7OXB6Hs98dKzZ+kXf3Xcz+nN"
    b"f8SZF/npi/yZ9tBooS0BGLU9XYKdLtz0sCsOSXNRdH6/2t8y1ua1VWiBBwD/Ub7/yV9/9jFh3tYbLvMUlHm9Uh9sOm7bX4aLhpHc"
    b"/Yj2F6x0TtWq31138Z6GUrm7yjDbyz/KC6a7BsavcpLF0G9mmdFAtaGK8qTQtx0OrSqe5OXo4EUmYQhAeEVSGrqHPH2HgW9y9lPv"
    b"/UkXP6Zc0WjPZ37EFD82lhgmZnazn3fOp5noBy0/0AJCtdE9bde7BsJ3ZR2AKJ+s8xXLIpbXdsXbmxl99G58K6NeYp4+5XQ/oZOt"
    b"TjGVyRZky5lx85lddxbNwBzoUm0gRbFD24G8IUVRh5Crf2bWMtZkhwyxS+rHtX3NF/io7zbf3wO7cIOk+Q3yQb1mCK/ZOleQS1qT"
    b"93WZalaUDpuaF1+qQErO5pCuTRv+9h4eHjP5Cl35zcbliwLGZrzO2zdzdI5jxOFRRM1XClhT4FVuXbpVzky9Mdc0mF9K7pZ3P60r"
    b"C9lptuyTn5qP55V5o0//5LxAynhuS26pxWeObHE7XmmLJTfqseBWt/Hlre67Qkz4BtjlW1hNeVBI1jchBH88NxP2Rzs+2fOfdQrZ"
    b"z2BObHZqX6Ub7AxqbMHZ5c6qDkBpsZq2uXAi2GLnFRiuWweQftpD71kb8uQ0vu7jfbn7MxDHKtUXZLvM86rz0n1HPAK/2Sun1K97"
    b"1L5x6UWIGENpgfOK/mkfR+xP11PsYcmVju6x7WbfdSe/8K7F2bmX0Gp7sileGPAdk9fWUdMvvFMMZs7bFYCxq5V7qtiK6i/Hn9b5"
    b"fnZ4P9m00Y6Mb2+y2wvWa5SZJ7Ur7mJrXs4M4ltnw+99sW13N67f3ZQg3QjqbSviaxS6ZPZPZ7j0QvyoM/2+xkVrl3MQkWLXxbBn"
    b"45ZOkIsIotfVnkt1gekAgTXKcx0eHpmcAWrHef9Z46iXvcL88g+Kca979/v9WXrIpPjXZz4Lj22TaHIywme+OI0AkIaUQ+vRMGKc"
    b"LhAPh3C0t1cCJP0PMqc+xb0Hys+ZoK++tKzMM+SYtc2HxIZzyAY4ggKflqaAmrfCsNGjwbkDGyAkdK52wBX6vqfIeGcQ4MsWvftd"
    b"CyYbsM0cT1lRiheXyNpg+A1b2MgJiNfIoS0LGCDjyxFBnbat9e5qsP+V9cGr+1YT+SqzW3wcp6/nPl4Gv6+lzaBDHDHcRmtB6kUL"
    b"2jigIXlgrtruFpxL9xgf2u935sn1NtNpDoRj463Hpm97uBu+zCxBIXEY9efkglMbdd3me95TOSlGHdKWZLla0/0KzvDm7K3/kvHs"
    b"ERe/yFpibxU256irpAMpVaqUW42zN829ayfdxcNVTdPsuoULSQXcaKCtVfovsr6w3eiTcUu/K3m2DTyqtOwhuipS30spTG1NQOau"
    b"1Kq63xrwrOFXEBIR/BRd8/33u/jRa0Z9zrkZ70hyeuobc+oz8nrvL+jXu5NOJIGAnN1SuURAYqWsE2nFBCLsik6lOXRdm7dcgghk"
    b"I/wla56p81lT/2rH+S8eOEagaCSwTM+JTdMc9rYgRPuqL5tVpKgcsT6Lp4g5FWSMH1f2H/s47t8U2xv93PEtmJOeDpa4/BKfHpdi"
    b"p9ZNqk0xby2u4attupMZUTxCeHemmkPR+Fv+vrW2yHc9Pfn2mTv+/5Ov+awNB/3xri8xt4GYdSWibUcUuDpDORY4ExfCtDbVo4ju"
    b"m3GTNX8FWY8eqNlyxf1xN6Y5ST7z0a/w9b6vjIVPDQi9VFDc4cDQu9prSMLPXUFcqYcyOob7hx1iGiP1xYCwf8j5mGuynFO3KODd"
    b"zBHAr+czOti39JZrDmWUOcFtvHTLpWutqBUA32aNs3IV7Azbf8iafGdnmiv06mcdXHaOmZ0BA0QgVQdlKrx0VlwQ3SFNS4UMlSPD"
    b"61e6TLPuWtTZX+eTNZ8+QuxP8ecRj4VvWIdEZz9L8ktxd2IZCaiUUJPs8KgcezJs7s51Eyusm5GUdzyHF/Kx+eOuz/2u5vjsFCe9"
    b"jDKX90XNgShpaEGl4zWdIohj/Sg2brQF6EPVgCf9eHloZwYvSaaQPKz/Q+bdA4Hyo0ZrxOG5WT/r+F4xBxPNaTHidqSuQ45uDNhi"
    b"sBP2uKLu9RZZ934VcJBm2P5RV3axTRyaP/YV+cghMNl2zsllUrxgjnTGHACMsChRW+2qxpFhlcgIJPFxv4vbJrhWj8cDjlpSJq7G"
    b"Tf5d3mctw9PPZMzk7c6Mymj2zY/p3WkPcizciKHZm42V52vvzADbmHUwZ3TqncfmdsrTIftTVsDI19/PD8+XOR160FDIuuJXg3wJ"
    b"hj3pjoaUZatIEfcbeUdTB3LYnVMmEcU/zu8jTmBPMunBB83GmXorvGIrCp9fugskeIkmq4gz1RpPup1fN6h5PyrwLQxq+6Y/kMcB"
    b"3auZ3Py1xmdM3Z/sTf6lV5brEs1caxJis8LSTlyyl+BNoGGAQtBAfqaZI1eXHXG8EOSWZEW6QKDf3/pn3GE4/Wl3MOA49/HYBFWU"
    b"tX0Y6D2b9A5/smqqFSiRYJKteoD0eOcF4xthJOPf9nX6Hsqb/T4Nsz8kr1qezfMjVpegvIF2o3oOrAPdrPVGGcTRiqB5uefRYyiw"
    b"/7TG9rlG4tVHJ/BZ5xDJyrDJu+XRxa0Ij/s1jkYPYkvdKAZD1JvIn4Ug3cp0FP/b2hYuyNv6oGHW13mQK6YF9XX+yIhLyIs1SSk4"
    b"6riauikzk90ed8HVRM3M+7f1zWfHLPksZvZVDs7Wrx7ILT8F3b0VA1r17g5Jt9e1/dCQ4UpYBxIcKjbyqj/WN8tY3h3RkvMeBseQ"
    b"POpx6NswwErrHI5jjYuacN90+brsOSkdjbpIVOPKfpfxzF+MNvmznvDZG2HUoy+6Rbhqc394F1IVz75XUYM1JrJ2zkTK6zggWuwO"
    b"wtt2o4J2gTw2TQv88e4mbPWU92aPlvGnxPDVcwATPJO2D26XXXq1uNXXHW9TfgaaW2JgMDomm4eVFGC6Mx/Nn2u05Xb01YfJn1za"
    b"ohC3+TNz4JWruuN9XJVZ0qxgYyfsswdlZs5OspKeq4HDFT1AkCz9IWfKJeefeaEPLtCI57xCecONwtxuixAIa/PYX+GK2vuEEMZu"
    b"tQ6dKkNChqajFE9VUiqjMJIOf/nMCx/9XVe/xBUjc45lQgoVAZe1jpZAEUj1VmaB4Vob1CrDtsolLNjDPZFiNdh+W6da+h89CpKP"
    b"/jdvMYDF5tHpHOUwTn4fOq1Ka9toDd1Kt17J1tZiJajdEMDukF1jYGcwKJepb3flrcc6Q5cfvC7+aY/e7DnJzVwTkTMeclA4nsSH"
    b"oj3sm/wObiG7KC9srntBdCFX2HANd/U1+F3WK+5f5C2aWeBmPk+bRaUur2THZEwfCahyLx+D87HZwxkD15rFqOIFi6QuRpG/5D3r"
    b"M7944K8+LThzV/BreUZgmyInpS/uDlZ0EVwDaEcwIdVUxGz3GGVfH3hhQe944OkjPN8aY8Y+aP6Kg2l11pfK1orCS+LphukwJ6vZ"
    b"4J44RGS+RfY6w2RMw7CajFzRm1f8V1Zgf8Vhl9jzu0zl5Q3M8kMqPAZHAmVRD2vYLRZXoGIeEF0bDtzx+NjeQry+kyjnf/PZv2Q+"
    b"Mb5TmOkH33CKKcjPGjJjeMH6p3lvibpqhWolG8IGP9arAxeVyYXzNjtOFy1iw68ToNJrzo+27/v5yan9ikeNdz/f36c8ize++yne"
    b"Pa6zH33C+BkrMr9yHE/stSSaZGfmoe227a4ycOomhAkkCyfL0IzcVDz+4fiPVm0Zp7TTG7jZee9x9ynPNN7Tr1jKi56ZMNJ0pz64"
    b"ee4zJrHkNl7qYwxi9vexe0qejAvK4kGJiRpPVyYlqw2yPz6uF/lMbGKHQaRkdSff9UEwvpMPHvWzX8XnHfvqUzZiz2HcOyB4j8cv"
    b"XCHJt+ZnXGMCbmzVEunuhXlBVUpPIVI6tAdg4Is2PCID3w/kYeebf+3DVz+ArxjaS45peVeFOt9BXVRuTuT2BQHbkZuDCij1d9e1"
    b"ATsqa67w2U7Bdia63frQX/fgo9fVJ8966vefu5OeZOXXdQ8veQh+fuNk65THSNicWt8npRDCiuwQbSP+FoNX0N3WACSrmbeFGOR/"
    b"s+6pzuUDk0znsHyHpe/UkZu/Q0QWDJOzj4A7MYNP09deQ+9DqtG3x0YfrA36sNLdCC9zjv/ffIerYyHpxKF7vX8vda4GPsdW9qB8"
    b"BDqQEyhcrI1HWd7AzN0XhmM2OXNMtDu0JTpfOieHf7l/c24P7MrpHEJLrpe3ON6FfsHyq1iaG3FJpbpf6RbOkxcRhI9gBBcHMqn7"
    b"uzBIra87KUqvOcceyOKPu7BwdJ5vcuqR97r+lz762H1u5XiBCgJU4qTkRCC4cCP4xxsnkhTMEIZGOBNETV06E/Mk/6/1LzlNfKqp"
    b"iZ+6l+kAz/roYWwMiwo6qcbsfySS1/ACvt6IGNjc0B1rq2u6v+wjDFDDLs/H23BBZWxH/bluHnjGd60nP3SqkXz++8SXCNisfXKF"
    b"J73w5KrO93HhCHHXWScyw1pMbX2oLmGXoPtU4cRd5uBOfNf4G2xNlh3f1Lh7BoO/7uM0g2TKRU85wX6K0brPfPDUA2zKmUx78vZd"
    b"lro9XplrrziIPSgnPe4cQiFIOQZX5+FeX2yXtwKRx5pmD+oPJd6msvn/47t8+lXMfsqDveis5bIUy8u16Y6HN4jGHjb5ORK90a+P"
    b"G7ENts4eXFcGxFCwa6NXb1D/8bw8i57m4o13ib4702y8iT//jKG8vNsF35BLPs7ZJd51ABwpPJ0HS9g2bb2vCC4i5SvnQG5qGNcQ"
    b"hbIexP68t8WT49mMb/Q5BySYanynGRg/6vGFUrTxZ86NoWAbM6VJy/RvWjAAFkUp/WG3w/gq1PuTkuwE6siKjeuz/7Yn33sxjb8H"
    b"fuTw3u7M8qBYeL6/oi8LhDr+ynFD3LJzcKudAU+wtL81O6XT9gkKnbeUJB8uf+rTZw/hH/bk2R/r9WyWuAGxmrEnSfD5yRb4fT06"
    b"wXhobMBtVwPyOtHQRoeq5NKuGfwKra0T9X42c/5iijG9zHlGNlM/MqN7mbkezXFeQHKx/lGqgHLmZGt/RVa0ZY6+cnqWgTXQra1V"
    b"2Xtiqfncuz9VeSA/xamne/cdT/yYt191N57WMtta3TawBO1UtAXJbaAZMH3CBRMibgWyIlWK0t/5aqd8f1n6Z7/JOb/kgGfHoA1O"
    b"u0doXUHEJQoUoIIOsBlUlvHeZ8Q0OWIwAFcrdON39A9yunh871Ns5z2Hh73OUPnCYq7YmLkNeydb12PTaHaHJucYrzrQQyzs4nsN"
    b"oY539DGLfz+n8uF87+X8K6cEY4SvlXEN8SDaJARjVrJHNbQ6XcOYPRWeGlx2h2FIoLK+1yHke8cf5E2zBrNpLsyve8hj8ztY22jQ"
    b"9vHowsSKjUuyf7/io09XHXgzR3Na20OPo0Hz9QA3/91DSB7t6DMG/76mJV7tz3rosGlzCOWAg3btc5PZQ2uzKO8oe+KEq0uwOjlg"
    b"gK1cgKzPf1jTENhTD2q39MH997z2ZfGXsLnHu8gfYdBg4sv2Rl8BF1Et4w7uKjmz1BiuxfrUHVM/tJnwm6866pNp9lO6zMZ4980X"
    b"zgMOLL1RLm3iDe0+ya4RF/hORpOhn1E8pRD19ny/K4okWtn+wF++xcWBxKf314BV229rWmKpGDeDI3hfq+B6D7YjIgXbQFJrfk8n"
    b"ubndYIGKdAJ5ViGeUA7E5t3mepbcfu7jF9b5hveWmAejzopq7a6OJ3Ev5RSfHvHRzbAQq9T5TUgV55OmRjx+dqMrjzwu7zascSB8"
    b"qdel9+M7U8vfeQ9YOL85NsPjdchC2gXkOtTvtnSiiN7N49OqEjGIShJ3h2hGB4aXH/bxybsZcV72bS9PC6YzhKWmy6W0w3UQq/U2"
    b"P3ottClvFSRfdWHdAq1Jk8WeK4JBgrX4v3sJBeUHZv7kfb7gFqmdwx5lZcem33dWT7c1d6W2aaVoYQMgF524YrgCkz7eaUGIWe+4"
    b"5bNuxB3vu/zpM068A3qKy41YESg/cDPyauPylz4fsx6WcxHSYpBpdAbwB6ZQyIZ8dAY1ehGbrtgRMprFt1oezPw9ruNNtvajXu0j"
    b"R/45N/S3GEG91B67sdH3FERm8GnELqczE/Bba9jqnf64ioY8xZK169GQttm7jZ97ey78Kf482tOpzmXUm+/YEJu5B0ScHQaC3wR6"
    b"BKj2ujQ2kLZ3ldHSXHL4tqtE2HjU5PkgXQ37F3mf/u7oC096c+JwTfG5CSfdR53zuscLOYBy5nukshIrVYKNyc3+zuhX/dZCYrJW"
    b"IOAoXJPtMXLb4S5A6IYqf97jjz7y03uZcDj45U+5r9zLfvExNWzea1wE+M0DWK9wOG2w1AdyjlbVZMR4JUZBlXdpvdBuUFl5/LLX"
    b"Xzz4l56ar+9mWS+ezpBQkHT3IphWOHA9fyS1VUS4G9OuhSYUwejiYCd+pdxlMY35X9YbXF3LrD84PM96nh+4H0vocFg42w5M5i60"
    b"aglE3q0HhaOtErqEbYw1kj4ovJHiGCppVbH+xt2Z1xuAceZ+1N5+4eB3nbRcaYto53lMZF12Lo1qWFGZiBRRDjsArhEXjtZX+uZB"
    b"ygwdGS6/Nt910hxfgk6MmXnf9N9LDF3FZ1/dP5T7nGABzWBr0hORjOmMc96YJO7btEK2heirHQRB1LcYD5IG5jLbceIhjva5fMaW"
    b"lzwgOseS5ONgHi6tCNrGeXWgtG1J8pCyjuLdOVhBbVXkF4bSVZqU6v9Jzm92BPvqW4cRCRk1GLbl3R0voIQIPmKjYh5mFtco+Rjo"
    b"zR7IyZyPnf03ftDdZafYK30/AR/8HdeON2/8x8urr4E3s4Y4yHfchEVWv2/w5DxCwYiK7mvCyxBfoLtozW9qZFVBfgsCP6yvH334"
    b"2ycXKgvZNyzxUh8Mz2lxwOeVvNgmtqlXGX6VwXu5uu7EQ6VtHTWZUPpD02NVG/H7tzehAvZUO5Q3Tzw+6js4oF9rRj7qVt98HDqy"
    b"57j9duWuIrtRUZUSzFgX985dVpHz0WIE2Dhf1zjSFt11pQTlr3JHzFA8+22/+DjC8g7oeZFseQFPXnuJMEOxwk00Ajm17FJWJOlY"
    b"hFLJbbcHSF7FaC3/vqfzm/jCjJ+z6tRJ3xQvsdeZIpgY9I1v4aDzLUry97y/J2LgQN5d4QEfWaGKsauGHgJSMOJf17jYszn2N/XT"
    b"6N/sJrMxllIKwidWtWm5rXow7rJWWj0WD2WcXqtzMrAwm8REPPT7pvxfyCwfJwt+y3nesPm9pDqs9puIlw326IOPpul9a0uK9oUP"
    b"suos+qXghyNqEjPV/vWNTH0GkokL/OavLmG0pvn6LNzdANU7eIUJSe3tLlG/8iBESxHZrSO87GuVZk/i6li0w7ezfHgjzp3iRdN9"
    b"nfhBwdNmcm98InL2B8g9lA/Rag/BuOpjBCZq56uHbjQTrmgcp8rhfBlvzXrb8em3t79wRKaaR2TxtbrFNnhzcJLkMNaiDBAHrtXo"
    b"bZWiuE4Kw8scBz4DQSGZj57gb/LGkpp32zD1GLlP63Kf3MA99Ja3otvZ7ilNdh/2ftntQLINxWHDbe+t7PTw2gXyRkDj8QpHq9uF"
    b"2L7jpC//4p2r+gsuYzezPG0vx4EJHMRbCfBpJOpOpEgFq1Z6eLmpt+AONAB/vwXSfv8m7z/1iK81Ewunhya+Ph/CqCV47MgUSYca"
    b"wc5UVelU5pwlA2DSyI9GgLAdhCsOSrzdhTmPD4yYqQNHeZdgkmO/6cvmp3i6wh9L4VQYcZVw+3BDqejtcS2j3MDgwMKlnEVReZ8A"
    b"ho3R/9PagEnOqDM/4jC2/LO/hnOz3lbMDR7pjyN0bFZwqlsjIoCUvjvbhuOmZAHJ0ali4LrGsuZv2UsM+Ysv+GPs2rfmmiGz60Ix"
    b"cQ0ClNpVkR3UslWFdar7o5++3sOczuKCBVlXGX331+b+ITbY1UEOvMTO1REXTHM8fsodkZa4DEw4rKM9sevW9zI3YN3jukDRkG1C"
    b"RY6zBe5OjQVXzask3v0fzniuEZp67E16YLQd92/5i8VGUpv52zijebrvZRwpZMG9I6C7H4wCTblmR9wxMNpe2lrN0s0xarp/3ffR"
    b"RgY/525kY87/6l2i+Zveszm5jAkYQbdiBuGmyxT0jQhvVyqvTCGGRDHL/lXuhBMefj5ihmc98Ft9yRL4xKM5bzY+4BpGzofGhgeO"
    b"JR73HiY9kMRlPNwPcmJVdbYa/OsBg76vfckVPP1z0I1HXyv9w29tlZk/EGDiwWe4LA/wAJzovvdgVQis3ecO0IaJgDRska9BsQ2+"
    b"nfnXOl85El9zlV45GduFi6g/FCrD/Fiz2bCMM1GvfQoxqpMZGGAT1nkK2UkO1u79ve7qJeftFGY5cfo/YpjZu1/5gv3QeFbPg6YN"
    b"h8COdwbsdcjqctShPZo/9Kr3GiJZ3ZsLzKPdGfb09/fUP/sIPHOB7xjkDQO+6+jHSzhm5k1Q7oZkZW98WyYO72kUv7TCOT9vNVim"
    b"KvZhXZoGbe+rwTp9O9cFf0x1BfUyr/YXXvqLX93GxqxPsrXEahDdmz1e3A/Gbn/FgnQfP+BNR97vHVj6pbrTCuL26/rfchq/1GuQ"
    b"NLnwOI6OWddlSx/uZWjvfSe6wmV5cBS7sg/3PdWLmxWkB7qW/3bOn3pjqj38NZ4QztEhglAE1mrYvLy1G0l0IXsoguMFa9Q6QKLs"
    b"yu4QPScCY8fhxW9r/G1PlwhUG32lCEiExnUcjYAssTScB43swZh5vSrrrXihHRCL4Ds3wqTStX+V9+nv/VbDhDvz5wfWydZ92/XC"
    b"7sxnt3KQMsE934NbDPeP2xUypKOeeMlWVZHf7s9XT4wfMPRi/gp87ruhr4kAvgDOfbc2yuFRtbjUJzTiIZkZiFK86jPDvqS3jZ1A"
    b"39Znyx9zcJ7Y79nHAfTAz9rVQv5ZB9LYzGXfIX3BH6BuRxfRnVRFOqVgl+MK6AzV9PgT/+gKWHa83Izg+1qHKR5mQ08+TjZjCJ0C"
    b"3jDLgjzxufZGBGpRelxZXHPvu/BEODcnyi7ZQUJILoESFcVjcKPmjkoG3+/r1BN/9itGu+cx9ObZG+QtR/1CcVpyf67arAWAhnWw"
    b"34a1F6kVop1MzvTBXWZkWx3uOn//KJyyK/7e42dMCDL7qeffmx+3SD3P/LvDjd3ikpbI9DrD1QJLgFpBXcaQCKPvwdOpMh94EBja"
    b"KUi+rzV46j3gyUuZuNjer7VbxG3OiRxgu/ZxRYijQT0ylXvYPU4+frWCx6VRxUuWD+19reA3Lnjnhb72J/rMk/235nqpo59ww6ds"
    b"tiWFm98nZcfrZVEz990IYFCP1rZWRZQcmbBbvXgY8eNbPHXugfSHD75wKI+UOcc1T/nNdzLxAA7JFaq359GFq0JZWUVeYEJYuT0N"
    b"21hR7e7xHj9d4mrPPpZTLcSUE2xP9ri3U49T7TVuQcDzedKX5MikwTEBZJXP8Hq/ruFQZ8/AyXpIq3MC3/CdvXPMZv3tDJ/5pXLK"
    b"C/tgN/Ucme3LdIZvmEbczBxA0xLCa7rBOXATOGhnCY7tx3TjSu0gJLbfHIV9awbnNgGBb+v7eY7cPIf41fcmjnONBG7qzdFT6AQy"
    b"NbGtbbiGgCzsci0uQhYbjuRAHcxM0p0N8o/yPvsL/8KXY7uvFkDE6iLbhSId8fN5xKS+YZNNhRHAA8bLpm9DPDx1Mrvp4eBbnfpr"
    b"TqH+4Gt98qfmmWncm67F5r4y2BEhVqsOSjEwb3j1BGb2ncbzfSTdhNQ5nEj/bGZAtj/Apv1vMr/6MgQWUk7zE8Z9XvqWScYc97/g"
    b"ZnNYw2Ju9bHgBdfgrt3JM70Oi4QhQuKqrWq84vsq/da749d9hlTEn3oRTXXbH3O/X3xOcvEDCbqto6RTwRPU0+y5gzy0jBMwPVEW"
    b"dwbp8sEbKLaC9uti++3+Tn07nnnzTyz1Sz4RP1Jf+o7JDhHP9L3Rplt/uF9PvFvZK4yDOaFd6Rubo7fAFWrjaTb8z7ISx8affWJ+"
    b"zSfSSw+W2zU4P8Bq12j2BrWPawsGI+gmQpzhuk0qr6Fd6o6aR6fW3/YUouvTc+bx6Gva+GP0De4fdTf4NO/ktY5Nn2POgsNih62j"
    b"gwwh8zoA+tCuj4sT1Z2YpJTt8kaCO59YJf6d/7a2bqoj++rn9MU1nPwf/xu3uVvmO3aP+qzuHbbW4EYow1uRtIUIX4sy9HYslJj8"
    b"WlyTB/M6fKupHHzr2QvrGQvynn7kM7+92MqJc7+kLnhxSUzJPCFWJLy7jv/jfZ14IZHYPbLeBlC/Eda7HDR024UI8vLL+pqTFfTP"
    b"Pn6vcUPaWDAXkzenI92mLPDYkoUScUijuOyNM4f9sRrSHhJPCQOAuR/8cl5AOeG/rzWNGLz68tPf9Cm39A70LkmRCgV70jkkwvbQ"
    b"bXNHKRzl1oFzKb2AGbzdCMH5dcjQ/yTzq2binWfRLuXT1/X1RhyUQTc5NrD2RMcR4r5/nA5epMH7PV9XHMftjd6Vf5b30b9mqodt"
    b"pt4voxxvOa10xjwoYeN7J94/dJzCkOwK1vu2DimEA3WPF6LHynOzOsFiVSj/Bzn7d84If50VJ38e4rwVVmmACakeskGrkblWahXA"
    b"kBS2FY+x3bPDkHow/7cMSN5MvYfe1iJc5ny6mKTtnbigmIjyqyHaMTRkWHT6uN3pnSyIkS5qsMgo2bbtfpMz+hLqsxfeW+xOuM7X"
    b"G0j1CyLZKg8Pt8CLLJXwo8GTxY6ryOai5HIQo758sVv3m98AmZcp7vDs8Qy868CXnqzwjFzYB1oDJwxNb0dNGg6F01CXRwS4O0AG"
    b"6R1cQek67nFyJTzgb+8I8Fm8PllTf7k3f2y65w83+63GnNjNfjaFhOC9rTqftHVwK0Q9XSnkJfSNhLms98l1zQFXlu8ZT+m/yUam"
    b"Ghbvg1c06ozuVxxozcUQWKclZHxtErkJaM9r6AuhxzfV6C5F69peLkl4shaYIl9B777fJhx9Lpd+nR25n2I3U2z5I27dL1ypcK62"
    b"JREDwkIlAwijcqSL1/TapvKF8rA6gmamk3u6TVTBVUn9G7b+wgtT3mjUvZ95+k/u1KQXP3D+C25Z/MCCmrkyq7ZKN/bGP4usr+yN"
    b"dXHihPVlR7CsJz8Qj3hoR8nopEZ759rOGOk5B+/+7LmWvcxOf8Mui59EYujcg2J1R+Cky5TdZvDYc3ZLgfMaP66ijm2VVhTNFYjc"
    b"M/m8Rt/3eeagPXmleVZ8cTffz3bJfSRzrS5RVccrIniuA9Wlfb9sHG/EpSJxwZLYb1YlXKnxBc1q3vmW+1h4b+89e561Gk/cstxb"
    b"HpvFaRnVEpZrkr0bJbeeLxmYbjlTF0bQre4eB+O6ie8BasHv9ehLT/o5/zn1UAusZ25i6gfWvNWgHIf5qTi7HD+ttQRgGWINoaud"
    b"D+N5vdtaexw9huT24PBMHQtUsX73e5e5oz/5uYsJ6pf+CLHv2r5rHu4dbh1ZR0Xv5knZ0mgM72Ixd7frK4ii3Pmou+zPe/kyP/zH"
    b"ni9LbpDklhG4e2TgqVvmC6OBAGOc6dE2IbtVZIw7z7fhpcksDXGB9f3+y54u87p/jp8sdUsMPF9ckt8J9x3UmNotLBqRUnvqvg5Y"
    b"gDnYTEkGDJwHRg7gesPhv+zrJwfwY/7Y1A/mvf6exGYgamBSvqLhc0hSZS+xtcvbD+NGpuAdjADn0J/9PXbOzoDk0D/LGnH1x1z4"
    b"8c48e00stFRj7imA74pLbd9yDtFG7ybxZIMpNsmuV4FsGCpk0HQyteJ9g5BA8fP5fc5+/Di795rHYvadWYDYphvk2rYDSbfK9r7L"
    b"W4LTOJozfEsnd3ps2eOzwE4C+8t5TX3Smmf9wujD/t//93/+PyHFyXsnuAQA"
)
NORMAL_MANIFEST_SOURCE_EDITS = json.loads("[[\"import stat\\n\",\"import stat\\nimport struct\\n\"],[\"    _keys(normal, (\\\"report\\\", \\\"manifest\\\", \\\"base_commit\\\"), \\\"complete normal generation custody required\\\")\",\"    _keys(normal, (\\\"report\\\", \\\"manifest\\\", \\\"binary_manifest\\\", \\\"base_commit\\\"),\\n          \\\"complete normal generation custody required\\\")\"],[\"    for key in (\\\"report\\\", \\\"manifest\\\"):\\n\",\"    for key in (\\\"report\\\", \\\"manifest\\\", \\\"binary_manifest\\\"):\\n\"],[\"    manifest_raw = capture.read(selected[\\\"manifest\\\"][\\\"path\\\"])\\n    require(pin(raw) == selected[\\\"report\\\"][\\\"pin\\\"]\\n            and pin(manifest_raw) == selected[\\\"manifest\\\"][\\\"pin\\\"],\",\"    manifest_raw = capture.read(selected[\\\"manifest\\\"][\\\"path\\\"])\\n    binary_raw = capture.read(selected[\\\"binary_manifest\\\"][\\\"path\\\"])\\n    require(pin(raw) == selected[\\\"report\\\"][\\\"pin\\\"]\\n            and pin(manifest_raw) == selected[\\\"manifest\\\"][\\\"pin\\\"]\\n            and pin(binary_raw) == selected[\\\"binary_manifest\\\"][\\\"pin\\\"],\"],[\"            and record[\\\"source_manifest\\\"] == pin(manifest_raw)\\n\",\"            and record[\\\"source_manifest\\\"] == pin(binary_raw)\\n\"],[\"    require(manifest == native, \\\"complete normal-preparation native manifest differs\\\")\\n\",\"    require(manifest == native and len(native) == 1913,\\n            \\\"complete normal-preparation native manifest differs\\\")\\n    files = binding[\\\"source\\\"][\\\"native_files\\\"]\\n    require(set(files) == set(native)\\n            and all(files[name][\\\"sha256\\\"] == digest for name, digest in native.items()),\\n            \\\"normal-preparation source pins differ from the actual native map\\\")\\n    expected_binary = b\\\"HIASXM01\\\" + struct.pack(\\\"<3Q\\\", len(native), 1, 0) + b\\\"\\\".join(\\n        struct.pack(\\\"<2Q\\\", len(name.encode(\\\"ascii\\\")), files[name][\\\"bytes\\\"]) +\\n        bytes.fromhex(digest) + name.encode(\\\"ascii\\\") for name, digest in sorted(native.items()))\\n    require(binary_raw == expected_binary\\n            and record[\\\"source_bytes\\\"] == sum(files[name][\\\"bytes\\\"] for name in native),\\n            \\\"complete normal-preparation binary manifest differs\\\")\\n\"]]")


# Complete 1923-domain reader successor, inverted before the retained manifest fix.
CURRENT_DOMAIN_READER_EDITS = (('"""Complete fixed-data admission and retained-reader selection for current1913.\n'
  '\n'
  'A public caller cannot supply a registry, expected pin, or Python adapter.\n'
  'REGISTRY is populated only by a reviewed source successor. The data validators\n',
  '"""Complete fixed-data admission for separately registered source domains.\n'
  '\n'
  'A public caller cannot supply a registry, expected pin, or Python adapter.\n'
  'REGISTRY is populated only by a reviewed source successor. The data validators\n'),
 ('SELF = "tools/hia_current_composition_ordinary_binding.py"\n'
  'SOURCE_PROFILE = "native-current-composition-1913-v1"\n'
  'INPUT_PROFILE = "current-composition-1913-post-release-and-publication-v1"\n'
  'SCHEMA = "hepta.hia.current-composition-ordinary-binding.v1"\n'
  'AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"\n'
  'CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"\n',
  'SELF = "tools/hia_current_composition_ordinary_binding.py"\n'
  'SOURCE_PROFILE = "native-current-composition-1913-v1"\n'
  'INPUT_PROFILE = "current-composition-1913-post-release-and-publication-v1"\n'
  'CURRENT_SOURCE_PROFILE = "native-current-composition-1923-v1"\n'
  'CURRENT_INPUT_PROFILE = "current-composition-1923-post-release-and-publication-v1"\n'
  'SOURCE_DOMAINS = MappingProxyType({\n'
  '    "native-current-composition-1913-v1": (\n'
  '        "current-composition-1913-post-release-and-publication-v1", 1913, 1912,\n'
  '        114992, "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"),\n'
  '    "native-current-composition-1923-v1": (\n'
  '        "current-composition-1923-post-release-and-publication-v1", 1923, 1922,\n'
  '        115699, "2469ad538c9f9f981e0dd2521fc2b37693f9d342cb49fe9542f9bde96d56659f"),\n'
  '})\n'
  'SCHEMA = "hepta.hia.current-composition-ordinary-binding.v1"\n'
  'AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"\n'
  'CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"\n'),
 ('REPLAY = "tools/hia_current_constructor_component_replay.py"\n'
  'REPLAY_PIN = {"bytes": 57887,\n'
  '    "sha256": "a3f98b0b68fb784be478a448299b688d65d42c4272150057c2d98c37c38298d2"}\n'
  'REGISTRY = MappingProxyType({SOURCE_PROFILE: None})\n'
  'EXECUTED_SOURCE = Path(__file__).read_bytes()\n'
  'VALIDATOR_MODULE = "tools.hia_release_contract"\n'
  'VALIDATOR_ENTRY = "validate_release_contract"\n',
  'REPLAY = "tools/hia_current_constructor_component_replay.py"\n'
  'REPLAY_PIN = {"bytes": 57887,\n'
  '    "sha256": "a3f98b0b68fb784be478a448299b688d65d42c4272150057c2d98c37c38298d2"}\n'
  'REGISTRY = MappingProxyType({SOURCE_PROFILE: None, CURRENT_SOURCE_PROFILE: None})\n'
  'EXECUTED_SOURCE = Path(__file__).read_bytes()\n'
  'VALIDATOR_MODULE = "tools.hia_release_contract"\n'
  'VALIDATOR_ENTRY = "validate_release_contract"\n'),
 ('    require(type(value) is dict and set(value) == set(expected), message)\n'
  '\n'
  '\n'
  'def registry(profile):\n'
  '    require(type(profile) is str and profile == SOURCE_PROFILE\n'
  '            == "native-current-composition-1913-v1", "unknown source profile")\n'
  '    declarations = [node for node in ast.parse(EXECUTED_SOURCE).body\n'
  '                    if isinstance(node, ast.Assign) and len(node.targets) == 1\n'
  '                    and isinstance(node.targets[0], ast.Name)\n',
  '    require(type(value) is dict and set(value) == set(expected), message)\n'
  '\n'
  '\n'
  'def profile_domain(profile):\n'
  '    """Select a complete source-fixed domain, never caller-supplied counts."""\n'
  '    declarations = [node for node in ast.parse(EXECUTED_SOURCE).body\n'
  '                    if isinstance(node, ast.Assign) and len(node.targets) == 1\n'
  '                    and isinstance(node.targets[0], ast.Name)\n'
  '                    and node.targets[0].id == "SOURCE_DOMAINS"]\n'
  '    require(len(declarations) == 1, "executing source domain declaration differs")\n'
  '    node = declarations[0].value\n'
  '    require(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)\n'
  '            and node.func.id == "MappingProxyType" and len(node.args) == 1\n'
  '            and not node.keywords and isinstance(node.args[0], ast.Dict),\n'
  '            "executing source domain wrapper differs")\n'
  '    literal = ast.literal_eval(node.args[0])\n'
  '    require(type(SOURCE_DOMAINS) is MappingProxyType and SOURCE_DOMAINS == literal,\n'
  '            "loaded source domains differ from the executing source literal")\n'
  '    require(type(profile) is str and profile in literal, "unknown source profile")\n'
  '    selected = literal[profile]\n'
  '    require(type(selected) is tuple and len(selected) == 5\n'
  '            and type(selected[0]) is str\n'
  '            and all(type(value) is int for value in selected[1:4])\n'
  '            and selected[1] == selected[2] + 1, "closed source domain differs")\n'
  '    positive(selected[1]); positive(selected[2]); positive(selected[3]); digest(selected[4])\n'
  '    return selected\n'
  '\n'
  '\n'
  'def authority_pin(profile):\n'
  '    selected = profile_domain(profile)\n'
  '    return {"bytes": selected[3], "sha256": selected[4]}\n'
  '\n'
  '\n'
  'def registry(profile):\n'
  '    profile_domain(profile)\n'
  '    declarations = [node for node in ast.parse(EXECUTED_SOURCE).body\n'
  '                    if isinstance(node, ast.Assign) and len(node.targets) == 1\n'
  '                    and isinstance(node.targets[0], ast.Name)\n'),
 ('            and not node.keywords and isinstance(node.args[0], ast.Dict),\n'
  '            "executing source registry wrapper differs")\n'
  '    table = node.args[0]\n'
  '    require(len(table.keys) == len(table.values) == 1\n'
  '            and isinstance(table.keys[0], ast.Name) and table.keys[0].id == "SOURCE_PROFILE",\n'
  '            "executing source registry profile differs")\n'
  '    literal = {SOURCE_PROFILE: ast.literal_eval(table.values[0])}\n'
  '    require(type(REGISTRY) is MappingProxyType and REGISTRY == literal,\n'
  '            "loaded registry differs from its executing source literal")\n'
  '    value = REGISTRY[profile]\n',
  '            and not node.keywords and isinstance(node.args[0], ast.Dict),\n'
  '            "executing source registry wrapper differs")\n'
  '    table = node.args[0]\n'
  '    names = {"SOURCE_PROFILE": "native-current-composition-1913-v1",\n'
  '             "CURRENT_SOURCE_PROFILE": "native-current-composition-1923-v1"}\n'
  '    require(SOURCE_PROFILE == names["SOURCE_PROFILE"]\n'
  '            and CURRENT_SOURCE_PROFILE == names["CURRENT_SOURCE_PROFILE"]\n'
  '            and len(table.keys) == len(table.values) == len(names)\n'
  '            and all(isinstance(key, ast.Name) and key.id in names for key in table.keys)\n'
  '            and {key.id for key in table.keys} == set(names),\n'
  '            "executing source registry profile differs")\n'
  '    literal = {names[key.id]: ast.literal_eval(value)\n'
  '               for key, value in zip(table.keys, table.values, strict=True)}\n'
  '    require(type(REGISTRY) is MappingProxyType and REGISTRY == literal,\n'
  '            "loaded registry differs from its executing source literal")\n'
  '    value = REGISTRY[profile]\n'),
 ('    _keys(value, ("schema", "source_profile", "input_profile", "supplier", "source",\n'
  '                  "locations", "relations", "physical", "adapters", "views", "claims"),\n'
  '          "closed registry fields required")\n'
  '    require(value["schema"] == SCHEMA and value["source_profile"] == SOURCE_PROFILE\n'
  '            and value["input_profile"] == INPUT_PROFILE, "cross-profile registry")\n'
  '    _keys(value["claims"], FALSE_CLAIMS, "closed false-claim set required")\n'
  '    require(all(value["claims"][name] is False for name in FALSE_CLAIMS), "registry cannot grant a '
  'qualification")\n'
  '    selected = value["supplier"]\n'
  '    _keys(selected, ("profile", "source", "inputs", "native_sources", "cold_sources",\n'
  '                     "whole_source_files", "source_profile", "package_members",\n'
  '                     "post_schema", "publication_schema"), "closed supplier descriptor required")\n'
  '    require(selected["profile"] == INPUT_PROFILE and selected["source_profile"] == SOURCE_PROFILE\n'
  '            and type(selected["native_sources"]) is int and selected["native_sources"] == 1913\n'
  '            and type(selected["cold_sources"]) is int and selected["cold_sources"] == 1912,\n'
  '            "exact 1913/1912 supplier domain required")\n'
  '    _keys(selected["source"], ("commit", "tree"), "supplier source identity required")\n'
  '    for raw in selected["source"].values():\n'
  '        digest(raw, 40)\n',
  '    _keys(value, ("schema", "source_profile", "input_profile", "supplier", "source",\n'
  '                  "locations", "relations", "physical", "adapters", "views", "claims"),\n'
  '          "closed registry fields required")\n'
  '    profile = value["source_profile"]\n'
  '    input_profile, native_count, cold_count, _, _ = profile_domain(profile)\n'
  '    expected_authority = authority_pin(profile)\n'
  '    require(value["schema"] == SCHEMA and value["input_profile"] == input_profile,\n'
  '            "cross-profile registry")\n'
  '    _keys(value["claims"], FALSE_CLAIMS, "closed false-claim set required")\n'
  '    require(all(value["claims"][name] is False for name in FALSE_CLAIMS), "registry cannot grant a '
  'qualification")\n'
  '    selected = value["supplier"]\n'
  '    _keys(selected, ("profile", "source", "inputs", "native_sources", "cold_sources",\n'
  '                     "whole_source_files", "source_profile", "package_members",\n'
  '                     "post_schema", "publication_schema"), "closed supplier descriptor required")\n'
  '    require(selected["profile"] == input_profile and selected["source_profile"] == profile\n'
  '            and type(selected["native_sources"]) is int and selected["native_sources"] == native_count\n'
  '            and type(selected["cold_sources"]) is int and selected["cold_sources"] == cold_count,\n'
  '            "exact selected supplier domain required")\n'
  '    _keys(selected["source"], ("commit", "tree"), "supplier source identity required")\n'
  '    for raw in selected["source"].values():\n'
  '        digest(raw, 40)\n'),
 ('            "closed actual report schemas required")\n'
  '    source = value["source"]\n'
  '    _keys(source, ("authority", "contract", "native_files", "host_inputs"), "closed source descriptor '
  'required")\n'
  '    require(source["authority"] == AUTHORITY_PIN, "complete 1913 authority differs")\n'
  '    checked_pin(source["contract"])\n'
  '    require(type(source["native_files"]) is dict and len(source["native_files"]) == 1913\n'
  '            and CONTRACT in source["native_files"] and AUTHORITY in source["native_files"]\n'
  '            and source["native_files"][AUTHORITY] == AUTHORITY_PIN\n'
  '            and source["native_files"][CONTRACT] == source["contract"],\n'
  '            "complete current native source pins required")\n'
  '    for name, expected in source["native_files"].items():\n',
  '            "closed actual report schemas required")\n'
  '    source = value["source"]\n'
  '    _keys(source, ("authority", "contract", "native_files", "host_inputs"), "closed source descriptor '
  'required")\n'
  '    require(source["authority"] == expected_authority, "complete selected authority differs")\n'
  '    checked_pin(source["contract"])\n'
  '    require(type(source["native_files"]) is dict and len(source["native_files"]) == native_count\n'
  '            and CONTRACT in source["native_files"] and AUTHORITY in source["native_files"]\n'
  '            and source["native_files"][AUTHORITY] == expected_authority\n'
  '            and source["native_files"][CONTRACT] == source["contract"],\n'
  '            "complete current native source pins required")\n'
  '    for name, expected in source["native_files"].items():\n'),
 ('            self.closed = True\n'
  '\n'
  '\n'
  'def current_native_map(capture, source, code):\n'
  '    authority_raw = capture.read(AUTHORITY)\n'
  '    require(pin(authority_raw) == AUTHORITY_PIN, "actual authority differs")\n'
  '    authority = document(authority_raw)\n'
  '    _keys(authority, ("schema", "paths"), "closed native authority required")\n'
  '    names = authority["paths"]\n'
  '    require(type(names) is list and len(names) == len(set(names)) == 1913\n'
  '            and set(names) == set(source["native_files"]), "complete native membership differs")\n'
  '    contract_raw = capture.read(CONTRACT)\n'
  '    normal_validator = code.function(VALIDATOR_MODULE, VALIDATOR_ENTRY)\n',
  '            self.closed = True\n'
  '\n'
  '\n'
  'def current_native_map(capture, source, code, *, profile=SOURCE_PROFILE):\n'
  '    _, native_count, cold_count, _, _ = profile_domain(profile)\n'
  '    authority_raw = capture.read(AUTHORITY)\n'
  '    require(pin(authority_raw) == authority_pin(profile), "actual authority differs")\n'
  '    authority = document(authority_raw)\n'
  '    _keys(authority, ("schema", "paths"), "closed native authority required")\n'
  '    names = authority["paths"]\n'
  '    require(type(names) is list and len(names) == len(set(names)) == native_count\n'
  '            and set(names) == set(source["native_files"]), "complete native membership differs")\n'
  '    contract_raw = capture.read(CONTRACT)\n'
  '    normal_validator = code.function(VALIDATOR_MODULE, VALIDATOR_ENTRY)\n'),
 ('            and pin(contract_raw) == source["contract"],\n'
  '            "normal release validator does not describe actual current bytes")\n'
  '    files = contract["source_identity"]["files"]\n'
  '    require(type(files) is dict and len(files) == 1912 and CONTRACT not in files\n'
  '            and set(names) == set(files) | {CONTRACT}, "exact cold/authority distinction differs")\n'
  '    actual = {name: pin(capture.read(name))["sha256"] for name in names}\n'
  '    require({name: digest for name, digest in actual.items() if name != CONTRACT} == files\n',
  '            and pin(contract_raw) == source["contract"],\n'
  '            "normal release validator does not describe actual current bytes")\n'
  '    files = contract["source_identity"]["files"]\n'
  '    require(type(files) is dict and len(files) == cold_count and CONTRACT not in files\n'
  '            and set(names) == set(files) | {CONTRACT}, "exact cold/authority distinction differs")\n'
  '    actual = {name: pin(capture.read(name))["sha256"] for name in names}\n'
  '    require({name: digest for name, digest in actual.items() if name != CONTRACT} == files\n'),
 ('\n'
  '\n'
  'def selected_supplier(selected):\n'
  '    frozen = canonical(selected)\n'
  '    def obtain(profile):\n'
  '        require(type(profile) is str and profile == INPUT_PROFILE, "unknown supplier profile")\n'
  '        require(canonical(selected) == frozen, "fixed supplier changed during admission")\n'
  '        return deepcopy(selected)\n'
  '    return obtain\n',
  '\n'
  '\n'
  'def selected_supplier(selected):\n'
  '    input_profile = profile_domain(selected["source_profile"])[0]\n'
  '    require(selected["profile"] == input_profile, "cross-profile supplier selection")\n'
  '    frozen = canonical(selected)\n'
  '    def obtain(profile):\n'
  '        require(type(profile) is str and profile == input_profile, "unknown supplier profile")\n'
  '        require(canonical(selected) == frozen, "fixed supplier changed during admission")\n'
  '        return deepcopy(selected)\n'
  '    return obtain\n'),
 ('def admit_supplier(binding, args, capture, code):\n'
  '    """Run complete original 1889 full-chain predicates with an explicit new subject."""\n'
  '    validate_registry(binding)\n'
  '    require(getattr(args, "native_input_profile", None) == INPUT_PROFILE, "wrong supplier input '
  'selection")\n'
  '    selected = deepcopy(binding["supplier"])\n'
  '    source = deepcopy(binding["source"])\n'
  '    before = canonical(binding)\n'
  '    native, contract = current_native_map(capture, source, code)\n'
  '    check_normal_generation(binding, capture, native)\n'
  '    for name, relation in binding["relations"].items():\n'
  '        raw = capture.read(name)\n',
  'def admit_supplier(binding, args, capture, code):\n'
  '    """Run complete original 1889 full-chain predicates with an explicit new subject."""\n'
  '    validate_registry(binding)\n'
  '    profile = binding["source_profile"]\n'
  '    input_profile, native_count, cold_count, _, _ = profile_domain(profile)\n'
  '    expected_authority = authority_pin(profile)\n'
  '    require(getattr(args, "native_input_profile", None) == input_profile, "wrong supplier input '
  'selection")\n'
  '    selected = deepcopy(binding["supplier"])\n'
  '    source = deepcopy(binding["source"])\n'
  '    before = canonical(binding)\n'
  '    native, contract = current_native_map(capture, source, code, profile=profile)\n'
  '    check_normal_generation(binding, capture, native)\n'
  '    for name, relation in binding["relations"].items():\n'
  '        raw = capture.read(name)\n'),
 ('        # The original checker supplies its actual Capture-based reader.\n'
  '        require(all(pin(read(name)) == expected for name, expected in source["native_files"].items()),\n'
  '                "retained checker callback differs from complete actual current source")\n'
  '        require(pin(read(AUTHORITY)) == AUTHORITY_PIN, "retained checker authority callback differs")\n'
  '        return dict(native), deepcopy(contract)\n'
  '    scope = retained_programs(capture.read(REPLAY), {\n'
  '        "__builtins__": __builtins__, "Path": Path, "ROOT": capture.root,\n'
  '        "json": SimpleNamespace(loads=document), "pin": pin, "require": require,\n'
  '        "UNIFIED_INPUT_PROFILE": INPUT_PROFILE, "COLD_CHECKS": COLD_CHECKS,\n'
  '        "_supplier_profile": selected_supplier(selected),\n'
  '        "generation": SimpleNamespace(unified_native_source_map=native_map)})\n'
  '    failure = None\n'
  '    try:\n'
  '        result = scope["_check_unified_inputs"](args, capture.read, pin)\n'
  '        scope["check_provenance"](result[3], result[2], native_contract={\n'
  '            "authority_paths": 1913, "source_files": 1912, "source_profile": SOURCE_PROFILE,\n'
  '            "normal_source_domain_check_passed": True})\n'
  '        require(canonical(binding) == before, "registry changed during complete supplier admission")\n'
  '        return result\n',
  '        # The original checker supplies its actual Capture-based reader.\n'
  '        require(all(pin(read(name)) == expected for name, expected in source["native_files"].items()),\n'
  '                "retained checker callback differs from complete actual current source")\n'
  '        require(pin(read(AUTHORITY)) == expected_authority, "retained checker authority callback '
  'differs")\n'
  '        return dict(native), deepcopy(contract)\n'
  '    scope = retained_programs(capture.read(REPLAY), {\n'
  '        "__builtins__": __builtins__, "Path": Path, "ROOT": capture.root,\n'
  '        "json": SimpleNamespace(loads=document), "pin": pin, "require": require,\n'
  '        "UNIFIED_INPUT_PROFILE": input_profile, "COLD_CHECKS": COLD_CHECKS,\n'
  '        "_supplier_profile": selected_supplier(selected),\n'
  '        "generation": SimpleNamespace(unified_native_source_map=native_map)})\n'
  '    failure = None\n'
  '    try:\n'
  '        result = scope["_check_unified_inputs"](args, capture.read, pin)\n'
  '        scope["check_provenance"](result[3], result[2], native_contract={\n'
  '            "authority_paths": native_count, "source_files": cold_count, "source_profile": profile,\n'
  '            "normal_source_domain_check_passed": True})\n'
  '        require(canonical(binding) == before, "registry changed during complete supplier admission")\n'
  '        return result\n'),
 ('\n'
  'def check_normal_generation(binding, capture, native):\n'
  '    """Consume actual normal preparation, separately from a qualification."""\n'
  '    selected = binding["views"]["normal_generation"]\n'
  '    raw = capture.read(selected["report"]["path"])\n'
  '    manifest_raw = capture.read(selected["manifest"]["path"])\n',
  '\n'
  'def check_normal_generation(binding, capture, native):\n'
  '    """Consume actual normal preparation, separately from a qualification."""\n'
  '    profile = binding["source_profile"]\n'
  '    native_count = profile_domain(profile)[1]\n'
  '    selected = binding["views"]["normal_generation"]\n'
  '    raw = capture.read(selected["report"]["path"])\n'
  '    manifest_raw = capture.read(selected["manifest"]["path"])\n'),
 ('    require(record["schema"] == "hepta.hia.current-native-source-preparation.v1"\n'
  '            and record["passed"] is True and record["development_authoring"] is True\n'
  '            and record["base_commit"] == selected["base_commit"]\n'
  '            and record["source_count"] == 1913\n'
  '            and record["source_manifest"] == pin(binary_raw)\n'
  '            and record["source_authority"] == AUTHORITY_PIN\n'
  '            and record["native_contract"] == binding["source"]["contract"]\n'
  '            and record["ndu_construction_profile"] == "current-composition-ndu-v1"\n'
  '            and record["source_phase_recipe_profile"] == "current-source-length-frame-v1"\n',
  '    require(record["schema"] == "hepta.hia.current-native-source-preparation.v1"\n'
  '            and record["passed"] is True and record["development_authoring"] is True\n'
  '            and record["base_commit"] == selected["base_commit"]\n'
  '            and record["source_count"] == native_count\n'
  '            and record["source_manifest"] == pin(binary_raw)\n'
  '            and record["source_authority"] == authority_pin(profile)\n'
  '            and record["native_contract"] == binding["source"]["contract"]\n'
  '            and record["ndu_construction_profile"] == "current-composition-ndu-v1"\n'
  '            and record["source_phase_recipe_profile"] == "current-source-length-frame-v1"\n'),
 ('            and record["whole_cold_qualified"] is False\n'
  '            and record["whole_native_delivery_qualified"] is False,\n'
  '            "normal-preparation source/profile/scope differs")\n'
  '    require(manifest == native and len(native) == 1913,\n'
  '            "complete normal-preparation native manifest differs")\n'
  '    files = binding["source"]["native_files"]\n'
  '    require(set(files) == set(native)\n',
  '            and record["whole_cold_qualified"] is False\n'
  '            and record["whole_native_delivery_qualified"] is False,\n'
  '            "normal-preparation source/profile/scope differs")\n'
  '    require(manifest == native and len(native) == native_count,\n'
  '            "complete normal-preparation native manifest differs")\n'
  '    files = binding["source"]["native_files"]\n'
  '    require(set(files) == set(native)\n'),
 ('class Session:\n'
  '    """One admitted operation; no source reader or qualification survives close."""\n'
  '    def __init__(self, root, profile, operation, args=None):\n'
  '        require(type(profile) is str and profile == SOURCE_PROFILE and operation in ADAPTERS,\n'
  '                "unknown current1913 operation/profile")\n'
  '        require(Path(root).is_absolute() and Path(root).resolve(strict=True) == ROOT,\n'
  '                "selection belongs to another executing checkout")\n'
  '        self.binding = registry(profile)\n',
  'class Session:\n'
  '    """One admitted operation; no source reader or qualification survives close."""\n'
  '    def __init__(self, root, profile, operation, args=None):\n'
  '        self.profile = profile\n'
  '        self.domain = profile_domain(profile)\n'
  '        require(operation in ADAPTERS, "unknown current composition operation")\n'
  '        require(Path(root).is_absolute() and Path(root).resolve(strict=True) == ROOT,\n'
  '                "selection belongs to another executing checkout")\n'
  '        self.binding = registry(profile)\n'),
 ('        self.views = None\n'
  '        locations = self.binding["locations"]\n'
  '        if operation == "component":\n'
  '            require(getattr(args, "native_input_profile", None) == INPUT_PROFILE,\n'
  '                    "component input profile differs")\n'
  '            require(all(str(getattr(args, name)) == locations[name] for name in INPUT_NAMES),\n'
  '                    "component request differs from the fixed original supplier locators")\n'
  '            self.args = args\n'
  '        else:\n'
  '            require(args is None, "ordinary source entry has no caller supplier override")\n'
  '            self.args = SimpleNamespace(native_input_profile=INPUT_PROFILE,\n'
  '                                        **{name: Path(value) for name, value in locations.items()})\n'
  '        source = self.binding["source"]\n'
  '        expected = dict(source["host_inputs"], **source["native_files"])\n'
  '        require(SELF not in expected, "registry cannot recursively pin its own literal")\n'
  '        expected[SELF] = pin(EXECUTED_SOURCE)\n'
  '        require(expected.get(AUTHORITY) == AUTHORITY_PIN,\n'
  '                "the complete authority must be captured within the native domain")\n'
  '        self.capture = Capture(root, expected, {Path(locations[name]): value\n'
  '            for name, value in self.binding["supplier"]["inputs"].items()})\n',
  '        self.views = None\n'
  '        locations = self.binding["locations"]\n'
  '        if operation == "component":\n'
  '            require(getattr(args, "native_input_profile", None) == self.domain[0],\n'
  '                    "component input profile differs")\n'
  '            require(all(str(getattr(args, name)) == locations[name] for name in INPUT_NAMES),\n'
  '                    "component request differs from the fixed original supplier locators")\n'
  '            self.args = args\n'
  '        else:\n'
  '            require(args is None, "ordinary source entry has no caller supplier override")\n'
  '            self.args = SimpleNamespace(native_input_profile=self.domain[0],\n'
  '                                        **{name: Path(value) for name, value in locations.items()})\n'
  '        source = self.binding["source"]\n'
  '        expected = dict(source["host_inputs"], **source["native_files"])\n'
  '        require(SELF not in expected, "registry cannot recursively pin its own literal")\n'
  '        expected[SELF] = pin(EXECUTED_SOURCE)\n'
  '        require(expected.get(AUTHORITY) == authority_pin(profile),\n'
  '                "the complete authority must be captured within the native domain")\n'
  '        self.capture = Capture(root, expected, {Path(locations[name]): value\n'
  '            for name, value in self.binding["supplier"]["inputs"].items()})\n'),
 ('\n'
  '    def relation_record(self):\n'
  '        return {"schema": "hepta.hia.current-composition-ordinary-source-relation.v1",\n'
  '            "source_profile": SOURCE_PROFILE,\n'
  '            "complete_relations": {name: {key: deepcopy(row[key]) for key in ("before", "after")}\n'
  '                                   for name, row in self.binding["relations"].items()},\n'
  '            "physical_capture_rewritten": False, "historical_qualification_transferred": False,\n',
  '\n'
  '    def relation_record(self):\n'
  '        return {"schema": "hepta.hia.current-composition-ordinary-source-relation.v1",\n'
  '            "source_profile": self.profile,\n'
  '            "complete_relations": {name: {key: deepcopy(row[key]) for key in ("before", "after")}\n'
  '                                   for name, row in self.binding["relations"].items()},\n'
  '            "physical_capture_rewritten": False, "historical_qualification_transferred": False,\n'),
 ('\n'
  '    def native_map(self, read):\n'
  '        require(callable(read), "actual current reader required")\n'
  '        result = current_native_map(self.capture, self.binding["source"], self.code)\n'
  '        for name, expected in self.binding["source"]["native_files"].items():\n'
  '            require(pin(read(name)) == expected and read(name) == self.capture.read(name),\n'
  '                    "native-map callback is not complete actual source")\n',
  '\n'
  '    def native_map(self, read):\n'
  '        require(callable(read), "actual current reader required")\n'
  '        result = current_native_map(self.capture, self.binding["source"], self.code,\n'
  '                                    profile=self.profile)\n'
  '        for name, expected in self.binding["source"]["native_files"].items():\n'
  '            require(pin(read(name)) == expected and read(name) == self.capture.read(name),\n'
  '                    "native-map callback is not complete actual source")\n'),
 ('    def verify(self):\n'
  '        require(not self.closed and canonical(self.binding) == self.binding_bytes,\n'
  '                "closed or mutated current1913 source owner")\n'
  '        self.capture.verify()\n'
  '        self.code.verify()\n'
  '        if self.selected_namespace is not None:\n',
  '    def verify(self):\n'
  '        require(not self.closed and canonical(self.binding) == self.binding_bytes,\n'
  '                "closed or mutated current1913 source owner")\n'
  '        require(self.binding["source_profile"] == self.profile\n'
  '                and self.domain == profile_domain(self.profile),\n'
  '                "selected source domain changed during operation")\n'
  '        self.capture.verify()\n'
  '        self.code.verify()\n'
  '        if self.selected_namespace is not None:\n'))
NORMAL_MANIFEST_SOURCE_EDITS += CURRENT_DOMAIN_READER_EDITS


class CurrentCompositionOrdinaryProfileSourceTests(unittest.TestCase):
    def test_complete_fixed_declaration_keeps_all_obligations_unbound(self):
        raw = (ROOT / current.DOCUMENT).read_bytes()
        value = current.declaration(raw)
        self.assertEqual(value["state"], "UNBOUND")
        self.assertEqual(value["native_domain"]["authority_paths"], 1913)
        self.assertEqual(value["native_domain"]["cold_source_files"], 1912)
        self.assertEqual(value["obligations"], {
            "cold_checks": 14, "cold_phases": 60, "qualification_families": 19,
            "compiler_generations": 3, "chain_commands": 6, "publication_stages": 7,
            "portable_assets": 13, "component_replays": 6, "ordinary_graphs": 14})
        self.assertEqual(value["budgets"], {
            "cold_seconds": 180, "cleanup_seconds": 3, "component_seconds": 1830,
            "per_native_call_seconds": 120, "release_seconds": 1800,
            "release_observer_seconds": 1830})
        self.assertEqual(set(value["bindings"]), set(current.MISSING_BINDINGS))
        self.assertTrue(all(v is None for v in value["bindings"].values()))
        self.assertFalse(any(v for k, v in value["qualification"].items() if k != "interface_only"))

    def test_ordinary_entry_refuses_both_write_modes_and_preserves_registered_bytes(self):
        before = {p: (ROOT / p).read_bytes() for p in current.SOURCES}
        for write in (False, True):
            with self.subTest(write=write), self.assertRaises(current.ProfileUnbound) as caught:
                current.prepare(ROOT, write=write)
            self.assertEqual(caught.exception.operation, "ordinary")
            self.assertEqual(caught.exception.missing, current.MISSING_BINDINGS)
            self.assertFalse(caught.exception.native_execution_authorized)
        self.assertEqual(before, {p: (ROOT / p).read_bytes() for p in current.SOURCES})

    def test_component_entry_refuses_without_reading_supplier_or_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "must-not-exist"
            class Arguments:
                native_input_profile = current.INPUT_PROFILE
                @property
                def compiler(self):
                    raise AssertionError("an unbound interface cannot read the compiler")
                @property
                def output(self):
                    raise AssertionError("an unbound interface cannot create output")
            with self.assertRaises(current.ProfileUnbound) as caught:
                current.component(Arguments())
            self.assertEqual(caught.exception.operation, "component")
            self.assertFalse(output.exists())

    def test_unknown_and_cross_profile_values_refuse_before_capture(self):
        old = ("enum-workspace-1888-post-release-and-publication-v1",
               "unified-runtime-1889-post-release-and-publication-v1")
        with patch.object(current, "_capture_declaration", side_effect=AssertionError("no capture")) as capture:
            for profile in (None, False, 1913, "", current.INPUT_PROFILE, *old):
                with self.subTest(source_profile=profile), self.assertRaisesRegex(ValueError, "unknown source profile"):
                    current.prepare(profile=profile)
            for profile in (None, False, 1913, "", current.SOURCE_PROFILE, *old):
                with self.subTest(input_profile=profile), self.assertRaisesRegex(ValueError, "unknown native input profile"):
                    current.component(SimpleNamespace(native_input_profile=profile))
            capture.assert_not_called()

    def test_single_binding_or_qualification_bit_cannot_enable_execution(self):
        value = json.loads(current.DECLARATION_BYTES)
        edits = [("bindings", name, {}) for name in current.MISSING_BINDINGS]
        edits += [("qualification", name, True) for name in value["qualification"] if name != "interface_only"]
        for group, name, replacement in edits:
            candidate = json.loads(current.DECLARATION_BYTES)
            candidate[group][name] = replacement
            raw = (json.dumps(candidate, sort_keys=True, indent=2) + "\n").encode()
            with self.subTest(group=group, name=name), self.assertRaisesRegex(ValueError, "declaration differs"):
                current.declaration(raw)

    def test_changed_shape_counts_budget_and_duplicate_keys_refuse(self):
        value = json.loads(current.DECLARATION_BYTES)
        candidates = []
        for field, replacement in (("state", "BOUND"), ("extra", None),
                                    ("source_profile", "unified-runtime-1889-post-release-and-publication-v1")):
            item = json.loads(current.DECLARATION_BYTES)
            item[field] = replacement
            candidates.append((json.dumps(item, sort_keys=True, indent=2) + "\n").encode())
        for group, key in (("native_domain", "authority_paths"), ("obligations", "cold_phases"),
                           ("budgets", "component_seconds")):
            item = json.loads(current.DECLARATION_BYTES)
            item[group][key] = True
            candidates.append((json.dumps(item, sort_keys=True, indent=2) + "\n").encode())
        candidates.append(current.DECLARATION_BYTES.replace(b'"state": "UNBOUND"', b'"state": "UNBOUND", "state": "BOUND"'))
        for ordinal, raw in enumerate(candidates):
            with self.subTest(ordinal=ordinal), self.assertRaises(ValueError):
                current.declaration(raw)
        with self.assertRaises(ValueError):
            current._unique([("same", 1), ("same", 1)])

    def test_fixed_physical_capture_rejects_links_and_oversized_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / current.DOCUMENT
            path.parent.mkdir()
            path.write_bytes(b"{}")
            self.assertEqual(current._physical_read(root, current.DOCUMENT)[0], b"{}")
            other = path.with_name("other.json")
            path.rename(other)
            path.symlink_to(other.name)
            with self.assertRaises(OSError):
                current._physical_read(root, current.DOCUMENT)
            path.unlink()
            os.link(other, path)
            with self.assertRaisesRegex(ValueError, "single-link"):
                current._physical_read(root, current.DOCUMENT)
            path.unlink()
            path.write_bytes(b"x" * ((1 << 20) + 1))
            with self.assertRaisesRegex(ValueError, "bounded"):
                current._physical_read(root, current.DOCUMENT)

    def test_postflight_runs_and_preserves_the_original_unbound_error(self):
        with patch.object(current, "_verify", side_effect=ValueError("changed source")) as verify:
            with self.assertRaises(current.ProfileUnbound) as caught:
                current.prepare(ROOT)
            verify.assert_called_once()
        self.assertEqual(caught.exception.operation, "ordinary")
        self.assertFalse(caught.exception.native_execution_authorized)
        self.assertEqual(len(caught.exception.__notes__), 1)
        self.assertIn("postflight registered source verification failed", caught.exception.__notes__[0])

    def test_complete_previous_entrypoint_bytes_and_functions_restore(self):
        for name, record in ENTRY_INVERSES.items():
            actual = (ROOT / name).read_text()
            restored = actual
            for before, after in reversed(record["edits"]):
                self.assertEqual(restored.count(after), 1)
                restored = restored.replace(after, before, 1)
            raw = restored.encode()
            self.assertEqual(len(raw), record["before"]["bytes"])
            self.assertEqual(sha256(raw).hexdigest(), record["before"]["sha256"])
            earlier = {node.name: ast.get_source_segment(restored, node)
                       for node in ast.parse(restored).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
            current_nodes = {node.name: ast.get_source_segment(actual, node)
                             for node in ast.parse(actual).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
            for function, body in earlier.items():
                if function != "main":
                    self.assertEqual(current_nodes[function], body)

    def test_real_public_clis_select_the_unbound_profile_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "component-output"
            cases = (
                ("tools.hia_native_final_proof_consumer_prepare", [
                    "--root", str(ROOT), "--native-source-profile", current.SOURCE_PROFILE], "ordinary"),
                ("tools.verify_hia_current_constructor_components", [
                    "--base", "0" * 40, "--native-input-profile", current.INPUT_PROFILE,
                    "--compiler", str(root / "absent-compiler"),
                    "--source-builder", str(root / "absent-builder"),
                    "--post-release-report", str(root / "absent-post"),
                    "--publication-report", str(root / "absent-publication"),
                    "--cold-report", str(root / "absent-cold"),
                    "--output", str(output)], "component"))
            for module, args, operation in cases:
                script = ("import runpy,sys;sys.path.insert(0,sys.argv[1]);"
                          "module=sys.argv[2];sys.argv=[module,*sys.argv[3:]];"
                          "runpy.run_module(module,run_name='__main__')")
                result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                         str(ROOT), module, *args],
                                        cwd=root, capture_output=True, timeout=30)
                with self.subTest(module=module):
                    self.assertEqual(result.returncode, 1, result.stderr.decode(errors="replace"))
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(("current1913 ordinary profile is UNBOUND for " + operation).encode(),
                                  result.stderr)
                    self.assertFalse(output.exists())

    def test_three_registered_sources_and_explicit_public_cli_choices(self):
        contract = (ROOT / "tools/hia_selfhost_contract.py").read_text()
        manifest = (ROOT / "MANIFEST.in").read_text()
        for name in REGISTRATION_NAMES:
            self.assertEqual(contract.count('    "' + name + '",\n'), 1)
            self.assertEqual(manifest.splitlines().count("include " + name), 1)
        ordinary = ast.parse((ROOT / "tools/hia_native_final_proof_consumer_prepare.py").read_text())
        components = ast.parse((ROOT / "tools/verify_hia_current_constructor_components.py").read_text())
        for tree, literal in ((ordinary, current.SOURCE_PROFILE), (components, current.INPUT_PROFILE)):
            self.assertTrue(any(isinstance(node, ast.Constant) and node.value == literal for node in ast.walk(tree)))
        self.assertEqual(set(current.SOURCES), {current.SELF, current.DOCUMENT})


class CurrentCompositionOrdinaryBindingSourceTests(unittest.TestCase):
    """Finite source/data controls; no supplier or native qualification."""
    @staticmethod
    def modules():
        from tools import hia_current_composition_ordinary_binding as binding
        from tools import hia_current_composition_ordinary_views as views
        return binding, views

    def test_fixed_registry_cannot_be_replaced_in_loaded_namespace(self):
        from types import MappingProxyType
        binding, _ = self.modules()
        with self.assertRaisesRegex(binding.BindingRefused, "UNBOUND"):
            binding.registry(binding.SOURCE_PROFILE)
        value = MappingProxyType({binding.SOURCE_PROFILE: (b"{}", binding.pin(b"{}"))})
        with patch.object(binding, "REGISTRY", value):
            with self.assertRaisesRegex(binding.BindingRefused, "executing source"):
                binding.registry(binding.SOURCE_PROFILE)
        self.assertIsNone(binding.REGISTRY[binding.SOURCE_PROFILE])

    def test_complete_relations_replay_and_reject_other_preimages(self):
        import base64
        binding, _ = self.modules()
        before, after = b"first\nsecond\nlast\n", b"first\nSECOND!\nlast\n"
        relation = {"before": binding.pin(before), "after": binding.pin(after),
            "before_base64": base64.b64encode(before).decode(),
            "edits": [{"offset": 6, "old_base64": base64.b64encode(b"second").decode(),
                       "new_base64": base64.b64encode(b"SECOND!").decode()}]}
        self.assertEqual(binding.replay_relation(before, relation), after)
        with self.assertRaises(binding.BindingRefused):
            binding.replay_relation(before + b"x", relation)
        changed = json.loads(json.dumps(relation))
        changed["edits"][0]["offset"] = 7
        with self.assertRaises(binding.BindingRefused):
            binding.replay_relation(before, changed)
        changed = json.loads(json.dumps(relation))
        changed["edits"].append(dict(changed["edits"][0]))
        with self.assertRaises(binding.BindingRefused):
            binding.replay_relation(before, changed)

    def test_duplicate_json_nonfinite_and_boolean_byte_sizes_refuse(self):
        binding, _ = self.modules()
        for raw in (b'{"a":1,"a":1}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                binding.document(raw)
        for size in (True, False, -1, 1 << 31):
            with self.subTest(size=size), self.assertRaises(binding.BindingRefused):
                binding.checked_pin({"bytes": size, "sha256": "0" * 64})
        self.assertEqual(binding.checked_pin(binding.pin(b"")), binding.pin(b""))

    def test_capture_checks_same_bytes_inode_replacement_and_links(self):
        binding, _ = self.modules()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "source"
            source.write_bytes(b"complete source")
            capture = binding.Capture(root, {"source": binding.pin(source.read_bytes())}, {})
            self.assertEqual(capture.read("source"), b"complete source")
            moved = root / "held"
            source.rename(moved)
            source.write_bytes(b"complete source")
            with self.assertRaisesRegex(binding.BindingRefused, "physical input changed"):
                capture.read("source")
            source.unlink()
            source.symlink_to("held")
            with self.assertRaises(OSError):
                binding.Capture._read(source, binding.pin(b"complete source"))
            source.unlink()
            os.link(moved, source)
            with self.assertRaisesRegex(binding.BindingRefused, "identity"):
                binding.Capture._read(source, binding.pin(b"complete source"))

    def test_named_comparison_never_replaces_physical_callback(self):
        import base64
        binding, views = self.modules()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "item").write_bytes(b"current")
            expected = binding.pin(b"current")
            capture = binding.Capture(root, {"item": expected}, {})
            owner = object.__new__(binding.Session)
            owner.capture = capture
            owner.binding = {"source": {"native_files": {}, "host_inputs": {"item": expected}},
                "relations": {"item": {"before": binding.pin(b"before"), "after": expected,
                    "before_base64": base64.b64encode(b"before").decode(),
                    "edits": [{"offset": 0, "old_base64": base64.b64encode(b"before").decode(),
                               "new_base64": base64.b64encode(b"current").decode()}]}}}
            named = views._NamedComparison(owner, capture.read)
            self.assertEqual(named.read("item"), b"before")
            self.assertEqual(capture.read("item"), b"current")
            self.assertEqual(capture.rows[root / "item"][0], b"current")
            named.verify()
            false_read = views._NamedComparison(owner, lambda name: b"before")
            with self.assertRaisesRegex(binding.BindingRefused, "physical bytes"):
                false_read.read("item")

    def test_private_complete_classes_preserve_super_defaults_and_original_namespace(self):
        from types import ModuleType
        binding, views = self.modules()
        raw = (b"OFFSET = 1\n"
               b"def call(value=3, *, extra=2):\n    return Child().run(value) + extra\n"
               b"class Base:\n    def run(self, value):\n        return value + OFFSET\n"
               b"class Child(Base):\n    def run(self, value):\n        return super().run(value) + OFFSET\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "complete.py"
            path.write_bytes(raw)
            module = ModuleType("complete1913_fixture")
            module.__file__ = str(path)
            exec(compile(raw, str(path), "exec", dont_inherit=True), vars(module))
            output = SimpleNamespace()
            chosen = views._private(module, raw, overrides={"OFFSET": 7},
                                    rebuild=("Base", "Child"), destination=vars(output))
            self.assertIs(chosen, vars(output))
            self.assertIs(output.call.__globals__, vars(output))
            self.assertEqual(output.call(), 19)
            self.assertEqual(module.call(), 7)
            self.assertEqual(output.call.__defaults__, module.call.__defaults__)
            self.assertEqual(output.call.__kwdefaults__, module.call.__kwdefaults__)
            self.assertIs(output.Child.__bases__[0], output.Base)
            self.assertIsNot(output.Child, module.Child)
            self.assertEqual(path.read_bytes(), raw)

    def test_complete_program_selection_requires_unique_preimage_and_full_inverse(self):
        binding, views = self.modules()
        raw = b"def value():\n    return 1889\n"
        selected = views.selected_source(raw, (("return 1889", "return 1913"),))
        self.assertEqual(selected, b"def value():\n    return 1913\n")
        self.assertEqual(selected.replace(b"return 1913", b"return 1889"), raw)
        for bad in (b"def value():\n    return 1913\n",
                    raw + b"def other():\n    return 1889\n"):
            with self.assertRaises(binding.BindingRefused):
                views.selected_source(bad, (("return 1889", "return 1913"),))

    def test_all_complete_retained_programs_and_selections_replay_inversely(self):
        binding, views = self.modules()
        factory_raw = (ROOT / views.SELF).read_bytes()
        programs = {}
        for name, expected in views.PROGRAM_PINS.items():
            raw = (ROOT / (name.replace(".", "/") + ".py")).read_bytes()
            self.assertEqual(binding.pin(raw), {"bytes": expected[0], "sha256": expected[1]})
            programs[name] = raw
        pairs = (("build_current", views.CURRENT), ("build_generation", views.GENERATION),
                 ("build_replay", views.REPLAY), ("build_source_owner", views.SOURCE_OWNER))
        for method, module in pairs:
            node = views._definition(factory_raw, method, "_Views")
            assignment = [item for item in node.body if isinstance(item, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "edits"
                                  for target in item.targets)]
            self.assertEqual(len(assignment), 1)
            rows = []
            for row in assignment[0].value.elts:
                values = []
                for item in row.elts:
                    if isinstance(item, ast.Name):
                        self.assertEqual((method, item.id), ("build_current", "block"))
                        value = views._constructor_slice(programs[module])
                    else:
                        value = ast.literal_eval(item)
                    values.append(value)
                rows.append(tuple(values))
            original = programs[module]
            selected = views.selected_source(original, tuple(rows))
            restored = selected.decode()
            for before, after in reversed(rows):
                self.assertEqual(restored.count(after), 1)
                restored = restored.replace(after, before, 1)
            self.assertEqual(restored.encode(), original)
            self.assertEqual(ast.dump(ast.parse(restored), include_attributes=False),
                             ast.dump(ast.parse(original), include_attributes=False))
        ordinary = views._definition(factory_raw, "selected_namespace")
        calls = [n for n in ast.walk(ordinary) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Call)
                 and isinstance(n.func.func, ast.Attribute) and n.func.func.attr == "make_reader"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.dump(calls[0].args[0]), "Name(id='root', ctx=Load())")
        self.assertEqual(len(calls[0].args), 1)

    def test_full_supplier_bodies_are_reused_without_dropping_predicates(self):
        from types import CodeType
        binding, _ = self.modules()
        raw = (ROOT / binding.REPLAY).read_bytes()
        selected = binding.retained_programs(raw, {"sentinel": object()})
        code = compile(raw, "<captured-current1913-retained-supplier>", "exec", dont_inherit=True)
        originals = {item.co_name: item for item in code.co_consts if type(item) is CodeType}
        for name in binding.RETAINED_FUNCTIONS:
            self.assertEqual(selected[name].__code__, originals[name])
            self.assertIs(selected[name].__globals__, selected)
            self.assertIsNone(selected[name].__closure__)
        self.assertEqual(selected["check_provenance"].__kwdefaults__, {"native_contract": None})
        with self.assertRaisesRegex(binding.BindingRefused, "original supplier program"):
            binding.retained_programs(raw + b"\n", {})

    def test_original_sixty_phase_topology_and_cleanup_remain_required(self):
        from copy import deepcopy
        binding, _ = self.modules()
        scope = binding.retained_programs((ROOT / binding.REPLAY).read_bytes(),
            {"require": binding.require})
        catalog, executions, indexes = [], [], []
        cold_root = Path("/synthetic-current1913/cold")
        for index in range(60):
            name = "phase-%02d" % index
            kind = "reference" if index < 19 else "base" if index == 19 else "qualification"
            plan = {"id": name, "kind": kind, "family": "retained-family", "label": name,
                    "plan_sha256": "1" * 64, "node_count": index + 1}
            catalog.append(plan)
            executions.append(dict(plan, journal_sha256="2" * 64, archive_sha256="3" * 64,
                nodes_retained=index + 1, returncode=0, cleanup_complete=True, sealed=True))
            indexes.append({"id": name,
                "journal": {"path": str(cold_root / "qualification" / name / "evidence.hiaqj"),
                            "bytes": 8, "sha256": "2" * 64},
                "archive": {"path": str(cold_root / "qualification" / (name + ".hiaqar")),
                            "bytes": 8, "sha256": "3" * 64}})
        post = {"phases": indexes, "qualification_nodes": sum(range(1, 61))}
        cold = {"phases": executions}
        contract = {"native_cold_qualification": {"phase_plan_catalog": catalog}}
        check = scope["_check_supplier_phases"]
        self.assertTrue(check(post, cold, contract, cold_root))
        for field, replacement in (("sealed", False), ("cleanup_complete", False),
                                   ("nodes_retained", 0), ("returncode", 1), ("kind", "reference")):
            changed = deepcopy(cold)
            changed["phases"][-1][field] = replacement
            with self.subTest(field=field), self.assertRaises(binding.BindingRefused):
                check(post, changed, contract, cold_root)
        changed = deepcopy(post)
        changed["phases"][0]["archive"]["path"] += ".other"
        with self.assertRaises(binding.BindingRefused):
            check(changed, cold, contract, cold_root)
        with self.assertRaises(binding.BindingRefused):
            check(post, {"phases": executions[:-1]}, contract, cold_root)

    def test_current_provenance_rejects_old_domain_and_broader_claims(self):
        from copy import deepcopy
        binding, _ = self.modules()
        identities = {name: binding.pin(name.encode()) for name in binding.INPUT_NAMES}
        supplier = {"profile": binding.INPUT_PROFILE, "inputs": identities,
            "source": {"commit": "a" * 40, "tree": "b" * 40},
            "native_sources": 1913, "cold_sources": 1912, "source_profile": binding.SOURCE_PROFILE}
        scope = binding.retained_programs((ROOT / binding.REPLAY).read_bytes(),
            {"require": binding.require, "Path": Path,
             "_supplier_profile": binding.selected_supplier(supplier)})
        record = {"schema": "hepta.hia.current-constructor-native-input-provenance.v2",
            "input_domain": binding.INPUT_PROFILE,
            "post_release_report": identities["post_release_report"],
            "publication_report": identities["publication_report"], "cold_report": identities["cold_report"],
            "compiler_generations": [identities["compiler"]] * 3,
            "source_builder": identities["source_builder"], "native_source_count": 1913,
            "native_source_domain_matches_current": True,
            "actual_retained_supplier_source": "/synthetic-current1913",
            "actual_retained_supplier_identity": supplier["source"],
            "old_seed_report_used": False, "new_cold_run_claimed": False,
            "default_public_both_profiles_qualified": False,
            "whole_current_release_qualification_transferred": False}
        native = {"authority_paths": 1913, "source_files": 1912,
                  "source_profile": binding.SOURCE_PROFILE, "normal_source_domain_check_passed": True}
        check = scope["check_provenance"]
        self.assertTrue(check(record, identities, native_contract=native))
        for key, value in (("native_source_count", 1889), ("new_cold_run_claimed", True),
                           ("input_domain", "unified-runtime-1889-post-release-and-publication-v1"),
                           ("whole_current_release_qualification_transferred", True), ("extra", None)):
            changed = deepcopy(record)
            changed[key] = value
            with self.subTest(field=key), self.assertRaises(binding.BindingRefused):
                check(changed, identities, native_contract=native)
        for field, value in (("source_files", 1888), ("source_profile", "old")):
            with self.subTest(field=field), self.assertRaises(binding.BindingRefused):
                check(record, identities, native_contract=dict(native, **{field: value}))

    def test_complete_binding_data_schema_is_implemented_without_granting_execution(self):
        from copy import deepcopy
        binding, views = self.modules()
        fixed = binding.pin(b"synthetic complete buffer")
        native = {"native/item-%04d" % i: dict(fixed) for i in range(1911)}
        native.update({binding.AUTHORITY: binding.AUTHORITY_PIN, binding.CONTRACT: dict(fixed)})
        hosts = {name.replace(".", "/") + ".py": dict(fixed) for name in views.CORE_MODULES}
        hosts.update({binding.REPLAY: binding.REPLAY_PIN,
            "tools/hia_release_contract.py": dict(fixed), binding.FACTORY_PATH: dict(fixed),
            "tools/hia_native_cold_chain.py": dict(fixed),
            "tools/verify_hia_current_constructor_components.py": dict(fixed),
            "evidence/retained.json": dict(fixed), "evidence/normal.json": dict(fixed),
            "evidence/manifest.json": dict(fixed), "evidence/manifest.hiasxm": dict(fixed)})
        adapters = {}
        for operation, (module, entry) in binding.ADAPTERS.items():
            adapters[operation] = {"module": module, "entry": entry, "source": dict(fixed),
                "program_sha256": "1" * 64,
                "factory": {"module": binding.FACTORY_MODULE, "entry": binding.FACTORY_ENTRY,
                            "source": dict(fixed), "program_sha256": "2" * 64},
                "namespace": {name: {"kind": "function" if operation == "ordinary" else "namespace",
                                     "factory_export": name} for name in binding.NAMESPACE_KEYS[operation]}}
        selected = {"schema": binding.SCHEMA, "source_profile": binding.SOURCE_PROFILE,
            "input_profile": binding.INPUT_PROFILE,
            "supplier": {"profile": binding.INPUT_PROFILE,
                "source": {"commit": "a" * 40, "tree": "b" * 40},
                "inputs": {name: dict(fixed) for name in binding.INPUT_NAMES},
                "native_sources": 1913, "cold_sources": 1912, "whole_source_files": 11239,
                "source_profile": binding.SOURCE_PROFILE, "package_members": 373,
                "post_schema": "hepta.hia.current-native-production-chain.v1",
                "publication_schema": "synthetic-data-schema"},
            "source": {"authority": binding.AUTHORITY_PIN, "contract": dict(fixed),
                       "native_files": native, "host_inputs": hosts},
            "locations": {name: "/synthetic-current1913/" + name for name in binding.INPUT_NAMES},
            "relations": {}, "physical": {"retained_comparison": {
                "path": "evidence/retained.json", "pin": dict(fixed)}, "current_record": None},
            "adapters": adapters,
            "views": {"constructor_table_stage36": dict(fixed), "root_graph": dict(fixed),
                "products": {name: dict(fixed) for name in (
                    "hia-generation-prepare.so", "hia-generation-sidecar-component.so", "hia-generation-component-root.so")},
                "normal_generation": {"base_commit": "c" * 40,
                    "report": {"path": "evidence/normal.json", "pin": dict(fixed)},
                    "manifest": {"path": "evidence/manifest.json", "pin": dict(fixed)},
                    "binary_manifest": {"path": "evidence/manifest.hiasxm", "pin": dict(fixed)}}},
            "claims": {name: False for name in binding.FALSE_CLAIMS}}
        self.assertTrue(binding.validate_registry(selected))
        self.assertIsNone(binding.REGISTRY[binding.SOURCE_PROFILE])
        missing_binary = deepcopy(selected)
        del missing_binary["views"]["normal_generation"]["binary_manifest"]
        with self.assertRaisesRegex(binding.BindingRefused, "normal generation custody"):
            binding.validate_registry(missing_binary)
        missing_binary = deepcopy(selected)
        del missing_binary["source"]["host_inputs"]["evidence/manifest.hiasxm"]
        with self.assertRaisesRegex(binding.BindingRefused, "normal-generation evidence"):
            binding.validate_registry(missing_binary)
        for group, key, value in (("supplier", "native_sources", 1889),
                ("supplier", "cold_sources", 1913), ("supplier", "package_members", True),
                ("claims", "historical_qualification_transferred", True),
                ("locations", "compiler", "relative/image")):
            changed = deepcopy(selected)
            changed[group][key] = value
            with self.subTest(group=group, field=key), self.assertRaises(binding.BindingRefused):
                binding.validate_registry(changed)
        changed = deepcopy(selected)
        del changed["source"]["host_inputs"][views.SOURCE_OWNER.replace(".", "/") + ".py"]
        with self.assertRaises(binding.BindingRefused):
            binding.validate_registry(changed)
        changed = deepcopy(selected)
        changed["adapters"]["ordinary"]["factory"]["module"] = "tools.caller_supplied"
        with self.assertRaises(binding.BindingRefused):
            binding.validate_registry(changed)

    def test_loaded_factory_defaults_constants_and_full_code_are_checked(self):
        binding, views = self.modules()
        expected = binding.pin((ROOT / views.SELF).read_bytes())
        capture = binding.Capture(ROOT, {views.SELF: expected}, {})
        code = binding.CodeCustody(capture)
        self.assertTrue(code.declarations(binding.FACTORY_MODULE))
        self.assertTrue(code.verify())
        old = views.PROGRAM_PINS[views.CURRENT]
        try:
            views.PROGRAM_PINS[views.CURRENT] = (old[0] + 1, old[1])
            with self.assertRaisesRegex(binding.BindingRefused, "factory data"):
                code.verify()
        finally:
            views.PROGRAM_PINS[views.CURRENT] = old
        self.assertTrue(code.verify())
        function = views.selected_source
        original = function.__code__
        try:
            function.__code__ = (lambda raw, edits: raw).__code__
            with self.assertRaisesRegex(binding.BindingRefused, "canonical function code"):
                code.verify()
        finally:
            function.__code__ = original
        self.assertTrue(code.verify())
        original = views._private.__kwdefaults__
        try:
            views._private.__kwdefaults__ = dict(original, rebuild=("other",))
            with self.assertRaisesRegex(binding.BindingRefused, "defaults"):
                code.verify()
        finally:
            views._private.__kwdefaults__ = original
        self.assertTrue(code.verify())



    def test_complete_frozen_comparison_projects_changed_extra_inputs_before_original_reader(self):
        import base64
        from types import FunctionType
        binding, views = self.modules()
        raw = (ROOT / (views.GENERATION.replace(".", "/") + ".py")).read_bytes()
        node = views._definition((ROOT / views.SELF).read_bytes(), "build_generation", "_Views")
        assignment = next(item for item in node.body if isinstance(item, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "edits"
                                  for target in item.targets))
        edits = tuple(tuple(ast.literal_eval(value) for value in row.elts)
                      for row in assignment.value.elts)
        selected = views.selected_source(raw, edits)
        programs = binding._code_index(compile(selected, "<complete-current1913-source-generation>",
                                              "exec", dont_inherit=True))
        code = programs["capture_source_generation.<locals>.comparison_read"][0]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "extra").write_bytes(b"actual-current")
            (root / "original-six").write_bytes(b"actual-six")
            capture = binding.Capture(root, {"extra": binding.pin(b"actual-current"),
                "original-six": binding.pin(b"actual-six")}, {})
            owner = object.__new__(binding.Session)
            owner.capture = capture
            owner.binding = {"source": {"native_files": {}, "host_inputs": {
                "extra": binding.pin(b"actual-current"), "original-six": binding.pin(b"actual-six")}},
                "relations": {"extra": {"before": binding.pin(b"frozen-before"),
                    "after": binding.pin(b"actual-current"),
                    "before_base64": base64.b64encode(b"frozen-before").decode(),
                    "edits": [{"offset": 0, "old_base64": base64.b64encode(b"frozen-before").decode(),
                               "new_base64": base64.b64encode(b"actual-current").decode()}]}}}
            captures = {}
            previous = {"original-six": b"complete-original-six-predecessor"}
            cell = lambda value: (lambda: value).__closure__[0]
            values = {"captures": captures, "previous": previous, "read": capture.read}
            function = FunctionType(code, {"require": binding.require,
                "_current1913_comparison_predecessor": owner.predecessor}, "comparison_read", None,
                tuple(cell(values[name]) for name in code.co_freevars))
            self.assertEqual(function("extra"), b"frozen-before")
            self.assertEqual(function("original-six"), b"complete-original-six-predecessor")
            self.assertEqual(captures, {"extra": b"actual-current", "original-six": b"actual-six"})
            self.assertEqual(capture.rows[root / "extra"][0], b"actual-current")
            self.assertEqual(capture.read("extra"), b"actual-current")
            capture.verify()
            owner.binding["relations"]["extra"]["after"] = binding.pin(b"other")
            with self.assertRaises(binding.BindingRefused):
                function("extra")

        # Exercise the unchanged production Registry and Graph on all five
        # real current HIA buffers. This is a data-only source publication
        # graph: no compiler or native image may run. The preimages below are
        # explicitly synthetic comparison fixtures, not historical receipts.
        import gzip
        import struct
        import time
        names = tuple("examples/hia_bootstrap/" + name + ".hepta" for name in (
            "composite_types", "core_admission", "core_nominal_report_json",
            "json_canonical", "nominal_json"))
        actual = {name: (ROOT / name).read_bytes() for name in names}
        self.assertEqual(tuple(sha256(actual[name]).hexdigest() for name in names), (
            "15babf63d418fd238bcb333ba1379a026d72a1258390677a39aed7c6f8f049b2",
            "43bc2e8bb490f50327427b760d0ffd5d4367cbc286bd1080e1f266ef8be5d8e3",
            "da58563ba07f4df3be75e76ea1f6332b4a60503482d9f5457c208070826e1f90",
            "a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092",
            "1b480aee30878cbb270a7902198a0e4b3778de50ebb53aa52bbd5013d6b50b42"))
        declared = json.loads((ROOT / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
        self.assertTrue(all(declared["source_identity"]["files"][name] == sha256(raw).hexdigest()
                            for name, raw in actual.items()))
        native = {name: binding.pin(raw) for name, raw in actual.items()}
        actual_capture = binding.Capture(ROOT, native, {})
        owner = object.__new__(binding.Session)
        owner.capture = actual_capture
        owner.binding = {"source": {"native_files": native, "host_inputs": {}},
                         "relations": {}}
        for index, (name, raw) in enumerate(actual.items()):
            before = ("synthetic-retained-comparison-" + str(index)).encode()
            owner.binding["relations"][name] = {"before": binding.pin(before),
                "after": binding.pin(raw), "before_base64": base64.b64encode(before).decode(),
                "edits": [{"offset": 0, "old_base64": base64.b64encode(before).decode(),
                           "new_base64": base64.b64encode(raw).decode()}]}
        captures = {}
        values = {"captures": captures, "previous": {}, "read": actual_capture.read}
        compare = FunctionType(code, {"require": binding.require,
            "_current1913_comparison_predecessor": owner.predecessor}, "comparison_read", None,
            tuple(cell(values[name]) for name in code.co_freevars))
        historical = {name: compare(name) for name in names}
        self.assertEqual(captures, actual)
        self.assertTrue(all(historical[name] != actual[name] for name in names))

        engine_raw = (ROOT / (views.ENGINE.replace(".", "/") + ".py")).read_bytes()
        toolchain_raw = (ROOT / "tools/hia_native_toolchain_binding.py").read_bytes()
        engine_codes = binding._code_index(compile(engine_raw, "<complete-original-engine>",
                                                   "exec", dont_inherit=True))
        toolchain_codes = binding._code_index(compile(toolchain_raw, "<complete-original-graph-codec>",
                                                      "exec", dont_inherit=True))
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder).resolve()
            (output / "dependency-products").mkdir()
            (output / "native-cas").mkdir()
            def refuse_native(*args, **kwargs):
                self.fail("a source-only registry control attempted native execution")
            namespace = {"__builtins__": __builtins__, "__name__": "source_registry_control",
                "Path": Path, "struct": struct, "sha256": sha256, "json": json,
                "gzip": gzip, "time": time, "SOURCE": ROOT, "OUT": output,
                "read": actual_capture.read, "need": binding.require,
                "PINS": {}, "TARGETS": {}, "report": {"dependencies": {}},
                "started": time.monotonic(), "run": refuse_native}
            for name in ("parse_graph", "encode_graph", "_capture_names"):
                namespace[name] = FunctionType(toolchain_codes[name][0], namespace, name)
            for name in ("pin", "canonical", "save", "retain", "named", "operands"):
                namespace[name] = FunctionType(engine_codes[name][0], namespace, name)
            for name in ("Graph", "Registry"):
                namespace[name] = __build_class__(FunctionType(engine_codes[name][0], namespace), name)
            nodes, publications = [], {}
            for index, (name, raw) in enumerate(actual.items()):
                handle = index * 2 + 1
                alias, path = ("current-" + str(index)).encode(), name.encode()
                capture_payload = struct.pack("<3Q", 1, len(alias), len(path)) + alias + path
                product = "current-source-" + str(index) + ".hepta"
                nodes.extend(((1, handle, (int.from_bytes(b"HIARAW01", "little"),), capture_payload),
                    (12, handle + 1, (), sha256(raw).digest()),
                    (7, 0, (handle, handle + 1), product.encode())))
                publications[product] = raw
            graph_raw = namespace["encode_graph"](5, nodes)
            namespace["PINS"]["current_sources"] = (None, None, len(nodes), 5)
            registry = namespace["Registry"]({"current_sources": graph_raw})
            published = {name: registry.product(name) for name in publications}
            self.assertEqual(published, publications)
            self.assertEqual(registry.products, publications)
            self.assertEqual(registry.graph("current_sources").overrides, {})
            self.assertEqual({name: (output / "dependency-products" / name).read_bytes()
                              for name in publications}, publications)
            self.assertEqual({name: actual_capture.read(name) for name in names}, actual)
            self.assertEqual(captures, actual)
            self.assertEqual(owner.binding["source"]["native_files"], native)
            self.assertEqual({name: row["complete_product"] for name, row in
                              namespace["report"]["dependencies"].items()},
                             {name: binding.pin(raw) for name, raw in publications.items()})
            # The exact same original publication guard rejects history in
            # the execution graph, even when history passed named comparison.
            wrong = namespace["Registry"]({"current_sources": graph_raw})
            wrong.graphs["current_sources"] = namespace["Graph"](
                "current_sources", graph_raw, historical, wrong, "history-must-not-publish")
            with self.assertRaisesRegex(binding.BindingRefused, "publication identity"):
                wrong.product(next(iter(publications)))
            self.assertEqual(wrong.products, {})
            actual_capture.verify()


    def test_exported_private_views_keep_complete_identity_and_binding_domain(self):
        binding, views = self.modules()
        owner = object.__new__(binding.Session)
        owner.closed = False
        selected = object.__new__(views._Views)
        selected.owner, selected.selection = owner, {"control": "synthetic"}
        selected.selection_bytes = binding.canonical(selected.selection)
        selected.histories, selected.namespaces, selected.guards = [], {}, []
        selected.export_guards = ()
        def complete_entry(value=3, *, extra=2):
            return value + extra
        for name in views.EXPORTED_VIEWS:
            namespace = {"entry": complete_entry, "settings": {"original": [1, 2]}}
            if name == "engine_view":
                exported = SimpleNamespace(**namespace, LIMIT=1830, PER_CALL=120)
                for field in views.RUNTIME_ENGINE_FIELDS:
                    setattr(exported, field, None)
            else:
                exported = selected.retain(name, namespace)
            setattr(selected, name, exported)
        selected.guards = [(value, dict(value)) for value in selected.namespaces.values()]
        selected.freeze_exports()
        selected.verify()
        for name in views.EXPORTED_VIEWS:
            exported = getattr(selected, name)
            with self.subTest(view=name, mutation="replacement"):
                try:
                    setattr(selected, name, SimpleNamespace(**vars(exported)))
                    with self.assertRaisesRegex(binding.BindingRefused, "exported view identity"):
                        selected.verify()
                finally:
                    setattr(selected, name, exported)
            with self.subTest(view=name, mutation="added-field"):
                try:
                    exported.unregistered = object()
                    with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                        selected.verify()
                finally:
                    del exported.unregistered
            with self.subTest(view=name, mutation="deleted-field"):
                original_entry = exported.entry
                original_bindings = dict(vars(exported))
                try:
                    del exported.entry
                    with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                        selected.verify()
                finally:
                    vars(exported).clear()
                    vars(exported).update(original_bindings)
                self.assertIs(exported.entry, original_entry)
                selected.verify()
            with self.subTest(view=name, mutation="nested-data"):
                try:
                    exported.settings["original"][0] = 9
                    with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                        selected.verify()
                finally:
                    exported.settings["original"][0] = 1
            selected.verify()
        original_code = complete_entry.__code__
        original_defaults = complete_entry.__defaults__
        original_kwdefaults = complete_entry.__kwdefaults__
        try:
            complete_entry.__code__ = (lambda: 0).__code__
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            complete_entry.__code__ = original_code
        try:
            complete_entry.__defaults__ = (4,)
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            complete_entry.__defaults__ = original_defaults
        try:
            complete_entry.__kwdefaults__ = {"extra": 4}
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            complete_entry.__kwdefaults__ = original_kwdefaults
        engine = selected.engine_view
        old_runtime = {name: getattr(engine, name) for name in views.RUNTIME_ENGINE_FIELDS}
        try:
            for name in views.RUNTIME_ENGINE_FIELDS:
                setattr(engine, name, object())
            selected.verify()
        finally:
            for name, value in old_runtime.items():
                setattr(engine, name, value)
        try:
            engine.PER_CALL = 121
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            engine.PER_CALL = 120
        selected.verify()
        with self.assertRaisesRegex(binding.BindingRefused, "frozen twice"):
            selected.freeze_exports()


    def test_one_engine_runtime_values_remain_permitted_through_complete_view_aliases(self):
        binding, views = self.modules()
        owner = object.__new__(binding.Session)
        owner.closed = False
        selected = object.__new__(views._Views)
        selected.owner, selected.selection = owner, {"control": "synthetic-real-view-aliases"}
        selected.selection_bytes = binding.canonical(selected.selection)
        selected.histories, selected.namespaces, selected.guards = [], {}, []
        selected.export_guards = ()
        for name in views.EXPORTED_VIEWS:
            exported = selected.retain(name, {"settings": {"current": 1}})
            setattr(selected, name, exported)
        engine = selected.engine_view
        engine.LIMIT, engine.PER_CALL = 1830, 120
        for field in views.RUNTIME_ENGINE_FIELDS:
            setattr(engine, field, None)
        # These are the real private factory's exported object references.
        selected.constructor_view.engine = engine
        selected.replay_view.constructor = selected.constructor_view
        selected.replay_view.current = selected.current_view
        selected.replay_view.generation = selected.generation_view
        selected.replay_view.components = selected.component_view
        selected.physical_view.replay = selected.replay_view
        selected.source_view.generation = selected.generation_view
        selected.source_view.constructor = selected.current_view
        selected.source_view.physical_evidence = selected.physical_view
        # Identically named fields on any other namespace have no exception.
        unrelated = SimpleNamespace(**{field: None for field in views.RUNTIME_ENGINE_FIELDS})
        selected.constructor_view.other_namespace = unrelated
        selected.guards = [(value, dict(value)) for value in selected.namespaces.values()]
        selected.freeze_exports()
        selected.verify()
        before = vars(engine).copy()
        try:
            for field in views.RUNTIME_ENGINE_FIELDS:
                setattr(engine, field, object())
            selected.verify()
            for field in views.RUNTIME_ENGINE_FIELDS:
                with self.subTest(other_namespace=field):
                    try:
                        setattr(unrelated, field, object())
                        with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                            selected.verify()
                    finally:
                        setattr(unrelated, field, None)
                    selected.verify()
            for field in views.RUNTIME_ENGINE_FIELDS:
                ordered = vars(engine).copy()
                with self.subTest(missing_engine_field=field):
                    try:
                        delattr(engine, field)
                        with self.assertRaisesRegex(binding.BindingRefused, "runtime field domain"):
                            selected.verify()
                    finally:
                        vars(engine).clear()
                        vars(engine).update(ordered)
                    selected.verify()
            try:
                selected.constructor_view.engine = SimpleNamespace(**vars(engine))
                with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                    selected.verify()
            finally:
                selected.constructor_view.engine = engine
            selected.verify()
            try:
                engine.PER_CALL = 121
                with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                    selected.verify()
            finally:
                engine.PER_CALL = 120
            selected.verify()
        finally:
            vars(engine).clear()
            vars(engine).update(before)
        selected.verify()


    def test_actual_normal_report_binds_binary_manifest_separately_from_json(self):
        import base64
        from copy import deepcopy
        import gzip
        import struct
        from types import FunctionType
        binding, _ = self.modules()
        # These complete original buffers are data, not a rerun of their eleven calls.
        packed = base64.b64decode(NORMAL_MANIFEST_ORIGINALS_B64, validate=True)
        self.assertEqual(binding.pin(packed), {
            "bytes": 111420, "sha256": "259ce66ee243f639df61b23041724bf360114d908eabbbd87541c560b21aadee"})
        fixture_raw = gzip.decompress(packed)
        self.assertEqual(binding.pin(fixture_raw), {
            "bytes": 309287, "sha256": "7dc0ffe13dea4aa3368e9f7d5389fb021216f240a89c9f2f64cacc23dfc7438a"})
        archived = binding.document(fixture_raw)
        self.assertEqual(set(archived), {"report.json", "source-manifest.hiasxm"})
        report_raw = base64.b64decode(archived["report.json"], validate=True)
        binary_raw = base64.b64decode(archived["source-manifest.hiasxm"], validate=True)
        self.assertEqual(binding.pin(report_raw), {
            "bytes": 40458, "sha256": "2a917654a41fb84ede9d7c8621d1b93e481bf80811aee9c4c471c736f5436fdb"})
        self.assertEqual(binding.pin(binary_raw), {
            "bytes": 191472, "sha256": "00377d76e5dcade00d729a89978f9229181670550fde9487819d3e2f69de4e78"})
        self.assertEqual(binary_raw[:8], b"HIASXM01")
        self.assertEqual(struct.unpack_from("<3Q", binary_raw, 8), (1913, 1, 0))
        files, native, position, order = {}, {}, 32, []
        for _ in range(1913):
            length, size = struct.unpack_from("<2Q", binary_raw, position)
            position += 16
            digest = binary_raw[position:position + 32].hex()
            position += 32
            name = binary_raw[position:position + length].decode("ascii")
            position += length
            self.assertNotIn(name, files)
            self.assertEqual(binding.path_name(name), name)
            files[name] = {"bytes": size, "sha256": digest}
            native[name] = digest
            order.append(name)
        self.assertEqual(position, len(binary_raw))
        self.assertEqual(order, sorted(order))
        # Reconstruct and pin the complete original JSON, not a reduced map.
        manifest_raw = binding.canonical(native)
        self.assertEqual(binding.pin(manifest_raw), {
            "bytes": 241181, "sha256": "7e68e25fa52442b35521895d4876669336b22d34d227f3c2bca0d42646017638"})
        report = binding.document(report_raw)
        self.assertEqual(report["source_manifest"], binding.pin(binary_raw))
        self.assertNotEqual(report["source_manifest"], binding.pin(manifest_raw))
        self.assertEqual(sum(row["bytes"] for row in files.values()), 350589660)
        self.assertEqual(files[binding.CONTRACT], report["native_contract"])
        paths = {"report": "evidence/report.json", "manifest": "evidence/source-manifest.json",
                 "binary_manifest": "evidence/source-manifest.hiasxm"}
        buffers = {paths["report"]: report_raw, paths["manifest"]: manifest_raw,
                   paths["binary_manifest"]: binary_raw}
        selection = {"base_commit": "df7efdb10f957ae8ecd411ad0f353abf8e6919ea",
                     **{key: {"path": path, "pin": binding.pin(buffers[path])}
                        for key, path in paths.items()}}
        declared = {"source_profile": binding.SOURCE_PROFILE,
                    "views": {"normal_generation": selection},
                    "source": {"native_files": files, "contract": report["native_contract"]}}
        reads = []
        def read(name):
            reads.append(name)
            return buffers[name]
        capture = SimpleNamespace(read=read)
        self.assertTrue(binding.check_normal_generation(declared, capture, native))
        self.assertEqual(reads, [paths[key] for key in ("report", "manifest", "binary_manifest")])
        self.assertIsNone(binding.REGISTRY[binding.SOURCE_PROFILE])

        # The complete earlier reader rejects this same real data at its JSON/binary mismatch.
        old_source = binding.EXECUTED_SOURCE
        for old, new in reversed(NORMAL_MANIFEST_SOURCE_EDITS):
            self.assertEqual(old_source.count(new.encode()), 1)
            old_source = old_source.replace(new.encode(), old.encode(), 1)
        self.assertEqual(binding.pin(old_source), {
            "bytes": 55415, "sha256": "1c01508a9386689cf913dfd2b5b3c8dbfe85fab841ac7c596753c4370f017ad5"})
        programs = binding._code_index(compile(old_source, "<complete-prior-normal-reader>",
                                               "exec", dont_inherit=True))
        old_check = FunctionType(programs["check_normal_generation"][0], vars(binding),
                                 "check_normal_generation")
        with self.assertRaisesRegex(binding.BindingRefused, "source/profile/scope"):
            old_check(declared, capture, native)

        def modified(*, binary=None, manifest=None, record=None, native_files=None):
            data = dict(buffers)
            chosen = deepcopy(declared)
            observed = deepcopy(report) if record is None else deepcopy(record)
            if binary is not None:
                data[paths["binary_manifest"]] = binary
                chosen["views"]["normal_generation"]["binary_manifest"]["pin"] = binding.pin(binary)
                observed["source_manifest"] = binding.pin(binary)
            if manifest is not None:
                data[paths["manifest"]] = binding.canonical(manifest)
                chosen["views"]["normal_generation"]["manifest"]["pin"] = binding.pin(data[paths["manifest"]])
            if native_files is not None:
                chosen["source"]["native_files"] = native_files
            data[paths["report"]] = binding.canonical(observed)
            chosen["views"]["normal_generation"]["report"]["pin"] = binding.pin(data[paths["report"]])
            return binding.check_normal_generation(chosen, SimpleNamespace(read=data.__getitem__), native)

        wrong_report = deepcopy(report)
        wrong_report["source_manifest"] = binding.pin(manifest_raw)
        with self.assertRaisesRegex(binding.BindingRefused, "source/profile/scope"):
            modified(record=wrong_report)
        for label, offset in (("header", 16), ("complete-file-size", 40), ("digest", 48)):
            changed = bytearray(binary_raw)
            changed[offset] ^= 1
            with self.subTest(binary=label), self.assertRaisesRegex(
                    binding.BindingRefused, "binary manifest differs"):
                modified(binary=bytes(changed))
        changed_json = dict(native)
        changed_json[order[0]] = "0" * 64
        with self.assertRaisesRegex(binding.BindingRefused, "native manifest differs"):
            modified(manifest=changed_json)
        changed_files = deepcopy(files)
        changed_files[order[0]]["bytes"] += 1
        with self.assertRaisesRegex(binding.BindingRefused, "binary manifest differs"):
            modified(native_files=changed_files)
        changed_files = deepcopy(files)
        changed_files[order[0]]["sha256"] = "0" * 64
        with self.assertRaisesRegex(binding.BindingRefused, "source pins differ"):
            modified(native_files=changed_files)
        wrong_report = deepcopy(report)
        wrong_report["source_bytes"] += 1
        with self.assertRaisesRegex(binding.BindingRefused, "binary manifest differs"):
            modified(record=wrong_report)
        for ordinal in range(11):
            changed = deepcopy(report)
            changed["calls"][ordinal]["process_ownership"]["qualification_seconds"] += 1
            with self.subTest(original_call=ordinal), self.assertRaisesRegex(
                    binding.BindingRefused, "normal call omitted"):
                modified(record=changed)
        self.assertTrue(binding.check_normal_generation(declared, capture, native))


class Current1923OrdinaryDomainTests(unittest.TestCase):
    """Current physical source and retained admission controls; no release claim."""

    @staticmethod
    def modules():
        from tools import hia_current_composition_ordinary_binding as binding
        from tools import hia_current_composition_ordinary_views as views
        return binding, views

    def test_current_domain_is_independent_and_registry_remains_unbound(self):
        binding, _ = self.modules()
        self.assertEqual(binding.profile_domain(binding.CURRENT_SOURCE_PROFILE), (
            "current-composition-1923-post-release-and-publication-v1", 1923, 1922,
            115699, "2469ad538c9f9f981e0dd2521fc2b37693f9d342cb49fe9542f9bde96d56659f"))
        self.assertEqual(binding.profile_domain(binding.SOURCE_PROFILE)[1:3], (1913, 1912))
        self.assertEqual(binding.authority_pin(binding.SOURCE_PROFILE), binding.AUTHORITY_PIN)
        self.assertEqual(binding.authority_pin(binding.CURRENT_SOURCE_PROFILE),
                         binding.pin((ROOT / binding.AUTHORITY).read_bytes()))
        class UnreadArguments:
            def __getattribute__(self, name):
                raise AssertionError("an unbound registry cannot consume caller inputs")
        for profile in (binding.SOURCE_PROFILE, binding.CURRENT_SOURCE_PROFILE):
            self.assertIsNone(binding.REGISTRY[profile])
            for operation in ("ordinary", "component"):
                with self.subTest(profile=profile, operation=operation):
                    with self.assertRaisesRegex(binding.BindingRefused, "UNBOUND"):
                        binding.dispatch(ROOT, operation, profile=profile, args=UnreadArguments())

    def test_loaded_domain_replacement_and_cross_profile_values_refuse(self):
        from types import MappingProxyType
        binding, _ = self.modules()
        for profile in (None, False, 1923, "", binding.CURRENT_INPUT_PROFILE,
                        "native-current-composition-1924-v1"):
            with self.subTest(profile=profile), self.assertRaisesRegex(
                    binding.BindingRefused, "unknown source profile"):
                binding.profile_domain(profile)
        changed = dict(binding.SOURCE_DOMAINS)
        row = list(changed[binding.CURRENT_SOURCE_PROFILE])
        row[1], row[2] = 1913, 1912
        changed[binding.CURRENT_SOURCE_PROFILE] = tuple(row)
        with patch.object(binding, "SOURCE_DOMAINS", MappingProxyType(changed)):
            with self.assertRaisesRegex(binding.BindingRefused, "executing source literal"):
                binding.profile_domain(binding.CURRENT_SOURCE_PROFILE)
        with patch.object(binding, "CURRENT_SOURCE_PROFILE", binding.SOURCE_PROFILE):
            with self.assertRaisesRegex(binding.BindingRefused, "registry profile differs"):
                binding.registry("native-current-composition-1923-v1")

    def test_complete_real_1923_native_map_uses_original_release_validator(self):
        binding, _ = self.modules()
        authority = binding.document((ROOT / binding.AUTHORITY).read_bytes())
        files = {name: binding.pin((ROOT / name).read_bytes()) for name in authority["paths"]}
        self.assertEqual(len(files), 1923)
        self.assertEqual(files[binding.CONTRACT], {
            "bytes": 377372, "sha256": "42197a3a37352bd716b88decb33db18fef776000a47c4aaffe654639f0143585"})
        validator = binding.VALIDATOR_MODULE.replace(".", "/") + ".py"
        captures = dict(files)
        captures[validator] = binding.pin((ROOT / validator).read_bytes())
        capture = binding.Capture(ROOT, captures, {})
        code = binding.CodeCustody(capture)
        source = {"native_files": files, "contract": files[binding.CONTRACT]}
        native, contract = binding.current_native_map(
            capture, source, code, profile=binding.CURRENT_SOURCE_PROFILE)
        self.assertEqual(native, {name: item["sha256"] for name, item in files.items()})
        self.assertEqual(len(contract["source_identity"]["files"]), 1922)
        with self.assertRaisesRegex(binding.BindingRefused, "actual authority differs"):
            binding.current_native_map(capture, source, code, profile=binding.SOURCE_PROFILE)
        wrong = dict(source, native_files={name: value for name, value in files.items()
                                        if name != binding.CONTRACT})
        with self.assertRaisesRegex(binding.BindingRefused, "complete native membership differs"):
            binding.current_native_map(capture, wrong, code, profile=binding.CURRENT_SOURCE_PROFILE)
        self.assertTrue(capture.verify())
        self.assertTrue(code.verify())
        self.assertTrue(all(value is None for value in binding.REGISTRY.values()))

    def test_current_supplier_provenance_cannot_reuse_old_domain_or_grant_qualification(self):
        from copy import deepcopy
        binding, _ = self.modules()
        identities = {name: binding.pin(("synthetic-current1923-" + name).encode())
                      for name in binding.INPUT_NAMES}
        selected = {"profile": binding.CURRENT_INPUT_PROFILE, "inputs": identities,
            "source": {"commit": "a" * 40, "tree": "b" * 40},
            "native_sources": 1923, "cold_sources": 1922,
            "source_profile": binding.CURRENT_SOURCE_PROFILE}
        obtain = binding.selected_supplier(selected)
        self.assertEqual(obtain(binding.CURRENT_INPUT_PROFILE), selected)
        with self.assertRaisesRegex(binding.BindingRefused, "unknown supplier profile"):
            obtain(binding.INPUT_PROFILE)
        scope = binding.retained_programs((ROOT / binding.REPLAY).read_bytes(), {
            "require": binding.require, "Path": Path, "_supplier_profile": obtain})
        record = {"schema": "hepta.hia.current-constructor-native-input-provenance.v2",
            "input_domain": binding.CURRENT_INPUT_PROFILE,
            "post_release_report": identities["post_release_report"],
            "publication_report": identities["publication_report"], "cold_report": identities["cold_report"],
            "compiler_generations": [identities["compiler"]] * 3,
            "source_builder": identities["source_builder"], "native_source_count": 1923,
            "native_source_domain_matches_current": True,
            "actual_retained_supplier_source": "/synthetic-current1923",
            "actual_retained_supplier_identity": selected["source"],
            "old_seed_report_used": False, "new_cold_run_claimed": False,
            "default_public_both_profiles_qualified": False,
            "whole_current_release_qualification_transferred": False}
        native = {"authority_paths": 1923, "source_files": 1922,
            "source_profile": binding.CURRENT_SOURCE_PROFILE, "normal_source_domain_check_passed": True}
        self.assertTrue(scope["check_provenance"](record, identities, native_contract=native))
        for key, value in (("native_source_count", 1913), ("input_domain", binding.INPUT_PROFILE),
                ("old_seed_report_used", True), ("new_cold_run_claimed", True),
                ("default_public_both_profiles_qualified", True),
                ("whole_current_release_qualification_transferred", True)):
            altered = deepcopy(record)
            altered[key] = value
            with self.subTest(field=key), self.assertRaises(binding.BindingRefused):
                scope["check_provenance"](altered, identities, native_contract=native)
        selected["cold_sources"] = 1912
        with self.assertRaisesRegex(binding.BindingRefused, "fixed supplier changed"):
            obtain(binding.CURRENT_INPUT_PROFILE)

    def test_current_generation_selection_restores_all_retained_program_bytes(self):
        binding, views = self.modules()
        original = (ROOT / (views.GENERATION.replace(".", "/") + ".py")).read_bytes()
        node = views._definition((ROOT / views.SELF).read_bytes(), "build_generation", "_Views")
        assignment = next(item for item in node.body if isinstance(item, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "edits"
                                  for target in item.targets))
        retained = tuple(tuple(ast.literal_eval(value) for value in row.elts)
                         for row in assignment.value.elts)
        selected = object.__new__(views._Views)
        for profile, count in ((binding.SOURCE_PROFILE, 1913),
                               (binding.CURRENT_SOURCE_PROFILE, 1923)):
            selected.owner = SimpleNamespace(profile=profile, domain=binding.profile_domain(profile))
            edits = retained + selected.generation_domain_edits()
            raw = views.selected_source(original, edits)
            self.assertIn(('"source_files": %d, "authority_paths": %d,' % (count - 1, count)).encode(), raw)
            self.assertIn(('"source_profile": "' + profile + '",').encode(), raw)
            restored = raw
            for before, after in reversed(edits):
                self.assertEqual(restored.count(after.encode()), 1)
                restored = restored.replace(after.encode(), before.encode(), 1)
            self.assertEqual(restored, original)
            self.assertEqual(ast.dump(ast.parse(restored)), ast.dump(ast.parse(original)))
        selected.owner.domain = binding.profile_domain(binding.SOURCE_PROFILE)
        with self.assertRaisesRegex(binding.BindingRefused, "another domain"):
            selected.generation_domain_edits()

    def test_full_reader_successor_has_complete_byte_inverse(self):
        binding, _ = self.modules()
        original = binding.EXECUTED_SOURCE
        for before, after in reversed(CURRENT_DOMAIN_READER_EDITS):
            self.assertEqual(original.count(after.encode()), 1)
            original = original.replace(after.encode(), before.encode(), 1)
        self.assertEqual(binding.pin(original), {
            "bytes": 56359, "sha256": "64c450d2ddb389242b51615d5ce8ca5d9124c5c1e6380353c6065c2cb140b294"})
        replayed = original
        for before, after in CURRENT_DOMAIN_READER_EDITS:
            self.assertEqual(replayed.count(before.encode()), 1)
            replayed = replayed.replace(before.encode(), after.encode(), 1)
        self.assertEqual(replayed, binding.EXECUTED_SOURCE)
        old_functions = {item.name: ast.get_source_segment(original.decode(), item)
                         for item in ast.parse(original).body if isinstance(item, ast.FunctionDef)}
        new_functions = {item.name: ast.get_source_segment(binding.EXECUTED_SOURCE.decode(), item)
                         for item in ast.parse(binding.EXECUTED_SOURCE).body if isinstance(item, ast.FunctionDef)}
        for name in ("retained_programs", "replay_relation", "select_adapter", "physical_namespace"):
            self.assertEqual(new_functions[name], old_functions[name])


if __name__ == "__main__":
    unittest.main()
