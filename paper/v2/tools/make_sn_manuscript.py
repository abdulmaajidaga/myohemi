"""Build the JNER submission manuscript in the Springer Nature template (sn-jnl, December 2024 version).

The template asks for one .tex file (no \\input) with figures attached separately. This script flattens
the working sources (main.tex, abstract.tex, the section files, the tables and their generated rows) into
paper/v2/upload/manuscript/manuscript.tex, with:
  - sn-jnl front matter (title, authors, affiliation, structured abstract, keywords);
  - class options referee (double spacing), lineno (line numbers), sn-vancouver-num (Vancouver, numbered);
  - references to Additional file 1 (Tables S1-S5, its sections) written out as text, since the journal
    compiles the manuscript without that file;
  - the figure files copied next to it (flat), plus sn-jnl.cls, sn-vancouver-num.bst and the .bib;
and compiles it there (latexmk), so manuscript.bbl is ready to upload. The working main.tex is unchanged.

    python paper/v2/tools/make_sn_manuscript.py      # after building additional_file_1 (its .aux is read)
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

V2 = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(V2, "upload", "manuscript")
TEMPLATE = os.path.join(V2, "sn-template", "sn-article-template")

TITLE = ("A stroke-impaired musculoskeletal arm, evaluated against drinking kinematics, as an open test bench "
         "for upper-limb exoskeleton controllers")
SHORT_TITLE = "A stroke-impaired arm as an exoskeleton test bench"
# Same people and addresses as main.tex's title page (taken from v1 of the paper); checked below.
AUTHORS = r"""\author*[1]{\fnm{Abdul Maajid} \sur{Aga}}\email{abdulmaajidaga@outlook.com}

\author[1]{\fnm{Shawgi} \sur{Mounis}}\email{S.Mounis@hw.ac.uk}

