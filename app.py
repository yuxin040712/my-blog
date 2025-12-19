
import os
import re

import sqlite3

from datetime import datetime
DB_PATH = os.path.join("data", "blog.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 让查询结果可以像 dict 一样用
    return conn

from flask import Flask, render_template, abort, request
from markupsafe import Markup, escape

app = Flask(__name__)

EMOTES_DIR = os.path.join(app.static_folder, "emotes")

def get_emote_set():
    try:
        return {
            os.path.splitext(f)[0]
            for f in os.listdir(EMOTES_DIR)
            if f.lower().endswith(".png")
        }
    except FileNotFoundError:
        return set()

EMOTE_SET = get_emote_set()

_emote_pat = re.compile(r"\[e:([a-zA-Z0-9_\-]+)\]")

def render_emotes(text: str) -> Markup:
    if not text:
        return Markup("")

    safe = escape(text).replace("\n", "<br>")


    def get_emote_names():
        return sorted(EMOTE_SET)
    

    def repl(m):
        name = m.group(1)
        if name in EMOTE_SET:
            return (
                f'<img class="emote" '
                f'src="/static/emotes/{name}.png" '
                f'alt="{name}">'
            )
        return m.group(0)

    return Markup(_emote_pat.sub(repl, safe))

app.jinja_env.filters["emotes"] = render_emotes





DATA_DIR = "data"
POSTS_FILE = os.path.join(DATA_DIR, "posts.json")
COMMENTS_FILE = os.path.join(DATA_DIR, "comments.json")

def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path, obj):
    ensure_data_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

POSTS = [
    
]
from datetime import datetime



from flask import redirect, url_for

SITE_COMMENTS = []  # [{'nickname':..., 'content':..., 'created_at':...}, ...]
ensure_data_dir()
POSTS = load_json(POSTS_FILE, POSTS)
SITE_COMMENTS = load_json(COMMENTS_FILE, [])



@app.get("/")
def index():
    q = (request.args.get("q") or "").strip()

    conn = get_db()
    cur = conn.cursor()

    if q:
        like = f"%{q}%"
        cur.execute("""
            SELECT * FROM posts
            WHERE title LIKE ? OR summary LIKE ?
            ORDER BY id DESC
        """, (like, like))
    else:
        cur.execute("""
            SELECT * FROM posts
            ORDER BY id DESC
        """)

    posts = cur.fetchall()

    cur.execute("""
        SELECT * FROM comments
        ORDER BY id DESC
    """)
    comments = cur.fetchall()

    conn.close()

    return render_template(
        "index.html",
        posts=posts,
        q=q,
        comments=comments,
        emote_names=sorted(EMOTE_SET),
    )




from datetime import datetime
from flask import redirect, url_for

@app.route("/new", methods=["GET", "POST"])
def new_post():
    if request.method == "GET":
        return render_template(
    "new.html",
    emote_names=sorted(EMOTE_SET)
)

    # POST：提交文章
    title = (request.form.get("title") or "").strip()[:60]
    summary = (request.form.get("summary") or "").strip()[:120]
    content = (request.form.get("content") or "").strip()[:5000]

    if not title or not content:
        # 简单兜底：必填项没写就回到页面（你也可以做 flash 提示，后面再加）
        return render_template(
            "new.html",                   
            error="标题和正文是必填的。", 
            title=title, 
            summary=summary, 
            content=content, 
            emote_names=sorted(EMOTE_SET))

    

    # 没填简介就自动截正文前一段
    if not summary:
        summary = content.replace("\n", " ")[:60] + ("..." if len(content) > 60 else "")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
      INSERT INTO posts (title, summary, content, created_at)
      VALUES (?, ?, ?, ?)
    """, (title, summary, content, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()

    return redirect(url_for("post_detail", post_id=new_id))







@app.get("/post/<int:post_id>")
def post_detail(post_id: int):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    post = cur.fetchone()
    conn.close()

    if not post:
        abort(404)

    return render_template("detail.html", post=post)



@app.post("/comment")
def add_site_comment():
    nickname = (request.form.get("nickname") or "匿名").strip()[:20]
    content = (request.form.get("content") or "").strip()[:300]

    if content:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
          INSERT INTO comments (nickname, content, created_at)
          VALUES (?, ?, ?)
        """, (nickname, content, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()

    return redirect(url_for("index") + "#comments")


    

@app.post("/post/<int:post_id>/delete")
def delete_post(post_id: int):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("index"))




if __name__ == "__main__":
    app.run(debug=True)