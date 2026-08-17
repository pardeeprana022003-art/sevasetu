import sqlite3
import json

DB_NAME = "database.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Users table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    ''')
    
    # Profiles table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL,
        age INTEGER,
        education TEXT,
        degree TEXT,
        service_exp TEXT,
        tech_skills TEXT,
        other_skills TEXT,
        interests TEXT,
        preferred_career TEXT,
        location TEXT,
        employment_status TEXT,
        target_career TEXT,
        target_date TEXT,
        financial_goal REAL DEFAULT 0.0,
        higher_study TEXT DEFAULT 'No',
        abroad_interest TEXT DEFAULT 'No',
        business_interest TEXT DEFAULT 'No',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
    # Opportunities table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        subcategory TEXT,
        description TEXT NOT NULL,
        eligibility TEXT,
        required_education TEXT,
        required_skills TEXT,
        experience_req TEXT,
        exams TEXT,
        courses TEXT,
        roadmap_json TEXT,
        documents_req TEXT,
        application_process TEXT,
        application_url TEXT,
        prep_time TEXT,
        difficulty TEXT,
        career_progression TEXT,
        expected_salary TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    ''')
    
    # Goals (Missions) table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        opportunity_id INTEGER,
        title TEXT NOT NULL,
        description TEXT,
        category TEXT DEFAULT 'Career',
        deadline TEXT,
        status TEXT DEFAULT 'In Progress',
        progress INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
    # Tasks table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        category TEXT DEFAULT 'General',
        description TEXT,
        deadline TEXT,
        completed INTEGER DEFAULT 0,
        completed_at TIMESTAMP,
        FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
    # Applications table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        organization TEXT NOT NULL,
        job_title TEXT NOT NULL,
        application_date TEXT,
        deadline TEXT,
        status TEXT DEFAULT 'Interested',
        interview_date TEXT,
        result TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
    # Skills table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        skill_name TEXT NOT NULL,
        current_level TEXT DEFAULT 'Beginner',
        target_level TEXT DEFAULT 'Job Ready',
        progress INTEGER DEFAULT 0,
        start_date TEXT,
        target_date TEXT,
        resources TEXT,
        projects TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
    # Financials table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS financials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL,
        monthly_income REAL DEFAULT 0.0,
        monthly_expenses REAL DEFAULT 0.0,
        current_savings REAL DEFAULT 0.0,
        target_savings REAL DEFAULT 0.0,
        target_date TEXT,
        monthly_target REAL DEFAULT 0.0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
    # Ensure database tables exist
    # (Demo accounts removed as per user requirements)

    # Insert sample seed opportunities if none exist
    cursor.execute("SELECT COUNT(*) FROM opportunities")
    if cursor.fetchone()[0] == 0:
        seed_opportunities = [
            {
                "title": "Data Analyst Pathway",
                "category": "Technology",
                "subcategory": "Data Analytics",
                "description": "Transform raw business data into actionable strategic insights. Highly sought-after role across corporate, logistics, and government organizations with rapid career growth.",
                "eligibility": "Open to all graduates or Agniveers with basic analytical aptitude and computer fundamentals.",
                "required_education": "Bachelor's Degree or equivalent certification",
                "required_skills": "Microsoft Excel, SQL, Python, Pandas, Power BI / Tableau",
                "experience_req": "0-2 years (Military discipline & data logging count as valuable experience)",
                "exams": "Google Data Analytics Certification, Microsoft Certified: Power BI Data Analyst",
                "courses": "Advanced Excel Mastery, SQL for Beginners to Pro, Python Data Science Basics",
                "roadmap": [
                    "Master Advanced Excel (Pivot tables, VLOOKUP/XLOOKUP, formulas)",
                    "Learn SQL Database Querying (SELECT, JOINs, Group By, Subqueries)",
                    "Learn Python Basics & Data Wrangling (Pandas, NumPy)",
                    "Master Power BI / Tableau Dashboard Creation",
                    "Build 3 Hands-on Data Portfolio Projects on GitHub",
                    "Craft Data-Focused Resume highlighting military logistics/analytics",
                    "Optimize LinkedIn Profile & Network with Recruiters",
                    "Apply for Junior Data Analyst Jobs & Prepare for Technical Interviews"
                ],
                "documents_req": "10th/12th Marksheet, Graduation Degree/Provisional, Service Certificate, Skill Badges",
                "application_process": "Build portfolio -> Apply via LinkedIn / Naukri / Corporate Job Portals -> Clearing Technical & HR Interview",
                "application_url": "https://www.naukri.com/data-analyst-jobs",
                "prep_time": "4 - 6 Months",
                "difficulty": "Intermediate",
                "career_progression": "Junior Data Analyst -> Senior Analyst -> Data Engineer / BI Lead -> Analytics Director",
                "expected_salary": "₹4.5 LPA - ₹9.0 LPA"
            },
            {
                "title": "Software Developer (Full Stack Python / Flask)",
                "category": "Technology",
                "subcategory": "Software Development",
                "description": "Build modern web applications, digital platforms, and software tools using Python, HTML5, CSS3, JavaScript, and Flask web frameworks.",
                "eligibility": "12th Pass or Any Graduate with strong logical thinking and problem-solving drive.",
                "required_education": "Diploma or Graduation in any field (CS/IT is a bonus)",
                "required_skills": "HTML5, CSS3, JavaScript, Python, Flask, SQLite/SQL, Git & GitHub",
                "experience_req": "0-1 year or project portfolio",
                "exams": "Python Institute PCEP/PCPP, AWS Certified Cloud Practitioner",
                "courses": "Web Development Fundamentals, Python for Beginners, Building Web Apps with Flask",
                "roadmap": [
                    "Learn HTML5 & CSS3 layout design and responsive styling",
                    "Master JavaScript basics and DOM manipulation",
                    "Learn Python programming & object-oriented concepts",
                    "Build backend servers with Flask & SQLite databases",
                    "Learn Version Control with Git & host projects on GitHub",
                    "Build 2 Full-Stack Web Projects (e.g. Portal, Task Manager)",
                    "Prepare Technical Resume & Portfolio Site",
                    "Start applying to IT startups and software agencies"
                ],
                "documents_req": "Educational Certificates, Portfolio Links, GitHub Profile, Service Discharge Certificate",
                "application_process": "Online Application -> Coding Assessment -> Technical Interview -> HR Round",
                "application_url": "https://github.com/",
                "prep_time": "6 - 8 Months",
                "difficulty": "Intermediate",
                "career_progression": "Junior Web Developer -> Full Stack Engineer -> Lead Developer -> Tech Lead",
                "expected_salary": "₹5.0 LPA - ₹10.0 LPA"
            },
            {
                "title": "SSC CGL & CHSL Government Service Pathway",
                "category": "Government",
                "subcategory": "SSC",
                "description": "Staff Selection Commission exams offer lucrative Officer and Inspector roles in Central Ministries, Customs, Income Tax, and Audit departments with Agniveer reservation/age relaxation benefits.",
                "eligibility": "Graduate for CGL / 12th Pass for CHSL. Ex-servicemen / Agniveer age relaxation applies as per government norms.",
                "required_education": "12th Pass (CHSL) / Graduation (CGL)",
                "required_skills": "Quantitative Aptitude, Reasoning Ability, English Comprehension, General Knowledge",
                "experience_req": "No prior civil experience required",
                "exams": "SSC CGL Tier-1 & Tier-2, SSC CHSL Tier-1",
                "courses": "SSC Math Special, English Grammar Mastery, Daily Current Affairs, GS Booster",
                "roadmap": [
                    "Understand Syllabus & Tier-1 / Tier-2 Exam Pattern",
                    "Prepare Core Mathematics (Arithmetic & Advanced Math)",
                    "Master English Grammar, Vocabulary & Comprehension",
                    "Study General Studies (History, Polity, Geography, Science, Current Affairs)",
                    "Practice Daily Reasoning Questions",
                    "Attempt 50+ Full-Length Mock Tests with Performance Analysis",
                    "Fill SSC Application Form & Submit Ex-Serviceman/Agniveer details",
                    "Appear for Tier-1 Exam & clear Tier-2 cutoff"
                ],
                "documents_req": "10th/12th/Degree Certificates, Agnipath Service Certificate, Caste/Category Certificate (if applicable), ID Proof",
                "application_process": "Register on ssc.gov.in -> Submit Application -> Tier-1 Exam -> Tier-2 Exam -> Document Verification",
                "application_url": "https://ssc.gov.in/",
                "prep_time": "6 - 12 Months",
                "difficulty": "Hard",
                "career_progression": "Tax Assistant / Auditor -> Inspector -> Assistant Section Officer -> Under Secretary",
                "expected_salary": "₹3.5 LPA - ₹8.5 LPA plus Central Govt Perks"
            },
            {
                "title": "Banking & Insurance Officer (IBPS / SBI / RRB)",
                "category": "Government",
                "subcategory": "Banking",
                "description": "Join Public Sector Banks (SBI, PNB, Bank of Baroda) as Probationary Officers or Clerks. Fast-track promotion policy and security.",
                "eligibility": "Graduation in any discipline from a recognized University.",
                "required_education": "Graduate",
                "required_skills": "Data Interpretation, Reasoning Puzzles, Speed Math, Banking Awareness, Computer Literacy",
                "experience_req": "None",
                "exams": "IBPS PO / Clerk, SBI PO / Clerk, IBPS RRB",
                "courses": "Speed Math & Vedic Math, Banking Awareness, Puzzle Mastery",
                "roadmap": [
                    "Check Eligibility Criteria & Annual IBPS Calendar",
                    "Master Speed Calculations & Simplification Techniques",
                    "Solve Complex Reasoning Puzzles & Seating Arrangements",
                    "Study Banking Terms, Monetary Policies & Financial Awareness",
                    "Take Daily Speed Tests (Prelims 60 min timed mocks)",
                    "Prepare for Mains Exam (Descriptive English & Advanced DI)",
                    "Prepare for Personal Interview & Group Discussion",
                    "Clear Document Verification and join as Bank Officer"
                ],
                "documents_req": "Graduation Degree, Category Certificate, ID Proof, Discharge Book / Service Proof",
                "application_process": "Online Application on ibps.in -> Prelims Exam -> Mains Exam -> Interview (for PO) -> Allotment",
                "application_url": "https://www.ibps.in/",
                "prep_time": "5 - 9 Months",
                "difficulty": "Hard",
                "career_progression": "Clerk / PO -> Assistant Manager -> Branch Manager -> Chief Manager -> AGM",
                "expected_salary": "₹4.0 LPA - ₹9.5 LPA"
            },
            {
                "title": "CAPF Assistant Commandant & Police Sub-Inspector",
                "category": "Defence & Security",
                "subcategory": "Police & CAPF",
                "description": "Utilize military leadership and tactical discipline to excel as Sub-Inspector in State Police / Delhi Police or Assistant Commandant in BSF, CRPF, CISF, ITBP, SSB.",
                "eligibility": "Graduation for CAPF AC & Police SI. Physical fitness standards directly aligned with military training.",
                "required_education": "Bachelor's Degree in any discipline",
                "required_skills": "Physical Fitness, Drill Discipline, Leadership, Essay Writing, General Studies",
                "experience_req": "Agniveer military service provides tremendous competitive advantage in PST/PET & Interview",
                "exams": "UPSC CAPF (AC) Exam, SSC CPO (Delhi Police & CAPF SI)",
                "courses": "CAPF Paper-2 Essay & Precis Writing, General Studies for Defence Exams, Physical Endurance Prep",
                "roadmap": [
                    "Review Physical Standard Test (PST) & Physical Efficiency Test (PET) requirements",
                    "Prepare General Studies & Science (Paper-1)",
                    "Practice English Essay, Report Writing & Comprehension (Paper-2)",
                    "Maintain Peak Physical Fitness (Running, Long Jump, Shot Put)",
                    "Fill SSC CPO / UPSC CAPF Online Application",
                    "Clear Written Examination Tiers",
                    "Clear Physical Test & Medical Examination",
                    "Excel in Personal Interview Board"
                ],
                "documents_req": "Graduation Certificate, Military Service Certificate, NCC Certificates (if any), ID Cards",
                "application_process": "Apply on upsc.gov.in / ssc.gov.in -> Written Test -> PET/PST -> Medical Exam -> Interview",
                "application_url": "https://upsc.gov.in/",
                "prep_time": "6 - 10 Months",
                "difficulty": "Hard",
                "career_progression": "Sub-Inspector / Asst Commandant -> Inspector / Deputy Commandant -> Commandant -> DIG",
                "expected_salary": "₹6.0 LPA - ₹11.0 LPA"
            },
            {
                "title": "Logistics & Operations Management (Private Sector)",
                "category": "Private Sector",
                "subcategory": "Operations & Supply Chain",
                "description": "Leverage military logistical experience to manage supply chains, warehouse operations, fleet transport, and inventory for major e-commerce (Amazon, Flipkart) and logistics firms.",
                "eligibility": "12th Pass or Graduate. Military logistics background is highly preferred by top recruiters.",
                "required_education": "12th Pass / Graduate / Diploma in Supply Chain",
                "required_skills": "Inventory Control, Fleet Tracking, Warehouse Management Systems (WMS), MS Excel, Team Leadership",
                "experience_req": "Agniveer service counts directly towards operational experience",
                "exams": "APICS Certified Supply Chain Professional (CSCP) / Lean Six Sigma Green Belt",
                "courses": "Supply Chain & Logistics Management Essentials, Warehouse Operations",
                "roadmap": [
                    "Translate military supply/transport duties into civilian resume keywords",
                    "Learn Inventory Management & WMS software basics",
                    "Obtain Lean Six Sigma Green Belt certification",
                    "Master MS Excel for inventory & dispatch tracking",
                    "Apply for Logistics Executive / Warehouse Supervisor roles",
                    "Clear Operational Interview showcasing leadership under pressure",
                    "Scale up from Supervisor to Area Operations Manager"
                ],
                "documents_req": "Service Record, 12th/Graduation Certificates, Logistics Certifications",
                "application_process": "Resume Shortlisting -> Operations Interview -> Offer Letter",
                "application_url": "https://www.linkedin.com/jobs/logistics-manager-jobs",
                "prep_time": "2 - 4 Months",
                "difficulty": "Intermediate",
                "career_progression": "Logistics Executive -> Warehouse Manager -> Supply Chain Lead -> VP Operations",
                "expected_salary": "₹4.0 LPA - ₹8.0 LPA"
            },
            {
                "title": "E-Commerce & Service Business Startup",
                "category": "Business",
                "subcategory": "Startup & Entrepreneurship",
                "description": "Start your own enterprise utilizing Seva Nidhi corpus and government entrepreneurship schemes like PM MUDRA Loan, Stand-Up India, and PMEGP.",
                "eligibility": "Motivated Agniveer with a clear business idea and disciplined execution mindset.",
                "required_education": "No formal degree barrier; functional literacy & market understanding required",
                "required_skills": "Market Research, Financial Planning, Digital Marketing, Sales, Operations, Customer Relations",
                "experience_req": "Entrepreneurial drive & military discipline",
                "exams": "PMKVY / EDI Entrepreneurship Development Workshops",
                "courses": "Business Plan Drafting, Digital Marketing Essentials, GST & MSME Registration",
                "roadmap": [
                    "Identify business niche (Logistics, Security Agency, Agri-tech, Retail, Service)",
                    "Conduct local market research & competitor analysis",
                    "Draft Detailed Project Report (DPR) & Financial Plan",
                    "Register Business (MSME Udyam, GST, FSSAI / Firm Registration)",
                    "Apply for PM MUDRA / PMEGP collateral-free loans",
                    "Set up operational setup & digital presence (Website, Social Media)",
                    "Launch marketing campaign & acquire first 100 paying customers",
                    "Manage cash flow, reinvest profit & scale operations"
                ],
                "documents_req": "Aadhaar Card, PAN Card, Business Plan DPR, MSME Udyam Registration, Bank Passbook",
                "application_process": "Prepare DPR -> Register MSME on udyamregistration.gov.in -> Apply for Bank Mudra Loan",
                "application_url": "https://udyamregistration.gov.in/",
                "prep_time": "3 - 6 Months",
                "difficulty": "Intermediate",
                "career_progression": "Founder -> Managing Director -> Regional Enterprise Owner",
                "expected_salary": "₹6.0 LPA - ₹15.0+ LPA (Business Revenue Potential)"
            },
            {
                "title": "Higher Education (B.Tech / BBA / BCA / Degree Programs)",
                "category": "Education",
                "subcategory": "Graduation & Certifications",
                "description": "Pursue higher education degree programs with specialized IGNOU / UGC Agniveer skill credit recognition or lateral entry into technical institutions.",
                "eligibility": "12th Pass or Equivalent Agniveer Skill Certificate issued by Defence Training Centers.",
                "required_education": "12th Standard / Agnipath Skill Certificate",
                "required_skills": "Academic Aptitude, Writing Skills, Subject Fundamentals",
                "experience_req": "Completion of 4 years Agnipath Service",
                "exams": "CUET UG, IGNOU Special Admission, State University Entrance Tests",
                "courses": "IGNOU Customized Skill-Based Bachelor Degree for Defence Personnel",
                "roadmap": [
                    "Evaluate career goals (Technical BCA/B.Tech vs Management BBA vs General BA/B.Sc)",
                    "Review IGNOU & Ministry of Education Agniveer degree equivalence guidelines",
                    "Gather Service Skill Certificates and 10th/12th Marksheets",
                    "Apply for University Admission via CUET or direct Agniveer quota",
                    "Complete coursework & project submissions diligently",
                    "Participate in campus placement drives during final year",
                    "Graduate with recognized degree for corporate/civil service eligibility"
                ],
                "documents_req": "12th Marksheet, Defence Training Skill Certificate, Service Discharge Book, Passport Photos",
                "application_process": "Online University Portal -> Submit Skill Credits & Marksheet -> Course Enrollment",
                "application_url": "http://ignou.ac.in/",
                "prep_time": "3 Years Duration",
                "difficulty": "Beginner",
                "career_progression": "Student -> Graduate Specialist -> Corporate Professional / Officer",
                "expected_salary": "Opens pathways to ₹5.0+ LPA roles"
            },
            {
                "title": "Skilled Jobs & Higher Studies Abroad (International Pathway)",
                "category": "Abroad",
                "subcategory": "International Opportunities",
                "description": "Explore skilled employment (Logistics, Technical, Security, Aviation) or international higher studies in countries like Germany, Canada, UAE, Japan, and UK.",
                "eligibility": "Graduate or Skilled Technician with valid passport and language proficiency.",
                "required_education": "12th Pass / Graduate / Technical Trade Certificate",
                "required_skills": "English Proficiency (IELTS/PTE/TOEFL) or German (A1-B2) / Japanese (JLPT N5-N4)",
                "experience_req": "Military discipline & technical skill certificates are respected globally",
                "exams": "IELTS Academic/General, PTE, JLPT, German Goethe Certification",
                "courses": "IELTS 7.0 Preparation, Conversational Foreign Language, International CV Drafting",
                "roadmap": [
                    "Choose target country & pathway (Study Visa vs Skilled Work Visa)",
                    "Prepare for required language exam (IELTS General/Academic or German/Japanese)",
                    "Obtain Passport & verify document attestation (HRD / MEA Apostille)",
                    "Convert Resume to International Europass / Canadian format",
                    "Apply to overseas universities or registered international recruitment agencies (NSDC International)",
                    "Receive Offer Letter / Job Contract & Proof of Funds",
                    "Apply for Student/Work Visa at Embassy",
                    "Relocate overseas & begin international career"
                ],
                "documents_req": "Valid Passport, MEA Attested Educational Certificates, Service Proof, Language Scorecard, Police Clearance Certificate (PCC)",
                "application_process": "Language Prep -> Document Verification -> Agency/University Application -> Visa Interview",
                "application_url": "https://nsdcinternational.com/",
                "prep_time": "6 - 12 Months",
                "difficulty": "Advanced",
                "career_progression": "International Skilled Worker -> Senior Specialist -> PR / Global Citizen",
                "expected_salary": "₹12.0 LPA - ₹30.0 LPA (converted from foreign currency)"
            },
            {
                "title": "Freelance Digital Services & Remote Work",
                "category": "Business",
                "subcategory": "Freelancing",
                "description": "Work flexibly from home providing digital services such as Python scripting, Web Design, Data Entry, Video Editing, or Virtual Assistance to global clients.",
                "eligibility": "Open to anyone with a computer, internet connection, and specialized digital skill.",
                "required_education": "Self-taught or Short Certification",
                "required_skills": "Web Development, Graphic Design, Video Editing, Python Automation, English Client Communication",
                "experience_req": "Portfolio of 3-5 practical samples",
                "exams": "Upwork Skill Verification Badges, Fiverr Pro Assessment",
                "courses": "Freelancing Essentials, Client Communication & Proposal Writing",
                "roadmap": [
                    "Choose 1 core skill (Web Development, Python Automation, Video Editing, Graphic Design)",
                    "Build 3 high-quality practice projects for your sample portfolio",
                    "Create professional profiles on Upwork, Fiverr, and Freelancer.com",
                    "Write compelling project proposals highlighting speed & military discipline",
                    "Complete initial low-cost projects to gather 5-star client reviews",
                    "Raise hourly rates & secure monthly retainer clients",
                    "Scale freelancing into a full-service digital agency"
                ],
                "documents_req": "ID Proof, Bank Account for International Wire / PayPal, Portfolio Samples",
                "application_process": "Create Profile -> Bid on Projects -> Deliver Work -> Receive Payment",
                "application_url": "https://www.upwork.com/",
                "prep_time": "2 - 3 Months",
                "difficulty": "Beginner",
                "career_progression": "Freelancer -> Top Rated Freelancer -> Agency Owner",
                "expected_salary": "₹3.0 LPA - ₹12.0 LPA"
            }
        ]

        for op in seed_opportunities:
            cursor.execute('''
                INSERT INTO opportunities (
                    title, category, subcategory, description, eligibility,
                    required_education, required_skills, experience_req, exams,
                    courses, roadmap_json, documents_req, application_process,
                    application_url, prep_time, difficulty, career_progression, expected_salary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                op["title"], op["category"], op["subcategory"], op["description"], op["eligibility"],
                op["required_education"], op["required_skills"], op["experience_req"], op["exams"],
                op["courses"], json.dumps(op["roadmap"]), op["documents_req"], op["application_process"],
                op["application_url"], op["prep_time"], op["difficulty"], op["career_progression"], op["expected_salary"]
            ))
        print(f"Inserted {len(seed_opportunities)} seed opportunities successfully.")

    conn.commit()
    conn.close()
    print("Database initialization complete.")

if __name__ == "__main__":
    init_db()
