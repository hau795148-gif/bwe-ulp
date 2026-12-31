"""Scan package paths and contents. Run with --self-test for planted controls."""
import argparse
from collections import Counter
import gzip
from pathlib import Path
import re
import tempfile
import zipfile

RULES = {
    "home path": rb"/(?:ho" rb"me|Users)/",
    "host": rb"\bSERVER[-_ ]?0[1-9]\b",
    "board identifier": rb"\bKR260[-_ ]?0[1-9]\b",
    "account": rb"\b(?:ubun" rb"tu|h" rb"au|cla" rb"ude-3)\b",
    "at sign": bytes([64]),
    "credential": rb"(?:sk-[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{24,}|AKIA[A-Z0-9]{16}|BEGIN [A-Z ]*PRIVATE KEY|(?:password|api[_-]?key|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,})",
    "hardware file": rb"\.(?:s?v|svh|vhd|gds|def|spef|lef|lib|bit|odb|sdf|xclbin|pdk)\b",
    "hardware statement": rb"\b(?:end" rb"mod" rb"ule|mod" rb"ule)\b",
    "internal path": rb"\b(?:AUTO" rb"_[A-Z][A-Z0-9_]*|AI_ORCH" rb"ESTRATOR|LEA" rb"DER|BWE_SO" rb"TA|tiny_audio" rb"_dsa)\b",
    "retired vocabulary": (
        rb"(?<![a-z0-9])(?:LEA" rb"D[_-]R\d+|lea" rb"d_source_\d+|R\d+(?:\.\d+)?[a-z]*|"
        rb"x\d{2,4}[a-z]*|E[0-3]|AR" rb"CH[23]|SO" rb"N2|V8" rb"LP(?:_[a-z0-9]+)*|"
        rb"[a-z0-9_]+_CO" rb"W_[a-z0-9_]+)(?![a-z0-9])"
    ),
    "IPv4 address": rb"(?<![-.\d])(?:\d{1,3}\.){3}\d{1,3}(?![-.\d])",
}
PATTERNS = {name: re.compile(pattern, 0 if name == "internal path" else re.I) for name, pattern in RULES.items()}

# The first author's public name contains a word that is also an account name.
AUTHOR = b"Long H" b"au"

def matches(data, binary=False):
    data = data.replace(AUTHOR, b"")
    return {name for name, pattern in PATTERNS.items()
            if (not binary or name not in {"at sign", "hardware file", "retired vocabulary"}) and pattern.search(data)}

def inspect(root):
    detected = Counter()
    for path in sorted(root.rglob("*")):
        if {".git", "__pycache__"} & set(path.relative_to(root).parts):
            continue
        relative = path.relative_to(root).as_posix()
        found = matches(relative.encode())
        if path.is_symlink():
            found.add("symbolic link")
        elif path.is_file():
            if path.suffix == ".gz":
                found |= matches(gzip.decompress(path.read_bytes()))
            elif path.suffix == ".npz":
                with zipfile.ZipFile(path) as archive:
                    for member in archive.namelist():
                        found |= matches(member.encode())
                        found |= matches(b"\n".join(re.findall(rb"[ -~]{5,}", archive.read(member))), binary=True)
            elif path.suffix in {".bin", ".npy"}:
                found |= matches(b"\n".join(re.findall(rb"[ -~]{5,}", path.read_bytes())), binary=True)
            else:
                found |= matches(path.read_bytes())
        if found:
            detected.update(found)
            print(relative, ", ".join(sorted(found)))
    return detected

def self_test():
    controls = [
        b"/ho" b"me/person/x", b"SER" b"VER-01", b"KR" b"260-04", b"ubun" b"tu",
        bytes([64]), b"gh" b"p_" + b"a" * 26, b"design." b"sv",
        b"mod" b"ule x", b"end" b"mod" b"ule", b"AU" b"TO_TEST", b"192." b"168.0.1",
        b"design." b"v", b"design." b"gds", b"image." b"bit",
        b"p" + bytes([64]) + b"example.invalid", b"/Us" b"ers/person/x",
    ]
    retired = [
        b"R" b"9f", b"LEA" b"D_" b"R" b"5", b"LEA" b"D_" b"R" b"7", b"x" b"120", b"R" b"8.2c",
        b"E" b"0", b"E" b"1", b"E" b"2", b"E" b"3", b"AR" b"CH2", b"AR" b"CH3",
        b"SO" b"N2", b"V8" b"LP_SAMPLE", b"demo_CO" b"W_example", b"lea" b"d_source_1",
        b"R" b"45", b"r" b"54",
    ]
    assert all(matches(value) == {"retired vocabulary"} for value in retired)
    assert not matches(AUTHOR) and matches(AUTHOR + b" h" b"au") == {"account"}
    boards = [b"KR" b"260-02"]
    assert all(matches(value) == {"board identifier"} for value in boards)
    controls.extend(retired + boards)
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        for index, data in enumerate(controls):
            (root / f"plant_{index}.txt").write_bytes(data)
        detected = inspect(root)
    assert set(detected) == set(RULES) and sum(detected.values()) == len(controls)
    print(f"Privacy controls detected {len(controls)} plants in {len(RULES)} categories")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif inspect(Path(__file__).resolve().parent):
        raise SystemExit(1)
    else:
        print("Privacy scan clean")
