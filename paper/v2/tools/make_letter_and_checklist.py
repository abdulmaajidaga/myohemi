"""Build the cover letter and the STROBE checklist for the JNER submission.

    python paper/v2/tools/make_sn_manuscript.py          # first: the checklist's page numbers come from it
    python paper/v2/tools/make_letter_and_checklist.py   # -> paper/v2/upload/{cover_letter,strobe_checklist}.pdf

The STROBE items are the official cross-sectional checklist ("STROBE Statement—Checklist of items that
should be included in reports of cross-sectional studies", www.strobe-statement.org, read 2026-12-24),
quoted verbatim. STROBE covers the measured comparison of people with stroke and healthy subjects; no
EQUATOR guideline covers the simulation. For each item, "where" names the place in the manuscript, and its
page is found by searching the submitted PDF for the anchor phrase (letters only, case ignored), which
must occur exactly once, so the page numbers stay right after any rebuild.
"""
import os, re, shutil, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.dirname(HERE)
UPLOAD = os.path.join(V2, "upload")
MANUSCRIPT = os.path.join(UPLOAD, "manuscript", "manuscript.pdf")

# (section, topic, item, recommendation (verbatim), where reported, anchor phrase or None)
ITEMS = [
    ("Title and abstract", "", "1a",
     "Indicate the study's design with a commonly used term in the title or the abstract",
     "Abstract, Methods: ``public cross-sectional motion-capture data''",
     "reconstructed from public cross-sectional motion-capture data"),
    ("", "", "1b",
     "Provide in the abstract an informative and balanced summary of what was done and what was found",
     "Abstract (structured; failures of the model reported with its successes)",
     "Exoskeleton controllers for the stroke-impaired arm are hard to test early"),
    ("Introduction", "Background/ rationale", "2",
     "Explain the scientific background and rationale for the investigation being reported",
     "Background",
     "In functional tasks people with stroke compensate"),
    ("", "Objectives", "3",
     "State specific objectives, including any prespecified hypotheses",
     "Background, last part (question and contributions); the primary measure, shoulder elevation at "
     "Drink, was named before any deficit was implemented (Methods, Validation)",
     "This paper presents such a model and the test bench built on it"),
    ("Methods", "Study design", "4",
     "Present key elements of study design early in the paper",
     "Methods, Data, first sentence (secondary, cross-sectional analysis of a public dataset)",
     "This is a secondary, cross-sectional analysis"),
    ("", "Setting", "5",
     "Describe the setting, locations, and relevant dates, including periods of recruitment, exposure, "
     "follow-up, and data collection",
     "Methods, Data: MHH (Hannover Medical School) recordings of the U-Limb database, seated drinking task. "
     "Recruitment and recording dates are not reported (secondary analysis of a published dataset)",
     "optical motion capture of seated participants"),
    ("", "Participants", "6a",
     "Give the eligibility criteria, and the sources and methods of selection of participants",
     "Methods, Data: selection from the dataset (task, tested arm, handedness, exclusions with reasons); "
     "the eligibility criteria of the original recordings are those of the dataset's study",
     "Two right-arm participants whose strokes occurred"),
    ("", "Variables", "7",
     "Clearly define all outcomes, exposures, predictors, potential confounders, and effect modifiers. "
     "Give diagnostic criteria, if applicable",
     "Methods, Validation (outcomes and sign conventions; group as exposure; body size and task targets "
     "addressed by the no-deficit model run on the stroke group's trials); impairment scale in Methods, Data",
     "Positive values mean: trunk forward lean"),
    ("", "Data sources/ measurement", "8*",
     "For each variable of interest, give sources of data and details of methods of assessment "
     "(measurement). Describe comparability of assessment methods if there is more than one group",
     "Methods, Data and Kinematics (same recordings, marker set and processing for both groups; accuracy "
     "in Table 1)",
     "Measured values at an instant are means over"),
    ("", "Bias", "9",
     "Describe any efforts to address potential sources of bias",
     "Methods, Validation (primary measure named in advance, and why its p value is descriptive); no "
     "parameter fitted to the stroke group; choices made with the comparison visible listed in Additional "
     "file 1, Table S1; left-arm plan committed before any left-arm result (Methods, Replication)",
     "Shoulder elevation at Drink was named the primary measure"),
    ("", "Study size", "10",
     "Explain how the study size was arrived at",
     "Methods, Data (set by the dataset; no sample size calculation); Discussion, Limitations",
     "The sample size was set by the dataset"),
    ("", "Quantitative variables", "11",
     "Explain how quantitative variables were handled in the analyses. If applicable, describe which "
     "groupings were chosen and why",
     "Methods, Validation (trials averaged within subject; no variable grouped)",
     "For each measure we computed subject means"),
    ("", "Statistical methods", "12a",
     "Describe all statistical methods, including those used to control for confounding",
     "Methods, Validation (Mann--Whitney U, bootstrap, BCa and permutation tests, Holm-adjusted p for "
     "reference); no adjustment for confounders",
     "Measured differences were tested with two-sided Mann"),
    ("", "", "12b",
     "Describe any methods used to examine subgroups and interactions",
     "Methods, Replication on the left arms (left-arm group; pooled secondary analysis); ablation by "
     "deficit (Methods, Validation); no interaction tests",
     "The dataset's 30 left-arm trials"),
    ("", "", "12c",
     "Explain how missing data were addressed",
     "Methods, Kinematics (the only marker with gaps is not tracked by the inverse kinematics); trials "
     "not used, with reasons, in Methods, Data",
     "the only marker with gaps"),
    ("", "", "12d",
     "If applicable, describe analytical methods taking account of sampling strategy",
     "Not applicable (no sampling design: the dataset's usable trials were all analysed)",
     None),
    ("", "", "12e",
     "Describe any sensitivity analyses",
     "Methods, Validation (synergy gain) and Robustness analyses",
     "The following analyses were designed after the comparison"),
    ("Results", "Participants", "13a*",
     "Report numbers of individuals at each stage of study---eg numbers potentially eligible, examined for "
     "eligibility, confirmed eligible, included in the study, completing follow-up, and analysed",
     "Methods, Data: right-arm stroke group 7 analysed (2 excluded, 2 not used); healthy 18 of 20 "
     "(right-handed); trials 18 and 52. Left arms: Methods, Replication",
     "Two further right-arm participants were not used"),
    ("", "", "13b*",
     "Give reasons for non-participation at each stage",
     "Methods, Data (reasons for each exclusion; reasons for trials set aside before the analysis were not "
     "recorded, as stated)",
     "were not recorded (decision log"),
    ("", "", "13c*",
     "Consider use of a flow diagram",
     "No participant flow diagram; counts in Methods, Data, and per analysis in Figure 1",
     None),
    ("", "Descriptive data", "14a*",
     "Give characteristics of study participants (eg demographic, clinical, social) and information on "
     "exposures and potential confounders",
     "Methods, Data (stroke group: sex, age, time since stroke, partial Fugl-Meyer, tested arm; healthy "
     "group from the dataset paper); left-arm group in Methods, Replication",
     "The cohort is 7 people with chronic stroke"),
    ("", "", "14b*",
     "Indicate number of participants with missing data for each variable of interest",
     "Methods, Data (individual ages and sexes of the healthy subjects not available; EMG for 14 of 18 "
     "healthy subjects and all 7 participants with stroke)",
     "the dataset gives no individual ages or sexes"),
    ("", "Outcome data", "15*",
     "Report numbers of outcome events or summary measures",
     "Results, Measured kinematics; Table 2; all measures in Additional file 1, Table S2",
     "At the sip the participants with stroke held the shoulder"),
    ("", "Main results", "16a",
     "Give unadjusted estimates and, if applicable, confounder-adjusted estimates and their precision (eg, "
     "95% confidence interval). Make clear which confounders were adjusted for and why they were included",
     "Table 2 (unadjusted stroke -- healthy differences of subject means with 95% bootstrap intervals); no "
     "adjusted estimates",
     "Stroke - healthy differences of subject means, measured and modelled"),
    ("", "", "16b",
     "Report category boundaries when continuous variables were categorized",
     "Not applicable (no variable categorised)",
     None),
    ("", "", "16c",
     "If relevant, consider translating estimates of relative risk into absolute risk for a meaningful "
     "time period",
     "Not applicable (no risk estimates)",
     None),
    ("", "Other analyses", "17",
     "Report other analyses done---eg analyses of subgroups and interactions, and sensitivity analyses",
     "Results: replication on the left arms, ablation, baselines, parameter uncertainty, structural "
     "choices, sensitivities (Tables 3--4; Additional file 1, Tables S3--S5)",
     "All 30 left-arm trials passed the IK acceptance"),
    ("Discussion", "Key results", "18",
     "Summarise key results with reference to study objectives",
     "Discussion, first paragraph",
     "We asked whether literature-based deficits"),
    ("", "Limitations", "19",
     "Discuss limitations of the study, taking into account sources of potential bias or imprecision. "
     "Discuss both direction and magnitude of any potential bias",
     "Discussion, Limitations (including unblinded development and the selection of the primary measure); "
     "Discussion, How robust the main result is",
     "The validation cohorts are small"),
    ("", "Interpretation", "20",
     "Give a cautious overall interpretation of results considering objectives, limitations, multiplicity "
     "of analyses, results from similar studies, and other relevant evidence",
     "Discussion (How robust the main result is; What the model gets right; What the model gets wrong; "
     "Relation to prior work)",
     "How robust the main result is"),
    ("", "Generalisability", "21",
     "Discuss the generalisability (external validity) of the study results",
     "Discussion, Limitations (one task, one chronic group on a partial Fugl-Meyer scale, deficits from a "
     "cohort on another scale)",
     "covers two instants of one task"),
    ("Other information", "Funding", "22",
     "Give the source of funding and the role of the funders for the present study and, if applicable, for "
     "the original study on which the present article is based",
     "Declarations, Funding (no specific funding); the funding of the original data collection is not "
     "restated",
     "This research received no specific grant"),
]


