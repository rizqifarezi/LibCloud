import json
import os
import urllib.error
import urllib.parse
import urllib.request
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, '..', 'frontend')


def load_local_env():
    env_path = os.path.join(BASE_DIR, '..', '.env')
    if not os.path.isfile(env_path):
        return
    with open(env_path, encoding='utf-8') as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)


load_local_env()


def get_cors_origins():
    origins = [
        o.strip()
        for o in os.environ.get(
            'CORS_ORIGINS',
            'http://localhost:5000,http://127.0.0.1:5000',
        ).split(',')
        if o.strip()
    ]
    vercel_url = os.environ.get('VERCEL_URL', '').strip()
    if vercel_url:
        origins.append(f'https://{vercel_url}')
    return origins


app = Flask(__name__, template_folder=TEMPLATE_DIR)
CORS(app, resources={r'/api/*': {'origins': get_cors_origins()}})

# ---------------------------------------------------------------------------
# Constants & In-memory fallback seed data
# ---------------------------------------------------------------------------

DEFAULT_PRODI = 'S1 PJJ Informatika'
ROLE_MAHASISWA = 'Mahasiswa'
ROLE_DOSEN = 'Dosen'
STATUS_AKTIF = 'Aktif'
STATUS_NONAKTIF = 'Nonaktif'
STATUS_DIPINJAM = 'Dipinjam'
STATUS_DIKEMBALIKAN = 'Dikembalikan'
PREFER_RETURN_REP = 'return=representation'

books = [
    {
        'id': 'BK-001',
        'isbn': '978-0262046305',
        'judul': 'Intro to Algorithms',
        'penulis': 'T. Cormen',
        'kategori': 'Algoritma',
        'rak': 'IF-A1',
        'stok': 5,
    },
    {
        'id': 'BK-002',
        'isbn': '978-1449373320',
        'judul': 'Designing Data-Intensive',
        'penulis': 'Martin Kleppmann',
        'kategori': 'Distributed Systems',
        'rak': 'IF-B2',
        'stok': 3,
    },
]

