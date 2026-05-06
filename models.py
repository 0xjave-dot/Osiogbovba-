from datetime import datetime
from app_factory import db


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='candidate')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    submissions = db.relationship('Submission', backref='user', lazy=True, foreign_keys='Submission.user_id')
    jobs_created = db.relationship('Job', backref='creator', lazy=True)

    def __repr__(self):
        return f'<User {self.username}>'


class Job(db.Model):
    __tablename__ = 'jobs'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.Text, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    submissions = db.relationship('Submission', backref='job', lazy=True)

    def __repr__(self):
        return f'<Job {self.title}>'


class Submission(db.Model):
    __tablename__ = 'submissions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)

    parsed_name = db.Column(db.String(200))
    parsed_email = db.Column(db.String(200))
    parsed_phone = db.Column(db.String(50))
    parsed_skills = db.Column(db.Text)
    parsed_education = db.Column(db.Text)
    parsed_certifications = db.Column(db.Text)
    work_experience_summary = db.Column(db.Text)
    resume_score = db.Column(db.Float, default=0.0)
    skill_match_percentage = db.Column(db.Float, default=0.0)
    recommended_jobs = db.Column(db.Text)
    candidate_status = db.Column(db.String(50), default='Pending')
    extracted_text = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Submission {self.id} by User {self.user_id}>'
