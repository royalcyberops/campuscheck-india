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
with (DATA / "registries/nirf.csv").open(encoding="utf8") as stream:
    ranks = {r["code"]: r for r in csv.DictReader(stream)}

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

def check(code, programme, year):
    course = canonical(programme)
    period = f"{year}–{str(year+1)[-2:]}"
    missing = "Select a programme and admission year." if not course else f"No matching record in this sample for {course}, {period}."
    approval = result("AICTE approval","unknown",missing,"AICTE dashboard",AICTE)
    affiliation = result("Affiliation","unknown",missing,"VTU · Karnataka","https://vtu.ac.in/")
    if code == "C-1306" and course in approved and year == 2026:
        approval = result("AICTE approval","pass",f"{course} · {period} · EoA 1-46210723587.","AICTE approval record",QR)
        affiliation = result("Affiliation","pass",f"VTU temporary affiliation · {course} · {period}.","VTU order · college copy",VTU)
    grade = result("NAAC grade","unknown","No current grade confirmed in the sample.","NAAC","https://naac.gov.in/")
    nba = result("NBA programme","unknown",missing,"NBA","https://www.nbaind.org/")
    if code == "C-1402":
        valid = date(2021,12,28) <= date.today() < date(2026,12,28)
        grade = result("NAAC grade","pass" if valid else "unknown","A+ · 3.44 CGPA · five years from 28 Dec 2021. Check renewal after expiry.",
                       "NAAC certificate · college copy",MITE+"#page=11")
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
