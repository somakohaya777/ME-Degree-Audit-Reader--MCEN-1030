



# How the program flows, start to finish:
#   Part 1  sets up the numbers and variable names everyone shares.
#   Part 2  stores the degree rules (every required course, its credits,
#           prerequisites, corequisites and alternatives) plus small helper
#           functions that read those rules.
#   Part 3  asks the student 4 questions and works out how many semesters are left.
#   Part 4  reads the degree-audit PDF and figures out which requirements are
#           still NOT done -> this becomes "master_requirements".
#   Part 5  places those remaining courses into the semesters that are left.
#   Part 6  double-checks the plan, prints it in color, and runs the swap menu.
#   RUN     glues all the parts together in order, and runs a self-test first.
#
# The very last lines of the file (if __name__ == "__main__") are what actually
# start everything. Everything above them just DEFINES things.
# -----------------------------------------------------------------------------
# %% PART 1 - Shared setup and program-wide variables
# All later parts use these same names.

# Libraries we use:
#   re        - "regular expressions": pattern matching on text (finding course codes)
#   math      - math.ceil() rounds UP (e.g. 13.2 -> 14)
#   textwrap  - breaks long text into lines that fit inside the boxes
# The other four (html, os, tempfile, webbrowser) were only used by the old
# web-page version. Nothing uses them now; they are harmless leftovers.
import re
import math
import html
import os
import tempfile
import textwrap
import webbrowser

# CONSTANTS (ALL CAPS = a value that never changes while the program runs).
# Every credit rule in the program reads these three names, so changing a
# number here changes the whole planner.
CREDITS_TO_GRADUATE = 128
MIN_CREDITS_PER_TERM = 12
MAX_CREDITS_PER_TERM = 19

# SHARED VARIABLES. These start out empty and get filled in by later parts.
# The comment on each line says what it holds and which part fills it.
# They were agreed on up front so six people could write separate parts
# that still fit together.
# Note: credits_to_graduate and credits_per_course_summer are never used later.
# summer_courses and completed_extra_credits are filled in but never printed.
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
# SECTION_NAMES is a dictionary: short key -> full name shown to the student.
# The short keys ("math", "mech", ...) are used everywhere in the code.
# Python keeps a dictionary in the order you wrote it, so this is also the
# order the scheduler goes through the sections.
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
# .keys() gives just the short keys; list() turns them into a normal list:
# ["gen_eng", "chem", "math", ...]
SECTION_ORDER = list(SECTION_NAMES.keys())

# Most courses of one section allowed in a single term (Part 5 rules).
# The most courses from one section allowed in a single semester.
# Example: "math": 1 means never two math classes in the same semester.
SECTION_LIMIT_PER_TERM = {
    "gen_eng": 2, "chem": 1, "math": 1, "physics": 1, "mech": 4,
    "writing": 1, "hss_upper": 1, "hss_remaining": 1,
    "gen_tech": 1, "free": 1, "me_tech": 1,
}


# alt() is a tiny helper that builds one alternative-course dictionary.
# alt("MATH 2300", 5) -> {"code": "MATH 2300", "credits": 5, "note": ""}
# It just saves typing in the catalog below.
def alt(code, credits, note=""):
    """One alternative course (or a bundle like 'A + B') for the drop-down."""
    return {"code": code, "credits": credits, "note": note}


# add_course() builds one course dictionary and stores it in course_catalog
# under its code, so later we can look it up with course_catalog["MCEN 2023"].
# alternatives=None (instead of =[]) is a Python habit: a list as a default
# value would be shared between every call, which causes weird bugs.
# "alternatives or []" turns None into a fresh empty list.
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


# build_catalog() fills course_catalog with every required course.
# It starts with .clear() because the planner adds temporary "placeholder"
# courses (electives) to the catalog later; clearing first means each run
# starts clean.
#
# HOW TO READ ONE ENTRY, e.g. MCEN 2023 below:
#   add_course("MCEN 2023", "Statics and Structures", 3, "mech",
#              prereqs="(APPM 1360|MATH 2300) & PHYS 1110", ...)
#   -> 3 credits, in the Mechanical Engineering section, and before you can
#      take it you need (APPM 1360 OR MATH 2300) AND PHYS 1110.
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


# ELECTIVE_REQUIREMENTS: requirements that are "any course from a category"
# instead of one specific course.
#   full    = credits the degree requires in that category
#   short   = short name used for the placeholder slots ("UD H&SS #1")
#   title   = description printed next to the slot
#   options = specific courses to show as alternatives (only writing has a list)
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
# EQUIVALENT_GROUPS: courses that count as the same thing (from the catalog's
# "duplicate credit" list). If a student took ANY course in a group, the
# program treats them as having taken ALL of them.
# "MATH 2130 + MATH 3430" is a bundle: both are needed to count.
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

# Fill the catalog once right away, then save the list of the REAL required
# courses. This happens before any elective placeholders get added, so
# REQUIRED_COURSES never includes things like "UD H&SS #1".
build_catalog()
REQUIRED_COURSES = list(course_catalog.keys())   # the specific courses (not electives)


# ---------- small helpers used by every later part ----------

