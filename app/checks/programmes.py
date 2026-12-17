"""Evidence keyed by AISHE ID to avoid matching institutions by fragments of names."""
import csv
from datetime import date
from app.db import DATA
from app.checks.ugc import result
from app.matching import normalize

AICTE = "https://facilities.aicte-india.org/dashboard/pages/angulardashboard.php"
QR = "https://approvalstatus.aicte.gov.in/api/getInstituteDetails/MS1MODhPNklS"
EOA = "https://www.jce.ac.in/docu/EOAReport202627.PDF"
VTU = "https://jce.ac.in/docu/vtu_aff_2026.pdf"
MITE = "https://mite.ac.in/wp-content/uploads/2025/05/NBA-and-NAAC-Mandatory-disclosure-01-May-2025.pdf"
NIRF = "https://www.nirfindia.org/Rankings/2025/UniversityRanking.html"
NAAC = "https://www.naac.gov.in/"
with (DATA / "registries/nirf.csv").open(encoding="utf8") as stream:
    ranks = {r["code"]: r for r in csv.DictReader(stream)}
with (DATA / "registries/naac.csv").open(encoding="utf8") as stream:
    naac_records = {r["code"]: r for r in csv.DictReader(stream)}

courses = {
    "Computer Science and Engineering": "CSE",
    "Computer Science and Engineering (Artificial Intelligence and Machine Learning)": "CSE AIML",
    "Civil Engineering": "CE",
    "Electrical and Electronics Engineering": "EEE",
    "Electronics and Communication Engineering": "ECE",
    "Mechanical Engineering": "ME",
    "Construction Technology": "MTech Construction Technology",
    "Master of Computer Applications": "MCA",
    "Master of Business Administration": "MBA",
    "Mechatronics": "Mechatronics Engineering",
    "Information Science and Engineering": "ISE",
    "Aeronautical Engineering": "AE",
}
approved = set(list(courses)[:9])
nba_periods = {"Mechatronics":(2025,2027),"Electronics and Communication Engineering":(2024,2026),
               "Information Science and Engineering":(2023,2025),"Aeronautical Engineering":(2022,2024)}

def canonical(value):
    for name, alias in courses.items():
        if normalize(value) in (normalize(name),normalize(alias)):
            return name
    return value.strip()

def check_naac(code, ambiguous=False):
    """Return the NAAC grade evidence dict for a resolved AISHE code."""
    row = naac_records.get(code) if code else None
    if row is None:
        if ambiguous:
            return result(
                "NAAC grade",
                "unknown",
                "Ambiguous institution match; select a unique AISHE identifier before checking NAAC grade.",
                "NAAC",
                NAAC,
            )
        detail = (
            f"No current grade confirmed in the sample for {code}."
            if code
            else "No current grade confirmed in the sample."
        )
        return result("NAAC grade", "unknown", detail, "NAAC", NAAC)

    start = date.fromisoformat(row["valid_from"])
    end = date.fromisoformat(row["valid_to"])
    active = start <= date.today() <= end
    detail = (
        f"{row['code']} · {row['grade']} ({row['cgpa']} CGPA) · "
        f"Cycle {row['cycle']} · valid {row['valid_from']} to {row['valid_to']}"
    )
    if not active:
        detail += " · Expired; check renewal."
    detail += f" · Retrieved {row['fetched']}."
    return result("NAAC grade", "pass" if active else "unknown", detail, row["source"], row["url"])


def check(code, programme, year, *, ambiguous=False):
    course = canonical(programme)
    period = f"{year}–{str(year+1)[-2:]}"
    missing = "Select a programme and admission year." if not course else f"No matching record in this sample for {course}, {period}."
    approval = result("AICTE approval","unknown",missing,"AICTE dashboard",AICTE)
    affiliation = result("Affiliation","unknown",missing,"VTU · Karnataka","https://vtu.ac.in/")
    if code == "C-1306" and course in approved and year == 2026:
        approval = result("AICTE approval","pass",f"{course} · {period} · EoA 1-46210723587.","AICTE approval record",QR)
        affiliation = result("Affiliation","pass",f"VTU temporary affiliation · {course} · {period}.","VTU order · college copy",VTU)
    grade = check_naac(code, ambiguous=ambiguous)
    nba = result("NBA programme","unknown",missing,"NBA","https://www.nbaind.org/")
    if code == "C-1402":
        if course in nba_periods:
            start,end = nba_periods[course]
            covered = start <= year <= end
            nba = result("NBA programme","pass" if covered else "unknown",
                         f"{course} · published admission years {start}–{end}. "+("Covers selected year." if covered else "Selected year outside this record."),
                         "NBA disclosure · college copy",MITE)
    rank = ranks.get(code)
    ranking = result("NIRF ranking","pass" if rank else "unknown",
                     f"University rank {rank['rank']} · score {rank['score']}." if rank else "Outside this sample. Absence carries no penalty.",
                     "NIRF University 2025",NIRF)
    return approval,grade,nba,ranking,affiliation
