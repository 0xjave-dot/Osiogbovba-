import re
import os
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TECHNICAL_SKILLS = [
    'python', 'java', 'javascript', 'typescript', 'react', 'angular', 'vue', 'svelte',
    'node.js', 'nodejs', 'express', 'django', 'flask', 'fastapi', 'spring', 'hibernate',
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'sqlite',
    'html', 'css', 'bootstrap', 'tailwind', 'sass', 'less', 'jquery',
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ansible', 'devops',
    'git', 'github', 'gitlab', 'jenkins', 'ci/cd', 'linux', 'bash', 'shell scripting',
    'machine learning', 'deep learning', 'nlp', 'computer vision', 'artificial intelligence',
    'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy', 'matplotlib',
    'data analysis', 'data science', 'statistics', 'r', 'matlab', 'spss',
    'c', 'c++', 'c#', 'rust', 'go', 'kotlin', 'swift', 'php', 'ruby', 'scala',
    'rest api', 'graphql', 'microservices', 'agile', 'scrum', 'kanban',
    'excel', 'powerpoint', 'tableau', 'power bi', 'microsoft office',
    'networking', 'cybersecurity', 'blockchain', 'cloud computing',
    'wordpress', 'magento', 'shopify', 'react native', 'flutter', 'android', 'ios',
    'firebase', 'heroku', 'vercel', 'nginx', 'apache', 'linux administration',
    'natural language processing', 'text mining', 'data mining', 'big data', 'hadoop', 'spark',
    'selenium', 'junit', 'pytest', 'unit testing', 'test automation',
    'adobe photoshop', 'adobe illustrator', 'figma', 'sketch', 'ui/ux', 'wireframing',
]

SOFT_SKILLS = [
    'leadership', 'communication', 'teamwork', 'problem solving', 'critical thinking',
    'time management', 'project management', 'collaboration', 'adaptability', 'creativity',
    'attention to detail', 'analytical thinking', 'presentation', 'negotiation', 'mentoring',
    'decision making', 'conflict resolution', 'emotional intelligence', 'organization',
    'multitasking', 'research', 'documentation', 'training',
]

ALL_SKILLS = TECHNICAL_SKILLS + SOFT_SKILLS

EDUCATION_KEYWORDS = [
    'bachelor', 'master', 'phd', 'doctorate', 'diploma', 'certificate', 'degree',
    'b.sc', 'b.eng', 'b.tech', 'b.a', 'm.sc', 'm.eng', 'm.tech', 'm.a', 'mba',
    'university', 'college', 'institute', 'school', 'faculty', 'department',
    'computer science', 'engineering', 'information technology', 'business administration',
    'mathematics', 'physics', 'chemistry', 'biology',
]

CERTIFICATION_KEYWORDS = [
    'certified', 'certification', 'certificate', 'aws certified', 'microsoft certified',
    'google certified', 'cisco', 'ccna', 'ccnp', 'pmp', 'scrum master', 'cissp',
    'comptia', 'oracle certified', 'red hat', 'salesforce', 'azure certified',
    'professional certificate', 'data science certificate', 'coursera', 'udemy', 'edx',
]


