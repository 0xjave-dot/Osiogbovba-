import json
from io import BytesIO
from datetime import datetime
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    session, flash, send_file, abort
)
from app_factory import db
from models import User, Job, Submission
from pdf_generator import generate_result_pdf

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def login_required_admin(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('role') != 'admin':
            flash('Access restricted to administrators.', 'danger')
            return redirect(url_for('auth.index'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required_admin
def dashboard():
    submissions = Submission.query.order_by(Submission.resume_score.desc()).all()
    candidates = User.query.filter_by(role='candidate').all()
    jobs = Job.query.order_by(Job.created_at.desc()).all()

    stats = {
        'total_candidates': len(candidates),
        'total_submissions': len(submissions),
        'total_jobs': len(jobs),
        'avg_score': round(
            sum(s.resume_score or 0 for s in submissions) / len(submissions), 1
        ) if submissions else 0,
    }

    sub_data = []
    for sub in submissions:
        user = db.session.get(User, sub.user_id)
        try:
            skills = json.loads(sub.parsed_skills or '[]')
        except Exception:
            skills = []
        sub_data.append({
            'submission': sub,
            'user': user,
            'skills_preview': skills[:5],
        })

    return render_template(
        'admin_dashboard.html',
        sub_data=sub_data,
        jobs=jobs,
        stats=stats,
    )


@admin_bp.route('/candidate/<int:submission_id>')
@login_required_admin
def view_candidate(submission_id):
    submission = db.session.get(Submission, submission_id) or abort(404)
    user = db.session.get(User, submission.user_id)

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
        'admin_candidate_detail.html',
        submission=submission,
        user=user,
        parsed=parsed,
    )


@admin_bp.route('/candidate/<int:submission_id>/download')
@login_required_admin
def download_candidate(submission_id):
    submission = db.session.get(Submission, submission_id) or abort(404)
    user = db.session.get(User, submission.user_id)
    pdf_buffer = generate_result_pdf(submission, user)
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'candidate_{submission.id}_report.pdf',
    )


@admin_bp.route('/export/excel')
@login_required_admin
def export_excel():
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    submissions = Submission.query.order_by(Submission.resume_score.desc()).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Candidate Rankings'

    green_dark  = '1B5E20'
    green_light = 'E8F5E9'
    header_font = Font(name='Calibri', bold=True, color='FFFFFF', size=11)
    title_font  = Font(name='Calibri', bold=True, color=green_dark, size=14)
    sub_font    = Font(name='Calibri', color='616161', size=10)
    cell_font   = Font(name='Calibri', size=10)
    thin_border = Border(
        left=Side(style='thin', color='C8E6C9'),
        right=Side(style='thin', color='C8E6C9'),
        top=Side(style='thin', color='C8E6C9'),
        bottom=Side(style='thin', color='C8E6C9'),
    )

    ws.merge_cells('A1:J1')
    ws['A1'] = 'Intelligent Resume Parser — Candidate Rankings'
    ws['A1'].font = title_font
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws['A1'].fill = PatternFill('solid', fgColor=green_light)
    ws.row_dimensions[1].height = 28

    ws.merge_cells('A2:J2')
    ws['A2'] = f'Exported on {datetime.utcnow().strftime("%B %d, %Y at %H:%M UTC")}  |  Total Candidates: {len(submissions)}'
    ws['A2'].font = sub_font
    ws['A2'].alignment = Alignment(horizontal='center', vertical='center')
    ws['A2'].fill = PatternFill('solid', fgColor=green_light)
    ws.row_dimensions[2].height = 18

    ws.append([])

    headers = [
        '#', 'Username', 'Full Name', 'Email', 'Phone',
        'Resume Score (/100)', 'Skill Match (%)', 'Qualification Status',
        'Top Skills', 'Date Submitted'
    ]
    ws.append(headers)
    hdr_row = ws.max_row
    for col, _ in enumerate(headers, 1):
        cell = ws.cell(row=hdr_row, column=col)
        cell.font = header_font
        cell.fill = PatternFill('solid', fgColor=green_dark)
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = thin_border
    ws.row_dimensions[hdr_row].height = 22

    status_colours = {
        'Highly Qualified': '1B5E20',
        'Qualified':        '1565C0',
        'Partially Qualified': 'E65100',
        'Not Qualified':    'B71C1C',
    }

    for rank, sub in enumerate(submissions, 1):
        user = db.session.get(User, sub.user_id)
        try:
            skills = json.loads(sub.parsed_skills or '[]')
        except Exception:
            skills = []

        score = round(sub.resume_score or 0, 1)
        match = round(sub.skill_match_percentage or 0, 1)
        status = sub.candidate_status or 'Pending'
        skills_str = ', '.join(skills[:6]) + (f' +{len(skills)-6} more' if len(skills) > 6 else '')

        row_data = [
            rank,
            user.username if user else '—',
            sub.parsed_name or '—',
            sub.parsed_email or (user.email if user else '—'),
            sub.parsed_phone or '—',
            score, match, status, skills_str,
            sub.created_at.strftime('%Y-%m-%d %H:%M') if sub.created_at else '—',
        ]
        ws.append(row_data)
        data_row = ws.max_row
        bg = 'FFFFFF' if rank % 2 == 0 else green_light

        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=data_row, column=col)
            cell.font = cell_font
            cell.border = thin_border
            cell.alignment = Alignment(vertical='center', wrap_text=(col == 9))
            if col not in (6, 7, 8):
                cell.fill = PatternFill('solid', fgColor=bg)

        score_cell = ws.cell(row=data_row, column=6)
        score_cell.fill = PatternFill('solid', fgColor='1B5E20' if score >= 70 else 'E65100' if score >= 50 else 'B71C1C')
        score_cell.font = Font(name='Calibri', bold=True, color='FFFFFF', size=10)
        score_cell.alignment = Alignment(horizontal='center', vertical='center')

        match_cell = ws.cell(row=data_row, column=7)
        match_cell.fill = PatternFill('solid', fgColor='1565C0' if match >= 60 else 'E65100' if match >= 30 else '616161')
        match_cell.font = Font(name='Calibri', bold=True, color='FFFFFF', size=10)
        match_cell.alignment = Alignment(horizontal='center', vertical='center')

        status_cell = ws.cell(row=data_row, column=8)
        status_cell.fill = PatternFill('solid', fgColor=status_colours.get(status, '616161'))
        status_cell.font = Font(name='Calibri', bold=True, color='FFFFFF', size=10)
        status_cell.alignment = Alignment(horizontal='center', vertical='center')
        ws.row_dimensions[data_row].height = 20

    col_widths = [5, 16, 20, 28, 16, 18, 16, 22, 40, 18]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = f'A{hdr_row + 1}'

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f'candidate_rankings_{datetime.utcnow().strftime("%Y%m%d_%H%M")}.xlsx'
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename,
    )


