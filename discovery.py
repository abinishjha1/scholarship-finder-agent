import re

GENERAL = r"computer science|\bCS\b|\binformatique\b|sciences informatiques|\binformatik\b|\binformatica\b|\binformatics\b|ingegneria informatica|ingeniería informática|ciência da computação|computerwetenschappen|computing science"
TRACKS = {
    "Software Engineering": "software engineering",
    "Computer Engineering": "computer engineering",
    "AI": r"artificial intelligence|\bAI\b",
    "Machine Learning": "machine learning",
    "Data Science": "data science",
    "Computer Vision": "computer vision|medical image analysis",
}
SUB = "|".join([GENERAL, *TRACKS.values()])
QUERIES = [
    ("Belgium","ugent.be","Computer Science Engineering"),
    ("Finland","aalto.fi","MSc Computer Science"),
    ("Belgium","ugent.be","Master of Science in Computer Science"),
    ("Belgium","kuleuven.be","Master of Engineering: Computer Science"),
    ("France","universite-paris-saclay.fr","Master Informatique"),
    ("Belgium","uclouvain.be","Master en sciences informatiques|\binformatik\b|\binformatica\b|\binformatics\b|ingegneria informatica|ingeniería informática|ciência da computação|computerwetenschappen|computing science"),
]


def queries():
    for country, domain, title in QUERIES:
        yield country, f'site:{domain} "{title}" (master OR scholarship OR funding)'
    for country,domain,title in [QUERIES[i] for i in (0,1,3,4)]:
        yield country, f'site:{domain} "{title}" (scholarships OR tuition OR fellowship)'


def category(title, degree="Master"):
    if degree == "PhD":
        return "Direct-entry PhD candidates"
    for name, pattern in TRACKS.items():
        if re.search(pattern,title,re.I):
            return name
    return "General CS"


def title_line(line):
    line = re.sub(r"^.{1,55} University: ","",line,flags=re.I)
    line = re.split(r"\s+[|–-]\s+(?:Aalto University|Ghent University)",line)[0]
    if len(line)>155 or line.endswith((".", "?", "!")) or re.search(
        r"\b(thesis|public defence|voorbereidingsprogramma|preparatory programme|minor|postdoc|diploma|undergraduate|bachelor|short course|scholarships?|prepares|applicants|admission requirements)\b",line,re.I):
        return ""
    return line
