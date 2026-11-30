#!/usr/bin/env python3
"""Section style counts for the prose pass. The same rules are used at c0 and c1."""

from __future__ import annotations

import re
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
SECTIONS = DRAFT / "sections"
BODY = (
    "abstract",
    "introduction",
    "background",
    "model",
    "incremental",
    "executor",
    "correctness",
    "scale",
    "limits",
    "related",
    "conclusion",
)

# A hedge is one of these phrases. Count occurrences, not sentences.
HEDGE_PATTERNS = (
    r"development results?",
    r"development exact\w*",
    r"development runs?",
    r"development points?",
    r"development cells?",
    r"development references?",
    r"development workloads?",
    r"development sections?",
    r"development zeros",
    r"development contracts?",
    r"development files",
    r"not a speed",
    r"no speed claim",
    r"make no speed",
    r"do not claim",
    r"does not claim",
    r"not measured",
    r"not a measurement",
    r"open obligations?",
    r"remain open",
    r"stays open",
    r"still open",
    r"not a discharge",
    r"not a completed argument",
    r"not a scale cell",
    r"did not use that database",
    r"search did not use",
    r"not the full release",
    r"not the full UniRef",
)

JOB_MACRO = re.compile(
    r"\\(?:Job[A-Za-z]+|Siii(?:[A-Za-z]*Job|ExecBind))\b"
)


def strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def load_macros() -> dict[str, str]:
    macros: dict[str, str] = {}
    for path in (DRAFT / "numbers.tex", DRAFT / "main.tex"):
        raw = strip_comments(path.read_text())
        for match in re.finditer(
            r"\\newcommand\{\\([A-Za-z]+)\}\{(.+)\}",
            raw,
        ):
            macros[match.group(1)] = match.group(2).strip()
    return macros


def expand(text: str, macros: dict[str, str]) -> str:
    def repl_braced(match: re.Match[str]) -> str:
        return macros.get(match.group(1), match.group(0))

    def repl_bare(match: re.Match[str]) -> str:
        return macros.get(match.group(1), match.group(0))

    for _ in range(6):
        updated = re.sub(r"\\([A-Za-z]+)\{\}", repl_braced, text)
        updated = re.sub(r"\\([A-Za-z]+)(?![A-Za-z{])", repl_bare, updated)
        if updated == text:
            break
        text = updated
    return text


def visible(text: str) -> str:
    text = strip_comments(text)
    text = re.sub(r"\\(?:label|ref|eqref|cite|citep|citet)\{[^{}]*\}", " ", text)
    text = re.sub(r"\\(?:begin|end)\{[^{}]*\}", " ", text)
    text = re.sub(r"\\(?:item|toprule|midrule|bottomrule|small|centering)\b", " ", text)
    text = re.sub(r"\\(?:texttt|emph|textbf|textit|text)\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\(?:section|subsection|subsubsection|caption|paragraph)\*?\{([^{}]*)\}", r"\1. ", text)
    text = text.replace("~", " ")
    text = text.replace("\\_", "_")
    text = text.replace("\\%", "%")
    text = re.sub(r"\$[^$]*\$", " math ", text)
    text = re.sub(r"\\[A-Za-z]+", " ", text)
    text = re.sub(r"[{}\\&]", " ", text)
    return text


def sentences(text: str) -> list[str]:
    protected = text
    for token in ("e.g.", "i.e.", "Fig.", "Sec.", "vs.", "Dr.", "Eq.", "et al.", "U.S."):
        protected = protected.replace(token, token.replace(".", "<prd>"))
    protected = re.sub(r"(\d)\.(\d)", r"\1<prd>\2", protected)
    parts = re.split(r"[.!?]+(?:\s+|$)", protected)
    out = []
    for part in parts:
        words = re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", part)
        if words:
            out.append(" ".join(words))
    return out


def paragraphs(raw: str) -> int:
    text = strip_comments(raw)
    text = re.sub(r"\\begin\{(?:figure\*?|table\*?|tabularx?|enumerate|itemize)\}.*?\\end\{(?:figure\*?|table\*?|tabularx?|enumerate|itemize)\}", "\n\n", text, flags=re.S)
    blocks = re.split(r"\n\s*\n", text)
    count = 0
    for block in blocks:
        if sentences(visible(block)):
            count += 1
    return count


def job_ids(raw: str, macros: dict[str, str]) -> list[str]:
    found = []
    for match in JOB_MACRO.finditer(strip_comments(raw)):
        name = match.group(0)[1:]
        found.append(macros.get(name, name))
    known = {value for name, value in macros.items() if name.startswith("Job") or name.endswith("Job") or name == "SiiiExecBind"}
    for number in re.findall(r"\b\d{7,8}\b", strip_comments(raw)):
        if number in known or number == "14458824":
            found.append(number)
    return found


def hedges(text: str) -> int:
    low = text.lower()
    return sum(len(re.findall(pattern, low)) for pattern in HEDGE_PATTERNS)


def measure(macros: dict[str, str]) -> list[dict[str, object]]:
    rows = []
    for name in BODY:
        raw = (SECTIONS / f"{name}.tex").read_text()
        prose = visible(expand(strip_comments(raw), macros))
        sens = sentences(prose)
        words = sum(len(sentence.split()) for sentence in sens)
        rows.append(
            {
                "section": name,
                "w": words,
                "n": len(sens),
                "ell": (words / len(sens)) if sens else 0.0,
                "p": paragraphs(raw),
                "j": len(job_ids(raw, macros)),
                "h": hedges(visible(strip_comments(raw))),
                "jobs": job_ids(raw, macros),
            }
        )
    return rows


def main() -> None:
    macros = load_macros()
    rows = measure(macros)
    print(f"{'section':<16} {'w':>6} {'n':>5} {'ell':>6} {'p':>4} {'j':>4} {'h':>4} {'n/p':>6}")
    tw = tn = tp = tj = th = 0
    for row in rows:
        ratio = row["n"] / row["p"] if row["p"] else 0
        print(
            f"{row['section']:<16} {row['w']:6} {row['n']:5} {row['ell']:6.1f} {row['p']:4} {row['j']:4} {row['h']:4} {ratio:6.2f}"
        )
        tw += row["w"]
        tn += row["n"]
        tp += row["p"]
        tj += row["j"]
        th += row["h"]
    print(f"{'body':<16} {tw:6} {tn:5} {'':6} {tp:4} {tj:4} {th:4}")


if __name__ == "__main__":
    main()
