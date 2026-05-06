import os
import json
import uuid
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    session, flash, current_app, send_file
)
from werkzeug.utils import secure_filename
from app_factory import db
from models import User, Job, Submission
from parser import get_parser
from pdf_generator import generate_result_pdf

candidate_bp = Blueprint('candidate', __name__, url_prefix='/candidate')


def login_required_candidate(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('role') != 'candidate':
            flash('Access restricted to candidates.', 'danger')
            return redirect(url_for('auth.index'))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


@candidate_bp.route('/upload', methods=['GET', 'POST'])
@login_required_candidate
def upload():
    jobs = Job.query.filter_by(is_active=True).all()

    if request.method == 'POST':
        if 'resume' not in request.files:
            flash('No file selected.', 'danger')
            return render_template('candidate_upload.html', jobs=jobs)

        file = request.files['resume']
        job_id = request.form.get('job_id', type=int)

        if file.filename == '':
            flash('No file selected.', 'danger')
            return render_template('candidate_upload.html', jobs=jobs)

        if not allowed_file(file.filename):
            flash('Invalid file type. Please upload a PDF or DOCX file.', 'danger')
            return render_template('candidate_upload.html', jobs=jobs)

        original_filename = secure_filename(file.filename)
        file_ext = original_filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}_{original_filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(save_path)

        selected_job = db.session.get(Job, job_id) if job_id else None
        job_description = selected_job.description if selected_job else ''
        all_jobs = Job.query.filter_by(is_active=True).all()

        parser = get_parser()
        result, error = parser.parse_resume(save_path, file_ext, job_description, all_jobs)

        if error:
            flash(f'Parsing error: {error}', 'danger')
            return render_template('candidate_upload.html', jobs=jobs)

        skill_match = result.get('skill_match_percentage', 0.0)
        if selected_job and not skill_match:
            try:
                req_skills = json.loads(selected_job.required_skills or '[]')
            except Exception:
                req_skills = [s.strip() for s in (selected_job.required_skills or '').split(',')]
            skill_match = parser.compute_skill_match(result.get('skills', []), req_skills)

        submission = Submission(
            user_id=session['user_id'],
            job_id=job_id,
            filename=unique_filename,
            original_filename=original_filename,
            parsed_name=result.get('name', ''),
            parsed_email=result.get('email', ''),
            parsed_phone=result.get('phone', ''),
            parsed_skills=json.dumps(result.get('skills', [])),
            parsed_education=json.dumps(result.get('education', [])),
            parsed_certifications=json.dumps(result.get('certifications', [])),
            work_experience_summary=result.get('work_experience_summary', ''),
            resume_score=result.get('resume_score', 0.0),
            skill_match_percentage=skill_match,
            recommended_jobs=json.dumps(result.get('recommended_jobs', [])),
            candidate_status=result.get('candidate_status', 'Pending'),
            extracted_text=result.get('extracted_text', '')[:5000],
        )
        db.session.add(submission)
        db.session.commit()

        flash('Resume uploaded and analysed successfully!', 'success')
        return redirect(url_for('candidate.dashboard', submission_id=submission.id))

    return render_template('candidate_upload.html', jobs=jobs)


@candidate_bp.route('/dashboard')
@login_required_candidate
def dashboard():
    submission_id = request.args.get('submission_id', type=int)
    user = db.session.get(User, session['user_id'])
    submissions = Submission.query.filter_by(user_id=session['user_id'])\
        .order_by(Submission.created_at.desc()).all()

    selected = None
    if submission_id:
        selected = Submission.query.filter_by(
            id=submission_id, user_id=session['user_id']
        ).first()
    elif submissions:
        selected = submissions[0]

    parsed = {}
    if selected:
        try:
            parsed['skills'] = json.loads(selected.parsed_skills or '[]')
        except Exception:
            parsed['skills'] = []
        try:
            parsed['education'] = json.loads(selected.parsed_education or '[]')
        except Exception:
            parsed['education'] = []
        try:
            parsed['certifications'] = json.loads(selected.parsed_certifications or '[]')
        except Exception:
            parsed['certifications'] = []
        try:
            parsed['recommended_jobs'] = json.loads(selected.recommended_jobs or '[]')
        except Exception:
            parsed['recommended_jobs'] = []

    return render_template(
        'candidate_dashboard.html',
        user=user,
        submissions=submissions,
        selected=selected,
        parsed=parsed,
    )


@candidate_bp.route('/result/<int:submission_id>/download')
@login_required_candidate
def download_result(submission_id):
    submission = Submission.query.filter_by(
        id=submission_id, user_id=session['user_id']
    ).first_or_404()
    user = db.session.get(User, session['user_id'])
    pdf_buffer = generate_result_pdf(submission, user)
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'resume_analysis_{submission.id}.pdf',
    )


@candidate_bp.route('/result/<int:submission_id>')
@login_required_candidate
def result(submission_id):
    submission = Submission.query.filter_by(
        id=submission_id, user_id=session['user_id']
    ).first_or_404()
    user = db.session.get(User, session['user_id'])

    parsed = {}
    try:
        parsed['skills'] = json.loads(submission.parsed_skills or '[]')
    except Exception:
        parsed['skills'] = []
    try:
        parsed['education'] = json.loads(submission.parsed_education or '[]')
    except Exception:
        parsed['education'] = []
    try:
        parsed['certifications'] = json.loads(submission.parsed_certifications or '[]')
    except Exception:
        parsed['certifications'] = []
    try:
        parsed['recommended_jobs'] = json.loads(submission.recommended_jobs or '[]')
    except Exception:
        parsed['recommended_jobs'] = []

    return render_template(
        'candidate_result.html',
        submission=submission,
        user=user,
        parsed=parsed,
    )