def norm(s):
    """Letters only, ligatures split (NFKC), case ignored: robust to line breaks, hyphenation, line numbers."""
    # T1-encoded ligatures without a Unicode mapping come out as control characters 0x1B-0x1F
    s = s.translate({0x1B: "ff", 0x1C: "fi", 0x1D: "fl", 0x1E: "ffi", 0x1F: "ffl"})
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKC", s).lower())


def pages_of(pdf):
    text = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True, check=True).stdout
    pages = text.split("\f")
    flat, starts = "", []
    for p in pages:
        starts.append(len(flat))
        flat += norm(p)
    return flat, starts


def page_for(anchor, flat, starts):
    a = norm(anchor)
    hits = [m.start() for m in re.finditer(re.escape(a), flat)]
    if len(hits) != 1:
        sys.exit(f"anchor {anchor!r}: found {len(hits)} times in the manuscript (need exactly 1)")
    return max(i for i, s in enumerate(starts) if s <= hits[0]) + 1


def tex_escape(s):
    s = s.replace("\\", r"\textbackslash{}")
    for c in "%&#_$":
        s = s.replace(c, "\\" + c)
    return s


def checklist_tex(rows):
    head = r"""\documentclass[10pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=1.8cm]{geometry}
\usepackage{longtable,array,booktabs}
\usepackage[hidelinks]{hyperref}
\setlength{\parindent}{0pt}
\renewcommand{\arraystretch}{1.15}
\pagestyle{plain}
\begin{document}
{\large\textbf{STROBE Statement---Checklist of items that should be included in reports of cross-sectional
studies}}\par\medskip
\textbf{Manuscript:} A stroke-impaired musculoskeletal arm, evaluated against drinking kinematics, as an open
test bench for upper-limb exoskeleton controllers (Journal of NeuroEngineering and Rehabilitation,
Research article).\par\smallskip
STROBE applies to the measured comparison of people with stroke and healthy subjects. No EQUATOR
reporting guideline covers the simulation; its modelling choices are recorded with dates and evidence in
the code repository's decision log and listed in Additional file~1, Table~S1. Page numbers refer to the
submitted manuscript file. Items: official STROBE checklist for cross-sectional studies
(\url{https://www.strobe-statement.org}), quoted verbatim.\par\medskip
\small
\begin{longtable}{>{\raggedright\arraybackslash}p{2.6cm} >{\raggedright\arraybackslash}p{0.9cm}
>{\raggedright\arraybackslash}p{5.7cm} >{\raggedright\arraybackslash}p{5.2cm} >{\raggedleft\arraybackslash}p{0.8cm}}
\toprule
 & Item No & Recommendation & Reported in & Page \\
\midrule
\endhead
\bottomrule
\endfoot
"""
    body = []
    for sec, topic, item, rec, where, page in rows:
        if sec:
            body.append(r"\multicolumn{5}{l}{\textbf{%s}}\\[2pt]" % tex_escape(sec))
        body.append(" & ".join([tex_escape(topic), tex_escape(item), tex_escape(rec).replace("---", "---"),
                                tex_escape(where), page]) + r" \\[3pt]")
    tail = r"""\end{longtable}
\normalsize
*Give information separately for exposed and unexposed groups (here: the stroke and the healthy group).
\end{document}
"""
    return head + "\n".join(body) + "\n" + tail