members = [
    {
        'id': 'MB-001',
        'nim_nip': '103042400012',
        'nama': 'Ringo Noer Junaedy',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'ringo@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
    {
        'id': 'MB-002',
        'nim_nip': '103042580015',
        'nama': 'Muhammad Rizqi Farezi',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'rizqi@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
    {
        'id': 'MB-003',
        'nim_nip': '103042400016',
        'nama': 'Maulika Fitriani',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'maulika@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
    {
        'id': 'MB-004',
        'nim_nip': '103042580020',
        'nama': 'Riki Andrian Nugraha',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'riki@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
    {
        'id': 'MB-005',
        'nim_nip': '103042400024',
        'nama': 'Lutfi Nasrullah Aziz',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'lutfi@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
]

users = [
    {
        'member_id': m['id'],
        'nim_nip': m['nim_nip'],
        'nama': m['nama'],
        'email': m['email'],
        'password': m['nim_nip'],
    }
    for m in members
]

borrowings = [
    {
        'id': 'BR-001',
        'member_id': 'MB-001',
        'book_id': 'BK-002',
        'tgl_pinjam': '2026-11-19',
        'jatuh_tempo': '2026-11-26',
        'status': STATUS_DIPINJAM,
        'member_name_fallback': 'Ringo Noer Junaedy',
        'book_title_fallback': 'Designing Data-Intensive',
        'book_rak_fallback': 'IF-B2',
    },
    {
        'id': 'BR-002',
        'member_id': 'MB-003',
        'book_id': 'BK-001',
        'tgl_pinjam': '2026-11-18',
        'jatuh_tempo': '2026-11-25',
        'status': STATUS_DIKEMBALIKAN,
        'member_name_fallback': 'Maulika Fitriani',
        'book_title_fallback': 'Intro to Algorithms',
        'book_rak_fallback': 'IF-A1',
    },
]


# ---------------------------------------------------------------------------
# Supabase PostgREST Data API client (stdlib only)
# ---------------------------------------------------------------------------

def get_supabase_config():
    url = os.environ.get('SUPABASE_URL', '').strip().rstrip('/')
    key = os.environ.get('SUPABASE_SERVICE_KEY', '').strip()
    return url, key


def is_supabase_enabled():
    url, key = get_supabase_config()
    return bool(url and key)


def build_supabase_headers(key, prefer=None):
    headers = {
        'apikey': key,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }
    if not key.startswith('sb_secret_'):
        headers['Authorization'] = f'Bearer {key}'
    if prefer:
        headers['Prefer'] = prefer
    return headers


def supabase_request(method, table, params=None, payload=None, prefer=None):
    base_url, key = get_supabase_config()
    endpoint = f'{base_url}/rest/v1/{table}'
    if params:
        endpoint = f'{endpoint}?{urllib.parse.urlencode(params)}'
    body = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers=build_supabase_headers(key, prefer=prefer),
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode('utf-8')
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'Supabase HTTP {exc.code}: {err_body}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f'Supabase connection error: {exc.reason}') from exc


# ---------------------------------------------------------------------------
# Storage Abstraction (Supabase when configured, otherwise in-memory)
# ---------------------------------------------------------------------------

def generate_next_id(prefix, records, key='id'):
    max_num = 0
    prefix_dash = f'{prefix}-'
    for item in records:
        val = str(item.get(key, ''))
        if val.startswith(prefix_dash):
            suffix = val[len(prefix_dash):]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f'{prefix}-{max_num + 1:03d}'


def list_books():
    if is_supabase_enabled():
        return supabase_request('GET', 'books', params={'select': '*', 'order': 'id.asc'})
    return books


def find_book(book_id):
    if is_supabase_enabled():
        rows = supabase_request('GET', 'books', params={'id': f'eq.{book_id}', 'select': '*'})
        return rows[0] if rows else None
    return next((b for b in books if b['id'] == book_id), None)


def insert_book(record):
    if is_supabase_enabled():
        rows = supabase_request('POST', 'books', payload=record, prefer=PREFER_RETURN_REP)
        return rows[0]
    books.append(record)
    return record


def update_book_record(book_id, fields):
    if is_supabase_enabled():
        rows = supabase_request(
            'PATCH',
            'books',
            params={'id': f'eq.{book_id}'},
            payload=fields,
            prefer=PREFER_RETURN_REP,
        )
        return rows[0] if rows else None
    book = find_book(book_id)
    if book:
        book.update(fields)
    return book


def delete_book_record(book_id):
    if is_supabase_enabled():
        supabase_request('DELETE', 'books', params={'id': f'eq.{book_id}'})
        return True
    book = find_book(book_id)
    if not book:
        return False
    books.remove(book)
    return True


def list_members():
    if is_supabase_enabled():
        return supabase_request('GET', 'members', params={'select': '*', 'order': 'id.asc'})
    return members


def find_member(member_id):
    if is_supabase_enabled():
        rows = supabase_request('GET', 'members', params={'id': f'eq.{member_id}', 'select': '*'})
        return rows[0] if rows else None
    return next((m for m in members if m['id'] == member_id), None)


def insert_member(record):
    if is_supabase_enabled():
        rows = supabase_request('POST', 'members', payload=record, prefer=PREFER_RETURN_REP)
        return rows[0]
    members.append(record)
    return record


def update_member_record(member_id, fields):
    if is_supabase_enabled():
        rows = supabase_request(
            'PATCH',
            'members',
            params={'id': f'eq.{member_id}'},
            payload=fields,
            prefer=PREFER_RETURN_REP,
        )
        return rows[0] if rows else None
    member = find_member(member_id)
    if member:
        member.update(fields)
    return member


def delete_member_record(member_id):
    if is_supabase_enabled():
        supabase_request('DELETE', 'members', params={'id': f'eq.{member_id}'})
        return True
    member = find_member(member_id)
    if not member:
        return False
    members.remove(member)
    return True


def list_users():
    if is_supabase_enabled():
        return supabase_request('GET', 'users', params={'select': '*'})
    return users


def insert_user(record):
    if is_supabase_enabled():
        rows = supabase_request('POST', 'users', payload=record, prefer=PREFER_RETURN_REP)
        return rows[0]
    users.append(record)
    return record


def list_borrowings():
    if is_supabase_enabled():
        return supabase_request('GET', 'borrowings', params={'select': '*', 'order': 'id.asc'})
    return borrowings


def find_borrowing(borrowing_id):
    if is_supabase_enabled():
        rows = supabase_request('GET', 'borrowings', params={'id': f'eq.{borrowing_id}', 'select': '*'})
        return rows[0] if rows else None
    return next((br for br in borrowings if br['id'] == borrowing_id), None)


def insert_borrowing(record):
    if is_supabase_enabled():
        rows = supabase_request('POST', 'borrowings', payload=record, prefer=PREFER_RETURN_REP)
        return rows[0]
    borrowings.append(record)
    return record


def update_borrowing_record(borrowing_id, fields):
    if is_supabase_enabled():
        rows = supabase_request(
            'PATCH',
            'borrowings',
            params={'id': f'eq.{borrowing_id}'},
            payload=fields,
            prefer=PREFER_RETURN_REP,
        )
        return rows[0] if rows else None
    record = find_borrowing(borrowing_id)
    if record:
        record.update(fields)
    return record


def delete_borrowing_record(borrowing_id):
    if is_supabase_enabled():
        supabase_request('DELETE', 'borrowings', params={'id': f'eq.{borrowing_id}'})
        return True
    record = find_borrowing(borrowing_id)
    if not record:
        return False
    borrowings.remove(record)
    return True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def enrich_borrowing(record, member_map=None, book_map=None):
    member = member_map.get(record['member_id']) if member_map is not None else find_member(record['member_id'])
    book = book_map.get(record['book_id']) if book_map is not None else find_book(record['book_id'])
    return {
        'id': record['id'],
        'member_id': record['member_id'],
        'book_id': record['book_id'],
        'member_name': member['nama'] if member else record.get('member_name_fallback', record['member_id']),
        'book_title': book['judul'] if book else record.get('book_title_fallback', record['book_id']),
        'book_rak': book['rak'] if book else record.get('book_rak_fallback', '-'),
        'tgl_pinjam': record['tgl_pinjam'],
        'jatuh_tempo': record['jatuh_tempo'],
        'status': record['status'],
    }


def parse_non_negative_int(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed >= 0 else None


# ---------------------------------------------------------------------------
# Frontend & Health Routes
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'ok',
        'message': 'AWS EC2 Connected',
        'storage': 'supabase' if is_supabase_enabled() else 'memory',
    }), 200


# ---------------------------------------------------------------------------
# Auth Routes
# ---------------------------------------------------------------------------

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    identifier = str(data.get('identifier', '')).strip().lower()
    password = str(data.get('password', ''))

    if not identifier or not password:
        return jsonify({'error': 'Email/NIM dan Password wajib diisi.'}), 400

    matched_user = next(
        (
            u for u in list_users()
            if (u['email'].lower() == identifier or u['nim_nip'].lower() == identifier)
            and u['password'] == password
        ),
        None,
    )
    if not matched_user:
        return jsonify({'error': 'Email/NIM atau Password tidak valid.'}), 401

    return jsonify({
        'message': 'Login berhasil.',
        'user': {
            'member_id': matched_user['member_id'],
            'nim_nip': matched_user['nim_nip'],
            'nama': matched_user['nama'],
            'email': matched_user['email'],
        },
    }), 200


@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    nim_nip = str(data.get('nim_nip', '')).strip()
    nama = str(data.get('nama', '')).strip()
    prodi = str(data.get('prodi', '')).strip()
    email = str(data.get('email', '')).strip()
    password = str(data.get('password', ''))
    confirm_password = str(data.get('confirm_password', ''))

    if not all([nim_nip, nama, prodi, email, password, confirm_password]):
        return jsonify({'error': 'Semua field registrasi wajib diisi.'}), 400

    if password != confirm_password:
        return jsonify({'error': 'Password dan Konfirmasi Password tidak sama.'}), 400

    all_users = list_users()
    all_members = list_members()
    duplicate = any(
        u['email'].lower() == email.lower() or u['nim_nip'].lower() == nim_nip.lower()
        for u in all_users
    ) or any(
        m['email'].lower() == email.lower() or m['nim_nip'].lower() == nim_nip.lower()
        for m in all_members
    )
    if duplicate:
        return jsonify({'error': 'Email atau NIM/NIP sudah terdaftar.'}), 409

    new_member_id = generate_next_id('MB', all_members)
    new_member = insert_member({
        'id': new_member_id,
        'nim_nip': nim_nip,
        'nama': nama,
        'prodi': prodi,
        'role': ROLE_MAHASISWA,
        'email': email,
        'status': STATUS_AKTIF,
    })

    insert_user({
        'member_id': new_member_id,
        'nim_nip': nim_nip,
        'nama': nama,
        'email': email,
        'password': password,
    })

    return jsonify({'message': 'Registrasi berhasil. Silakan login.', 'member': new_member}), 201


# ---------------------------------------------------------------------------
# Books Routes
# ---------------------------------------------------------------------------

@app.route('/api/books', methods=['GET'])
def get_books():
    return jsonify(list_books()), 200


@app.route('/api/books', methods=['POST'])
def create_book():
    data = request.get_json(silent=True) or {}
    isbn = str(data.get('isbn', '')).strip()
    judul = str(data.get('judul', '')).strip()
    penulis = str(data.get('penulis', '')).strip()
    kategori = str(data.get('kategori', '')).strip()
    rak = str(data.get('rak', '')).strip()
    stok = parse_non_negative_int(data.get('stok'))

    if not all([isbn, judul, penulis, kategori, rak]) or stok is None:
        return jsonify({'error': 'Semua field buku wajib diisi dan stok harus bilangan >= 0.'}), 400

    new_book = insert_book({
        'id': generate_next_id('BK', list_books()),
        'isbn': isbn,
        'judul': judul,
        'penulis': penulis,
        'kategori': kategori,
        'rak': rak,
        'stok': stok,
    })
    return jsonify(new_book), 201


@app.route('/api/books/<book_id>', methods=['PUT'])
def update_book(book_id):
    if not find_book(book_id):
        return jsonify({'error': f'Buku {book_id} tidak ditemukan.'}), 404

    data = request.get_json(silent=True) or {}
    isbn = str(data.get('isbn', '')).strip()
    judul = str(data.get('judul', '')).strip()
    penulis = str(data.get('penulis', '')).strip()
    kategori = str(data.get('kategori', '')).strip()
    rak = str(data.get('rak', '')).strip()
    stok = parse_non_negative_int(data.get('stok'))

    if not all([isbn, judul, penulis, kategori, rak]) or stok is None:
        return jsonify({'error': 'Semua field buku wajib diisi dan stok harus bilangan >= 0.'}), 400

    updated = update_book_record(book_id, {
        'isbn': isbn,
        'judul': judul,
        'penulis': penulis,
        'kategori': kategori,
        'rak': rak,
        'stok': stok,
    })
    return jsonify(updated), 200


@app.route('/api/books/<book_id>', methods=['DELETE'])
def delete_book(book_id):
    if not find_book(book_id):
        return jsonify({'error': f'Buku {book_id} tidak ditemukan.'}), 404

    delete_book_record(book_id)
    return jsonify({'message': f'Buku {book_id} berhasil dihapus.'}), 200


# ---------------------------------------------------------------------------
# Members Routes
# ---------------------------------------------------------------------------

@app.route('/api/members', methods=['GET'])
def get_members():
    return jsonify(list_members()), 200


@app.route('/api/members', methods=['POST'])
def create_member():
    data = request.get_json(silent=True) or {}
    nim_nip = str(data.get('nim_nip', '')).strip()
    nama = str(data.get('nama', '')).strip()
    prodi = str(data.get('prodi', '')).strip()
    role = str(data.get('role', '')).strip()
    email = str(data.get('email', '')).strip()
    status = str(data.get('status', '')).strip()

    if not all([nim_nip, nama, prodi, role, email, status]):
        return jsonify({'error': 'Semua field anggota wajib diisi.'}), 400

    if role not in (ROLE_MAHASISWA, ROLE_DOSEN):
        return jsonify({'error': 'Role harus Mahasiswa atau Dosen.'}), 400

    if status not in (STATUS_AKTIF, STATUS_NONAKTIF):
        return jsonify({'error': 'Status harus Aktif atau Nonaktif.'}), 400

    new_member = insert_member({
        'id': generate_next_id('MB', list_members()),
        'nim_nip': nim_nip,
        'nama': nama,
        'prodi': prodi,
        'role': role,
        'email': email,
        'status': status,
    })
    return jsonify(new_member), 201


@app.route('/api/members/<member_id>', methods=['PUT'])
def update_member(member_id):
    if not find_member(member_id):
        return jsonify({'error': f'Anggota {member_id} tidak ditemukan.'}), 404

    data = request.get_json(silent=True) or {}
    nim_nip = str(data.get('nim_nip', '')).strip()
    nama = str(data.get('nama', '')).strip()
    prodi = str(data.get('prodi', '')).strip()
    role = str(data.get('role', '')).strip()
    email = str(data.get('email', '')).strip()
    status = str(data.get('status', '')).strip()

    if not all([nim_nip, nama, prodi, role, email, status]):
        return jsonify({'error': 'Semua field anggota wajib diisi.'}), 400

    if role not in (ROLE_MAHASISWA, ROLE_DOSEN):
        return jsonify({'error': 'Role harus Mahasiswa atau Dosen.'}), 400

    if status not in (STATUS_AKTIF, STATUS_NONAKTIF):
        return jsonify({'error': 'Status harus Aktif atau Nonaktif.'}), 400

    updated = update_member_record(member_id, {
        'nim_nip': nim_nip,
        'nama': nama,
        'prodi': prodi,
        'role': role,
        'email': email,
        'status': status,
    })
    return jsonify(updated), 200


@app.route('/api/members/<member_id>', methods=['DELETE'])
def delete_member(member_id):
    if not find_member(member_id):
        return jsonify({'error': f'Anggota {member_id} tidak ditemukan.'}), 404

    delete_member_record(member_id)
    return jsonify({'message': f'Anggota {member_id} berhasil dihapus.'}), 200


# ---------------------------------------------------------------------------
# Borrowings Routes
# ---------------------------------------------------------------------------

@app.route('/api/borrowings', methods=['GET'])
def get_borrowings():
    member_map = {m['id']: m for m in list_members()}
    book_map = {b['id']: b for b in list_books()}
    return jsonify([enrich_borrowing(br, member_map=member_map, book_map=book_map) for br in list_borrowings()]), 200


@app.route('/api/borrowings', methods=['POST'])
def create_borrowing():
    data = request.get_json(silent=True) or {}
    member_id = str(data.get('member_id', '')).strip()
    book_id = str(data.get('book_id', '')).strip()
    tgl_pinjam = str(data.get('tgl_pinjam', '')).strip()
    jatuh_tempo = str(data.get('jatuh_tempo', '')).strip()

    if not all([member_id, book_id, tgl_pinjam, jatuh_tempo]):
        return jsonify({'error': 'Semua field peminjaman wajib diisi.'}), 400

    member = find_member(member_id)
    if not member:
        return jsonify({'error': f'Anggota {member_id} tidak ditemukan.'}), 404
    if member['status'] != STATUS_AKTIF:
        return jsonify({'error': f'Anggota {member_id} berstatus Nonaktif dan tidak dapat meminjam.'}), 400

    book = find_book(book_id)
    if not book:
        return jsonify({'error': f'Buku {book_id} tidak ditemukan.'}), 404
    if book['stok'] <= 0:
        return jsonify({'error': f'Stok buku {book["judul"]} habis.'}), 400

    update_book_record(book_id, {'stok': book['stok'] - 1})
    new_borrowing = insert_borrowing({
        'id': generate_next_id('BR', list_borrowings()),
        'member_id': member_id,
        'book_id': book_id,
        'tgl_pinjam': tgl_pinjam,
        'jatuh_tempo': jatuh_tempo,
        'status': STATUS_DIPINJAM,
        'member_name_fallback': member['nama'],
        'book_title_fallback': book['judul'],
        'book_rak_fallback': book['rak'],
    })
    return jsonify(enrich_borrowing(new_borrowing)), 201


@app.route('/api/borrowings/<borrowing_id>/return', methods=['PUT'])
def return_borrowing(borrowing_id):
    record = find_borrowing(borrowing_id)
    if not record:
        return jsonify({'error': f'Data peminjaman {borrowing_id} tidak ditemukan.'}), 404

    if record['status'] == STATUS_DIKEMBALIKAN:
        return jsonify({'error': f'Peminjaman {borrowing_id} sudah dikembalikan.'}), 400

    updated = update_borrowing_record(borrowing_id, {'status': STATUS_DIKEMBALIKAN})
    book = find_book(record['book_id'])
    if book:
        update_book_record(record['book_id'], {'stok': book['stok'] + 1})

    return jsonify(enrich_borrowing(updated)), 200


@app.route('/api/borrowings/<borrowing_id>', methods=['DELETE'])
def delete_borrowing(borrowing_id):
    if not find_borrowing(borrowing_id):
        return jsonify({'error': f'Data peminjaman {borrowing_id} tidak ditemukan.'}), 404

    delete_borrowing_record(borrowing_id)
    return jsonify({'message': f'Data peminjaman {borrowing_id} berhasil dihapus.'}), 200


if __name__ == '__main__':
    is_debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', '5000'))
    app.run(host=host, port=port, debug=is_debug)
