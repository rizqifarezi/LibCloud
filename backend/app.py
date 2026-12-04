import os
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

app = Flask(__name__, template_folder='../frontend')
CORS(
    app,
    resources={
        r'/api/*': {
            'origins': os.environ.get(
                'CORS_ORIGINS',
                'http://localhost:5000,http://127.0.0.1:5000',
            ).split(',')
        }
    },
)

# ---------------------------------------------------------------------------
# Constants & In-memory storage / seed data
# ---------------------------------------------------------------------------

DEFAULT_PRODI = 'S1 PJJ Informatika'
ROLE_MAHASISWA = 'Mahasiswa'
ROLE_DOSEN = 'Dosen'
STATUS_AKTIF = 'Aktif'
STATUS_NONAKTIF = 'Nonaktif'
STATUS_DIPINJAM = 'Dipinjam'
STATUS_DIKEMBALIKAN = 'Dikembalikan'
DEFAULT_SEED_KEY = os.environ.get('LIBCLOUD_SEED_KEY', 'password123')

book_counter = 2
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

member_counter = 3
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
        'nama': 'M. Rizqi Farezi',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'rizqi@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
    {
        'id': 'MB-003',
        'nim_nip': '103042400099',
        'nama': 'Maulika F.',
        'prodi': DEFAULT_PRODI,
        'role': ROLE_MAHASISWA,
        'email': 'maulika@student.telkomuniversity.ac.id',
        'status': STATUS_AKTIF,
    },
]

users = [
    {
        'member_id': 'MB-001',
        'nim_nip': '103042400012',
        'nama': 'Ringo Noer Junaedy',
        'email': 'ringo@student.telkomuniversity.ac.id',
        'password': DEFAULT_SEED_KEY,
    },
    {
        'member_id': 'MB-002',
        'nim_nip': '103042580015',
        'nama': 'M. Rizqi Farezi',
        'email': 'rizqi@student.telkomuniversity.ac.id',
        'password': DEFAULT_SEED_KEY,
    },
    {
        'member_id': 'MB-003',
        'nim_nip': '103042400099',
        'nama': 'Maulika F.',
        'email': 'maulika@student.telkomuniversity.ac.id',
        'password': DEFAULT_SEED_KEY,
    },
]

borrowing_counter = 2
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
        'member_name_fallback': 'Maulika F.',
        'book_title_fallback': 'Intro to Algorithms',
        'book_rak_fallback': 'IF-A1',
    },
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_book(book_id):
    return next((b for b in books if b['id'] == book_id), None)


def find_member(member_id):
    return next((m for m in members if m['id'] == member_id), None)


def find_borrowing(borrowing_id):
    return next((br for br in borrowings if br['id'] == borrowing_id), None)