class ResumeParser:
    def __init__(self, cohere_api_key=None):
        self.cohere_client = None
        self.ner_pipeline = None
        self._init_cohere(cohere_api_key)
        self._init_ner()

    def _init_cohere(self, api_key=None):
        try:
            import cohere
            key = api_key or os.environ.get('COHERE_API_KEY', '')
            if key:
                self.cohere_client = cohere.ClientV2(api_key=key)
                logger.info("Cohere client initialised successfully.")
            else:
                logger.warning("No Cohere API key provided, using fallback scoring.")
        except Exception as e:
            logger.warning(f"Cohere initialisation failed: {e}")

    def _init_ner(self):
        try:
            from transformers import pipeline
            self.ner_pipeline = pipeline(
                'ner',
                model='dslim/bert-base-NER',
                aggregation_strategy='simple',
            )
            logger.info("Hugging Face NER pipeline loaded.")
        except Exception as e:
            logger.warning(f"HuggingFace NER not available, using fallback: {e}")

    def extract_text_from_pdf(self, filepath):
        text = ''
        try:
            from pdfminer.high_level import extract_text as pdfminer_extract
            text = pdfminer_extract(filepath)
        except Exception:
            pass
        if not text.strip():
            try:
                import PyPDF2
                with open(filepath, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        text += page.extract_text() or ''
            except Exception as e:
                logger.error(f"PDF extraction error: {e}")
        return text

    def extract_text_from_docx(self, filepath):
        try:
            from docx import Document
            doc = Document(filepath)
            return '\n'.join([p.text for p in doc.paragraphs])
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            return ''

    def extract_text(self, filepath, file_ext):
        if file_ext.lower() == 'pdf':
            return self.extract_text_from_pdf(filepath)
        elif file_ext.lower() == 'docx':
            return self.extract_text_from_docx(filepath)
        return ''

    def extract_email(self, text):
        pattern = r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
        matches = re.findall(pattern, text)
        return matches[0] if matches else ''

    def extract_phone(self, text):
        pattern = r'(\+?\d{1,3}[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}'
        matches = re.findall(pattern, text)
        return matches[0].strip() if matches else ''

    def extract_name(self, text):
        if self.ner_pipeline:
            try:
                entities = self.ner_pipeline(text[:1000])
                for ent in entities:
                    if ent.get('entity_group') == 'PER':
                        return ent['word'].strip()
            except Exception:
                pass
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        if lines:
            first_line = lines[0]
            if len(first_line.split()) <= 5 and first_line[0].isupper():
                return first_line
        return ''

    def extract_skills(self, text):
        text_lower = text.lower()
        found = []
        for skill in ALL_SKILLS:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower):
                found.append(skill.title())
        return list(dict.fromkeys(found))

    def extract_education(self, text):
        edu_entries = []
        lines = text.split('\n')
        for i, line in enumerate(lines):
            line_lower = line.lower()
            if any(kw in line_lower for kw in EDUCATION_KEYWORDS):
                entry = line.strip()
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line and len(next_line) < 100:
                        entry += ' — ' + next_line
                if entry and len(entry) > 5:
                    edu_entries.append(entry)
        seen = set()
        unique = []
        for e in edu_entries:
            key = e[:60]
            if key not in seen:
                seen.add(key)
                unique.append(e)
        return unique[:6]

    def extract_certifications(self, text):
        certs = []
        lines = text.split('\n')
        for line in lines:
            line_lower = line.lower()
            if any(kw in line_lower for kw in CERTIFICATION_KEYWORDS):
                cert = line.strip()
                if cert and len(cert) > 5:
                    certs.append(cert)
        return list(dict.fromkeys(certs))[:8]

    def generate_work_experience_summary(self, text):
        if not self.cohere_client:
            return self._fallback_experience_summary(text)
        try:
            prompt = (
                "You are an expert HR analyst. Read the resume text below and write a concise, "
                "professional summary of the candidate's work experience in 3-5 sentences. "
                "Focus on roles held, industries, and key achievements.\n\n"
                f"Resume Text:\n{text[:3000]}\n\nWork Experience Summary:"
            )
            response = self.cohere_client.chat(
                model="command-r-plus-08-2024",
                messages=[{"role": "user", "content": prompt}],
            )
            return response.message.content[0].text.strip()
        except Exception as e:
            logger.error(f"Cohere work experience error: {e}")
            return self._fallback_experience_summary(text)

    def _fallback_experience_summary(self, text):
        lines = text.split('\n')
        exp_section = []
        in_exp = False
        for line in lines:
            ll = line.lower()
            if any(kw in ll for kw in ['experience', 'employment', 'work history', 'career']):
                in_exp = True
            elif any(kw in ll for kw in ['education', 'skills', 'certification', 'project', 'reference']):
                in_exp = False
            if in_exp and line.strip():
                exp_section.append(line.strip())
        if exp_section:
            return ' '.join(exp_section[:10])
        return "Work experience details extracted from the uploaded resume."

    def score_resume(self, text, job_description=''):
        if not self.cohere_client:
            return self._fallback_score(text)
        try:
            context = f"Job Description:\n{job_description}\n\n" if job_description else ""
            prompt = (
                "You are an expert resume evaluator. Evaluate the resume below and assign a score "
                "from 0 to 100 based on clarity, completeness, experience, skills, and education. "
                "Return ONLY a single integer number between 0 and 100, nothing else.\n\n"
                f"{context}Resume:\n{text[:3000]}\n\nScore:"
            )
            response = self.cohere_client.chat(
                model="command-r-plus-08-2024",
                messages=[{"role": "user", "content": prompt}],
            )
            raw = response.message.content[0].text.strip()
            nums = re.findall(r'\d+', raw)
            if nums:
                score = min(100, max(0, int(nums[0])))
                return float(score)
        except Exception as e:
            logger.error(f"Cohere scoring error: {e}")
        return self._fallback_score(text)

    def _fallback_score(self, text):
        score = 40.0
        if self.extract_email(text):
            score += 5
        if self.extract_phone(text):
            score += 5
        skills = self.extract_skills(text)
        score += min(20, len(skills) * 2)
        edu = self.extract_education(text)
        if edu:
            score += 10
        certs = self.extract_certifications(text)
        if certs:
            score += 5
        text_lower = text.lower()
        if any(kw in text_lower for kw in ['experience', 'worked', 'employed', 'position']):
            score += 10
        if len(text.split()) > 300:
            score += 5
        return min(100.0, score)

    def compute_skill_match(self, candidate_skills, job_required_skills):
        if not job_required_skills:
            return 0.0
        required = [s.lower().strip() for s in job_required_skills]
        candidate = [s.lower().strip() for s in candidate_skills]
        matched = sum(1 for r in required if any(r in c or c in r for c in candidate))
        return round((matched / len(required)) * 100, 1)

    def recommend_jobs(self, candidate_skills, all_jobs):
        recommendations = []
        for job in all_jobs:
            try:
                req_skills = json.loads(job.required_skills) if job.required_skills else []
            except Exception:
                req_skills = [s.strip() for s in job.required_skills.split(',')]
            match_pct = self.compute_skill_match(candidate_skills, req_skills)
            if match_pct > 0:
                recommendations.append({'title': job.title, 'id': job.id, 'match': match_pct})
        recommendations.sort(key=lambda x: x['match'], reverse=True)
        return recommendations[:5]

    def parse_resume(self, filepath, file_ext, job_description='', all_jobs=None):
        text = self.extract_text(filepath, file_ext)
        if not text.strip():
            return None, "Could not extract text from the uploaded file."

        name = self.extract_name(text)
        email = self.extract_email(text)
        phone = self.extract_phone(text)
        skills = self.extract_skills(text)
        education = self.extract_education(text)
        certifications = self.extract_certifications(text)
        work_summary = self.generate_work_experience_summary(text)
        score = self.score_resume(text, job_description)

        req_skills = []
        if job_description:
            req_skills = self.extract_skills(job_description)
        skill_match = self.compute_skill_match(skills, req_skills) if req_skills else 0.0

        recommended = []
        if all_jobs:
            recommended = self.recommend_jobs(skills, all_jobs)

        status = (
            'Highly Qualified' if score >= 80 else
            'Qualified' if score >= 60 else
            'Partially Qualified' if score >= 40 else
            'Not Qualified'
        )

        result = {
            'name': name,
            'email': email,
            'phone': phone,
            'skills': skills,
            'education': education,
            'certifications': certifications,
            'work_experience_summary': work_summary,
            'resume_score': score,
            'skill_match_percentage': skill_match,
            'recommended_jobs': recommended,
            'candidate_status': status,
            'extracted_text': text,
        }
        return result, None


_parser_instance = None


def get_parser():
    global _parser_instance
    if _parser_instance is None:
        api_key = os.environ.get('COHERE_API_KEY', '')
        _parser_instance = ResumeParser(cohere_api_key=api_key)
    return _parser_instance
