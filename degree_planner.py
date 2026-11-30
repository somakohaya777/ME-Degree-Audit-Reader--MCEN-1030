# =============================================================================
#  BS MECHANICAL ENGINEERING (CU Boulder) - DEGREE COMPLETION PLANNER
#
#  How to run (VS Code):
#    1. Install the PDF reader once:   pip install pypdf
#    2. Run this file (Run Python File, or "Run Cell" on each # %% cell in order)
#    3. Answer the questions. For the PDF path you can type  sample  to use the
#       built-in sample audit instead of a real PDF.
#    4. The plan prints in the terminal AND is saved as degree_plan.html, which
#       opens in your browser (that page has the alternative-course drop-downs).
# =============================================================================


# %% PART 1 - Shared setup and program-wide variables
# All later parts use these same names.

import re
import math
import html
import os
import webbrowser

CREDITS_TO_GRADUATE = 128
MIN_CREDITS_PER_TERM = 12
MAX_CREDITS_PER_TERM = 19

degree_audit = {}            # section name -> credits still needed
summer_courses = []          # courses suggested for summer (only if the plan does not fit)
years_wanted = 4
current_year = 1             # 1=freshman, 2=sophomore, 3=junior, 4=senior
current_semester = 1         # 1=fall/first semester, 2=spring/second semester
completed_classes = []       # courses already finished (or in progress this term)
completed_extra_credits = 0  # credits that do not count toward a listed requirement
credits_to_graduate = CREDITS_TO_GRADUATE
credits_per_course_summer = 3

course_catalog = {}          # course code -> course dictionary (built in Part 2)
choice_groups = []           # "pick 1 of these" groups used for the drop-downs
student_info = {}            # answers from Part 3
audit_results = {}           # what was read from the PDF (Part 4)
master_requirements = []     # courses still needed, in the order to take them (Part 4)
semester_schedule = []       # list of term dictionaries (Part 5)


# %% PART 2 - Degree requirements, prerequisites, corequisites, alternatives
# Notation in requisites:  |  means OR,  &  means AND,  ( ) groups.
# "prereqs" must be finished in an EARLIER term.
# "coreqs"  must be finished earlier OR taken in the SAME term.
# WRITING means "any approved writing course".
# An alternative written "A + B" is a bundle: you need ALL of those courses.

# The 11 sections of the degree, in the order the scheduler fills them.
SECTION_NAMES = {
    "gen_eng": "General Engineering",
    "chem": "Chemistry",
    "math": "Mathematics",
    "physics": "Physics",
    "mech": "Mechanical Engineering",
    "writing": "College Writing Requirement",
    "hss_upper": "Upper Division Humanities and Social Sciences (H&SS)",
    "hss_remaining": "Remaining Humanities and Social Sciences (H&SS)",
    "gen_tech": "General Technical Electives",
    "free": "Free Electives",
    "me_tech": "Mechanical Engineering Technical Electives",
}
SECTION_ORDER = list(SECTION_NAMES.keys())

# Most courses of one section allowed in a single term (Part 5 rules).
SECTION_LIMIT_PER_TERM = {
    "gen_eng": 2, "chem": 1, "math": 1, "physics": 1, "mech": 4,
    "writing": 1, "hss_upper": 1, "hss_remaining": 1,
    "gen_tech": 1, "free": 1, "me_tech": 1,
}


def alt(code, credits, note=""):
    """One alternative course (or a bundle like 'A + B') for the drop-down."""
    return {"code": code, "credits": credits, "note": note}


def add_course(code, title, credits, section, prereqs="", coreqs="",
               alternatives=None, note=""):
    course_catalog[code] = {
        "code": code,
        "title": title,
        "credits": credits,
        "section": section,
        "prereqs": prereqs,
        "coreqs": coreqs,
        "offered": ["Fall", "Spring"],   # no term-offering data was provided
        "alternatives": alternatives or [],
        "note": note,
    }


