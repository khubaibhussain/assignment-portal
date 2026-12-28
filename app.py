import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, render_template, request, flash, redirect, url_for, jsonify

app = Flask(__name__)
app.secrettttt_key = os.environ.get('SECRET_KEY', 'super_secret_key')


def get_data_dir():
    default_dir = Path(__file__).resolve().parent / 'data'
    raw = os.environ.get('DATA_DIR', '').strip()
    return Path(raw) if raw else default_dir


def get_data_file():
    return get_data_dir() / 'submissions.json'


def load_submissions():
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    data_file = get_data_file()
    if not data_file.exists():
        return []
    with data_file.open('r', encoding='utf-8') as f:
        return json.load(f)


def save_submissions(items):
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    data_file = get_data_file()
    fd, tmp_name = tempfile.mkstemp(dir=data_dir, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=2)
        os.replace(tmp_name, data_file)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def is_valid_url(u):
    """URL validation to ensure proper scheme and domain syntax."""
    if not u:
        return False
    p = urlparse(u)
    return p.scheme in ('http', 'https') and bool(p.netloc) and '.' in p.netloc


@app.route('/health', methods=['GET'])
def health():
    try:
        data_dir = get_data_dir()
        data_dir.mkdir(parents=True, exist_ok=True)
        return jsonify({'status': 'ok'}), 200
    except OSError as exc:
        return jsonify({'status': 'error', 'detail': str(exc)}), 500


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        reg_no = (request.form.get('reg_no') or '').strip()
        title = (request.form.get('title') or '').strip()
        url = (request.form.get('url') or '').strip()

        if not name or not reg_no or not title or not url:
            flash('Error: Tamam fields fill karna zaroori hai!', 'error')
            return redirect(url_for('index'))

        if not is_valid_url(url):
            flash('Error: Invalid submission URL.', 'error')
            return redirect(url_for('index'))

        submissions = load_submissions()
        submissions.append({
            'name': name,
            'reg_no': reg_no,
            'title': title,
            'url': url,
        })
        save_submissions(submissions)
        flash('Success: Assignment submit ho gaya!', 'success')
        return redirect(url_for('index'))

    return render_template('index.html', submissions=load_submissions())


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=False)