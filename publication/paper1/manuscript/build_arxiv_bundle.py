"""Build the private arXiv-style TeX source bundle from paper.md (Track W).

Reproducible replacement for the hand-assembled bundle. Steps:
  1. pandoc (same defaults as the PDF build) -> standalone paper.tex, with
     citeproc resolving citations into the document and the preamble inlined;
  2. rewrite every \\includegraphics path to figures/<basename>.pdf and copy
     exactly those figures into the bundle;
  3. copy references.bib, latex/header.tex and the paper licence notice for audit;
  4. compile with tectonic in a scratch copy and keep only paper.pdf.

No inference, no network beyond tectonic's TeX package cache, no upload.

Run from the repo root (mise puts tectonic on PATH):
    mise exec -- python3 publication/paper1/manuscript/build_arxiv_bundle.py
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MS = Path(__file__).resolve().parent
ROOT = MS.parents[2]
OUT = MS / "arxiv_bundle"
FIG_DIRS = [MS / "figures", MS.parent / "figures"]


def run(cmd: list[str], cwd: Path) -> None:
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.stderr.write(res.stdout + res.stderr)
        raise SystemExit(f"command failed: {' '.join(cmd)}")


def find_figure(name: str) -> Path:
    for d in FIG_DIRS:
        p = d / name
        if p.exists():
            return p
    raise SystemExit(f"figure not found: {name}")


def main() -> None:
    # Keep the hand-written README; rebuild everything else.
    readme = (OUT / "README.md").read_text() if (OUT / "README.md").exists() else None
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "figures").mkdir(parents=True)
    (OUT / "latex").mkdir()
    if readme is not None:
        (OUT / "README.md").write_text(readme)

    tex = OUT / "paper.tex"
    run(["pandoc", "--defaults", str(MS / "pandoc.yaml"), "-t", "latex", "-s", "-o", str(tex)], ROOT)

    src = tex.read_text()
    figs: list[str] = []

    def repl(m: re.Match) -> str:
        name = Path(m.group(2)).name
        figs.append(name)
        return f"{m.group(1)}{{figures/{name}}}"

    src = re.sub(r"(\\includegraphics(?:\[[^\]]*\])?)\{([^}]+\.pdf)\}", repl, src, flags=re.S)
    tex.write_text(src)
    for name in sorted(set(figs)):
        shutil.copy2(find_figure(name), OUT / "figures" / name)

    shutil.copy2(MS / "references.bib", OUT / "references.bib")
    shutil.copy2(MS / "latex" / "header.tex", OUT / "latex" / "header.tex")
    shutil.copy2(ROOT / "PAPER_LICENSE.md", OUT / "PAPER_LICENSE.md")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "bundle"
        shutil.copytree(OUT, work)
        run(["tectonic", "-X", "compile", "paper.tex"], work)
        shutil.copy2(work / "paper.pdf", OUT / "paper.pdf")

    print(f"bundle: {OUT.relative_to(ROOT)} | figures: {len(set(figs))} | paper.pdf rebuilt")


if __name__ == "__main__":
    main()