def build_catalog():
    course_catalog.clear()

    # ---- General Engineering ----
    add_course("MCEN 1030", "Intro to Engineering Computing", 3, "gen_eng",
               coreqs="APPM 1235|APPM 1340|APPM 1345|APPM 1350|MATH 1150|MATH 1300|MATH 1310",
               alternatives=[alt("ASEN 1030", 3, "College of Engineering"),
                             alt("CSCI 1300", 4), alt("ECEN 1310", 4)])
    add_course("GEEN 1400", "Engineering Projects", 3, "gen_eng",
               alternatives=[alt("GEEN 2400", 3), alt("GEEN 3400", 3, "57-180 credits"),
                             alt("ASEN 1400", 3), alt("ASEN 1403", 3), alt("ECEN 1400", 3)],
               note="75 credits or fewer")

    # ---- Chemistry ----
    add_course("MCEN 1024", "Chemistry for Energy & Materials Science", 3, "chem",
               alternatives=[alt("CHEM 1113", 4, "not open to MCEN majors"),
                             alt("CHEM 1400", None, "credits not provided"),
                             alt("CHEN 1201", 4), alt("CHEN 1203", 2), alt("CHEN 1211", 4)])

    # ---- Mathematics (taken in order, one per term) ----
    add_course("APPM 1350", "Calculus 1 for Engineers", 4, "math",
               alternatives=[alt("APPM 1340 + APPM 1345", 8), alt("MATH 1300", 5)])
    add_course("APPM 1360", "Calculus 2 for Engineers", 4, "math",
               prereqs="APPM 1345|APPM 1350|MATH 1300",
               alternatives=[alt("MATH 2300", 5)])
    add_course("APPM 2350", "Calculus 3 for Engineers", 4, "math",
               prereqs="APPM 1360|MATH 2300",
               alternatives=[alt("MATH 2400", 5)])
    add_course("APPM 2360", "Differential Equations with Linear Algebra", 4, "math",
               prereqs="APPM 1360|MATH 2300",
               alternatives=[alt("MATH 2130 + MATH 3430", 6), alt("MATH 2135 + MATH 3430", 6)])

    # ---- Physics ----
    # The catalog lists "PRE: GEEN 3830" for PHYS 1110; that looks like a
    # placement code, so it is not enforced here.
    add_course("PHYS 1110", "General Physics 1", 4, "physics",
               coreqs="APPM 1345|APPM 1350|MATH 1300|MATH 1310",
               alternatives=[alt("PHYS 1115", 4, "Physics/Astro majors only")])
    add_course("PHYS 1120", "General Physics 2", 4, "physics",
               prereqs="PHYS 1110|PHYS 1115", coreqs="APPM 1360|MATH 2300",
               alternatives=[alt("PHYS 1125", 4, "Physics/Astro majors only")])
    add_course("PHYS 1140", "Experimental Physics 1", 1, "physics",
               coreqs="PHYS 1120|PHYS 1125")

    # ---- Mechanical Engineering core (in degree-audit order) ----
    add_course("MCEN 1026", "Computer-Aided Design", 3, "mech",
               alternatives=[alt("BMEN 1020", 3), alt("BMEN 1025", 4, "BMEN majors only"),
                             alt("GEEN 1017", 3), alt("MCEN 1025", 4, "also covers MCEN 2026")])
    add_course("MCEN 2000", "Mechanical Engineering as a Profession", 1, "mech")
    add_course("MCEN 2023", "Statics and Structures", 3, "mech",
               prereqs="(APPM 1360|MATH 2300) & PHYS 1110",
               alternatives=[alt("ASEN 2401", 3), alt("CVEN 2121", 3, "CVEN/EVEN/AREN majors"),
                             alt("GEEN 2851", 3)])
    add_course("MCEN 2024", "Materials Science", 3, "mech",
               prereqs="(MCEN 1024|CHEN 1211|CHEM 1113|CHEN 1201) & PHYS 1110",
               alternatives=[alt("GEEN 3024", 3)])
    add_course("MCEN 2026", "Introduction to Fabrication", 1, "mech",
               prereqs="MCEN 1026|BMEN 1020",
               alternatives=[alt("MCEN 1025", 4)])
    add_course("MCEN 2043", "Dynamics", 3, "mech",
               prereqs="(MCEN 2023|CVEN 2121|GEEN 2851|ASEN 2401|ASEN 2701) & (APPM 1360|MATH 2300)",
               alternatives=[alt("ASEN 2403", 3), alt("CVEN 3111", 3, "AREN/CVEN/EVEN majors"),
                             alt("PHYS 3210", 3)])
    add_course("MCEN 2063", "Mechanics of Solids", 3, "mech",
               prereqs="(MCEN 2023|CVEN 2121|GEEN 2851|ASEN 2001|ASEN 2401|ASEN 2701) & (APPM 1360|MATH 2300)",
               alternatives=[alt("ASEN 3401", 3), alt("CVEN 3161", 3, "AREN/CVEN/EVEN majors")])
    add_course("MCEN 3012", "Thermodynamics", 3, "mech",
               prereqs="APPM 1360|MATH 2300",
               alternatives=[alt("AREN 2110", 3), alt("ASEN 2402", 3),
                             alt("EVEN 3012", 3), alt("GEEN 3852", 3)])
    add_course("MCEN 3017", "Circuits and Electronics", 3, "mech",
               prereqs="PHYS 1120", coreqs="APPM 2360|APPM 3310|MATH 3430",
               alternatives=[alt("ASEN 3503", 3), alt("ECEN 3010", 3), alt("GEEN 3010", 3),
                             alt("ECEN 2250 + ECEN 2260 + ECEN 2270", 9)])
    add_course("MCEN 3021", "Fluid Mechanics", 3, "mech",
               prereqs="(MCEN 2023|CVEN 2121|GEEN 2851|ASEN 2001|ASEN 2401|ASEN 2701|CHEN 2120) & (APPM 2350|MATH 2400)",
               alternatives=[alt("AREN 2120", 3), alt("CHEN 3200", 3), alt("CVEN 3313", 3)])
    add_course("MCEN 3022", "Heat Transfer", 3, "mech",
               prereqs="(MCEN 3021|CVEN 3313|AREN 2120) & (MCEN 3012|AREN 2110|GEEN 3852|EVEN 3012) & (APPM 2360|APPM 3310|MATH 3430)",
               alternatives=[alt("ASEN 3402", 3), alt("CHEN 3210", 4)])
    add_course("MCEN 3025", "Component Design", 4, "mech",
               prereqs="(MCEN 1025|MCEN 1026|BMEN 1020|GEEN 1017) & (MCEN 1025|MCEN 2026) & (MCEN 2024|GEEN 3024) & (MCEN 2063|CVEN 3161|ASEN 3401)")
    add_course("MCEN 3030", "Computational Methods", 3, "mech",
               prereqs="(APPM 2360|MATH 3430|APPM 3310) & (MCEN 1030|CSCI 1300|CSCI 1310|CSCI 1320|ECEN 1310|ASEN 1320)",
               alternatives=[alt("APPM 4600", 4), alt("ASEN 3502", 3), alt("CSCI 3656", 3)])
    add_course("MCEN 3032", "Thermodynamics 2", 3, "mech",
               prereqs="(MCEN 3021|CHEN 3200|CVEN 3313) & (MCEN 3012|GEEN 3852|AREN 2110|EVEN 3012|CHEN 2120) & (APPM 2360|MATH 3430|APPM 3310)")
    add_course("MCEN 3047", "Data Analysis & Experimental Methods", 4, "mech",
               prereqs="PHYS 1140",
               coreqs="WRITING & (MCEN 3017|ECEN 2270|GEEN 3010) & (MCEN 3030|APPM 4600|CSCI 3656)",
               alternatives=[alt("GEEN 3853", 4)])
    add_course("MCEN 4026", "Manufacturing Processes and Systems", 4, "mech",
               prereqs="MCEN 2024|GEEN 3024|ASEN 1022")
    add_course("MCEN 4043", "System Dynamics", 4, "mech",
               prereqs="(MCEN 2043|CVEN 3111) & (MCEN 3017|ECEN 2270|GEEN 3010)",
               coreqs="MCEN 3030|APPM 4600|CSCI 3656")
    add_course("MCEN 4045", "Senior Design Project 1", 4, "mech",
               prereqs="(GEEN 1400|GEEN 2400|GEEN 3400) & MCEN 2000 & MCEN 3012 & MCEN 3021 & MCEN 3025 & MCEN 3030 & (MCEN 3022|MCEN 4043|MCEN 3047)",
               coreqs="MCEN 4026 & MCEN 3022 & MCEN 4043 & MCEN 3047 & WRITING")
    add_course("MCEN 4085", "Senior Design Project 2", 3, "mech",
               prereqs="MCEN 4045")


