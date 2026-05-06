from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os
import json

db = SQLAlchemy()


def create_app():
    app = Flask(__name__, template_folder='.', static_folder=None)
    from config import Config
    app.config.from_object(Config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)

    @app.template_filter('fromjson')
    def fromjson_filter(value):
        if not value:
            return []
        try:
            return json.loads(value)
        except Exception:
            return [s.strip() for s in value.split(',') if s.strip()]

    @app.template_filter('truncate')
    def truncate_filter(value, length=30, end='…'):
        if not value:
            return ''
        return value if len(value) <= length else value[:length] + end

    from auth import auth_bp
    from candidate import candidate_bp
    from admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(candidate_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()

    return app
