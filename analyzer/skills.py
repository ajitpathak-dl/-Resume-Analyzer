"""Find skills in text by keyword matching.

A plain keyword search makes three kinds of mistakes. Each has one fix here:

1. "Java" is found inside "JavaScript"      -> match whole words only
2. "sklearn" is not seen as "Scikit-learn"  -> keep a list of other names (aliases)
3. "Go" is found in "Go through the bills"  -> names that are also normal words count only
                                               beside another skill, or alone on a line
"""
import json
import re
from pathlib import Path

_DATA = json.loads((Path(__file__).parent / "skills.json").read_text(encoding="utf-8"))

ALIASES = {skill: other_names
           for group in _DATA["skills"].values()
           for skill, other_names in group.items()}
NEEDS_CONTEXT = set(_DATA["needs_context"])      # "Go", "Spring", "R" and other normal words
SEPARATORS = ",;:|/()•·&"


def _whole_word(name):
    """Pattern that finds `name` only when it stands alone as a word."""
    body = re.escape(name).replace(r"\ ", r"[\s-]+")      # "deep learning" also finds "deep-learning"
    # The character after must not be + or #, so "C" is not found in "C++" or "C#".
    after = r"(?![A-Za-z0-9+#])"
    if name in NEEDS_CONTEXT:
        after += r"(?![&-]\w)"                            # not "R&D" or "Go-to"
    return re.compile(rf"(?<![A-Za-z0-9]){body}{after}", re.IGNORECASE)


# (skill, name, pattern) for every skill name, without and with the aliases
_NAMES = [(skill, skill, _whole_word(skill)) for skill in ALIASES]
_ALL_NAMES = _NAMES + [(skill, name, _whole_word(name)) for skill, names in ALIASES.items() for name in names]


def _written_like_a_skill(line, start, end, name):
    """Does a normal word look like a skill here? It has its usual capitals or is an item in a list."""
    before, after = line[:start].rstrip(), line[end:].lstrip()
    in_a_list = (not before or before[-1] in SEPARATORS) and (not after or after[0] in SEPARATORS)
    return line[start:end] == name or in_a_list


def _find_in_line(line, names, use_context):
    matches = [(m.start(), m.end(), skill, name) for skill, name, pattern in names for m in pattern.finditer(line)]
    # The longest name wins: "React Native" should not also report "React".
    matches = [a for a in matches
               if not any(b[0] <= a[0] and a[1] <= b[1] and b[1] - b[0] > a[1] - a[0] for b in matches)]
    if use_context:
        matches = [m for m in matches if m[3] not in NEEDS_CONTEXT or _written_like_a_skill(line, m[0], m[1], m[3])]
        has_clear_skill = any(name not in NEEDS_CONTEXT for *_, name in matches)
        has_two_skills = len({skill for *_, skill, _ in matches}) > 1
        fills_the_line = any(line.strip(" \t•·*-") == line[m[0]:m[1]] for m in matches)      # "- Go"
        if not (has_clear_skill or has_two_skills or fills_the_line):
            return set()
    return {skill for *_, skill, _ in matches}


def find_skills(text, use_aliases=True, use_context=True):
    """Return {skill: the first line that shows it}, so every result can be checked by a person."""
    found = {}
    for line in text.splitlines():
        for skill in sorted(_find_in_line(line, _ALL_NAMES if use_aliases else _NAMES, use_context)):
            found.setdefault(skill, line.strip())
    return found


def simple_search(text):
    """The usual first attempt: is the skill's name anywhere in the text? Kept for comparison."""
    lowered = text.lower()
    return {skill for skill in ALIASES if skill.lower() in lowered}


def compare(resume_skills, job_skills):
    """Return (score out of 100, matched skills, missing skills)."""
    matched = sorted(set(job_skills) & set(resume_skills))
    missing = sorted(set(job_skills) - set(resume_skills))
    score = round(100 * len(matched) / len(job_skills)) if job_skills else 0
    return score, matched, missing