# Requirements that are "any course from a category" (shown as themselves).
# full = credits the degree requires in that section.
ELECTIVE_REQUIREMENTS = {
    "writing": {"full": 3, "short": "WRITING", "title": "Approved writing course",
                "options": ["ENES 1010", "ENES 2000", "ENES 3100", "ENLP 3100",
                            "PHYS 3050", "WRTG 3030", "WRTG 3035"]},
    "hss_upper": {"full": 6, "short": "UD H&SS", "title": "Upper-division H&SS (3000-4000 level)", "options": []},
    "hss_remaining": {"full": 9, "short": "H&SS", "title": "Humanities / Social Science course", "options": []},
    "gen_tech": {"full": 6, "short": "GEN TECH ELECTIVE", "title": "General Technical Elective (3000+ level)", "options": []},
    "free": {"full": 6, "short": "FREE ELECTIVE", "title": "Free Elective (any course)", "options": []},
    "me_tech": {"full": 6, "short": "ME TECH ELECTIVE", "title": "ME Technical Elective (MCEN 3000+)", "options": []},
}

# Duplicate-credit groups: taking one counts as taking the others.
EQUIVALENT_GROUPS = [
    ["APPM 1360", "MATH 2300"], ["APPM 2350", "MATH 2400"],
    ["APPM 1350", "APPM 1345", "MATH 1300"],
    ["APPM 2360", "MATH 2130 + MATH 3430"], ["MATH 2130", "MATH 2135", "APPM 3310"],
    ["PHYS 1110", "PHYS 1115"], ["PHYS 1120", "PHYS 1125"],
    ["MCEN 1024", "CHEM 1113", "CHEM 1400", "CHEN 1201", "CHEN 1211"],
    ["GEEN 1400", "ASEN 1400", "ASEN 1403", "ECEN 1400", "ASTR 2500"],
    ["CSCI 1300", "ECEN 1310"], ["MCEN 1026", "BMEN 1020", "GEEN 1017"],
    ["MCEN 2023", "CVEN 2121", "GEEN 2851"], ["MCEN 2043", "CVEN 3111"],
    ["MCEN 2063", "CVEN 3161"], ["MCEN 2024", "GEEN 3024"],
    ["MCEN 3012", "AREN 2110", "GEEN 3852"], ["MCEN 3021", "CHEN 3200", "CVEN 3313"],
    ["MCEN 3017", "ECEN 3010"], ["MCEN 3047", "GEEN 3853"],
]

build_catalog()
REQUIRED_COURSES = list(course_catalog.keys())   # the specific courses (not electives)


# ---------- small helpers used by every later part ----------

CODE_PATTERN = re.compile(r"\b([A-Z]{2,5})\s?(\d{4}[A-Z]{0,2})\b")


def normalize_code(text):
    """'MATH1300' or 'MATH  1300' -> 'MATH 1300'."""
    match = CODE_PATTERN.search(text.upper())
    if match:
        return match.group(1) + " " + match.group(2)
    return text.strip().upper()


def option_is_done(option_code, codes):
    """True if a course (or every course in an 'A + B' bundle) is in codes."""
    parts = [p.strip() for p in option_code.split("+")]
    for part in parts:
        if part not in codes:
            return False
    return True


def expand_equivalents(codes):
    """Add every course that counts the same as something already in codes."""
    result = set(codes)
    for _ in range(3):   # repeat so chains (A = B, B = C) are followed
        for group in EQUIVALENT_GROUPS:
            if any(option_is_done(member, result) for member in group):
                for member in group:
                    if "+" not in member:
                        result.add(member)
        for code in REQUIRED_COURSES:
            for option in course_catalog[code]["alternatives"]:
                if option_is_done(option["code"], result):
                    result.add(code)
    return result


def requisite_met(expression, available):
    """Evaluate a requisite like '(APPM 1360|MATH 2300) & PHYS 1110'."""
    if not expression.strip():
        return True
    text = expression.upper()

    def swap(match):
        token = match.group(0)
        code = "WRITING" if token == "WRITING" else normalize_code(token)
        return " True " if code in available else " False "

    text = re.sub(r"WRITING|\b[A-Z]{2,5}\s?\d{4}\b", swap, text)
    text = text.replace("&", " and ").replace("|", " or ")
    text = re.sub(r"\bAND\b", " and ", text)
    text = re.sub(r"\bOR\b", " or ", text)
    if not re.fullmatch(r"(\s|True|False|and|or|\(|\))*", text):
        raise ValueError("Could not read requisite: " + expression)
    return bool(eval(text, {"__builtins__": {}}, {}))


def requirement_for(code):
    """Which required course does this course count as? (or None)"""
    if code in course_catalog:
        return code
    counts_as = expand_equivalents({code})
    for req in REQUIRED_COURSES:
        if req in counts_as:
            return req
    return None


# %% PART 3 - Student input
# The degree audit must be a PDF with readable text (scanned PDFs need OCR).
# The current semester is ignored: planning starts with the NEXT semester.

def get_student_inputs():
    year_map = {"freshman": 1, "sophomore": 2, "junior": 3, "senior": 4,
                "1": 1, "2": 2, "3": 3, "4": 4}
    year_text = input("Current year (freshman/sophomore/junior/senior): ").strip().lower()
    if year_text not in year_map:
        raise ValueError("Enter freshman, sophomore, junior, or senior.")

    semester_text = input("Current semester (1/first/fall or 2/second/spring): ").strip().lower()
    if semester_text in ("1", "first", "fall"):
        semester = 1
    elif semester_text in ("2", "second", "spring"):
        semester = 2
    else:
        raise ValueError("Semester must be first/fall or second/spring.")

    years = int(input("Total years in college before graduation (minimum 1): "))
    if years < 1:
        raise ValueError("Years to graduation must be at least 1.")

    pdf_path = input("Path to degree-audit PDF (or type 'sample'): ").strip().strip('"')
    return {
        "current_year": year_map[year_text],
        "current_semester": semester,
        "years_wanted": years,
        "pdf_path": pdf_path,
    }


def semesters_remaining(year, semester, years):
    # Example: 2nd-year student in first semester, 4 years -> 8 - 3 = 5 left.
    total_semesters = years * 2
    finished_or_current = (year - 1) * 2 + semester
    return max(0, total_semesters - finished_or_current)


# %% PART 4 - Read the degree audit and identify unmet requirements

