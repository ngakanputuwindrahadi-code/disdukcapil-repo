# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from dotenv import load_dotenv
import os, json, re, io
import qrcode

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('APP_SECRET', 'dummy-secret-key')
ADMIN_KEY = os.environ.get('ADMIN_KEY', 'admin123')
CONTENT_PATH = os.path.join(os.path.dirname(__file__), 'content.json')
ID_PATTERN = re.compile(r'^[A-Za-z0-9_\-]+$')

def load_content():
    if not os.path.exists(CONTENT_PATH):
        return {}
    with open(CONTENT_PATH, 'r', encoding='utf-8') as f:
        try:
            return json.load(f)
        except Exception:
            return {}

def save_content(data):
    with open(CONTENT_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def qr_payload_for(kode_id):
    content = load_content()
    page = content.get('pindai', {}).get(kode_id, {})
    payload = page.get('qr_payload')
    if payload:
        return payload
    base_url = os.environ.get('BASE_URL', '')
    if base_url:
        return f"{base_url}/Terpusat/Pindai/{kode_id}/"
    return f"/Terpusat/Pindai/{kode_id}/"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/Terpusat/Pindai/<kode_id>/')
def pindai(kode_id):
    if not ID_PATTERN.match(kode_id):
        flash('Format ID tidak valid', 'error')
        return redirect(url_for('index'))
    content = load_content()
    page = content.get('pindai', {}).get(kode_id)
    if not page:
        page = {
            'title': 'Halaman Pindai (Dummy)',
            'subtitle': f'ID: {kode_id}',
            'description': 'Ini adalah dummy page yang dapat diedit melalui halaman admin.',
            'badge': 'STATUS: DIVERIFIKASI',
            'qr_text': 'Contoh QR/Barcode',
            'qr_payload': '',
            'details': {},
            'links': [
                {'text': 'Unduh PDF (contoh)', 'href': '#'},
                {'text': 'Petunjuk Layanan', 'href': '#'}
            ]
        }
    return render_template('pindai.html', page=page, kode_id=kode_id)

@app.route('/admin/pindai/<kode_id>/', methods=['GET', 'POST'])
def admin_pindai(kode_id):
    if not ID_PATTERN.match(kode_id):
        flash('Format ID tidak valid', 'error')
        return redirect(url_for('index'))
    key = request.args.get('key') or request.form.get('key')
    if key != ADMIN_KEY:
        flash('Kunci admin salah. Tambahkan ?key=ADMIN_KEY di URL atau isi di form.', 'error')
        return render_template('auth_required.html')
    content = load_content()
    if request.method == 'POST':
        payload = {
            'title': request.form.get('title') or 'Halaman Pindai (Dummy)',
            'subtitle': request.form.get('subtitle') or f'ID: {kode_id}',
            'description': request.form.get('description') or 'Ini adalah dummy page.',
            'badge': request.form.get('badge') or 'STATUS: DIVERIFIKASI',
            'qr_text': request.form.get('qr_text') or 'Contoh QR/Barcode',
            'qr_payload': request.form.get('qr_payload', ''),
            'details': {
                'Nama Suami': request.form.get('nama_suami', ''),
                'Nama Istri': request.form.get('nama_istri', ''),
                'Tanggal Lapor': request.form.get('tanggal_lapor', ''),
                'Daerah': request.form.get('daerah', ''),
                'Tgl Penandatanganan': request.form.get('tgl_ttd', ''),
            },
            'links': []
        }
        for i in range(1, 6):
            lt = request.form.get(f'link_text_{i}')
            lh = request.form.get(f'link_href_{i}')
            if lt and lh:
                payload['links'].append({'text': lt, 'href': lh})
        content.setdefault('pindai', {})[kode_id] = payload
        save_content(content)
        flash('Konten berhasil disimpan', 'success')
        return redirect(url_for('pindai', kode_id=kode_id))
    page = content.get('pindai', {}).get(kode_id, {})
    return render_template('admin_pindai.html', page=page, kode_id=kode_id, admin_key=key)

@app.route('/api/pindai/<kode_id>', methods=['GET'])
def api_get_pindai(kode_id):
    content = load_content()
    return jsonify(content.get('pindai', {}).get(kode_id, {}))

@app.route('/qr/<kode_id>.png')
def qr_image(kode_id):
    if not ID_PATTERN.match(kode_id):
        return jsonify({'error':'invalid id'}), 400
    payload = qr_payload_for(kode_id)
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