def enrich_borrowing(record):
    member = find_member(record['member_id'])
    book = find_book(record['book_id'])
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
    return jsonify({'status': 'ok', 'message': 'AWS EC2 Connected'}), 200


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
            u for u in users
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
    global member_counter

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

    duplicate = any(
        u['email'].lower() == email.lower() or u['nim_nip'].lower() == nim_nip.lower()
        for u in users
    ) or any(
        m['email'].lower() == email.lower() or m['nim_nip'].lower() == nim_nip.lower()
        for m in members
    )
    if duplicate:
        return jsonify({'error': 'Email atau NIM/NIP sudah terdaftar.'}), 409

    member_counter += 1
    new_member_id = f'MB-{member_counter:03d}'

    new_member = {
        'id': new_member_id,
        'nim_nip': nim_nip,
        'nama': nama,
        'prodi': prodi,
        'role': ROLE_MAHASISWA,
        'email': email,
        'status': STATUS_AKTIF,
    }
    members.append(new_member)

    users.append({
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
    return jsonify(books), 200


@app.route('/api/books', methods=['POST'])
def create_book():
    global book_counter

    data = request.get_json(silent=True) or {}
    isbn = str(data.get('isbn', '')).strip()
    judul = str(data.get('judul', '')).strip()
    penulis = str(data.get('penulis', '')).strip()
    kategori = str(data.get('kategori', '')).strip()
    rak = str(data.get('rak', '')).strip()
    stok = parse_non_negative_int(data.get('stok'))

    if not all([isbn, judul, penulis, kategori, rak]) or stok is None:
        return jsonify({'error': 'Semua field buku wajib diisi dan stok harus bilangan >= 0.'}), 400

    book_counter += 1
    new_book = {
        'id': f'BK-{book_counter:03d}',
        'isbn': isbn,
        'judul': judul,
        'penulis': penulis,
        'kategori': kategori,
        'rak': rak,
        'stok': stok,
    }
    books.append(new_book)
    return jsonify(new_book), 201


@app.route('/api/books/<book_id>', methods=['PUT'])
def update_book(book_id):
    book = find_book(book_id)
    if not book:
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

    book.update({
        'isbn': isbn,
        'judul': judul,
        'penulis': penulis,
        'kategori': kategori,
        'rak': rak,
        'stok': stok,
    })
    return jsonify(book), 200


@app.route('/api/books/<book_id>', methods=['DELETE'])
def delete_book(book_id):
    book = find_book(book_id)
    if not book:
        return jsonify({'error': f'Buku {book_id} tidak ditemukan.'}), 404

    books.remove(book)
    return jsonify({'message': f'Buku {book_id} berhasil dihapus.'}), 200


# ---------------------------------------------------------------------------
# Members Routes
# ---------------------------------------------------------------------------

@app.route('/api/members', methods=['GET'])
def get_members():
    return jsonify(members), 200


@app.route('/api/members', methods=['POST'])
def create_member():
    global member_counter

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

    member_counter += 1
    new_member = {
        'id': f'MB-{member_counter:03d}',
        'nim_nip': nim_nip,
        'nama': nama,
        'prodi': prodi,
        'role': role,
        'email': email,
        'status': status,
    }
    members.append(new_member)
    return jsonify(new_member), 201


@app.route('/api/members/<member_id>', methods=['PUT'])
def update_member(member_id):
    member = find_member(member_id)
    if not member:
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

    member.update({
        'nim_nip': nim_nip,
        'nama': nama,
        'prodi': prodi,
        'role': role,
        'email': email,
        'status': status,
    })
    return jsonify(member), 200


@app.route('/api/members/<member_id>', methods=['DELETE'])
def delete_member(member_id):
    member = find_member(member_id)
    if not member:
        return jsonify({'error': f'Anggota {member_id} tidak ditemukan.'}), 404

    members.remove(member)
    return jsonify({'message': f'Anggota {member_id} berhasil dihapus.'}), 200


# ---------------------------------------------------------------------------
# Borrowings Routes
# ---------------------------------------------------------------------------

@app.route('/api/borrowings', methods=['GET'])
def get_borrowings():
    return jsonify([enrich_borrowing(br) for br in borrowings]), 200


@app.route('/api/borrowings', methods=['POST'])
def create_borrowing():
    global borrowing_counter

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

    book['stok'] -= 1
    borrowing_counter += 1
    new_borrowing = {
        'id': f'BR-{borrowing_counter:03d}',
        'member_id': member_id,
        'book_id': book_id,
        'tgl_pinjam': tgl_pinjam,
        'jatuh_tempo': jatuh_tempo,
        'status': STATUS_DIPINJAM,
        'member_name_fallback': member['nama'],
        'book_title_fallback': book['judul'],
        'book_rak_fallback': book['rak'],
    }
    borrowings.append(new_borrowing)
    return jsonify(enrich_borrowing(new_borrowing)), 201


@app.route('/api/borrowings/<borrowing_id>/return', methods=['PUT'])
def return_borrowing(borrowing_id):
    record = find_borrowing(borrowing_id)
    if not record:
        return jsonify({'error': f'Data peminjaman {borrowing_id} tidak ditemukan.'}), 404

    if record['status'] == STATUS_DIKEMBALIKAN:
        return jsonify({'error': f'Peminjaman {borrowing_id} sudah dikembalikan.'}), 400

    record['status'] = STATUS_DIKEMBALIKAN
    book = find_book(record['book_id'])
    if book:
        book['stok'] += 1

    return jsonify(enrich_borrowing(record)), 200


@app.route('/api/borrowings/<borrowing_id>', methods=['DELETE'])
def delete_borrowing(borrowing_id):
    record = find_borrowing(borrowing_id)
    if not record:
        return jsonify({'error': f'Data peminjaman {borrowing_id} tidak ditemukan.'}), 404

    borrowings.remove(record)
    return jsonify({'message': f'Data peminjaman {borrowing_id} berhasil dihapus.'}), 200


if __name__ == '__main__':
    is_debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=5000, debug=is_debug)
