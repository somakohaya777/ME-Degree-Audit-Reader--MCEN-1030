# Mcen-1030-final-project
degree audit reader
ME Degree Audit Planner:
Reads a CU Boulder degree audit (PDF) for the BS in Mechanical Engineering and builds a
semester-by-semester plan for the rest of the degree. The plan respects prerequisites and
corequisites, keeps every semester between 12 and 19 credits, and reaches at least 128 credits.
It prints in the terminal, and you can swap any course for an approved alternative.
Quick start

Install Python 3. Tested with Python 3.13 and 3.15.
Install the one package it needs (it pulls text out of the PDF):
Python3, m pip install pypdf
On Windows use `python` instead of `python3`.
Run the program from this folder:
cd path/to/this/repo
python3 degree_audit_planner.py
Answer the four questions:**
   - Current year: freshman, sophomore, junior or senior
   - Current semester: fall or spring
   - Total years in college: a whole number, at least 1 (for example 4)
   - Path to the degree-audit PDF: drag the PDF file into the terminal window to paste its path,
     or type sample to use the built-in sample audit (no PDF or pypdf needed)
Read the plan, then swap courses if you like. Type a course code such as mcen 3017
   to pick an alternative. The plan reprints with the new credits. Press Enter to finish.
Start with degree_audit_planner.py. It is the only code file.
Where the data goes
 data where it comes from where it goes
Degree audit You download it from CU Boulder's degree-audit page (Audit Results tab, print to PDF). Keep it anywhere on your computer. Read only. The program never changes or copies it.
Degree rules (courses, prerequisites, alternatives) Typed by hand from the CU Boulder 2026–27 catalog into Part 2 of the code Stay inside the code
Sample audit SAMPLE_AUDIT_TEXT near the bottom of the code Used for the automatic test 
The plan Built by the program Printed in the terminal only. No files are written. 
How to check it works
Every time the program runs, it first tests the built-in sample degree audit.
If everything is working correctly, the program should display:
Sample test passed: all courses placed, no warnings, 133 credits.
If an AssertionError appears instead, then something in the code is not working correctly and needs to be fixed.
What Is in the Code
The main file is called degree_audit_planner.py.
The file is divided into sections that run in order. In VS Code, the entire program can be run at once using Run Python File, or individual sections can be run separately.
Part 1 - Setup
This section contains the main constants and shared variables used throughout the program.
The program assumes that the mechanical engineering degree requires at least 128 credits.
It also assumes that a normal semester should contain between 12 and 19 credits.
Part 2 - Course Catalog
This section stores information about the courses required for the mechanical engineering degree.
For each course, the program can store information such as:
Course credits
Prerequisites
Corequisites
Alternative courses
Courses that cannot both count toward the degree
Part 3 - Student Input
This section asks the student for information needed to create the plan.
The program asks questions about the student's degree progress and determines how many semesters the student has remaining.
Part 4 - Degree Audit
This section reads the student's degree audit PDF.
It identifies:
Courses that have already been completed
Courses currently in progress
Courses already registered for future semesters
Requirements that have not yet been completed
The program then determines which courses and credits the student still needs.
Part 5 - Schedule
This section creates the recommended semester by semester course plan.
The program attempts to place all remaining courses into the student's available semesters while following prerequisites and other scheduling rules.
Part 6 - Display
This section displays the finished plan in the VS Code terminal.
The program shows the student's semester schedules, credit totals, degree requirements, and course alternatives.
The student can also use the swap menu to replace certain courses with approved alternatives.
Run Section
When the program is run, it first performs the sample test.
If the sample test passes, the actual degree planner begins.
Common Problems
Problem: pypdf is not installed or Import pypdf could not be resolved
Solution:
Install pypdf into the same Python environment being used to run the program.
Use:
python3 -m pip install pypdf
In VS Code, the Python environment can also be checked using Python: Select Interpreter.
Problem: No such file or directory for the PDF
Solution:
Instead of typing the PDF file path manually, drag the PDF file into the terminal so the correct path is entered automatically.
Problem: No readable text found in the PDF
Solution:
The degree audit may have been saved as an image or scan instead of a readable PDF.
Print or download the degree audit as a PDF directly from the website instead of scanning it.
Problem: The boxes in the terminal do not display correctly
Solution:
Make the terminal window wider. A width of around 78 characters or more usually displays the plan correctly.
Spec History
The spec_history folder contains the different versions of our project specifications and prompts as the project changed.
Each version includes:
The date
The prompt or specification used at that time
What changed
Why the change was made
Older versions are kept instead of being edited so that the development of the project can be followed over time.
The final specification is included in the Specify section of the final project report.
Project Limitations
This program is meant to be a planning tool and should not replace official academic advising.
The current version assumes that required courses are offered every fall and spring.
The program does not currently check minimum grade requirements for prerequisites.
It does not check every possible major restriction.
It also does not automatically schedule summer courses.
Students should confirm their final course plan with a CU Boulder academic advisor.
