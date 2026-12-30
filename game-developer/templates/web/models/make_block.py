"""Builds the block in NucleonModeller from its design and writes block.glb into the folder given.

    python models/make_block.py <output folder>          NMODELLER_BIN or `nmodeller` on PATH

make_block_plain.py writes the same file name with the standard library only (a plain box, no bevel).
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from design.block import plan  # noqa: E402


def script():
    # The design has y up and z forward, the modeller z up: the export turns it back. Colours are sRGB, 0 to 1.
    width, height, length = plan.DESIGN["size"]
    x, y, z = plan.centre()
    return (f'block = box({width}, {length}, {height}) | bevel("all", {plan.DESIGN["bevel"]}, 3) | move({x}, {-z}, {y}) '
            f'| mat("block", color=({", ".join(map(str, plan.DESIGN["colour"]))}), roughness=0.5)\n')


def main():
    exe = os.environ.get("NMODELLER_BIN") or shutil.which("nmodeller")
    if not exe:
        sys.exit("nmodeller not found: set NMODELLER_BIN, or use make_block_plain.py for a first run")
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "block.forma").write_text(script(), encoding="utf-8")
        made = subprocess.run([exe, "eval", "--scene", "block.forma", "--out", "block.glb"], cwd=tmp, capture_output=True, text=True)
        if made.returncode:
            sys.exit((made.stderr or made.stdout).strip())
        shutil.copy(Path(tmp) / "block.glb", out / "block.glb")
    print(f"block.glb: {(out / 'block.glb').stat().st_size} bytes")


if __name__ == "__main__":
    main()
