"""Find the candidate's name, contact details and education, and check the links."""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w.])\(?\+?\(?\d[\d ()-]{8,16}\d(?!\w)")
PROFILE = re.compile(r"(?:https?://)?(?:www\.)?(linkedin\.com/in|github\.com)/([\w-]+)", re.I)
DEGREE = re.compile(r"\b(?:B\.?\s?Tech|M\.?\s?Tech|B\.?E|M\.?E|B\.?\s?Sc|M\.?\s?Sc|BCA|MCA|BBA|MBA|B\.?\s?Com|M\.?\s?Com"
                    r"|B\.?A|M\.?A|B\.?Ed|Ph\.?\s?D|Bachelor|Master|Diploma|Intermediate|Matriculation)\b(?!['’])")
NOT_A_NAME = {"resume", "cv", "curriculum vitae", "biodata", "bio data"}


def find_name(text):
    """The name is nearly always the first line that has 2 to 4 words and no digits or symbols."""
    for line in text.splitlines()[:8]:
        line = re.sub(r"^name\s*[:\-]\s*", "", line.strip(), flags=re.I)
        line = re.sub(r"^(?:dr|mr|mrs|ms|prof)\.?\s+", "", line, flags=re.I)
        words = line.split()
        if line.lower() in NOT_A_NAME or not 2 <= len(words) <= 4:
            continue
        if all(re.fullmatch(r"[^\W\d_][\w.'’-]*", word) for word in words):
            return line.title() if line.isupper() else line
    return None


def find_phone(text):
    for match in PHONE.finditer(text):
        digits = re.sub(r"\D", "", match.group())
        if 10 <= len(digits) <= 13:
            return match.group().strip()
    return None


def find_education(text):
    """Lines that name a degree. If there is an Education heading, look only below it."""
    heading = re.search(r"^\W*(?:education|academic|qualification)[^\n]{0,25}$", text, re.I | re.M)
    section = text[heading.end():] if heading else text
    return [line.strip(" •-\t") for line in section.splitlines() if DEGREE.search(line)]


def find_details(text, links=()):
    """Return name, email, phone, profile links and education lines."""
    email = EMAIL.search(text)
    profiles = PROFILE.findall(text + "\n" + "\n".join(links))
    return {
        "name": find_name(text),
        "email": email.group() if email else None,
        "phone": find_phone(text),
        "profiles": sorted({f"{site.lower()}/{user}" for site, user in profiles}),
        "education": find_education(text),
    }


def check_links(links):
    """Return warnings about links that an employer could not use."""
    warnings = [f"This link opens a file on the candidate's own computer: {link}"
                for link in links if link.lower().startswith("file:")]
    owners = sorted({user for site, user in PROFILE.findall("\n".join(links)) if site.lower() == "github.com"},
                    key=str.lower)
    if len({owner.lower() for owner in owners}) > 1:
        warnings.append(f"The GitHub links go to different accounts: {', '.join(owners)}")
    return warnings
