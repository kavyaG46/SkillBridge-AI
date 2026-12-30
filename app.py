
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from werkzeug.utils import secure_filename

from PyPDF2 import PdfReader
from docx import Document

from config import Config
from career_data import CAREERS

import os
import re
import uuid


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)
app.config.from_object(Config)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs("database", exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

db = SQLAlchemy(app)


# ==========================================
# DATABASE MODELS
# ==========================================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student")


class StudentProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        unique=True,
        nullable=False
    )
    education = db.Column(db.String(100))
    semester = db.Column(db.String(50))
    graduation_year = db.Column(db.String(20))
    career_goal = db.Column(db.String(100))
    preferred_level = db.Column(db.String(50))


class StudentInterest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )
    interest = db.Column(db.String(100), nullable=False)


class StudentSkill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )
    skill_name = db.Column(db.String(100), nullable=False)
    skill_level = db.Column(db.String(50), nullable=False)


class CareerSelection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )
    career_name = db.Column(db.String(150), nullable=False)
   
# Create database tables
with app.app_context():
    db.create_all()


# ==========================================
# CAREER DATA HELPERS
# ==========================================

def get_career_by_name(career_name):
    for career in CAREERS:
        if career["name"].lower() == career_name.lower():
            return career

    return None


def get_student_skills(user_id):
    return StudentSkill.query.filter_by(user_id=user_id).all()


def get_student_interests(user_id):
    return StudentInterest.query.filter_by(user_id=user_id).all()


def calculate_recommendations(user_id):

    student_skills = get_student_skills(user_id)
    student_interests = get_student_interests(user_id)

    skill_names = {
        skill.skill_name.lower()
        for skill in student_skills
    }

    interest_names = {
        interest.interest.lower()
        for interest in student_interests
    }

    results = []

    for career in CAREERS:

        required_skills = career["skills"]

        matched_skills = [
            skill for skill in required_skills
            if skill.lower() in skill_names
        ]

        missing_skills = [
            skill for skill in required_skills
            if skill.lower() not in skill_names
        ]

        skill_score = (
            len(matched_skills) / len(required_skills) * 60
            if required_skills else 0
        )

        category_match = career["category"].lower() in interest_names

        career_keywords = {
            "software development": [
                "programming", "web development"
            ],
            "ai and data": [
                "artificial intelligence", "data analytics"
            ],
            "cybersecurity": [
                "cybersecurity", "networking"
            ],
            "cloud and devops": [
                "cloud computing", "networking"
            ],
            "design": [
                "designing", "ui/ux design"
            ],
            "mobile development": [
                "app development", "programming"
            ],
            "emerging technology": [
                "iot", "emerging technology", "programming"
            ],
            "business and management": [
                "business", "management", "data analytics"
            ]
        }

        related_interests = career_keywords.get(
            career["category"].lower(), []
        )

        interest_match = (
            category_match
            or any(item in interest_names for item in related_interests)
        )

        interest_score = 30 if interest_match else 0

        total_score = min(
            round(skill_score + interest_score),
            100
        )

        results.append({
            "name": career["name"],
            "category": career["category"],
            "description": career["description"],
            "score": total_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results


# ==========================================
# RESUME ANALYZER FUNCTIONS
# ==========================================

ALLOWED_EXTENSIONS = {"pdf", "docx"}

SKILLS = [
    "Python", "Java", "JavaScript", "HTML", "CSS",
    "React", "Angular", "Node.js", "Express",
    "Flask", "Django", "SQL", "MySQL", "SQLite",
    "MongoDB", "Git", "GitHub", "REST API",
    "Machine Learning", "Artificial Intelligence",
    "Data Analysis", "Power BI", "Excel",
    "C", "C++", "Bootstrap", "PHP", "AWS",
    "Docker", "Linux", "Communication",
    "Problem Solving", "Teamwork"
]


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def extract_resume_text(filepath):

    extension = filepath.rsplit(".", 1)[1].lower()

    text = ""

    if extension == "pdf":

        reader = PdfReader(filepath)

        for page in reader.pages:
            text += (page.extract_text() or "") + "\n"

    elif extension == "docx":

        document = Document(filepath)

        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + "\n"

    return text


def analyze_resume(text):

    if not text.strip():
        raise ValueError(
            "No readable text found. Upload a text-based PDF or DOCX."
        )

    lower_text = text.lower()

    found_skills = []

    for skill in SKILLS:

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(skill.lower())
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, lower_text):
            found_skills.append(skill)

    email = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )

    phone = re.search(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
        text
    )

    education = any(
        word in lower_text
        for word in ["education", "bca", "b.tech", "degree", "university"]
    )

    projects = any(
        word in lower_text
        for word in ["projects", "project"]
    )

    experience = any(
        word in lower_text
        for word in ["experience", "internship", "employment"]
    )

    score = 0

    score += 20 if email else 0
    score += 10 if phone else 0
    score += min(len(found_skills) * 4, 40)
    score += 10 if education else 0
    score += 10 if projects else 0
    score += 10 if experience else 0

    score = min(score, 100)

    recommended_skills = [
        skill for skill in [
            "Python", "SQL", "Git", "REST API",
            "JavaScript", "Flask", "Communication",
            "Problem Solving"
        ]
        if skill not in found_skills
    ]

    suggestions = []

    if not email:
        suggestions.append("Add a professional email address.")

    if not phone:
        suggestions.append("Add a valid contact number.")

    if not education:
        suggestions.append("Add a clear Education section.")

    if not projects:
        suggestions.append("Include academic or personal projects.")

    if not experience:
        suggestions.append(
            "Add internship, volunteering or practical experience if available."
        )

    if len(found_skills) < 5:
        suggestions.append(
            "Include more relevant technical skills that you genuinely possess."
        )

    if len(text.split()) < 100:
        suggestions.append(
            "Your resume appears short. Consider adding more project and education details."
        )

    if not suggestions:
        suggestions.append(
            "Good basic structure! Review your project descriptions and achievements."
        )

    email_address = email.group(0) if email else "Not detected"

    return {
        "score": score,
        "skills": found_skills,
        "missing_skills": recommended_skills,
        "suggestions": suggestions,
        "email": email_address,
        "education": education,
        "projects": projects,
        "experience": experience,
        "word_count": len(text.split())
    }


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def index():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("index.html")

