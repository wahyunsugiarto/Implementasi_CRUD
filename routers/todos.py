# ============================================================
# routers/todos.py
# Router untuk fitur Todo: implementasi lengkap CRUD.
#   CREATE → POST /todos/add
#   READ   → GET  /todos
#   UPDATE → GET/POST /todos/{id}/edit  &  POST /todos/{id}/toggle
#   DELETE → POST /todos/{id}/delete
# Pola & gaya kode sengaja mengikuti auth.py dan profile.py.
# ============================================================

from fastapi import APIRouter, Depends, Request, Form, HTTPException, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from models import TodoItem   # ← ambil model TodoItem, bukan User

router = APIRouter()
templates = Jinja2Templates(directory="templates")


# ── LIHAT SEMUA TODO (Read) ────────────────────────────────
@router.get("/todos", response_class=HTMLResponse)
def list_todos(request: Request, db: Session = Depends(get_db),
               uid: str = Cookie(default="")):
    # db.query(TodoItem) → SELECT * FROM todos
    # .order_by(TodoItem.id.desc()) → yang terbaru tampil di atas
    # .all() → ambil SEMUA baris sebagai list (beda dengan .first())
    todos = db.query(TodoItem).order_by(TodoItem.id.desc()).all()

    # uid dikirim ke template supaya link "Kembali ke Profil" tahu tujuannya
    return templates.TemplateResponse(request, "todos.html", {
        "todos": todos,
        "uid": uid
    })


# ── TAMBAH TODO (Create) ───────────────────────────────────
@router.post("/todos/add")
def add_todo(
    request: Request,
    title: str = Form(...),        # Form(...) → wajib diisi
    description: str = Form(""),   # Form("")  → boleh kosong
    db: Session = Depends(get_db)
):
    # Buat objek TodoItem baru.
    # is_done tidak diisi → otomatis False (sesuai default di models.py)
    new_todo = TodoItem(
        title=title,
        description=description
    )

    db.add(new_todo)   # masukkan ke antrian penyimpanan
    db.commit()        # simpan ke database

    # Redirect balik ke daftar, dengan ?added=1 untuk memicu pesan sukses
    return RedirectResponse(url="/todos?added=1", status_code=303)


# ── HALAMAN EDIT TODO (Read untuk mengisi form) ────────────
@router.get("/todos/{todo_id}/edit", response_class=HTMLResponse)
def edit_todo_page(todo_id: int, request: Request, db: Session = Depends(get_db)):
    # Cari 1 todo berdasarkan ID
    todo = db.query(TodoItem).filter(TodoItem.id == todo_id).first()

    if not todo:
        raise HTTPException(status_code=404, detail="Todo tidak ditemukan")

    # Tampilkan form edit, data lama diisi ke dalam form (lihat todo_edit.html)
    return templates.TemplateResponse(request, "todo_edit.html", {
        "todo": todo
    })


# ── SIMPAN EDIT TODO (Update) ──────────────────────────────
@router.post("/todos/{todo_id}/edit")
def edit_todo(
    todo_id: int,
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    # PENTING: checkbox HTML hanya terkirim kalau dicentang.
    # Kalau tidak dicentang, field 'is_done' tidak ada → pakai default False.
    is_done: bool = Form(False),
    db: Session = Depends(get_db)
):
    todo = db.query(TodoItem).filter(TodoItem.id == todo_id).first()

    if not todo:
        raise HTTPException(status_code=404, detail="Todo tidak ditemukan")

    # Ubah atribut objek secara langsung, lalu commit (pola sama seperti edit_profile)
    todo.title = title
    todo.description = description
    todo.is_done = is_done

    db.commit()

    return RedirectResponse(url="/todos?updated=1", status_code=303)


# ── TOGGLE STATUS SELESAI (Update cepat) ───────────────────
# Dipakai oleh tombol ⬜/✅ di halaman daftar.
@router.post("/todos/{todo_id}/toggle")
def toggle_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = db.query(TodoItem).filter(TodoItem.id == todo_id).first()

    if not todo:
        raise HTTPException(status_code=404, detail="Todo tidak ditemukan")

    # Balik nilai boolean: True→False, False→True
    todo.is_done = not todo.is_done
    db.commit()

    return RedirectResponse(url="/todos", status_code=303)


# ── HAPUS TODO (Delete) ────────────────────────────────────
@router.post("/todos/{todo_id}/delete")
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = db.query(TodoItem).filter(TodoItem.id == todo_id).first()

    if not todo:
        raise HTTPException(status_code=404, detail="Todo tidak ditemukan")

    db.delete(todo)   # tandai objek untuk dihapus
    db.commit()       # eksekusi penghapusan di database

    return RedirectResponse(url="/todos?deleted=1", status_code=303)