RECORD_PATTERN = re.compile(
    r"^\s*(FA|SP|SU)(\d{2})\s+([A-Z]{2,5})\s?(\d{4}[A-Z]{0,2})\s+(\d+\.\d+)\s+(\S+)\s*(.*)$")
MATCHED_PATTERN = re.compile(r"MATCHED AS:\s*([A-Z]{2,5})\s?(\d{4})")
NEEDS_PATTERN = re.compile(r"NEEDS:\s*([\d.]+)\s*HOUR")
NOT_EARNED_GRADES = ["F", "W", "I", "NR", "NC", "IF", "IW", "WF", "E"]

# Lines that start a section of the audit (checked in this order).
SECTION_HEADERS = [
    ("College Writing Requirement", "writing"),
    ("Upper Division Humanities", "hss_upper"),
    ("Remaining Humanities", "hss_remaining"),
    ("MECHANICAL ENGINEERING", "other"),
    ("Mechanical Engineering GPA", "other"),
    ("Mathematics (", "math"),
    ("Chemistry (", "chem"),
    ("Physics (", "physics"),
    ("General Engineering (", "gen_eng"),
    ("Mechanical Engineering Technical Electives", "me_tech"),
    ("Mechanical Engineering (", "mech"),
    ("General Technical Electives", "gen_tech"),
    ("Free Electives (", "free"),
    ("Fundamentals of Engineering", "other"),
    ("Other Coursework Not Applied", "other"),
    ("Coursework History", "other"),
]


def extract_pdf_text(pdf_path):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("pypdf is not installed. In the VS Code terminal run:  pip install pypdf")
    reader = PdfReader(pdf_path)
    pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    if not pdf_text.strip():
        raise ValueError("No readable text found in the PDF. The PDF may need OCR.")
    return pdf_text


def term_sort_key(term_code):
    """'FA26' -> (2026, 3) so terms sort in calendar order."""
    season_rank = {"SP": 1, "SU": 2, "FA": 3}
    return (2000 + int(term_code[2:]), season_rank[term_code[:2]])


def parse_audit_text(pdf_text):
    records = []          # unique course records found anywhere in the audit
    seen = set()
    needs = {}            # section key -> credits the audit says are still needed
    sections_found = set()
    section = None
    last_record = None

    for raw_line in pdf_text.splitlines():
        line = raw_line.strip()

        # 1) Is this the start of a section?
        for start, key in SECTION_HEADERS:
            if line.startswith(start):
                section = key
                sections_found.add(key)
                break

        # 2) NEEDS line belongs to the most recent section
        needs_match = NEEDS_PATTERN.search(line)
        if needs_match and section:
            needs[section] = float(needs_match.group(1))

        # 3) Course record, e.g. "FA26 MATH2300 5.0 *** Calculus 2"
        rec = RECORD_PATTERN.match(line)
        if rec:
            term = rec.group(1) + rec.group(2)
            code = rec.group(3) + " " + rec.group(4)
            credits = float(rec.group(5))
            grade = rec.group(6)
            key = (term, code, credits)
            if key not in seen:
                seen.add(key)
                last_record = {"term": term, "code": code, "credits": credits,
                               "grade": grade, "title": rec.group(7).strip(),
                               "matched_as": None}
                records.append(last_record)
            else:
                last_record = None
            continue

        # 4) ">>MATCHED AS: APPM1350" means the course above counts as APPM 1350
        matched = MATCHED_PATTERN.search(line)
        if matched and last_record:
            last_record["matched_as"] = matched.group(1) + " " + matched.group(2)

    # Sort records into completed / in progress
    completed = set()
    in_progress_terms = {}     # term -> list of registered records
    credits_earned = 0.0
    for r in records:
        if r["grade"] == "***":
            in_progress_terms.setdefault(r["term"], []).append(r)
        elif r["grade"] not in NOT_EARNED_GRADES:
            completed.add(r["code"])
            if r["matched_as"]:
                completed.add(r["matched_as"])
            credits_earned += r["credits"]

    # The earliest registered term is the CURRENT term. Later registered terms
    # are courses the student already signed up for in future semesters.
    term_list = sorted(in_progress_terms.keys(), key=term_sort_key)
    current_term = term_list[0] if term_list else None
    current_ip = []
    future_registered = {}
    for term in term_list:
        if term == current_term or term.startswith("SU"):
            current_ip.extend(in_progress_terms[term])
        else:
            future_registered[term] = in_progress_terms[term]

    all_ip = [r for t in term_list for r in in_progress_terms[t]]
    return {
        "records": records,
        "completed": completed,
        "in_progress": set(r["code"] for r in all_ip),
        "current_ip": set(r["code"] for r in current_ip),
        "current_term": current_term,
        "future_registered": future_registered,
        "needs": needs,
        "sections_found": sections_found,
        "credits_earned": credits_earned,
        "credits_current_ip": sum(r["credits"] for r in current_ip),
        "credits_future_registered": sum(r["credits"] for t in future_registered
                                         for r in future_registered[t]),
    }


def make_elective_slots(key, credits_needed):
    """Turn 'needs 6 credits of X' into placeholder courses of 3 credits each."""
    info = ELECTIVE_REQUIREMENTS[key]
    slots = []
    remaining = int(math.ceil(credits_needed))
    number = 1
    while remaining > 0:
        credits = min(3, remaining)
        code = "WRITING" if key == "writing" else f"{info['short']} #{number}"
        course_catalog[code] = {
            "code": code, "title": info["title"], "credits": credits, "section": key,
            "prereqs": "", "coreqs": "", "offered": ["Fall", "Spring"],
            "alternatives": [alt(o, 3) for o in info["options"]], "note": "",
        }
        slots.append(code)
        remaining -= credits
        number += 1
    return slots


