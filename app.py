from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy
import os
import json
import time

# --- 1. INISIALISASI APP ---
app = Flask(__name__)
app.secret_key = 'maharatu_secret'

# --- 2. KONFIGURASI DATABASE & UPLOAD ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'maharatu.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db = SQLAlchemy(app)

# --- 3. FILTER JINJA2 ---
@app.template_filter('from_json')
def from_json_filter(value):
    if value:
        try:
            return json.loads(value)
        except:
            return []
    return []

# --- 4. MODEL DATABASE ---

# Tabel untuk testimoni (Project Baru)
class Testimoni(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(100), nullable=True) # Tambah ini
    gambar = db.Column(db.String(200), nullable=False)

# Tabel untuk foto produk (Relasi ke Produk)
class ProdukFoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama_foto = db.Column(db.String(100), nullable=False)
    produk_id = db.Column(db.Integer, db.ForeignKey('produk.id'), nullable=False)

class Produk(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    harga_tiktok = db.Column(db.Integer, nullable=False, default=0)
    harga_shopee = db.Column(db.Integer, nullable=False, default=0)
    harga_pelunasan = db.Column(db.Integer, nullable=False, default=0)
    stok = db.Column(db.Integer, default=0) 
    kategori = db.Column(db.String(50), nullable=False)
    foto = db.Column(db.String(100), nullable=True) 
    deskripsi = db.Column(db.Text, nullable=True) 
    details = db.Column(db.Text, nullable=True)
    fotos = db.relationship('ProdukFoto', backref='produk', cascade="all, delete-orphan", lazy=True)

class HeaderInfo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(50))
    gambar = db.Column(db.String(100))
    tipe_aksi = db.Column(db.String(20))
    isi_konten = db.Column(db.Text)

# --- 5. ROUTES ---

@app.route('/')
def welcome():
    # Mengarahkan ke katalog jika sudah login, jika belum ke login page
    return redirect(url_for('index'))

@app.route('/katalog')
def index():
    try:
        # PERBAIKAN: Gunakan HeaderInfo sesuai nama Class di atas
        headers = HeaderInfo.query.all() 
        produk = Produk.query.all()
        testis = Testimoni.query.all() 
        return render_template('katalog.html', headers=headers, produk=produk, testis=testis)
    except Exception as e:
        print(f"Error detail: {e}") 
        return f"Terjadi kesalahan saat memuat data: {e}"
    
@app.route('/login-admin', methods=['GET', 'POST'])
def login_admin():
    if request.method == 'POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        if user == 'admin' and pw == 'admin123':
            session['admin_logged_in'] = True 
            return redirect(url_for('admin_choice'))
        else:
            flash("Username atau Password salah!")
    return render_template('admin_login.html')

@app.route('/admin-choice')
def admin_choice():
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    return render_template('admin_choice.html')

# --- ROUTES TESTIMONI ---
@app.route('/admin-testimoni', methods=['GET', 'POST'])
def admin_testimoni():
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    
    if request.method == 'POST':
        judul_input = request.form.get('judul_testi') # Ambil input judul
        files = request.files.getlist('testi_fotos')
        for file in files:
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                unique_name = f"testi_{int(time.time())}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
                
                # Simpan dengan judul
                new_testi = Testimoni(gambar=unique_name, judul=judul_input)
                db.session.add(new_testi)
        
        db.session.commit()
        flash("Testimoni berhasil ditambahkan!")
        return redirect(url_for('admin_testimoni'))
    
    testis = Testimoni.query.all()
    return render_template('admin_testimoni.html', testis=testis)

@app.route('/hapus-testimoni/<int:id>')
def hapus_testimoni(id):
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    t = Testimoni.query.get_or_404(id)
    try:
        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], t.gambar))
    except:
        pass
    db.session.delete(t)
    db.session.commit()
    flash("Testimoni berhasil dihapus!")
    return redirect(url_for('admin_testimoni'))

# --- ROUTES HEADER ---
@app.route('/admin-header', methods=['GET', 'POST'])
def admin_header():
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    
    if request.method == 'POST':
        judul = request.form.get('judul')
        tipe = request.form.get('tipe_aksi')
        konten = request.form.get('isi_konten')
        file = request.files.get('gambar')

        if file and file.filename != '':
            filename = f"header_{int(time.time())}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            new_header = HeaderInfo(
                judul=judul,
                gambar=filename,
                tipe_aksi=tipe,
                isi_konten=konten
            )
            db.session.add(new_header)
            db.session.commit()
            flash("Info Header berhasil ditambahkan!")
        return redirect(url_for('admin_header'))

    headers = HeaderInfo.query.all()
    return render_template('admin_header.html', headers=headers)

