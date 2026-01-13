import pdfplumber
import spacy

# Load spaCy model once
nlp = spacy.load("en_core_web_sm")


def extract_text_from_pdf(file_path):
    """
    Reads a PDF file and returns all text as a string.
    """
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def parse_resume_text(text):
    """
    Uses NLP + simple rules to extract:
    - skills
    - education
    - experience
    """
    doc = nlp(text)

    skills = []
    education = []
    experience = []

    # ---- Simple keyword lists (you can extend later) ----
    skill_keywords = ["python", "django", "java", "sql", "react", "ml", "ai"]
    education_keywords = ["bachelor", "master", "b.sc", "m.sc", "btech", "mtech"]
    experience_keywords = ["experience", "worked", "intern", "developer", "engineer"]

    lower_text = text.lower()

    # ---- Extract skills (rule-based) ----
    for skill in skill_keywords:
        if skill in lower_text:
            skills.append(skill)

    # ---- Extract education (rule-based) ----
    for edu in education_keywords:
        if edu in lower_text:
            education.append(edu)

    # ---- Extract experience (NLP-based using sentences) ----
    for sent in doc.sents:
        s = sent.text.lower()
        if any(word in s for word in experience_keywords):
            experience.append(sent.text.strip())

    return {
        "skills": ", ".join(set(skills)),
        "education": ", ".join(set(education)),
        "experience": "\n".join(experience),
        "raw_text": text
    }


def parse_resume(file_path):
    """
    Main function:
    PDF → Text → NLP Parsing → Structured data
    """
    text = extract_text_from_pdf(file_path)
    parsed_data = parse_resume_text(text)
    return parsed_data