# A regular expression that finds a course code anywhere in some text:
#   [A-Z]{2,5}     2 to 5 capital letters  (the department, e.g. MCEN)
#   \s?            an optional space
#   \d{4}          exactly 4 digits        (the number, e.g. 2023)
#   [A-Z]{0,2}     up to 2 extra letters   (e.g. the "TC" in HIST1999TC)
#   \b             a "word boundary", so it doesn't match inside a longer word
# The ( ) parts are "groups", so we can pull out the letters and the
# number separately later with match.group(1) and match.group(2).
CODE_PATTERN = re.compile(r"\b([A-Z]{2,5})\s?(\d{4}[A-Z]{0,2})\b")


# The audit writes "MATH1300" but our catalog uses "MATH 1300".
# normalize_code() puts every code into the catalog's form so they match.
def normalize_code(text):
    """'MATH1300' or 'MATH  1300' -> 'MATH 1300'."""
    match = CODE_PATTERN.search(text.upper())
    if match:
        return match.group(1) + " " + match.group(2)
    return text.strip().upper()


# Checks whether one option is done.
#   option_is_done("MATH 2300", {"MATH 2300"})               -> True
#   option_is_done("MATH 2130 + MATH 3430", {"MATH 2130"})   -> False (need both)
# .split("+") breaks a bundle into its parts; .strip() removes extra spaces.
def option_is_done(option_code, codes):
    """True if a course (or every course in an 'A + B' bundle) is in codes."""
    parts = [p.strip() for p in option_code.split("+")]
    for part in parts:
        if part not in codes:
            return False
    return True


# Given the courses a student has, adds every course that COUNTS THE SAME.
# Example: {"MATH 2300"} -> {"MATH 2300", "APPM 1360"}
# This is why a student who took MATH 2300 still meets a rule that says APPM 1360.
# It does two kinds of matching:
#   1) EQUIVALENT_GROUPS (the duplicate-credit list)
#   2) each required course's alternatives (took ASEN 2402 -> counts as MCEN 3012)
# It repeats 3 times so chains work: if A = B and B = C, taking A gives C too.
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


# requisite_met() answers: "does this student meet this prerequisite rule?"
# It turns the rule into True/False logic that Python can work out.
#
# WORKED EXAMPLE: rule "(APPM 1360|MATH 2300) & PHYS 1110", student has
# {"MATH 2300", "PHYS 1110"}:
#   step 1  each course code -> True or False:  "( False | True ) & True"
#   step 2  & -> and,  | -> or:                 "( False or True ) and True"
#   step 3  Python works it out:                True
def requisite_met(expression, available):
    """Evaluate a requisite like '(APPM 1360|MATH 2300) & PHYS 1110'."""
    if not expression.strip():
        return True
    text = expression.upper()

    # swap() gets called once for every course code that re.sub finds below.
    # It returns " True " if the student has that course, otherwise " False ".
    def swap(match):
        token = match.group(0)
        code = "WRITING" if token == "WRITING" else normalize_code(token)
        return " True " if code in available else " False "

    # re.sub(pattern, swap, text) finds every match of the pattern (WRITING or
    # a course code) and replaces it with whatever swap() returns.
    text = re.sub(r"WRITING|\b[A-Z]{2,5}\s?\d{4}\b", swap, text)
    text = text.replace("&", " and ").replace("|", " or ")
    text = re.sub(r"\bAND\b", " and ", text)
    text = re.sub(r"\bOR\b", " or ", text)
    # SAFETY CHECK: eval() runs text as Python code, which can be dangerous.
    # fullmatch makes sure the text contains ONLY True, False, and, or,
    # parentheses and spaces. Anything else (like a typo in the catalog)
    # stops the program with a clear error instead of running it.
    if not re.fullmatch(r"(\s|True|False|and|or|\(|\))*", text):
        raise ValueError("Could not read requisite: " + expression)
    # eval() works out the True/False expression. {"__builtins__": {}} takes away
    # all of Python's built-in functions inside eval, as a second layer of safety.
    # bool() makes sure the answer is exactly True or False.
    return bool(eval(text, {"__builtins__": {}}, {}))


# Answers "which required course does this course count for?"
#   requirement_for("MCEN 2023") -> "MCEN 2023"  (it IS a required course)
#   requirement_for("MATH 2400") -> "APPM 2350"  (it's an alternative)
#   requirement_for("ECON 2020") -> None         (doesn't count for anything)
# Used for courses already registered for, so the plan knows which
# section they belong to (for colors and per-semester limits).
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