# ==========================================
# REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered.")
            return redirect(url_for("register"))

        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")
 
# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            session["user_id"] = user.id
            session["user_name"] = user.name
            session["role"] = user.role

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    selection = CareerSelection.query.filter_by(
        user_id=user_id
    ).order_by(CareerSelection.id.desc()).first()

    total_skills = StudentSkill.query.filter_by(
        user_id=user_id
    ).count()

    return render_template(
        "dashboard.html",
        name=session.get("user_name", "Student"),
        career_name=selection.career_name if selection else None,
        progress=0,
        skills_count=total_skills,
        total_stages=0,
        completed_stages=0
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()
    flash("You have logged out successfully.")

    return redirect(url_for("index"))


# ==========================================
# CAREER GUIDANCE
# ==========================================


@app.route("/career", methods=["GET", "POST"])
def career():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if request.method == "POST":

        education = request.form.get("education", "").strip()
        semester = request.form.get("semester", "").strip()
        graduation_year = request.form.get("graduation_year", "").strip()
        career_goal = request.form.get("career_goal", "").strip()
        preferred_level = request.form.get("preferred_level", "").strip()

        # Get selected career
        career_choice = request.form.get("career_choice", "").strip()

        interests = request.form.getlist("interests")

        # Accept skills as comma-separated text.
        skills_text = request.form.get("skills", "").strip()

        # Also accept repeated skill_name fields.
        skill_names = request.form.getlist("skill_name")

        if skills_text:
            skill_names.extend(skills_text.split(","))

        # Remove old profile and assessment data.
        profile = StudentProfile.query.filter_by(
            user_id=user_id
        ).first()

        if not profile:
            profile = StudentProfile(user_id=user_id)
            db.session.add(profile)

        profile.education = education
        profile.semester = semester
        profile.graduation_year = graduation_year
        profile.career_goal = career_goal
        profile.preferred_level = preferred_level

        StudentInterest.query.filter_by(
            user_id=user_id
        ).delete()

        StudentSkill.query.filter_by(
            user_id=user_id
        ).delete()

        for interest in interests:

            if interest.strip():
                db.session.add(
                    StudentInterest(
                        user_id=user_id,
                        interest=interest.strip()
                    )
                )

        # Skill levels can be submitted as a matching list.
        skill_levels = request.form.getlist("skill_level")

        for index, skill_name in enumerate(skill_names):

            skill_name = skill_name.strip()

            if not skill_name:
                continue

            level = (
                skill_levels[index]
                if index < len(skill_levels)
                else "Beginner"
            )

            db.session.add(
                StudentSkill(
                    user_id=user_id,
                    skill_name=skill_name,
                    skill_level=level
                )
            )

        # Save selected career for the learning roadmap.
        if career_choice:

            selected_career = get_career_by_name(career_choice)

            if selected_career:

                CareerSelection.query.filter_by(
                    user_id=user_id
                ).delete()

                selection = CareerSelection(
                    user_id=user_id,
                    career_name=selected_career["name"]
                )

                db.session.add(selection)

            else:
                flash("Please select a valid career.")
                return redirect(url_for("career"))

        db.session.commit()

        flash("Your career profile has been saved successfully.")

        return redirect(url_for("career_recommendations"))

    profile = StudentProfile.query.filter_by(
        user_id=user_id
    ).first()

    interests = get_student_interests(user_id)
    skills = get_student_skills(user_id)

    return render_template(
        "career.html",
        careers=CAREERS,
        profile=profile,
        interests=interests,
        student_skills=skills
    )

# ==========================================
# CAREER RECOMMENDATIONS
# ==========================================

@app.route("/career-recommendations")
def career_recommendations():

    if "user_id" not in session:
        return redirect(url_for("login"))

    recommendations = calculate_recommendations(
        session["user_id"]
    )

    return render_template(
        "career_recommendations.html",
        recommendations=recommendations
    )


# ==========================================
# CAREER DETAILS
# ==========================================

@app.route("/career-details/<path:career_name>")
def career_details(career_name):

    if "user_id" not in session:
        return redirect(url_for("login"))

    selected_career = get_career_by_name(career_name)

    if not selected_career:
        flash("Career information not found.")
        return redirect(url_for("career"))

    return render_template(
        "career_details.html",
        career=selected_career
    )


# ==========================================
# SELECT CAREER
# ==========================================

@app.route("/select-career", methods=["POST"])
def select_career():

    if "user_id" not in session:
        return redirect(url_for("login"))

    career_name = request.form.get("career_name", "").strip()

    selected_career = get_career_by_name(career_name)

    if not selected_career:
        flash("Please select a valid career.")
        return redirect(url_for("career"))

    user_id = session["user_id"]

    CareerSelection.query.filter_by(
        user_id=user_id
    ).delete()

    selection = CareerSelection(
        user_id=user_id,
        career_name=selected_career["name"]
    )

    db.session.add(selection)
    db.session.commit()

    flash("Your selected career has been saved.")

    return redirect(url_for("skill_gap"))


# ==========================================
# CAREER COMPARISON
# ==========================================

@app.route("/career-compare", methods=["GET", "POST"])
def career_compare():

    if "user_id" not in session:
        return redirect(url_for("login"))

    first_career = None
    second_career = None

    if request.method == "POST":

        first_name = request.form.get("career_one", "")
        second_name = request.form.get("career_two", "")

        first_career = get_career_by_name(first_name)
        second_career = get_career_by_name(second_name)

        if not first_career or not second_career:
            flash("Please select two valid careers.")

    return render_template(
        "career_compare.html",
        careers=CAREERS,
        first_career=first_career,
        second_career=second_career
    )


# ==========================================
# SKILL GAP ANALYSIS
# ==========================================

@app.route("/skill-gap")
def skill_gap():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    selection = CareerSelection.query.filter_by(
        user_id=user_id
    ).order_by(CareerSelection.id.desc()).first()

    if not selection:
        flash("Please select a career first.")
        return redirect(url_for("career"))

    selected_career = get_career_by_name(
        selection.career_name
    )

    if not selected_career:
        flash("Career information is unavailable.")
        return redirect(url_for("career"))

    student_skills = get_student_skills(user_id)

    skill_levels = {
        skill.skill_name.lower(): skill.skill_level
        for skill in student_skills
    }

    skill_analysis = []

    for required_skill in selected_career["skills"]:

        level = skill_levels.get(required_skill.lower())

        skill_analysis.append({
            "name": required_skill,
            "level": level or "Not learned",
            "status": (
                "Known" if level and level.lower() != "beginner"
                else "Improve" if level
                else "Missing"
            )
        })

    return render_template(
        "skill_gap.html",
        career=selected_career,
        skill_analysis=skill_analysis
    )
def build_roadmap(career):
    roadmap_steps = []

    roadmap_steps.append({
        "title": "Introduction to " + career["name"],
        "level": "Beginner",
        "duration": "1 Week",
        "description": career["description"],
        "topics": [
            "Understand the career role",
            "Learn job responsibilities",
            "Explore career opportunities"
        ],
        "exercise": "Research three companies hiring for this role.",
        "project": "Create a career learning plan.",
        "resources": []
    })

    for skill in career["skills"]:
        roadmap_steps.append({
            "title": "Learn " + skill,
            "level": "Beginner to Intermediate",
            "duration": "1-2 Weeks",
            "description": "Learn the fundamentals of " + skill,
            "topics": [
                "Introduction",
                "Important concepts",
                "Practical exercises",
                "Real-world applications"
            ],
            "exercise": "Practise using " + skill,
            "project": "Create a small practice task.",
            "resources": []
        })

    if career["tools"]:
        roadmap_steps.append({
            "title": "Learn Professional Tools",
            "level": "Intermediate",
            "duration": "1 Week",
            "description": "Learn the tools used in this career.",
            "topics": career["tools"],
            "exercise": "Practise using the tools.",
            "project": "Complete a practical task.",
            "resources": []
        })

    for project in career["projects"]:
        roadmap_steps.append({
            "title": "Build " + project,
            "level": "Intermediate",
            "duration": "2 Weeks",
            "description": "Build a practical project.",
            "topics": [
                "Planning",
                "Development",
                "Testing",
                "Implementation"
            ],
            "exercise": "Plan the project features.",
            "project": project,
            "resources": []
        })

    roadmap_steps.append({
        "title": "Portfolio and Interview Preparation",
        "level": "Advanced",
        "duration": "2 Weeks",
        "description": "Prepare for job opportunities.",
        "topics": [
            "Create a portfolio",
            "Prepare your resume",
            "Practise interview questions",
            "Upload projects to GitHub"
        ],
        "exercise": "Practise explaining your projects.",
        "project": "Build your career portfolio.",
        "resources": []
    })

    return roadmap_steps

# ==========================================
# LEARNING ROADMAP
# ==========================================

@app.route("/roadmap")
def roadmap():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    # Get selected career
    selection = CareerSelection.query.filter_by(
        user_id=user_id
    ).order_by(CareerSelection.id.desc()).first()

    if not selection:
        flash("Please select a career first.")
        return redirect(url_for("career"))

    # Get career information
    selected_career = get_career_by_name(
        selection.career_name
    )

    if not selected_career:
        flash("Career information not found.")
        return redirect(url_for("career"))

    # Generate roadmap
    roadmap_steps = build_roadmap(selected_career)

    return render_template(
        "roadmap.html",
        career_name=selected_career["name"],
        roadmap_steps=roadmap_steps
    )

# ==========================================
# RESUME ANALYZER
# ==========================================

@app.route("/resume", methods=["GET", "POST"])
def resume():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        if "resume" not in request.files:
            flash("Please select a resume.")
            return redirect(url_for("resume"))

        file = request.files["resume"]

        if file.filename == "":
            flash("Please select a file.")
            return redirect(url_for("resume"))

        if not allowed_file(file.filename):
            flash("Only PDF and DOCX files are allowed.")
            return redirect(url_for("resume"))

        filename = secure_filename(file.filename)

        extension = filename.rsplit(".", 1)[1].lower()

        unique_filename = str(uuid.uuid4()) + "." + extension

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            unique_filename
        )

        try:

            file.save(filepath)

            resume_text = extract_resume_text(filepath)

            results = analyze_resume(resume_text)

            return render_template(
                "resume.html",
                results=results,
                filename=filename
            )

        except Exception:

            app.logger.exception("Resume analysis failed")

            flash(
                "Unable to analyse this file. Please check that it is "
                "a valid, readable PDF or DOCX."
            )

            return redirect(url_for("resume"))

        finally:

            if os.path.exists(filepath):
                os.remove(filepath)

    return render_template("resume.html")


# ==========================================
# CHATBOT PAGE
# ==========================================

@app.route("/chatbot")
def chatbot():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("chatbot.html")


# ==========================================
# ADMIN PAGE
# ==========================================

@app.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("dashboard"))

    users = User.query.all()

    return render_template(
        "admin.html",
        users=users
    )


# ==========================================
# FILE SIZE ERROR
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    flash("File is too large. Maximum allowed size is 10 MB.")

    return redirect(url_for("resume"))


# ==========================================
# CREATE DATABASE AND START SERVER
# ==========================================

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)