@admin_bp.route('/jobs')
@login_required_admin
def jobs():
    all_jobs = Job.query.order_by(Job.created_at.desc()).all()
    return render_template('admin_jobs.html', jobs=all_jobs)


@admin_bp.route('/jobs/create', methods=['GET', 'POST'])
@login_required_admin
def create_job():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        skills_raw = request.form.get('required_skills', '').strip()

        if not title or not description or not skills_raw:
            flash('All fields are required.', 'danger')
            return render_template('admin_create_job.html')

        skills_list = [s.strip() for s in skills_raw.split(',') if s.strip()]

        job = Job(
            title=title,
            description=description,
            required_skills=json.dumps(skills_list),
            created_by=session['user_id'],
        )
        db.session.add(job)
        db.session.commit()
        flash(f'Job "{title}" created successfully!', 'success')
        return redirect(url_for('admin.jobs'))

    return render_template('admin_create_job.html')


@admin_bp.route('/jobs/<int:job_id>/toggle')
@login_required_admin
def toggle_job(job_id):
    job = db.session.get(Job, job_id) or abort(404)
    job.is_active = not job.is_active
    db.session.commit()
    status = 'activated' if job.is_active else 'deactivated'
    flash(f'Job "{job.title}" {status}.', 'success')
    return redirect(url_for('admin.jobs'))


@admin_bp.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required_admin
def delete_job(job_id):
    job = db.session.get(Job, job_id) or abort(404)
    db.session.delete(job)
    db.session.commit()
    flash('Job deleted successfully.', 'success')
    return redirect(url_for('admin.jobs'))
