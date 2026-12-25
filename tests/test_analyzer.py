"""Run with:  python -m pytest"""
from pathlib import Path
from types import SimpleNamespace

import pytest

from analyzer.details import check_links, find_details
from analyzer.reader import UnreadableFile, _page_lines, read_file
from analyzer.skills import compare, find_skills
from evaluate import STEPS, load, score

ROOT = Path(__file__).parent.parent


def skills(text):
    return set(find_skills(text))


# --- finding skills ---------------------------------------------------------

def test_java_is_not_found_inside_javascript():
    assert skills("JavaScript, HTML") == {"JavaScript", "HTML"}


def test_c_family_is_kept_apart():
    assert skills("Languages: C++, C#") == {"C++", "C#"}
    assert skills("Languages: C, C++") == {"C", "C++"}


def test_other_names_are_understood():
    assert skills("sklearn, K8s, Postgres") == {"Scikit-learn", "Kubernetes", "PostgreSQL"}


def test_longest_name_wins():
    assert skills("React Native, Git") == {"React Native", "Git"}


@pytest.mark.parametrize("line", [
    "Go through supplier bills and approve payments",
    "Gave R&D clear feedback",
    "Express interest in policy design",
    "I excel at turning data into stories",
    "Ran the spring campaign",
])
def test_normal_words_are_not_skills(line):
    assert skills(line) == set()


def test_normal_words_count_next_to_another_skill():
    assert skills("Go, Docker") == {"Go", "Docker"}
    assert skills("python, go, bash") == {"Python", "Go", "Bash"}


def test_normal_word_alone_on_a_line_is_a_skill():
    assert skills("- Go\n- Excel") == {"Go", "Excel"}


def test_each_skill_comes_with_its_line():
    assert find_skills("Summary\nBuilt models in PyTorch") == {"PyTorch": "Built models in PyTorch"}


def test_score_is_the_share_of_job_skills_found():
    assert compare({"Python", "SQL", "Git"}, {"Python", "SQL", "Docker", "AWS"}) == (
        50, ["Python", "SQL"], ["AWS", "Docker"])
    assert compare({"Python"}, set()) == (0, [], [])


# --- contact details and links ----------------------------------------------

def test_contact_details():
    details = find_details("RESUME\nName: Asha Verma\nasha@example.com\n+91 90000 00201\nB.Tech, 2025")
    assert (details["name"], details["email"], details["phone"]) == ("Asha Verma", "asha@example.com", "+91 90000 00201")
    assert details["education"] == ["B.Tech, 2025"]


def test_years_are_not_a_phone_number():
    assert find_details("Asha Verma\nWorked 2019 - 2023")["phone"] is None


def test_bad_links_are_reported():
    assert len(check_links(["file:///C:/Users/me/certificate.pdf"])) == 1
    assert len(check_links(["https://github.com/one", "https://github.com/two/project"])) == 1
    assert check_links(["https://github.com/one", "https://github.com/One/project"]) == []


# --- reading files ----------------------------------------------------------

@pytest.mark.parametrize("name, skill", [
    ("resume_asha_verma.pdf", "PyTorch"), ("resume_ravi_teja.docx", "React"), ("resume_meenal_joshi.txt", "Power BI")])
def test_every_file_type_is_read(name, skill):
    text, _ = read_file(name, (ROOT / "sample" / name).read_bytes())
    assert skill in find_skills(text)


def test_two_columns_are_not_mixed():
    words = [("Python", 50, 80), ("Kite", 260, 280), ("Labs", 283, 305)]        # text, left edge, right edge
    page = SimpleNamespace(extract_words=lambda: [
        {"text": text, "x0": left, "x1": right, "top": 100, "bottom": 110} for text, left, right in words])
    assert _page_lines(page) == ["Python", "Kite Labs"]


@pytest.mark.parametrize("name, data", [("photo.png", b"x"), ("broken.pdf", b"not a pdf"), ("empty.txt", b"  ")])
def test_unreadable_files_give_a_clear_message(name, data):
    with pytest.raises(UnreadableFile):
        read_file(name, data)


# --- accuracy ---------------------------------------------------------------

def test_accuracy_does_not_get_worse():
    """If a change breaks the matcher, this fails."""
    results = [score(load(ROOT / "data" / "test_resumes.txt"), find)["f1"] for _, find in STEPS]
    assert results == sorted(results)       # every step helps
    assert results[-1] > 0.87