def build(texfile, name, outdir, runs=2):
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(texfile, os.path.join(tmp, name + ".tex"))
        for _ in range(runs):
            r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"],
                               cwd=tmp, capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"{name}: pdflatex failed\n{r.stdout[-2000:]}")
        log = open(os.path.join(tmp, name + ".log"), errors="replace").read()
        issues = re.findall(r"^(?:LaTeX|Package \w+) Warning.*$|^Overfull.*$|^Underfull.*$", log, re.M)
        os.makedirs(outdir, exist_ok=True)
        shutil.copy(os.path.join(tmp, name + ".pdf"), os.path.join(outdir, name + ".pdf"))
        pages = re.search(r"Output written on .*?\((\d+) pages?", log)
        print(f"wrote {os.path.relpath(os.path.join(outdir, name + '.pdf'), V2)}: "
              f"{pages.group(1) if pages else '?'} page(s), log issues {len(issues)}")
        for i in issues:
            print("   ", i)


def main():
    if not os.path.exists(MANUSCRIPT):
        sys.exit(f"missing {MANUSCRIPT}: run tools/make_sn_manuscript.py first")
    flat, starts = pages_of(MANUSCRIPT)
    rows = []
    for sec, topic, item, rec, where, anchor in ITEMS:
        page = str(page_for(anchor, flat, starts)) if anchor else "--"
        rows.append((sec, topic, item, rec, where, page))
    with tempfile.TemporaryDirectory() as tmp:
        t = os.path.join(tmp, "strobe_checklist.tex")
        open(t, "w").write(checklist_tex(rows))
        build(t, "strobe_checklist", UPLOAD)
    build(os.path.join(V2, "cover_letter.tex"), "cover_letter", UPLOAD)


if __name__ == "__main__":
    main()
