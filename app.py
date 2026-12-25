"""The upload page. Start it with:  python -m streamlit run app.py"""
from pathlib import Path

import streamlit as st

from analyzer.details import check_links, find_details
from analyzer.reader import UnreadableFile, read_file
from analyzer.skills import ALIASES, compare, find_skills

SAMPLES = Path(__file__).parent / "sample"


def analyze(name, data, job_skills):
    """Run every step for one resume and return the results in one dictionary."""
    text, links = read_file(name, data)
    skills = find_skills(text)
    score, matched, missing = compare(skills, job_skills)
    return {"file": name, "score": score, "matched": matched, "missing": missing, "skills": skills,
            "details": find_details(text, links), "warnings": check_links(links)}


def badges(skills, colour):
    return " ".join(f":{colour}-badge[{skill}]" for skill in skills) or "None"


def show(result):
    """Show one resume: score, skills, contact details, link warnings and the proof for each match."""
    details = result["details"]
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown(f"**Found ({len(result['matched'])})**  \n{badges(result['matched'], 'green')}")
        st.markdown(f"**Not found ({len(result['missing'])})**  \n{badges(result['missing'], 'red')}")
        others = sorted(set(result["skills"]) - set(result["matched"]))
        st.markdown(f"**Other skills in this resume**  \n{badges(others, 'gray')}")
    with right:
        for label in ("email", "phone"):
            st.markdown(f"**{label.capitalize()}:** {details[label] or 'Not found'}")
        st.markdown(f"**Profiles:** {', '.join(details['profiles']) or 'Not found'}")
        st.markdown("**Education:**  \n" + ("  \n".join(details["education"]) or "Not found"))
    for warning in result["warnings"]:
        st.warning(warning, icon="🔗")
    if result["matched"]:
        st.markdown("**Where each skill was found**")
        st.dataframe([{"Skill": skill, "Line in the resume": result["skills"][skill]} for skill in result["matched"]],
                     hide_index=True, width="stretch")


st.set_page_config(page_title="Resume Analyzer", page_icon="📄", layout="wide")
st.title("Resume Analyzer")
st.write("Compare resumes with a job description. Every match shows the line it came from.")

use_samples = st.toggle("Try it with sample files")
job_column, resume_column = st.columns(2, gap="large")
with job_column:
    sample_job = (SAMPLES / "job_description.txt").read_text(encoding="utf-8") if use_samples else ""
    job_text = st.text_area("1. Paste the job description", value=sample_job, height=220)
with resume_column:
    if use_samples:
        st.markdown("**Sample resumes**")
        files = [(path.name, path.read_bytes()) for path in sorted(SAMPLES.glob("resume_*"))]
        st.markdown("\n".join(f"- {name}" for name, _ in files))
    else:
        uploads = st.file_uploader("2. Upload one or more resumes", type=["pdf", "docx", "txt"],
                                   accept_multiple_files=True)
        files = [(upload.name, upload.getvalue()) for upload in uploads]
    st.caption("Uploaded files are not saved.")

job_skills = st.multiselect("3. Check the skills this job needs. Add or remove any that were read wrongly.",
                            options=sorted(ALIASES), default=sorted(find_skills(job_text)))

if not job_skills or not files:
    st.info("Add a job description and at least one resume to see the results.")
    st.stop()

results = []
for name, data in files:
    try:
        results.append(analyze(name, data, job_skills))
    except UnreadableFile as problem:
        st.error(f"{name}: {problem}")
results.sort(key=lambda result: -result["score"])

if results:
    st.header("Results")
    st.dataframe([{"Candidate": r["details"]["name"] or r["file"], "Match": r["score"],
                   "Skills found": f"{len(r['matched'])} of {len(job_skills)}", "File": r["file"]} for r in results],
                 hide_index=True, width="stretch",
                 column_config={"Match": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100)})
    st.caption("The score only counts skills written in the resume. A person should read the resume before deciding.")
    for position, result in enumerate(results):
        with st.expander(f"{result['details']['name'] or result['file']}: {result['score']}%", expanded=position == 0):
            show(result)