# Asks the student 4 questions and returns the answers in one dictionary.
def get_student_inputs():
    # Lets the student type the year several ways ("sophomore", "2nd", "2")
    # and turns them all into a number 1-4.
    year_map = {
        "freshman": 1, "1st": 1, "first": 1, "1": 1,
        "sophomore": 2, "2nd": 2, "second": 2, "2": 2,
        "junior": 3, "3rd": 3, "third": 3, "3": 3,
        "senior": 4, "4th": 4, "fourth": 4, "4": 4,
    }
    # "while True" + "break" = keep asking until the answer is valid.
    # .strip() removes extra spaces; .lower() makes "Freshman" and "freshman" match.
    while True:
        year_text = input(
            "Current year (freshman/sophomore/junior/senior): "
        ).strip().lower()
        if year_text in year_map:
            break
        print("Please enter freshman, sophomore, junior, senior, or 1-4.")

    while True:
        semester_text = input(
            "Current semester (1/first/fall or 2/second/spring): "
        ).strip().lower()
        if semester_text in ("1", "first", "fall"):
            semester = 1
            break
        if semester_text in ("2", "second", "spring"):
            semester = 2
            break
        print("Please enter first/fall or second/spring (or 1/2).")

    # int() crashes with a ValueError if the student types something like "four".
    # try/except catches that crash, does nothing ("pass"), and the loop asks again.
    while True:
        try:
            years = int(input(
                "Total years in college before graduation (minimum 1): "
            ).strip())
            if years >= 1:
                break
        except ValueError:
            pass
        print("Please enter a whole number of at least 1.")

    # .strip('"') removes quote marks, because dragging a file into the Mac
    # terminal sometimes wraps its path in quotes.
    pdf_path = input("Path to degree-audit PDF (or type 'sample'): ").strip().strip('"')
    return {
        "current_year": year_map[year_text],
        "current_semester": semester,
        "years_wanted": years,
        "pdf_path": pdf_path,
    }


# How many semesters are left to plan (the current semester is not counted).
# Example: sophomore (2), first semester (1), wants 4 years total:
#   total_semesters     = 4 * 2            = 8
#   finished_or_current = (2 - 1) * 2 + 1  = 3
#   semesters left      = 8 - 3            = 5
# max(0, ...) stops it from ever going negative.
def semesters_remaining(year, semester, years):
    # Example: 2nd-year student in first semester, 4 years -> 8 - 3 = 5 left.
    total_semesters = years * 2
    finished_or_current = (year - 1) * 2 + semester
    return max(0, total_semesters - finished_or_current)


# %% PART 4 - Read the degree audit and identify unmet requirements

# PATTERNS FOR READING THE AUDIT.
#
# RECORD_PATTERN matches one course line, e.g.  "FA26 MATH2300 5.0 *** Calculus 2"
#   group 1  (FA|SP|SU)          season         -> FA
#   group 2  (\d{2})             2-digit year   -> 26
#   group 3  ([A-Z]{2,5})        department     -> MATH
#   group 4  (\d{4}[A-Z]{0,2})   number         -> 2300
#   group 5  (\d+\.\d+)          credits        -> 5.0
#   group 6  (\S+)               grade          -> ***  (*** = registered/in progress)
#   group 7  (.*)                course title   -> Calculus 2
# ^ means "start of the line" and $ means "end of the line".
RECORD_PATTERN = re.compile(
    r"^\s*(FA|SP|SU)(\d{2})\s+([A-Z]{2,5})\s?(\d{4}[A-Z]{0,2})\s+(\d+\.\d+)\s+(\S+)\s*(.*)$")
# MATCHED_PATTERN finds lines like ">>MATCHED AS: APPM1350", meaning the course
# on the line above counts as APPM 1350.
# NEEDS_PATTERN finds lines like "NEEDS: 6.0 HOURS" (credits still needed).
MATCHED_PATTERN = re.compile(r"MATCHED AS:\s*([A-Z]{2,5})\s?(\d{4})")
NEEDS_PATTERN = re.compile(r"NEEDS:\s*([\d.]+)\s*HOUR")
# Grades that do NOT give credit (F = fail, W = withdrew, I = incomplete,
# NR = not reported, NC = no credit, ...).
NOT_EARNED_GRADES = ["F", "W", "I", "NR", "NC", "IF", "IW", "WF", "E"]

# Lines that start a section of the audit (checked in this order).
# Text that starts each section of the audit, paired with our short key.
# ORDER MATTERS: "Mechanical Engineering Technical Electives" has to be
# checked BEFORE "Mechanical Engineering (", or the tech-electives section
# would be mistaken for the main ME section.
# "other" = a section we don't care about. It still matters, because it
# stops a NEEDS line from being credited to the wrong section.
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


# Pulls all the text out of the PDF.
# The import is INSIDE the function on purpose: the program can still run
# the sample test even if pypdf isn't installed. It only needs pypdf when
# it actually reads a real PDF.
# "\n".join(...) glues the pages together with a line break between them.
# "or ''" handles a page with no text, so it doesn't crash.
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


# Turns a term like "FA26" into something that sorts in time order.
# "SP27" -> (2027, 1)   "FA26" -> (2026, 3)
# Tuples sort by the first number, then the second, so FA26 comes before SP27.
def term_sort_key(term_code):
    """'FA26' -> (2026, 3) so terms sort in calendar order."""
    season_rank = {"SP": 1, "SU": 2, "FA": 3}
    return (2000 + int(term_code[2:]), season_rank[term_code[:2]])


