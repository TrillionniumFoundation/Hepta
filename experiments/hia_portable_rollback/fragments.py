"""Optional independent assembly of the stage and commit fragments."""
from pathlib import Path
import subprocess,struct

HERE=Path(__file__).resolve().parent


def fragments():
    for arch in ("x86_64","aarch64"):
        src=(HERE/(arch+".S")).read_text().split("/* split */")
        for half,s in enumerate(src):
            if half:
                s=(".intel_syntax noprefix\n" if arch=="x86_64" else "")+".text\n"+s
            image=subprocess.check_output(["clang","--target="+arch+"-linux-gnu","-c","-x","assembler","-o","-","-"],input=s.encode())
            tab,=struct.unpack_from("<Q",image,40)
            n,idx=struct.unpack_from("<HH",image,60)
            sections=[struct.unpack_from("<IIQQQQIIQQ",image,tab+64*j) for j in range(n)]
            if any(row[1] in (4,9) and row[5] for row in sections):
                raise ValueError("fragment contains relocation")
            labels=sections[idx][4]
            text,=[s for s in sections if image[labels+s[0]:].startswith(b".text\0")]
            yield image[text[4]:text[4]+text[5]].hex()


if __name__=="__main__":
    print(*fragments(),sep="\n")