def identify_remaining_requirements(results):
    """Build master_requirements: every course still needed, in scheduling order."""
    taken = expand_equivalents(results["completed"] | results["in_progress"])
    remaining = []
    satisfied = {}
    section_needs = {}

    for key in SECTION_ORDER:
        if key in ELECTIVE_REQUIREMENTS:
            full = ELECTIVE_REQUIREMENTS[key]["full"]
            if key in results["sections_found"]:
                need = results["needs"].get(key, 0)   # section shown with no NEEDS = done
            else:
                need = full                            # section missing from audit
            section_needs[key] = need
            remaining.extend(make_elective_slots(key, need))
            continue

        # Specific courses. If the audit shows the section with no NEEDS line,
        # the audit says it is finished (trust it, e.g. for petitions).
        audit_says_done = (key in results["sections_found"] and key not in results["needs"])
        still_needed = 0
        for code in REQUIRED_COURSES:
            if course_catalog[code]["section"] != key:
                continue
            if code in taken or audit_says_done:
                satisfied[code] = code in results["in_progress"] or any(
                    requirement_for(c) == code for c in results["in_progress"])
            else:
                remaining.append(code)
                still_needed += course_catalog[code]["credits"]
        section_needs[key] = still_needed

    master = []
    for code in remaining:
        course = course_catalog[code]
        master.append({
            "code": code,
            "title": course["title"],
            "credits": course["credits"],
            "section": course["section"],
            "alternatives": course["alternatives"],
            "prereqs": course["prereqs"],
            "coreqs": course["coreqs"],
        })
    return master, satisfied, section_needs


# %% PART 5 - Split the remaining courses into semesters

def next_term(term_code):
    season, yy = term_code[:2], int(term_code[2:])
    if season == "FA":
        return f"SP{yy + 1:02d}"
    return f"FA{yy:02d}"     # after spring (or summer) comes fall


def term_label(term_code):
    names = {"FA": "Fall", "SP": "Spring", "SU": "Summer"}
    if term_code.startswith("T"):          # generic label (no dates in audit)
        return term_code.split("|")[1]
    return f"{names[term_code[:2]]} 20{term_code[2:]}"


def term_season(term_code):
    if term_code.startswith("T"):
        return term_code.split("|")[2]
    return "Fall" if term_code.startswith("FA") else "Spring"


def planning_term_codes(current_term, count, start_semester, start_year):
    codes = []
    if current_term:
        term = current_term
        for _ in range(count):
            term = next_term(term)
            codes.append(term)
    else:
        season = "Spring" if start_semester == 1 else "Fall"
        year = start_year
        for i in range(count):
            if season == "Fall":
                year += 1
            codes.append(f"T{i}|{season} (Year {year})|{season}")
            season = "Fall" if season == "Spring" else "Spring"
    return codes


def can_place(code, term_index, n_terms, term, before, this_term, counts, limit):
    course = course_catalog[code]
    section = course["section"]
    if term["credits"] + course["credits"] > limit:
        return False
    # Capstones: 4045 second-to-last term, 4085 last term
    if n_terms >= 2 and code == "MCEN 4045" and term_index != n_terms - 2:
        return False
    if n_terms >= 2 and code == "MCEN 4085" and term_index != n_terms - 1:
        return False
    # ME technical electives go in the last two terms
    if section == "me_tech" and term_index < n_terms - 2:
        return False
    # One math / one physics / up to 4 ME courses per term, etc.
    # (PHYS 1140 lab may go with PHYS 1120.)
    if code != "PHYS 1140" and counts.get(section, 0) >= SECTION_LIMIT_PER_TERM[section]:
        return False
    if term["season"] not in course["offered"]:
        return False
    if not requisite_met(course["prereqs"], before):
        return False
    if not requisite_met(course["coreqs"], expand_equivalents(before | this_term)):
        return False
    return True


def build_schedule(pending_codes, term_codes, base_available, extra_load):
    terms = []
    for tc in term_codes:
        terms.append({"code": tc, "label": term_label(tc), "season": term_season(tc),
                      "courses": [], "credits": 0})

    # Courses the student already registered for in a future term stay there.
    for term in terms:
        for rec in audit_results["future_registered"].get(term["code"], []):
            term["courses"].append({"code": rec["code"], "credits": rec["credits"],
                                    "registered": True, "title": rec["title"],
                                    "counts_as": requirement_for(rec["code"])})
            term["credits"] += rec["credits"]

    pending = list(pending_codes)
    done = set(base_available)
    n = len(terms)

    for i, term in enumerate(terms):
        # Aim for an even load: credits left / terms left (at least 12, at most 19)
        load_left = sum(course_catalog[c]["credits"] for c in pending)
        load_left += sum(t["credits"] for t in terms[i:])
        target = max(MIN_CREDITS_PER_TERM, math.ceil(load_left / (n - i))) + extra_load
        limit = min(target, MAX_CREDITS_PER_TERM)

        before = expand_equivalents(done)
        this_term = set(c["code"] for c in term["courses"])
        counts = {}
        for item in term["courses"]:
            req = item.get("counts_as")
            if req:
                sec = course_catalog[req]["section"]
                counts[sec] = counts.get(sec, 0) + 1

        progress = True
        while progress:                 # repeat so same-term corequisites can join
            progress = False
            for code in list(pending):
                if can_place(code, i, n, term, before, this_term, counts, limit):
                    course = course_catalog[code]
                    term["courses"].append({"code": code, "credits": course["credits"],
                                            "registered": False, "title": course["title"],
                                            "counts_as": code})
                    term["credits"] += course["credits"]
                    this_term.add(code)
                    counts[course["section"]] = counts.get(course["section"], 0) + 1
                    pending.remove(code)
                    progress = True
        done |= this_term

    return terms, pending


def add_filler_electives(terms, start_total):
    """Keep every term at 12+ credits and the degree at 128+ credits."""
    filler_number = 1
    for term in terms:
        while term["credits"] < MIN_CREDITS_PER_TERM:
            credits = min(3, MAX_CREDITS_PER_TERM - term["credits"])
            term["courses"].append({"code": f"Additional Elective #{filler_number}",
                                    "credits": credits, "registered": False,
                                    "title": "Any course (keeps you full-time)",
                                    "counts_as": None})
            term["credits"] += credits
            filler_number += 1

    total = start_total + sum(t["credits"] for t in terms)
    while total < CREDITS_TO_GRADUATE:
        roomy = [t for t in terms if t["credits"] + 3 <= MAX_CREDITS_PER_TERM]
        if not roomy:
            break
        lightest = min(roomy, key=lambda t: t["credits"])
        lightest["courses"].append({"code": f"Additional Elective #{filler_number}",
                                    "credits": 3, "registered": False,
                                    "title": "Any course (reaches 128 credits)",
                                    "counts_as": None})
        lightest["credits"] += 3
        total += 3
        filler_number += 1