# THE MAIN AUDIT READER. Goes through the audit text one line at a time and
# collects:
#   records         every course line (with term, credits and grade)
#   needs           credits still needed in each section
#   sections_found  which sections showed up at all
def parse_audit_text(pdf_text):
    records = []          # unique course records found anywhere in the audit
    seen = set()
    needs = {}            # section key -> credits the audit says are still needed
    sections_found = set()
    section = None
    last_record = None

    # .splitlines() breaks the text into a list of lines; we look at each one.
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
            # The same course shows up in several places in the audit (the overall list,
            # its section, the term history...). "seen" remembers (term, code, credits)
            # so each course is only counted ONCE.
            key = (term, code, credits)
            if key not in seen:
                seen.add(key)
                last_record = {"term": term, "code": code, "credits": credits,
                               "grade": grade, "title": rec.group(7).strip(),
                               "matched_as": None}
                records.append(last_record)
            else:
                last_record = None
            # "continue" jumps straight to the next line, because a course line can't
            # also be a MATCHED AS line.
            continue

        # 4) ">>MATCHED AS: APPM1350" means the course above counts as APPM 1350
        matched = MATCHED_PATTERN.search(line)
        if matched and last_record:
            last_record["matched_as"] = matched.group(1) + " " + matched.group(2)

    # Now sort every record:
    #   grade "***"            -> in progress, grouped by term
    #   any grade that earns   -> completed, and its credits are added up
    # .setdefault(term, []) makes an empty list for a term the first time we see it.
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

    # Example from our real audit: registered courses in FA26 and SP27.
    #   sorted -> ["FA26", "SP27"]
    #   FA26 = current semester (counts as done for planning)
    #   SP27 = already registered for next semester (kept in the plan as-is)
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

    # all_ip = every in-progress course in every term, in one list.
    all_ip = [r for t in term_list for r in in_progress_terms[t]]
    # Everything we learned from the audit, packed into one dictionary.
    # This becomes audit_results, which the later parts read from.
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


# Elective requirements have no specific course, so we make placeholder
# "slots" of 3 credits each.
# Example: needs 6 credits of upper-division H&SS
#   -> two slots, "UD H&SS #1" and "UD H&SS #2", 3 credits each.
# Each slot is added to course_catalog like a real course (with no
# prerequisites) so the scheduler can place it like any other course.
# The writing requirement is always called "WRITING", because some
# corequisite rules use that word.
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


# Builds the MASTER LIST: every course still needed, in the order the
# scheduler should try them. Returns three things:
#   master        list of course dictionaries still needed
#   satisfied     required courses already done or in progress
#   section_needs credits still needed in each of the 11 sections
def identify_remaining_requirements(results):
    """Build master_requirements: every course still needed, in scheduling order."""
    # "taken" = completed + in progress + everything that counts the same.
    # The | between two sets means "combine them" (union).
    taken = expand_equivalents(results["completed"] | results["in_progress"])
    remaining = []
    satisfied = {}
    section_needs = {}

    # Go through the 11 sections in order.
    for key in SECTION_ORDER:
        # ELECTIVE sections: use the audit's own NEEDS number to make placeholder slots.
        if key in ELECTIVE_REQUIREMENTS:
            full = ELECTIVE_REQUIREMENTS[key]["full"]
            if key in results["sections_found"]:
                need = results["needs"].get(key, 0)   # section shown with no NEEDS = done
            else:
                need = full                            # section missing from audit
            section_needs[key] = need
            remaining.extend(make_elective_slots(key, need))
            continue

        # SPECIFIC-COURSE sections: check each required course in this section.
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

    # Turn the list of codes into a list of full dictionaries (the master list).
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

# PART 5 helpers for naming semesters (the plan skips summer):
#   next_term("FA26") -> "SP27"      next_term("SP27") -> "FA27"
# f"{yy + 1:02d}" keeps 2 digits, so year 9 prints as "09".
def next_term(term_code):
    season, yy = term_code[:2], int(term_code[2:])
    if season == "FA":
        return f"SP{yy + 1:02d}"
    return f"FA{yy:02d}"     # after spring (or summer) comes fall


# "SP27" -> "Spring 2027".
# If the audit had no dates, generic codes like "T0|Spring (Year 1)|Spring"
# are used instead; .split("|")[1] pulls out the middle part.
def term_label(term_code):
    names = {"FA": "Fall", "SP": "Spring", "SU": "Summer"}
    if term_code.startswith("T"):          # generic label (no dates in audit)
        return term_code.split("|")[1]
    return f"{names[term_code[:2]]} 20{term_code[2:]}"


# Fall or Spring (used to check whether a course is offered that semester).
def term_season(term_code):
    if term_code.startswith("T"):
        return term_code.split("|")[2]
    return "Fall" if term_code.startswith("FA") else "Spring"


# Makes the list of semesters to plan.
# With audit dates: start at the current term and step forward,
#   e.g. FA26 with 7 semesters -> SP27, FA27, SP28, FA28, SP29, FA29, SP30
# Without dates: generic labels built from the student's answers.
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


# can_place() = "can this course go in this semester?"
# It runs through every rule; the first rule that fails returns False.
# If it gets past all of them, it returns True.
#   before    = courses finished BEFORE this semester (for prerequisites)
#   this_term = courses already in THIS semester (corequisites can be here)
#   counts    = how many courses from each section are already in this semester
#   limit     = the credit target for this semester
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
    # Every course is currently offered Fall and Spring (we had no real data),
    # so this check never fails, but it's ready if offering data gets added.
    if term["season"] not in course["offered"]:
        return False
    # Prerequisites must be done BEFORE this semester.
    # Corequisites can be done before OR in this same semester.
    if not requisite_met(course["prereqs"], before):
        return False
    if not requisite_met(course["coreqs"], expand_equivalents(before | this_term)):
        return False
    return True


