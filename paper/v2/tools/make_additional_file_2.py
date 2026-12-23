"""Additional file 2: the decision log (notes/decision.md) as a PDF, for publication with the paper.

pandoc is not installed on the machine that produced the paper, so this converts the log's Markdown subset
(headings, paragraphs, "- " lists, "---" rules, pipe tables; **bold**, *italic*, `code`) to LaTeX itself and
compiles it with pdfLaTeX; the log's Unicode symbols are mapped to LaTeX in UNICODE (the build stops on any
character not in the map; LuaLaTeX's font loader is not installed there). Standard library only.

Section numbers are kept exactly as in the log (the paper cites "Additional file 2, §n"); §10 follows §18,
as in the log. Each table row becomes a block (the decision, then its evidence and where it is implemented),
because some rows are longer than a page. For publication the converter makes the edits in PUBLIC_EDITS
(each is applied exactly as often as stated, or the build stops) and leaves out the closing "Open" list
(internal working notes). The log itself is not changed.

    python paper/v2/tools/make_additional_file_2.py     # -> paper/v2/upload/additional_file_2.{tex,pdf}
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[os.pardir] * 3))
SRC = os.path.join(ROOT, "notes", "decision.md")
OUT_DIR = os.path.join(ROOT, "paper", "v2", "upload")

# (old, new, expected count). Internal remarks: who asked for or approved a step, the assistant tools used to
# draft a script, and local scratch paths. The decisions, evidence and numbers are unchanged.
PUBLIC_EDITS = [
    ("user's go-ahead to proceed overnight; reversible", "reversible", 1),
    ("user's go-ahead", "author decision", 1),
    ("(agent, reviewed; key grid re-computed independently)", "(key grid re-computed independently)", 1),
    ("(agent, reviewed)", "(reviewed)", 1),
    ("(found by the figures agent, checked)", "(found while drawing the figures, checked)", 1),
    ("the literature agent's hypothesis", "the hypothesis", 1),
    ("scratch experiment (`scratchpad/elev_axis_exp.py`, not kept)", "scratch experiment (not kept)", 1),
    ("Fixed-posture check (scratchpad `verify_claim.py`)", "Fixed-posture check (script not kept)", 1),
    ("hostile review", "adversarial review", 1),
    ("(CLAUDE.md: ", "(project notes: ", 1),
    ("MyoArm stays upstream, CLAUDE.md", "MyoArm stays upstream", 1),
    ("README, CLAUDE.md, literature review corrected", "README, project notes, literature review corrected", 1),
]
# "user" is the project's lead author throughout the log.
USER_WORDS = [(r"\bUser\b", "Author"), (r"\buser's\b", "author's"), (r"\buser\b", "author")]
DROP_SECTIONS = ("Open",)


def public_text(s: str) -> str:
    for old, new, n in PUBLIC_EDITS:
        if s.count(old) != n:
            sys.exit(f"public edit expected {n}x, found {s.count(old)}x: {old!r}")
        s = s.replace(old, new)
    for pat, new in USER_WORDS:
        s = re.sub(pat, new, s)
    # pointers to the local, copyrighted copies of the papers read (pdfs/N.pdf, not distributed)
    pdf = r"`?pdfs/[\w.-]+\.pdf`?"
    s = re.sub(rf"{pdf}(?:, {pdf})+", "full texts read", s)
    s = re.sub(pdf, "full text read", s)
    for name in DROP_SECTIONS:
        m = re.search(rf"^## {name}\n", s, flags=re.M)
        if m:
            nxt = re.search(r"^## ", s[m.end():], flags=re.M)
            s = s[:m.start()] + (s[m.end() + nxt.start():] if nxt else "")
    return s


SPECIAL = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#", "%": r"\%",
           "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}",
           ">": r"\textgreater{}", "|": r"\textbar{}"}


M = r"\ensuremath"
UNICODE = {"§": r"\S{}", "°": r"\textdegree{}", "±": M + r"{\pm}", "²": r"\textsuperscript{2}",
           "³": r"\textsuperscript{3}", "¹": r"\textsuperscript{1}", "⁴": r"\textsuperscript{4}",
           "⁵": r"\textsuperscript{5}", "⁶": r"\textsuperscript{6}", "⁻": M + r"{^{-}}", "ᵀ": M + r"{^{\mathsf{T}}}",
           "ᵢ": M + r"{_{i}}", "₀": M + r"{_{0}}", "µ": r"\textmu{}", "μ": M + r"{\mu}", "·": r"\textperiodcentered{}",
           "½": r"\textonehalf{}", "×": M + r"{\times}", "÷": M + r"{\div}", "Σ": M + r"{\Sigma}",
           "Ω": M + r"{\Omega}", "β": M + r"{\beta}", "ε": M + r"{\varepsilon}", "ζ": M + r"{\zeta}",
           "θ": M + r"{\theta}", "λ": M + r"{\lambda}", "π": M + r"{\pi}", "ρ": M + r"{\rho}", "τ": M + r"{\tau}",
           "ω": M + r"{\omega}", "–": r"\textendash{}", "—": r"\textemdash{}", "‖": M + r"{\|}", "…": r"\ldots{}",
           "←": M + r"{\leftarrow}", "→": M + r"{\rightarrow}", "↔": M + r"{\leftrightarrow}",
           "∂": M + r"{\partial}", "∈": M + r"{\in}", "−": r"\textminus{}", "√": M + r"{\surd}",
           "∝": M + r"{\propto}", "∪": M + r"{\cup}", "≈": M + r"{\approx}", "≠": M + r"{\neq}",
           "≤": M + r"{\leq}", "≥": M + r"{\geq}"}
LATIN = set("áàâäãåéèêëíìîïóòôöõøúùûüñçÁÉÍÓÖØÚÜÑÇßæÆœŒ")   # T1 + utf8 inputenc set them directly


def char(c: str) -> str:
    if c in SPECIAL:
        return SPECIAL[c]
    if c in UNICODE:
        return UNICODE[c]
    if ord(c) < 128 or c in LATIN:
        return c
    sys.exit(f"character {c!r} (U+{ord(c):04X}) is not in UNICODE")


def esc(t: str) -> str:
    return "".join(char(c) for c in t)


def code(t: str) -> str:
    # breakable after / . _ - and similar, so long paths do not overrun the margin
    out = []
    for c in t:
        out.append(char(c))
        if c in "/._-,=(":
            out.append(r"\allowbreak{}")
    return r"\texttt{" + "".join(out) + "}"


def inline(t: str) -> str:
    # code spans become placeholders first, so that emphasis may span them
    spans = []

    def hold(m):
        spans.append(code(m.group(1)))
        return f"\x00{len(spans) - 1}\x00"

    t = re.sub(r"`([^`]+)`", hold, t)
    t = esc(t.replace("\\|", "|"))       # GitHub's escaped pipe
    t = re.sub(r'"([^"]*)"', r"``\1''", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)([^*]+?)(?<!\s)\*(?![\w*])", r"\\emph{\1}", t)
    return re.sub("\x00(\\d+)\x00", lambda m: spans[int(m.group(1))], t)


def cells(line: str) -> list[str]:
    """Split a pipe-table row. Column separators have whitespace (or the line's end) on both sides; a pipe
    touching text is literal (the log writes absolute values as |x|), as is any pipe inside a code span."""
    line = line.strip()
    out, cur, in_code = [], "", False
    for k, c in enumerate(line):
        if c == "`":
            in_code = not in_code
        sep = (c == "|" and not in_code and (k == 0 or line[k - 1].isspace())
               and (k == len(line) - 1 or line[k + 1].isspace()))
        if sep:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    out.append(cur.strip())
    return out[1:-1]                      # drop the empty pieces before the first and after the last pipe


N_ROWS = [0]


def table(lines: list[str], head: list[str] | None) -> tuple[str, list[str]]:
    """A block of pipe lines. With a header and separator it starts a table; without them it continues the
    previous table (the log has blank lines inside some tables, after which GitHub would print the rows as
    plain text)."""
    if len(lines) > 1 and re.match(r"\|\s*:?-{3,}", lines[1]):
        head, rows = cells(lines[0]), lines[2:]
    elif head is not None:
        rows = lines
    else:
        sys.exit(f"pipe block without a header: {lines[0][:80]}")
    out = []
    for l in rows:
        row = cells(l)
        N_ROWS[0] += 1
        if len(row) > len(head):          # GitHub would drop the extra cells; keep them in the last column
            print(f"note: row with {len(row)} cells (header {len(head)}), extra cells joined: {l[:70]}")
            row = row[:len(head) - 1] + [" ".join(row[len(head) - 1:])]
        row = row + [""] * (len(head) - len(row))   # fewer cells are padded, as GitHub renders them
        blk = [r"\begin{logrow}", inline(row[0])]
        for name, cell in zip(head[1:], row[1:]):
            if cell:
                blk.append(r"\par\smallskip{\small\textsc{" + esc(name.lower()) + r"}\quad " + inline(cell) + "}")
        blk.append(r"\end{logrow}")
        out.append("\n".join(blk))
    return "\n".join(out), head


def convert(md: str) -> str:
    lines = md.splitlines()
    out, i, head = [], 0, None
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1
            continue
        if l.startswith("# "):
            out.append(r"\begin{center}{\Large\bfseries " + inline(l[2:]) + r"}\end{center}")
            i += 1
        elif l.startswith("## "):
            h, head = inline(l[3:].strip()), None
            out.append(r"\section*{" + h + "}\n" + r"\addcontentsline{toc}{section}{" + h + "}")
            i += 1
        elif l.strip() == "---":
            i += 1
        elif l.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            txt, head = table(lines[i:j], head)
            out.append(txt)
            i = j
        elif l.startswith("- "):
            items = []
            while i < len(lines) and (lines[i].startswith("- ") or lines[i].startswith("  ")):
                if lines[i].startswith("- "):
                    items.append(lines[i][2:])
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append(r"\begin{itemize}" + "".join(r"\item " + inline(t) + "\n" for t in items) + r"\end{itemize}")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||- |---)", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(inline(" ".join(para)) + "\n")
    return "\n\n".join(out)


PREAMBLE = r"""\documentclass[10pt,a4paper]{article}
\usepackage[margin=2.2cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage{textcomp}
\usepackage{amsmath,amssymb}
\usepackage{microtype}
\usepackage[hidelinks]{hyperref}
\usepackage{xcolor}
\setlength{\parindent}{0pt}
\setlength{\parskip}{3pt}
\sloppy
\newenvironment{logrow}{\par\medskip\noindent}{\par\smallskip\noindent{\color{black!25}\rule{\linewidth}{0.4pt}}\par}
\begin{document}
\begin{center}{\large\bfseries Additional file 2: Decision log}\end{center}
\noindent\textit{Supplement to: A stroke-impaired musculoskeletal arm, evaluated against drinking kinematics, as an open test bench for upper-limb exoskeleton controllers}\par\medskip
\noindent This is the project's decision log (\texttt{notes/decision.md} in the repository, version
\texttt{%(commit)s}), converted to PDF. ``Additional file~2, \S n'' in the paper refers to section $n$ here.
Section numbers are those of the log; \S10 (scope and plan) follows \S18, as in the log. Each entry gives the
decision, its evidence and where it is implemented in the code; entries are in the order they were made,
and a later entry that corrects an earlier one says so. For publication, remarks on who asked for or
approved a step, references to the drafting tools, local scratch paths and pointers to local copies of
the papers read were removed, ``user'' (the lead
author) reads ``author'', and the internal list of open items at the end of the log is left out; no decision,
evidence or number was changed.
\tableofcontents
\bigskip
"""


def main():
    md = public_text(open(SRC, encoding="utf-8").read())
    n_md = sum(1 for l in md.splitlines() if l.startswith("|") and not re.match(r"\|\s*:?-{3,}", l)) \
        - sum(1 for k, l in enumerate(md.splitlines()[1:], 1) if re.match(r"\|\s*:?-{3,}", l))
    commit = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%h", "--", "notes/decision.md"],
                            capture_output=True, text=True).stdout.strip() or "unknown"
    dirty = subprocess.run(["git", "-C", ROOT, "diff", "--quiet", "--", "notes/decision.md"]).returncode != 0
    body = convert(md)
    if N_ROWS[0] != n_md:
        sys.exit(f"{N_ROWS[0]} table rows converted, {n_md} in the log")
    tex = PREAMBLE.replace("%(commit)s", commit + ("+uncommitted" if dirty else "")) + body + "\n\\end{document}\n"
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "additional_file_2.tex")
    with open(path, "w", encoding="utf-8") as f:
        f.write(tex)
    for _ in range(2):
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "additional_file_2.tex"],
                           cwd=OUT_DIR, capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit(r.stdout[-3000:])
    log = open(os.path.join(OUT_DIR, "additional_file_2.log"), encoding="utf-8", errors="replace").read()
    missing = sorted(set(re.findall(r"Missing character: There is no (\S+)", log)))
    print(f"{N_ROWS[0]} entries; wrote {os.path.join(OUT_DIR, 'additional_file_2.pdf')}; missing glyphs: {missing or 'none'}; "
          f"overfull boxes: {log.count('Overfull')}")


if __name__ == "__main__":
    main()