\affil*[1]{\orgdiv{Department of Engineering and Physical Sciences}, \orgname{Heriot-Watt University Dubai
Campus}, \orgaddress{\street{Dubai Knowledge Park, PO Box 501745}, \city{Dubai}, \country{United Arab
Emirates}}}"""
MAIN_MUST_CONTAIN = ["Abdul Maajid Aga", "Shawgi Mounis", "abdulmaajidaga@outlook.com", "S.Mounis@hw.ac.uk",
                     "Heriot-Watt University Dubai Campus", "PO Box 501745"]


def read(name):
    return open(os.path.join(V2, name), encoding="utf-8").read()


def strip_comments(s):
    """Drop full-line comments and trailing comments (an unescaped %), keep the line structure."""
    out = []
    for line in s.splitlines():
        if line.lstrip().startswith("%"):
            continue
        m = re.search(r"(?<!\\)%", line)
        out.append(line[:m.start()].rstrip() if m else line)
    return "\n".join(out)


def flatten(s, depth=0):
    """Inline \\input{file} and the primitive \\csname @@input\\endcsname file (generated table rows)."""
    if depth > 5:
        raise RuntimeError("input nesting too deep")

    def inc(path):
        p = path if path.endswith(".tex") else path + ".tex"
        return flatten(strip_comments(read(p)), depth + 1)

    s = re.sub(r"\\csname @@input\\endcsname\s+(\S+)", lambda m: inc(m.group(1)), s)
    s = re.sub(r"\\input\{([^}]+)\}", lambda m: inc(m.group(1)), s)
    return s


def af1_labels():
    aux = os.path.join(V2, "additional_file_1.aux")
    if not os.path.exists(aux):
        sys.exit("build additional_file_1.tex first (its .aux holds the Table S numbers)")
    return {m.group(1): m.group(2) for m in
            re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", open(aux, encoding="utf-8").read())}


def fit_tables(s):
    """sn-jnl wraps every `table` in threeparttable, which breaks a tabular inside a box (\\resizebox,
    adjustbox; tested: the table errors, or with the tabular pre-boxed its caption and table are dropped).
    `table*` is not wrapped and, in this one-column layout, floats like `table`, so every table uses it;
    a tabular not already resized is shrunk only if wider than the text (adjustbox, max width)."""
    n = 0

    def one(m):
        nonlocal n
        n += 1
        opt, inner = m.group(1) or "", m.group(2)
        if r"\resizebox" not in inner:
            inner = re.sub(r"(\\begin\{tabular\}.*?\\end\{tabular\})",
                           lambda t: "\\begin{adjustbox}{max width=\\linewidth}\n" + t.group(1) + "\n\\end{adjustbox}",
                           inner, count=1, flags=re.S)
        return r"\begin{table*}" + opt + inner + r"\end{table*}"

    s = re.sub(r"\\begin\{table\}(\[[^\]]*\])?(.*?)\\end\{table\}", one, s, flags=re.S)
    return s, n


def between(s, start, end):
    i = s.index(start)
    j = s.index(end, i)
    return s[i:j]


def main():
    main_tex = read("main.tex")
    for x in MAIN_MUST_CONTAIN:
        if x not in main_tex:
            sys.exit(f"main.tex title page no longer contains {x!r}: update AUTHORS here")
    if TITLE.replace(" ", "") not in re.sub(r"\s+", "", main_tex):
        sys.exit("main.tex title differs from TITLE here")

    # abstract and keywords
    ab = strip_comments(read("abstract.tex"))
    ab_text, kw = ab.split(r"\noindent\textbf{Keywords:}")
    ab_text = re.sub(r"\\noindent\\textbf\{(\w+)\.\}", r"\\textbf{\1:}", ab_text).strip()
    kw = ", ".join(k.strip() for k in " ".join(kw.split()).rstrip(".").split(";"))

    # body and back matter
    body = flatten("\n".join(r"\input{%s}" % s for s in ("intro", "methods", "results", "discussion", "conclusion")))
    back = strip_comments(between(main_tex, r"\section*{List of abbreviations}", r"\bibliographystyle"))
    addfiles = strip_comments(between(main_tex, r"\section*{Additional files}", r"\clearpage"))

    doc = body + "\n" + back + "\n" + addfiles
    # references to Additional file 1, written out (the journal compiles without that file)
    lab = af1_labels()
    own = set(re.findall(r"\\label\{([^}]+)\}", doc))
    missing = []

    def ref(m):
        k = m.group(1)
        if k in own:
            return m.group(0)
        if k in lab:
            return lab[k]
        missing.append(k)
        return m.group(0)

    doc = re.sub(r"\\ref\{([^}]+)\}", ref, doc)
    if missing:
        sys.exit(f"unresolved references: {sorted(set(missing))}")
    if re.search(r"\\(input|include)\{|@@input", doc):
        sys.exit("an \\input survived the flattening")
    back_i = doc.index(r"\section*{List of abbreviations}")
    add_i = doc.index(r"\section*{Additional files}")
    body, back, addfiles = doc[:back_i], doc[back_i:add_i], doc[add_i:]

    body, nbox = fit_tables(body)
    figs = sorted(set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", body)))
    tex = "\n".join([
        r"\documentclass[pdflatex,referee,lineno,sn-vancouver-num]{sn-jnl}",
        "% Generated by paper/v2/tools/make_sn_manuscript.py from the working sources; do not edit here.",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{graphicx,multirow,amsmath,amssymb,booktabs,array}",
        r"\usepackage{adjustbox}",
        r"\hypersetup{bookmarksdepth=2}",  # no PDF bookmarks for \paragraph headings (level jumps, math)
        r"\raggedbottom",
        r"\begin{document}",
        r"\title[%s]{%s}" % (SHORT_TITLE, TITLE),
        AUTHORS,
        r"\abstract{" + ab_text + "}",
        r"\keywords{" + kw + "}",
        r"\maketitle",
        body.strip(),
        "",
        r"\backmatter",
        back.strip(),
        "",
        r"\bibliography{references_v2}",
        "",
        addfiles.strip(),
        r"\end{document}",
        "",
    ])
    tex = re.sub(r"\n{3,}", "\n\n", tex)

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    open(os.path.join(OUT, "manuscript.tex"), "w", encoding="utf-8").write(tex)
    shutil.copy(os.path.join(TEMPLATE, "sn-jnl.cls"), OUT)
    shutil.copy(os.path.join(TEMPLATE, "bst", "sn-vancouver-num.bst"), OUT)
    shutil.copy(os.path.join(V2, "references_v2.bib"), OUT)
    for f in figs:
        shutil.copy(os.path.join(V2, "figures", f + ".pdf"), OUT)

    r = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "manuscript.tex"], cwd=OUT,
                       capture_output=True, text=True)
    log = open(os.path.join(OUT, "manuscript.log"), encoding="latin-1").read()
    # sn-jnl itself reports one "Underfull \\vbox ... while \\output is active" per page (its own sample
    # does the same, with or without referee/lineno); those are not counted.
    issues = [l for l in log.splitlines() if re.search(r"Warning|Overfull|Underfull|undefined|^!", l)
              and "has occurred while \\output is active" not in l]
    blg_p = os.path.join(OUT, "manuscript.blg")
    blg = open(blg_p, encoding="latin-1").read() if os.path.exists(blg_p) else "Warning-- (BibTeX did not run)"
    pages = re.search(r"Output written on manuscript.pdf \((\d+) pages", log)
    print(f"wrote {OUT}/manuscript.tex ({len(figs)} figures, {nbox} tables set as table*); latexmk exit {r.returncode}; "
          f"{pages.group(1) if pages else '?'} pages; log issues {len(issues)}; "
          f"bibtex warnings {len(re.findall('Warning--', blg))}")
    for l in issues[:20]:
        print("  ", l)
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