# THE SCHEDULER. Goes through the semesters in order, filling each one
# with courses that pass can_place(), up to a credit target.
# extra_load = extra credits allowed above the even-split target
# (make_plan() tries 0 first, then 1, 2, ... if things don't fit).
# Returns the filled semesters and the list of courses that didn't fit.
def build_schedule(pending_codes, term_codes, base_available, extra_load):
    # Start with empty semesters.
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

    # pending = courses still to place.   done = courses finished so far.
    # set() makes copies, so changing them doesn't change the originals.
    pending = list(pending_codes)
    done = set(base_available)
    n = len(terms)

    # enumerate gives both the position (i = 0, 1, 2...) and the semester itself.
    for i, term in enumerate(terms):
        # Example: 80 credits left over 6 semesters -> 80 / 6 = 13.3 -> ceil -> 14.
        # max(12, ...) keeps it at least full-time; min(..., 19) keeps it under the max.
        # Aim for an even load: credits left / terms left (at least 12, at most 19)
        load_left = sum(course_catalog[c]["credits"] for c in pending)
        load_left += sum(t["credits"] for t in terms[i:])
        target = max(MIN_CREDITS_PER_TERM, math.ceil(load_left / (n - i))) + extra_load
        limit = min(target, MAX_CREDITS_PER_TERM)

        before = expand_equivalents(done)
        this_term = set(c["code"] for c in term["courses"])
        # Count courses already sitting in this semester (the registered ones), so the
        # one-math-per-semester style limits include them.
        counts = {}
        for item in term["courses"]:
            req = item.get("counts_as")
            if req:
                sec = course_catalog[req]["section"]
                counts[sec] = counts.get(sec, 0) + 1

        # Keep going through the pending list until a full pass adds nothing.
        # It needs more than one pass because of corequisites: course B might only
        # fit after course A was added earlier in the same pass.
        # list(pending) makes a copy, because we remove items while looping.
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
        # Everything placed this semester counts as done for the next semester.
        # |= means "add these to the set".
        done |= this_term

    return terms, pending