def make_plan(pending_codes, n_terms, base_available, start_semester, start_year):
    """Try the most even load first; add load only if something does not fit."""
    term_codes = planning_term_codes(audit_results["current_term"], n_terms,
                                     start_semester, start_year)
    best = None
    for extra in range(0, MAX_CREDITS_PER_TERM - MIN_CREDITS_PER_TERM + 1):
        terms, left = build_schedule(pending_codes, term_codes, base_available, extra)
        if best is None or len(left) < len(best[1]):
            best = (terms, left)
        if not left:
            break
    return best


def semesters_needed(pending_codes, n_terms, base_available, start_semester, start_year):
    """If the plan does not fit, find how many extra semesters would make it fit."""
    for added in range(1, 7):
        terms, left = make_plan(pending_codes, n_terms + added, base_available,
                                start_semester, start_year)
        if not left:
            return added
    return None


# %% PART 6 - Validation and display (terminal + HTML page with drop-downs)

def validate_plan(terms, unscheduled, base_available, start_total):
    warnings = []
    done = set(base_available)
    placed = set()
    running = start_total
    for i, term in enumerate(terms):
        before = expand_equivalents(done)
        this_term = set(item["code"] for item in term["courses"])
        with_this = expand_equivalents(before | this_term)
        for item in term["courses"]:
            code = item["code"]
            placed.add(code)
            if item["registered"] or code not in course_catalog:
                continue
            course = course_catalog[code]
            if not requisite_met(course["prereqs"], before):
                warnings.append(f"{code} in {term['label']}: prerequisites "
                                f"({course['prereqs']}) are not finished before this term.")
            if not requisite_met(course["coreqs"], with_this):
                warnings.append(f"{code} in {term['label']}: corequisites "
                                f"({course['coreqs']}) are not done by the end of this term.")
            if term["season"] not in course["offered"]:
                warnings.append(f"{code} is not offered in {term['season']}.")
        if not MIN_CREDITS_PER_TERM <= term["credits"] <= MAX_CREDITS_PER_TERM:
            warnings.append(f"{term['label']} has {term['credits']:g} credits; it should be "
                            f"between {MIN_CREDITS_PER_TERM} and {MAX_CREDITS_PER_TERM}.")
        running += term["credits"]
        term["running_total"] = running
        done |= this_term

    if len(terms) >= 2:
        last_two = [[it["code"] for it in terms[-2]["courses"]],
                    [it["code"] for it in terms[-1]["courses"]]]
        if "MCEN 4045" in placed and "MCEN 4045" not in last_two[0]:
            warnings.append("MCEN 4045 is not in the second-to-last semester.")
        if "MCEN 4085" in placed and "MCEN 4085" not in last_two[1]:
            warnings.append("MCEN 4085 is not in the last semester.")

    missing = [r["code"] for r in master_requirements if r["code"] not in placed]
    if missing:
        warnings.append("These requirements are not in the plan yet: " + ", ".join(missing) + ".")
    if running < CREDITS_TO_GRADUATE:
        warnings.append(f"The plan reaches {running:g} credits, which is "
                        f"{CREDITS_TO_GRADUATE - running:g} short of {CREDITS_TO_GRADUATE}.")
    return warnings, running


def print_plan(terms, warnings, final_total, advice):
    line = "=" * 74
    print("\n" + line)
    print("BS MECHANICAL ENGINEERING - DEGREE COMPLETION PLAN")
    print(line)
    print(f"Credits earned so far:            {audit_results['credits_earned']:g}")
    print(f"Credits in progress this term:    {audit_results['credits_current_ip']:g}")
    print(f"Credits left to take (planned):   {sum(t['credits'] for t in terms):g}")
    print(f"Projected total at graduation:    {final_total:g} / {CREDITS_TO_GRADUATE}")
    print()
    for key in SECTION_ORDER:
        need = degree_audit.get(SECTION_NAMES[key], 0)
        status = "done / in progress" if need == 0 else f"needs {need:g} credit(s)"
        print(f"  {SECTION_NAMES[key]:<56} {status}")
    print()
    for term in terms:
        print(f"{term['label']:<22} {term['credits']:>4g} credits    "
              f"running total {term['running_total']:g}")
        print("-" * 74)
        for item in term["courses"]:
            tag = " (registered)" if item["registered"] else ""
            print(f"   {item['code']:<22} {item['credits']:>4g} cr  {item['title']}{tag}")
            course = course_catalog.get(item["code"])
            if course and course["alternatives"] and not item["registered"]:
                names = " / ".join(a["code"] for a in course["alternatives"])
                print(f"      alternatives: {names}")
        print()
    print("VALIDATION")
    print("-" * 74)
    if warnings:
        for w in warnings:
            print("  WARNING:", w)
    else:
        print("  Every required course is placed, no prerequisite problems,")
        print(f"  and the plan reaches {final_total:g} credits (128 needed).")
    for a in advice:
        print("  NOTE:", a)


SECTION_COLORS = {
    "gen_eng": "#64748b", "chem": "#d97706", "math": "#7c3aed", "physics": "#0d9488",
    "mech": "#2563eb", "writing": "#db2777", "hss_upper": "#e11d48",
    "hss_remaining": "#be185d", "gen_tech": "#16a34a", "free": "#65a30d",
    "me_tech": "#0891b2", None: "#94a3b8",
}


def course_row_html(item, term_index):
    e = html.escape
    code = item["code"]
    course = course_catalog.get(code)
    section = course["section"] if course else None
    if item["registered"] and item["counts_as"]:
        section = course_catalog[item["counts_as"]]["section"]
    color = SECTION_COLORS.get(section, "#94a3b8")
    credits = item["credits"]

    # Course name area: drop-down if there are alternatives
    if course and course["alternatives"] and not item["registered"]:
        options = f'<option value="{credits:g}">{e(code)} - {e(course["title"])} ({credits:g} cr)</option>'
        for a in course["alternatives"]:
            a_credits = a["credits"] if a["credits"] is not None else credits
            shown = f'{a["credits"]:g} cr' if a["credits"] is not None else "credits ?"
            note = f' - {a["note"]}' if a["note"] else ""
            options += f'<option value="{a_credits:g}">{e(a["code"])} ({shown}){e(note)}</option>'
        name = f'<select class="pick" onchange="pick(this)">{options}</select>'
        alt_list = " &middot; ".join(e(a["code"]) for a in course["alternatives"])
        name += f'<div class="alts">Alternatives: {alt_list}</div>'
    else:
        title = item["title"] or (course["title"] if course else "")
        name = f'<span class="code">{e(code)}</span> <span class="title">{e(title)}</span>'
        if item["registered"]:
            name += ' <span class="badge">Registered</span>'
            if item["counts_as"] and item["counts_as"] != code:
                name += f'<div class="alts">counts as {e(item["counts_as"])}</div>'

    return (f'<tr data-credits="{credits:g}"><td class="bar" style="background:{color}"></td>'
            f'<td>{name}</td><td class="cr">{credits:g}</td></tr>')


