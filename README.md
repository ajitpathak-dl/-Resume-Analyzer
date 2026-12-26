# Resume Analyzer

Compares resumes with a job description, scores each one, and shows the exact line behind every match.

Built with Python, pdfplumber, python-docx and Streamlit.

![Resume Analyzer results page](docs/screenshot.png)

## The problem

Reading many resumes by hand is slow, and required skills are easy to miss. A plain keyword search is fast but makes mistakes:

- It finds **Java** inside **JavaScript**.
- It does not know that **sklearn** means **Scikit-learn**.
- It counts "**Go** through supplier bills" as the Go programming language.

A match score alone does not show these mistakes. This project fixes them, measures the improvement, and shows the proof for every result.

I added the link check after I found bad links in my own resume. One of them opened a file that existed only on my laptop.

## Existing solutions

Checked in December 2026.

| Solution | What it offers | Limits for a student or a small team |
|---|---|---|
| [Jobscan](https://www.jobscan.co/) | Match score and missing keywords for one job | [5 scans a month](https://jobscan.co/video-jobscan-premium) on the free plan; paid plans cost [about $50 a month](https://www.aixploria.com/?p=25334) |
| Applicant tracking systems, such as Workday and Greenhouse | The whole hiring process, including resume reading | Paid software made for companies |
| [pyresparser](https://pypi.org/project/pyresparser/) | Open-source extraction of names, contacts and skills | Last released in December 2019; no job match score |

**What this project does differently**

- It is free and runs on your own computer.
- Each matched skill comes with the line it was found on, so a person can check it.
- It warns about links an employer cannot open and about GitHub links that go to different accounts.
- Its accuracy is measured, and the mistakes are published below.

Commercial tools know many more skills than the 211 in this project.

## How it works

1. **Read the file** (`analyzer/reader.py`): takes the text and links from a PDF, DOCX or TXT file. Text in two columns is kept apart.
2. **Find the details** (`analyzer/details.py`): name, email, phone, profiles and education, using patterns.
3. **Find the skills** (`analyzer/skills.py`): matches 211 skills and their other names, listed in `analyzer/skills.json`.
   - **Whole words only:** Java is not found in JavaScript.
   - **Other names:** sklearn, K8s and Postgres are understood.
   - **Context check:** names that are also normal words, such as Go, Spring and Excel, count only beside another skill or alone on a line.
4. **Score the match:** the share of the job's skills that the resume shows.

I chose rules instead of a machine learning model because each result can be explained, and training a model needs many labelled resumes.

## Results

Measured on 30 fictional resumes with 338 labelled skills, from developers to accountants and teachers. These are the results of the first version, which had 209 skills.

| Version | Precision | Recall | F1 | Wrong skills reported |
|---|---|---|---|---|
| Simple text search | 72.3% | 71.9% | 72.1% | 93 |
| + whole words only | 94.8% | 69.8% | 80.4% | 13 |
| + other names | 94.7% | 79.0% | 86.1% | 15 |
| **+ context check (final)** | **98.5%** | **78.1%** | **87.1%** | **4** |

- **Precision:** of the skills reported, how many are right. **Recall:** of the skills in the resumes, how many are found. **F1** combines both.
- **What it misses:** 69 of the 74 missed skills were not in the skill list, such as Maven and gRPC. Of the skills that were in the list, it found 98.1%.
- **The trade-off:** the context check removed 11 wrong skills but also lost 3 correct ones.
- The name, email and phone number were read correctly in all 30 resumes.
- **After the test:** Vercel and Gradle were added to the list. Running `evaluate.py` now gives an F1 of 87.7%, but those two skills came from the test resumes, so the table keeps the first result.

**How the test was done.** The test resumes are fictional and were written with AI help before the matcher. The matcher was improved using 10 other resumes. Real resumes are messier, so expect lower numbers on them.

## Limits

- It checks whether a skill is **written**, not how well the person knows it.
- "Hired Java developers" is still counted as knowing Java.
- Only skills in `skills.json` can be found.
- Scanned resumes are images and cannot be read without OCR.
- The score is a reading aid. It should not be used alone to reject anyone.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Mac or Linux
pip install -r requirements.txt
python -m streamlit run app.py
```

The page opens in your browser. Turn on **Try it with sample files** to see it work.

```
python evaluate.py --errors       # measure accuracy and list every mistake
python -m pytest                  # run the tests
```

## Next steps

- Add the missing skills, then measure again on **new** test resumes.
- Let the user mark skills as required or optional, so they count differently.
- Test on real resumes, shared with permission.
