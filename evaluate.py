"""Measure how well the analyzer reads resumes whose correct answers are known.

    python evaluate.py                                  # the 30 test resumes
    python evaluate.py --data data/tuning_resumes.txt   # while improving the matcher
    python evaluate.py --errors                         # also list every mistake

Precision: of the skills the program reported, how many were right?
Recall:    of the skills really in the resumes, how many did it find?
F1:        one number that is high only when both are high.
"""
import argparse
import re
from pathlib import Path

from analyzer.details import find_details
from analyzer.skills import ALIASES, find_skills, simple_search

HERE = Path(__file__).parent

STEPS = [
    ("Simple text search", simple_search),
    ("+ whole words only", lambda text: find_skills(text, use_aliases=False, use_context=False)),
    ("+ other names (aliases)", lambda text: find_skills(text, use_context=False)),
    ("+ context check (final)", find_skills),
]


def load(path):
    """Read a file of labelled resumes. See data/test_resumes.txt for the format."""
    resumes = []
    for block in re.split(r"^### ", Path(path).read_text(encoding="utf-8"), flags=re.M)[1:]:
        header, text = block.split("\n---\n", 1)
        title, *fields = header.splitlines()
        item = {key: value.strip() for key, value in (field.split(":", 1) for field in fields)}
        item["skills"] = {skill.strip() for skill in item["skills"].split(",")}
        resumes.append({"title": title, "text": text, **item})
    return resumes


def score(resumes, find):
    right = wrong = missed = 0
    mistakes = []
    for resume in resumes:
        found, true = set(find(resume["text"])), resume["skills"]
        right, wrong, missed = right + len(found & true), wrong + len(found - true), missed + len(true - found)
        mistakes.append((resume["title"], sorted(found - true), sorted(true - found)))
    precision, recall = right / (right + wrong), right / (right + missed)
    return {"precision": precision, "recall": recall, "f1": 2 * precision * recall / (precision + recall),
            "right": right, "wrong": wrong, "missed": missed, "mistakes": mistakes}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=HERE / "data" / "test_resumes.txt")
    parser.add_argument("--errors", action="store_true", help="list every wrong and missed skill")
    args = parser.parse_args()

    resumes = load(args.data)
    total = sum(len(r["skills"]) for r in resumes)
    lines = [f"{len(resumes)} resumes, {total} skills to find", "",
             "| Version | Precision | Recall | F1 | Right | Wrong | Missed |",
             "|---|---|---|---|---|---|---|"]
    for name, find in STEPS:
        r = score(resumes, find)
        lines.append(f"| {name} | {r['precision']:.1%} | {r['recall']:.1%} | {r['f1']:.1%} "
                     f"| {r['right']} | {r['wrong']} | {r['missed']} |")

    lines += ["", "| Contact detail | Correct |", "|---|---|"]
    for field in ("name", "email", "phone"):
        correct = sum((find_details(r["text"])[field] or "") == r[field] for r in resumes)
        lines.append(f"| {field.capitalize()} | {correct} of {len(resumes)} |")

    unknown = {skill for r in resumes for skill in r["skills"]} - set(ALIASES)
    lines += ["", f"Skills in these resumes that are not in skills.json, so they can never be found: {len(unknown)}"]
    report = "\n".join(lines)
    print(report)

    if args.errors:
        print("\nMistakes of the final version")
        for title, wrong, missed in score(resumes, find_skills)["mistakes"]:
            if wrong or missed:
                print(f"  {title}\n     wrong : {', '.join(wrong) or '-'}\n     missed: {', '.join(missed) or '-'}")

    if Path(args.data).name == "test_resumes.txt":
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / "accuracy.md").write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