def build_html(terms, warnings, final_total, advice, start_total, satisfied):
    e = html.escape
    planned = sum(t["credits"] for t in terms)
    new_credits = planned - audit_results["credits_future_registered"]

    # Requirement checklist
    req_rows = ""
    for key in SECTION_ORDER:
        name = SECTION_NAMES[key]
        need = degree_audit.get(name, 0)
        still = [r["code"] for r in master_requirements if r["section"] == key]
        if need == 0:
            status = '<span class="ok">Done / in progress</span>'
        else:
            status = f'<span class="todo">{need:g} credit{"" if need == 1 else "s"} left</span>'
        detail = ", ".join(still) if still and key not in ELECTIVE_REQUIREMENTS else ""
        req_rows += (f'<tr><td><span class="dot" style="background:{SECTION_COLORS[key]}"></span>'
                     f'{e(name)}</td><td>{status}</td><td class="small">{e(detail)}</td></tr>')

    cards = ""
    for i, term in enumerate(terms):
        rows = "".join(course_row_html(item, i) for item in term["courses"])
        cards += (f'<section class="term" data-index="{i}"><header><h3>{e(term["label"])}</h3>'
                  f'<span class="pill"><b class="tcred">{term["credits"]:g}</b> cr</span></header>'
                  f'<table>{rows}</table><footer>Running total: '
                  f'<b class="run">{term["running_total"]:g}</b> / {CREDITS_TO_GRADUATE}</footer></section>')

    if warnings:
        checks = "".join(f'<li class="warn">{e(w)}</li>' for w in warnings)
    else:
        checks = ('<li class="good">Every required course is placed.</li>'
                  '<li class="good">No prerequisite or corequisite problems.</li>'
                  f'<li class="good">Every semester is {MIN_CREDITS_PER_TERM}-{MAX_CREDITS_PER_TERM} credits.</li>'
                  f'<li class="good">Total reaches {final_total:g} credits ({CREDITS_TO_GRADUATE} needed).</li>')
    checks += "".join(f'<li class="note">{e(a)}</li>' for a in advice)

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>ME Degree Completion Plan</title>
<style>
 body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#f1f5f9;color:#0f172a;margin:0;padding:32px}}
 .wrap{{max-width:1180px;margin:auto}}
 h1{{margin:0 0 4px;font-size:28px}} .sub{{color:#475569;margin:0 0 24px}}
 .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:24px}}
 .stat{{background:#fff;border-radius:12px;padding:16px;box-shadow:0 1px 3px #0001}}
 .stat b{{display:block;font-size:30px}} .stat span{{color:#64748b;font-size:13px}}
 .stat.main{{background:#1e3a8a;color:#fff}} .stat.main span{{color:#c7d2fe}}
 .panel{{background:#fff;border-radius:12px;padding:16px 20px;box-shadow:0 1px 3px #0001;margin-bottom:24px}}
 .panel h2{{font-size:18px;margin:0 0 10px}}
 .panel table{{width:100%;border-collapse:collapse}} .panel td{{padding:6px 4px;border-top:1px solid #e2e8f0}}
 .dot{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px}}
 .ok{{color:#15803d;font-weight:600;white-space:nowrap}} .todo{{color:#b45309;font-weight:600;white-space:nowrap}} .small{{font-size:13px;color:#475569}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:16px;margin-bottom:24px}}
 .term{{background:#fff;border-radius:12px;box-shadow:0 1px 3px #0001;overflow:hidden}}
 .term header{{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:#0f172a;color:#fff}}
 .term h3{{margin:0;font-size:17px}} .pill{{background:#334155;border-radius:20px;padding:3px 10px;font-size:13px}}
 .term table{{width:100%;border-collapse:collapse}}
 .term td{{padding:8px 10px;border-bottom:1px solid #e2e8f0;vertical-align:top;font-size:14px}}
 .bar{{width:5px;padding:0!important}} .cr{{text-align:right;font-weight:600;width:34px}}
 .code{{font-weight:700}} .title{{color:#475569}}
 .alts{{font-size:12px;color:#64748b;margin-top:3px}}
 .badge{{background:#e2e8f0;border-radius:6px;padding:1px 6px;font-size:11px;color:#334155}}
 select.pick{{width:100%;padding:4px;border:1px solid #cbd5e1;border-radius:6px;font-size:13px;background:#f8fafc}}
 .term footer{{padding:8px 16px;font-size:13px;color:#475569;background:#f8fafc}}
 li.warn{{color:#b91c1c}} li.good{{color:#15803d}} li.note{{color:#1d4ed8}} li{{margin:4px 0}}
 .fine{{font-size:12px;color:#64748b}}
</style></head><body><div class="wrap">
<h1>Mechanical Engineering &mdash; Degree Completion Plan</h1>
<p class="sub">BS Mechanical Engineering, CU Boulder &middot; plan starts {e(terms[0]["label"]) if terms else ""} &middot; {len(terms)} semesters</p>

<div class="stats">
 <div class="stat main"><span>Credits left to take</span><b id="left">{planned:g}</b></div>
 <div class="stat"><span>Credits earned</span><b>{audit_results["credits_earned"]:g}</b></div>
 <div class="stat"><span>In progress this term</span><b>{audit_results["credits_current_ip"]:g}</b></div>
 <div class="stat"><span>Already registered (future)</span><b>{audit_results["credits_future_registered"]:g}</b></div>
 <div class="stat"><span>Projected total / {CREDITS_TO_GRADUATE}</span><b id="total">{final_total:g}</b></div>
</div>

<div class="panel"><h2>Requirements</h2><table>{req_rows}</table></div>
<div class="grid">{cards}</div>
<div class="panel"><h2>Validation</h2><ul>{checks}</ul>
<p class="fine">Picking an alternative in a drop-down updates the credit totals. Check that the
alternative's own prerequisites and major restrictions apply to you. This is a planning aid:
confirm course offerings, approved electives and your final audit with your CU Boulder advisor.</p></div>
</div>
<script>
const START = {start_total:g};
function pick(sel) {{
  sel.closest('tr').dataset.credits = sel.value;
  sel.closest('tr').querySelector('.cr').textContent = sel.value;
  let running = START, planned = 0;
  document.querySelectorAll('.term').forEach(term => {{
    let sum = 0;
    term.querySelectorAll('tr').forEach(r => sum += parseFloat(r.dataset.credits));
    term.querySelector('.tcred').textContent = sum;
    running += sum; planned += sum;
    term.querySelector('.run').textContent = running;
  }});
  document.getElementById('left').textContent = planned;
  document.getElementById('total').textContent = running;
}}
</script></body></html>"""


# %% RUN - puts all the parts together

SAMPLE_AUDIT_TEXT = """
Sample Student - Mechanical Engineering (sample audit for testing)
SU26 MATH1300 5.0 TC Calculus 1
>>MATCHED AS: APPM1350
SP26 HIST1999TC 3.0 TC AP World History
SP26 ECON2020 4.0 TC Prin of Macroeconomics
FA26 COEN1500 1.0 A CEAS FYS
FA26 APPM1360 4.0 *** Calculus 2 for Engineers
FA26 MCEN1030 3.0 *** Intro to Engineering Computing
FA26 MCEN1026 3.0 *** Computer-Aided Design
FA26 PHYS1110 4.0 *** General Physics 1
College Writing Requirement (3 hours)
NEEDS: 3.0 HOURS
Upper Division Humanities and Social Sciences (H&SS)
NEEDS: 6.0 HOURS
Remaining Humanities and Social Sciences (H&SS)
SP26 HIST1999TC 3.0 TC AP World History
SP26 ECON2020 4.0 TC Prin of Macroeconomics
NEEDS: 2.0 HOURS
Mathematics (16 hours)
NEEDS: 8.0 HOURS
Chemistry (3 - 4 hours)
NEEDS: 3.0 HOURS
Physics (9 hours)
NEEDS: 5.0 HOURS
General Engineering (6 hours)
NEEDS: 3.0 HOURS
Mechanical Engineering (54 hours)
NEEDS: 51.0 HOURS
Mechanical Engineering Technical Electives (6 hours)
NEEDS: 6.0 HOURS
General Technical Electives (6 hours)
NEEDS: 6.0 HOURS
Free Electives (6 hrs)
NEEDS: 6.0 HOURS
"""


def run_planner(info, audit_text=None, open_browser=True, html_path="degree_plan.html",
                quiet=False):
    global audit_results, master_requirements, semester_schedule, degree_audit
    global completed_classes, completed_extra_credits, summer_courses, choice_groups
    global student_info, current_year, current_semester, years_wanted

    build_catalog()
    student_info = dict(info)
    current_year = info["current_year"]
    current_semester = info["current_semester"]
    years_wanted = info["years_wanted"]
    student_info["semesters_left"] = semesters_remaining(current_year, current_semester,
                                                         years_wanted)

    # Part 4: read the audit
    if audit_text is None:
        if info["pdf_path"].lower() == "sample":
            audit_text = SAMPLE_AUDIT_TEXT
        else:
            audit_text = extract_pdf_text(info["pdf_path"])
    audit_results = parse_audit_text(audit_text)
    completed_classes = sorted(audit_results["completed"] | audit_results["current_ip"])

    master_requirements, satisfied, section_needs = identify_remaining_requirements(audit_results)
    degree_audit = {SECTION_NAMES[k]: v for k, v in section_needs.items()}
    choice_groups = [{"group": r["code"], "pick": 1,
                      "options": [r["code"]] + [a["code"] for a in r["alternatives"]]}
                     for r in master_requirements if r["alternatives"]]
    used = sum(course_catalog[c]["credits"] for c in satisfied)
    completed_extra_credits = max(0, audit_results["credits_earned"] - used)

    # Part 5: schedule
    n_terms = student_info["semesters_left"]
    base_available = audit_results["completed"] | audit_results["current_ip"]
    if not audit_results["needs"].get("writing") and "writing" in audit_results["sections_found"]:
        base_available = base_available | {"WRITING"}
    pending = [r["code"] for r in master_requirements]
    start_total = audit_results["credits_earned"] + audit_results["credits_current_ip"]

    advice = []
    if n_terms == 0:
        semester_schedule, unscheduled = [], pending
        advice.append("There are no semesters left to plan with the years you entered.")
    else:
        semester_schedule, unscheduled = make_plan(pending, n_terms, base_available,
                                                   current_semester, current_year)
        add_filler_electives(semester_schedule, start_total)

    if unscheduled:
        summer_courses = list(unscheduled)
        extra = semesters_needed(pending, n_terms, base_available, current_semester, current_year)
        msg = (f"{len(unscheduled)} course(s) do not fit in {years_wanted} year(s): "
               + ", ".join(unscheduled) + ". ")
        if extra:
            msg += (f"Adding {extra} more semester(s)"
                    f"{' (about one more year)' if extra >= 2 else ''} would fit everything. ")
        msg += "Summer courses could also cover some of these if they are offered in summer."
        advice.append(msg)

    # Part 6: validate and display
    warnings, final_total = validate_plan(semester_schedule, unscheduled, base_available,
                                          start_total)
    if not quiet:
        print("\nSemesters available for planning:", n_terms)
        print_plan(semester_schedule, warnings, final_total, advice)

    page = build_html(semester_schedule, warnings, final_total, advice, start_total, satisfied)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    if not quiet:
        print("\nSaved the visual plan to:", os.path.abspath(html_path))
    if open_browser:
        webbrowser.open("file://" + os.path.abspath(html_path))
    return warnings, final_total, unscheduled


def run_sample_test():
    """The sample audit must give: every course placed, no violations, 128+ credits."""
    info = {"current_year": 1, "current_semester": 1, "years_wanted": 4, "pdf_path": "sample"}
    warnings, total, unscheduled = run_planner(info, open_browser=False,
                                               html_path="sample_plan.html", quiet=True)
    assert not unscheduled, f"Unscheduled: {unscheduled}"
    assert not warnings, f"Warnings: {warnings}"
    assert total >= CREDITS_TO_GRADUATE, f"Only {total} credits"
    print(f"Sample test passed: all courses placed, no warnings, {total:g} credits.")


if __name__ == "__main__":
    run_sample_test()
    run_planner(get_student_inputs())