# Two fix-ups after scheduling:
#   1) any semester under 12 credits gets "EXTRA ELECTIVE" slots until it's 12+
#   2) if the whole plan is under 128 credits, add 3-credit electives to the
#      lightest semester that still has room, until it reaches 128
def add_filler_electives(terms, start_total):
    """Keep every term at 12+ credits and the degree at 128+ credits."""
    filler_number = 1
    for term in terms:
        while term["credits"] < MIN_CREDITS_PER_TERM:
            credits = min(3, MAX_CREDITS_PER_TERM - term["credits"])
            term["courses"].append({"code": f"EXTRA ELECTIVE #{filler_number}",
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
        lightest["courses"].append({"code": f"EXTRA ELECTIVE #{filler_number}",
                                    "credits": 3, "registered": False,
                                    "title": "Any course (reaches 128 credits)",
                                    "counts_as": None})
        lightest["credits"] += 3
        total += 3
        filler_number += 1


# Tries the scheduler with the most even load first (extra = 0).
# If some courses don't fit, it allows 1 more credit per semester and tries
# again, and so on. It stops at the first try where everything fits.
# "best" remembers the try that left out the fewest courses, just in case.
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


# Only used when the plan doesn't fit. Tries again with 1, 2, ... up to 6
# more semesters and returns the first number that fits everything.
def semesters_needed(pending_codes, n_terms, base_available, start_semester, start_year):
    """If the plan does not fit, find how many extra semesters would make it fit."""
    for added in range(1, 7):
        _, left = make_plan(pending_codes, n_terms + added, base_available,
                            start_semester, start_year)
        if not left:
            return added
    return None


# %% PART 6 - Validation and display (colored terminal view + swap menu)

# PART 6: validate_plan() re-checks the finished plan, separately from the
# scheduler, and makes a list of plain-English warnings.
# IMPORTANT: it also works out each semester's running total (term["running_total"])
# and the final credit total, which is why this function can't be deleted
# even though the validation box is no longer printed.
def validate_plan(terms, base_available, start_total):
    warnings = []
    done = set(base_available)
    placed = set()
    running = start_total
    for term in terms:
        before = expand_equivalents(done)
        # Courses in this semester. A bundle "A + B" is split so both count, and a
        # swapped-in alternative also counts as the course it replaced.
        this_term = set()
        for item in term["courses"]:
            for part in item["code"].split("+"):      # "A + B" bundles count as A and B
                this_term.add(part.strip())
            if item.get("replaces"):                  # a swapped-in alternative counts
                this_term.add(item["replaces"])       # as the course it replaced
        with_this = expand_equivalents(before | this_term)
        # Check each course placed by the scheduler. Registered and swapped-in
        # courses are skipped, since we can't check those against our catalog.
        for item in term["courses"]:
            code = item["code"]
            placed.add(item.get("replaces") or code)
            if item["registered"] or item.get("replaces") or code not in course_catalog:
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
        # Check the 12-19 credit range.
        if not MIN_CREDITS_PER_TERM <= term["credits"] <= MAX_CREDITS_PER_TERM:
            warnings.append(f"{term['label']} has {term['credits']:g} credits; it should be "
                            f"between {MIN_CREDITS_PER_TERM} and {MAX_CREDITS_PER_TERM}.")
        # Add this semester to the running total and save it on the semester.
        running += term["credits"]
        term["running_total"] = running
        done |= this_term

    # Check the capstones are in the right spots: terms[-2] = second-to-last
    # semester, terms[-1] = last semester.
    if len(terms) >= 2:
        last_two = [[it["code"] for it in terms[-2]["courses"]],
                    [it["code"] for it in terms[-1]["courses"]]]
        if "MCEN 4045" in placed and "MCEN 4045" not in last_two[0]:
            warnings.append("MCEN 4045 is not in the second-to-last semester.")
        if "MCEN 4085" in placed and "MCEN 4085" not in last_two[1]:
            warnings.append("MCEN 4085 is not in the last semester.")

    # Anything on the master list that never got placed.
    missing = [r["code"] for r in master_requirements if r["code"] not in placed]
    if missing:
        warnings.append("These requirements are not in the plan yet: " + ", ".join(missing) + ".")
    if running < CREDITS_TO_GRADUATE:
        warnings.append(f"The plan reaches {running:g} credits, which is "
                        f"{CREDITS_TO_GRADUATE - running:g} short of {CREDITS_TO_GRADUATE}.")
    return warnings, running


# ---------- Terminal display (works in the VS Code terminal) ----------
# TERMINAL DISPLAY.
# ANSI codes are special characters (starting with \033[ ) that the terminal
# reads as "switch color". RESET switches back to normal.
# TERMINAL_COLORS gives each section its own color for the bar next to a course.
# These are ANSI color codes: special text the terminal turns into colors.
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
BLUE_BG = "\033[44m\033[97m"
TERMINAL_COLORS = {
    "gen_eng": "\033[90m", "chem": "\033[33m", "math": "\033[35m", "physics": "\033[36m",
    "mech": "\033[34m", "writing": "\033[95m", "hss_upper": "\033[91m",
    "hss_remaining": "\033[31m", "gen_tech": "\033[32m", "free": "\033[92m",
    "me_tech": "\033[96m", None: "\033[37m",
}
BOX_WIDTH = 78          # width of every box, in characters


# paint("hello", GREEN) -> the word hello in green, then back to normal.
def paint(text, color):
    return color + text + RESET


# Makes text exactly "width" characters long, so the box borders line up:
# too long -> cut it and add "...";  too short -> add spaces.
def fit(text, width):
    """Cut text to width (adding ...) or pad it with spaces to exactly width."""
    if len(text) > width:
        return text[:width - 3] + "..."
    return text + " " * (width - len(text))


# The top of a box: a line of ─ with rounded corners, then a blue title bar.
# The right_text (like "15 credits") is pushed to the right side.
def box_top(title, right_text=""):
    inner = BOX_WIDTH - 2
    middle = f" {title} " + " " * (inner - len(title) - len(right_text) - 4) + f" {right_text} "
    return "╭" + "─" * inner + "╮\n│" + paint(BOLD + middle, BLUE_BG) + "│"


# One line inside a box. The color is added AFTER padding, because color
# codes are invisible but would still count toward the length.
def box_line(plain_text, color=""):
    """One line inside a box. Color is applied after padding so borders line up."""
    text = fit(plain_text, BOX_WIDTH - 4)
    if color:
        text = paint(text, color)
    return "│ " + text + " │"


def box_bottom():
    return "╰" + "─" * (BOX_WIDTH - 2) + "╯"


# Which section a planned course belongs to, used to pick its color.
# Swapped and registered courses use the section of the course they count for.
def item_section(item):
    if item.get("replaces"):
        return course_catalog[item["replaces"]]["section"]
    if item["counts_as"] and item["counts_as"] in course_catalog:
        return course_catalog[item["counts_as"]]["section"]
    if item["code"] in course_catalog:
        return course_catalog[item["code"]]["section"]
    return None


# Builds the printed line(s) for one course:
#   line 1:  colored bar, code, title, credits
#   line 2+: its alternatives (wrapped onto more lines if long), or for a
#            registered course, which requirement it counts as
def course_lines(item):
    """The line(s) for one course: colored bar, code, title, credits, alternatives."""
    color = TERMINAL_COLORS.get(item_section(item), TERMINAL_COLORS[None])
    title = item["title"]
    if item["registered"]:
        title += "  [registered]"
    if item.get("replaces"):
        title = f"(swapped in for {item['replaces']})"
    code_text = fit(item["code"], 20) + " "
    title_text = fit(title, BOX_WIDTH - 4 - 2 - 21 - 8)
    credit_text = f"{item['credits']:>4g} cr"
    bar = paint("█", color)
    lines = ["│ " + bar + " " + paint(BOLD + code_text, "") + title_text + " " + credit_text + " │"]

    course = course_catalog.get(item.get("replaces") or item["code"])
    if course and course["alternatives"] and not item["registered"]:
        options = [course["code"]] + [a["code"] for a in course["alternatives"]]
        options = [o for o in options if o != item["code"]]
        text = "↳ alternatives: " + " / ".join(options)
        for piece in textwrap.wrap(text, BOX_WIDTH - 8, subsequent_indent="  "):
            lines.append(box_line("    " + piece, DIM))
    elif item["registered"] and item["counts_as"] and item["counts_as"] != item["code"]:
        lines.append(box_line(f"    ↳ counts as {item['counts_as']}", DIM))
    return lines


# Prints the whole plan, in this order:
#   1) summary box (credits left, earned, in progress, projected total)
#   2) requirements checklist (11 sections, done or credits left)
#   3) one box per semester
#   4) any advice (e.g. "doesn't fit in 3 years, add 1 semester")
# "warnings" is passed in but not printed anymore (the validation box was removed).
def print_plan(terms, warnings, final_total, advice):
    planned = sum(t["credits"] for t in terms)
    print()
    print(box_top("BS MECHANICAL ENGINEERING - DEGREE COMPLETION PLAN"))
    print(box_line(""))
    print(box_line(f"CREDITS LEFT TO TAKE:  {planned:g}", BOLD + YELLOW))
    print(box_line(f"Credits earned so far:          {audit_results['credits_earned']:g}"))
    print(box_line(f"In progress this term:          {audit_results['credits_current_ip']:g}"))
    print(box_line(f"Already registered (future):    {audit_results['credits_future_registered']:g}"))
    print(box_line(f"Projected total at graduation: {final_total:g} / {CREDITS_TO_GRADUATE}",
                   GREEN if final_total >= CREDITS_TO_GRADUATE else RED))
    print(box_bottom())

    # Requirements checklist
    print()
    print(box_top("REQUIREMENTS"))
    for key in SECTION_ORDER:
        need = degree_audit.get(SECTION_NAMES[key], 0)
        dot = paint("●", TERMINAL_COLORS[key])
        name = fit(SECTION_NAMES[key], 52)
        if need == 0:
            status = paint(fit("✓ done/in progress", 19), GREEN)
        else:
            status = paint(fit(f"{need:g} credit{'' if need == 1 else 's'} left", 19), YELLOW)
        print("│ " + dot + " " + name + " " + status + " │")
    print(box_bottom())

    # One box per semester
    for term in terms:
        print()
        print(box_top(term["label"].upper(), f"{term['credits']:g} credits"))
        for item in term["courses"]:
            for line in course_lines(item):
                print(line)
        print(box_line(f"Running total: {term['running_total']:g} / {CREDITS_TO_GRADUATE}", DIM))
        print(box_bottom())

    
    # Advice messages are only made when the plan doesn't fit.
    for a in advice:
        print(a)


# Finds a course in the plan from what the student typed.
# Spaces are removed and letters made uppercase, so "mcen2023",
# "MCEN 2023" and "mcen 2023" all match.
def find_item(code_text):
    """Find a planned course by the code the student typed (e.g. 'mcen2023')."""
    wanted = code_text.strip().upper().replace(" ", "")
    for term in semester_schedule:
        for item in term["courses"]:
            for name in (item["code"], item.get("replaces") or ""):
                if name and name.upper().replace(" ", "") == wanted:
                    return item
    return None


# SWAP MENU (the terminal version of a drop-down):
#   1) ask for a course code (Enter with nothing typed = quit)
#   2) find it in the plan
#   3) list the original course plus every alternative, numbered from 0
#   4) the student picks a number; that course replaces it
#   5) recompute credits, re-check the plan, and print it again
def swap_menu(base_available, start_total, advice):
    """The terminal version of a drop-down: pick an alternative, plan updates."""
    while True:
        answer = input("\nType a course code to swap it for an alternative "
                       "(or press Enter to finish): ").strip()
        if not answer:
            break
        item = find_item(answer)
        if item is None:
            print(paint("That course is not in your plan.", RED))
            continue
        # If this course was already swapped, "replaces" remembers the original,
        # so the menu always shows the same list of options.
        original = item.get("replaces") or item["code"]
        course = course_catalog.get(original)
        if item["registered"] or not course or not course["alternatives"]:
            print(paint(f"{item['code']} has no alternatives to choose from.", YELLOW))
            continue

        # Option 0 is always the original course, so the student can undo a swap.
        options = [{"code": original, "credits": course["credits"], "note": "original"}]
        options += course["alternatives"]
        print(f"\nOptions for {original}:")
        for number, option in enumerate(options):
            credits = "credits ?" if option["credits"] is None else f"{option['credits']:g} cr"
            note = f"  - {option['note']}" if option["note"] else ""
            marker = "  ← current" if option["code"] == item["code"] else ""
            print(f"  {number}) {option['code']:<36} {credits}{note}{marker}")
        choice = input("Pick a number: ").strip()
        # .isdigit() checks it's a number; the second check makes sure it's in range.
        if not choice.isdigit() or int(choice) >= len(options):
            print(paint("Not a valid number, nothing changed.", RED))
            continue

        # Put the chosen course into the plan. If it has no credit value
        # (like CHEM 1400), keep the original course's credits.
        option = options[int(choice)]
        item["code"] = option["code"]
        if option["credits"] is not None:
            item["credits"] = option["credits"]
        else:
            item["credits"] = course["credits"]
        if option["code"] == original:
            item["title"] = course["title"]
            item.pop("replaces", None)
        else:
            item["replaces"] = original

        # Re-add each semester's credits, re-check, and print the updated plan.
        for term in semester_schedule:      # update term credit totals
            term["credits"] = sum(i["credits"] for i in term["courses"])
        warnings, final_total = validate_plan(semester_schedule, base_available, start_total)
        print_plan(semester_schedule, warnings, final_total, advice)



# %% RUN - puts all the parts together

# RUN SECTION.
# SAMPLE_AUDIT_TEXT is a small fake audit written in the same format as a
# real one. The self-test uses it, and typing "sample" for the PDF path
# uses it too. Triple quotes let a string go over many lines.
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


# run_planner() runs Parts 3-6 in order and returns:
#   warnings, final credit total, courses that didn't fit
# open_browser and html_path are leftovers from the web page; nothing uses them.
# quiet=True       -> don't print anything (used by the self-test)
# interactive=False -> skip the swap menu (also used by the self-test)
def run_planner(info, audit_text=None, open_browser=True, html_path="degree_plan.html",
                quiet=False, interactive=True):
    # "global" lets this function change the shared Part 1 variables instead of
    # making new local copies that disappear when the function ends.
    global audit_results, master_requirements, semester_schedule, degree_audit
    global completed_classes, completed_extra_credits, summer_courses, choice_groups
    global student_info, current_year, current_semester, years_wanted

    # Fresh catalog every run (removes leftover elective placeholders).
    build_catalog()
    student_info = dict(info)
    current_year = info["current_year"]
    current_semester = info["current_semester"]
    years_wanted = info["years_wanted"]
    student_info["semesters_left"] = semesters_remaining(current_year, current_semester,
                                                         years_wanted)

    # PART 4: get the audit text (sample or real PDF), then read it.
    # Part 4: read the audit
    if audit_text is None:
        if info["pdf_path"].lower() == "sample":
            audit_text = SAMPLE_AUDIT_TEXT
        else:
            audit_text = extract_pdf_text(info["pdf_path"])
    audit_results = parse_audit_text(audit_text)
    completed_classes = sorted(audit_results["completed"] | audit_results["current_ip"])

    # Build the master list of what's still needed.
    master_requirements, satisfied, section_needs = identify_remaining_requirements(audit_results)
    # degree_audit: full section name -> credits still needed (used by the checklist).
    # choice_groups: for each remaining course with alternatives, the options to pick from.
    # This is a "list comprehension": a one-line for-loop that builds a list.
    degree_audit = {SECTION_NAMES[k]: v for k, v in section_needs.items()}
    choice_groups = [{"group": r["code"], "pick": 1,
                      "options": [r["code"]] + [a["code"] for a in r["alternatives"]]}
                     for r in master_requirements if r["alternatives"]]
    # Credits earned that didn't go toward a required course (not printed anywhere).
    used = sum(course_catalog[c]["credits"] for c in satisfied)
    completed_extra_credits = max(0, audit_results["credits_earned"] - used)

    # PART 5: set up and build the schedule.
    # base_available = what's done (or in progress) before the plan starts.
    # Part 5: schedule
    n_terms = student_info["semesters_left"]
    base_available = audit_results["completed"] | audit_results["current_ip"]
    # If the audit says the writing requirement is already done, count "WRITING"
    # as done, so rules that need WRITING are met.
    if not audit_results["needs"].get("writing") and "writing" in audit_results["sections_found"]:
        base_available = base_available | {"WRITING"}
    pending = [r["code"] for r in master_requirements]
    # Credits before the first planned semester: earned + in progress now.
    start_total = audit_results["credits_earned"] + audit_results["credits_current_ip"]

    # 0 semesters left = nothing to plan, so every course is "unscheduled".
    advice = []
    if n_terms == 0:
        semester_schedule, unscheduled = [], pending
        advice.append("There are no semesters left to plan with the years you entered.")
    else:
        semester_schedule, unscheduled = make_plan(pending, n_terms, base_available,
                                                   current_semester, current_year)
        add_filler_electives(semester_schedule, start_total)

    # If anything didn't fit, build a plain-English message saying what's missing
    # and how many more semesters would fix it.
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

    # PART 6: check the plan (also calculates the totals), then print it.
    # Part 6: validate and display
    warnings, final_total = validate_plan(semester_schedule, base_available, start_total)
    if not quiet:
        print("\nSemesters available for planning:", n_terms)
        print_plan(semester_schedule, warnings, final_total, advice)

    
    # Only open the swap menu for a real run, not the self-test.
    if interactive and semester_schedule:
        swap_menu(base_available, start_total, advice)
    return warnings, final_total, unscheduled


# SELF-TEST: runs the planner on the sample audit, quietly.
# "assert" stops the program with an error if its condition is False.
# These three asserts are our definition of success:
#   every course placed, no rule broken, at least 128 credits.
def run_sample_test():
    """The sample audit must give: every course placed, no violations, 128+ credits."""
    info = {"current_year": 1, "current_semester": 1, "years_wanted": 4, "pdf_path": "sample"}
    warnings, total, unscheduled = run_planner(info, open_browser=False, quiet=True,
                                               interactive=False)
    assert not unscheduled, f"Unscheduled: {unscheduled}"
    assert not warnings, f"Warnings: {warnings}"
    assert total >= CREDITS_TO_GRADUATE, f"Only {total} credits"
    print(f"Sample test passed: all courses placed, no warnings, {total:g} credits.")


# This is what actually starts the program.
# __name__ == "__main__" is only True when you run THIS file directly
# (not when another file imports it).
# Order: run the self-test first, then ask the student's questions and plan.
if __name__ == "__main__":
    run_sample_test()
    run_planner(get_student_inputs())