@app.route('/update-header/<int:id>', methods=['POST'])
def update_header(id):
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    h = HeaderInfo.query.get_or_404(id)
    h.judul = request.form.get('judul')
    h.tipe_aksi = request.form.get('tipe_aksi')
    h.isi_konten = request.form.get('isi_konten')
    
    file = request.files.get('gambar')
    if file and file.filename != '':
        try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], h.gambar))
        except: pass
        filename = f"header_upd_{int(time.time())}_{secure_filename(file.filename)}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        h.gambar = filename
        
    db.session.commit()
    flash("Header berhasil diperbarui!")
    return redirect(url_for('admin_header'))

@app.route('/hapus-header/<int:id>')
def hapus_header(id):
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    h = HeaderInfo.query.get(id)
    if h:
        try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], h.gambar))
        except: pass
        db.session.delete(h)
        db.session.commit()
    return redirect(url_for('admin_header'))

# --- ROUTES PRODUK ---
@app.route('/admin-manage', methods=['GET', 'POST'])
def admin_manage():
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    if request.method == 'POST':
        sku = request.form.get('sku')
        nama = request.form.get('nama_produk')
        h_tiktok = int(request.form.get('harga_tiktok') or 0)
        h_shopee = int(request.form.get('harga_shopee') or 0)
        h_pelunasan = int(request.form.get('harga_pelunasan') or 0)
        stok = int(request.form.get('stok') or 0)
        kategori = request.form.get('kategori')
        deskripsi = request.form.get('deskripsi')
        files = request.files.getlist('fotos')
        
        # Logika hapus produk lama jika SKU sama (Opsional, tergantung kebutuhanmu)
        old = Produk.query.filter_by(sku=sku).first()
        if old:
            db.session.delete(old)
            db.session.commit()

        p_baru = Produk(
            sku=sku, nama=nama, harga_tiktok=h_tiktok,
            harga_shopee=h_shopee, harga_pelunasan=h_pelunasan,
            stok=stok, kategori=kategori,
            deskripsi=deskripsi, details=json.dumps([])
        )
        db.session.add(p_baru)
        db.session.flush()

        if files:
            for idx, file in enumerate(files):
                if file and file.filename != '':
                    filename = f"{sku}_{int(time.time())}_{idx}_{secure_filename(file.filename)}"
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    foto_entry = ProdukFoto(nama_foto=filename, produk_id=p_baru.id)
                    db.session.add(foto_entry)
        
        db.session.commit()
        flash("Produk Berhasil Ditambahkan!")
        return redirect(url_for('admin_manage'))
        
    return render_template('admin_manage.html', produk=Produk.query.all())

@app.route('/edit-produk/<int:id>')
def edit_produk_page(id):
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    p = Produk.query.get_or_404(id)
    return render_template('admin_edit.html', p=p)

@app.route('/update-produk/<int:id>', methods=['POST'])
def update_produk(id):
    p = Produk.query.get_or_404(id)
    p.nama = request.form['nama_produk']
    p.kategori = request.form['kategori']
    p.harga_tiktok = request.form['harga_tiktok']
    p.harga_shopee = request.form['harga_shopee']
    p.harga_pelunasan = request.form['harga_pelunasan']
    p.stok = int(request.form['stok'])
    p.deskripsi = request.form['deskripsi']

    files = request.files.getlist('fotos')
    for file in files:
        if file and file.filename != '':
            filename = f"{int(time.time())}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            foto_baru = ProdukFoto(nama_foto=filename, produk_id=p.id)
            db.session.add(foto_baru)

    db.session.commit()
    return redirect(url_for('admin_manage'))

@app.route('/hapus-foto/<int:foto_id>')
def hapus_foto(foto_id):
    foto = ProdukFoto.query.get_or_404(foto_id)
    p_id = foto.produk_id
    try:
        path = os.path.join(app.config['UPLOAD_FOLDER'], foto.nama_foto)
        if os.path.exists(path): os.remove(path)
    except: pass
    db.session.delete(foto)
    db.session.commit()
    return redirect(url_for('edit_produk_page', id=p_id))

@app.route('/hapus-produk/<int:id>')
def hapus_produk(id):
    if not session.get('admin_logged_in'): return redirect(url_for('login_admin'))
    p = Produk.query.get(id)
    if p:
        for f in p.fotos:
            try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], f.nama_foto))
            except: pass
        db.session.delete(p)
        db.session.commit()
    return redirect(url_for('admin_manage'))

@app.route('/logout-admin')
def logout_admin():
    session.clear()
    return redirect(url_for('login_admin'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all() # Membuat semua tabel (Termasuk Testimoni) otomatis
    app.run(debug=True, port=5000)