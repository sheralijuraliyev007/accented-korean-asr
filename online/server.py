"""Online voice recorder. One shared link; speaker numbers are given automatically.

Run from the main project folder:   python3 online/server.py
Delete one speaker's data:          python3 online/server.py --delete UZ03

It listens only on this machine. A web server with HTTPS must stand in front of it.
"""
import csv
import hashlib
import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---- Settings (change them with environment variables) ----
PORT = int(os.environ.get("PORT", 8090))
DATA = os.environ.get("DATA_DIR", os.path.join(ROOT, "data", "online"))
LINK_KEY = os.environ.get("LINK_KEY", "")                # secret part of the shared link
TAKES = int(os.environ.get("TAKES", 2))                  # readings per sentence
TEST_SENTENCES = int(os.environ.get("TEST_SENTENCES", 4))  # TT speakers read only these, once
MAX_PER_GROUP = int(os.environ.get("MAX_PER_GROUP", 60))
MIN_FREE_MB = int(os.environ.get("MIN_FREE_MB", 1000))   # stop before the disk is full

AUDIO = os.path.join(DATA, "recordings")
DB = os.path.join(DATA, "speakers.db")
MAX_BYTES = 1_500_000                                    # about 45 seconds at 16 kHz

LANGUAGES = ["Uzbek", "Korean", "Russian", "Tajik", "Karakalpak", "Kazakh", "Kyrgyz", "Turkmen",
             "Chinese", "Vietnamese", "Mongolian", "Nepali", "Thai", "Indonesian", "Khmer",
             "Burmese", "Bengali", "Sinhala", "Urdu", "Hindi", "Filipino", "English", "Other"]

# The native language decides the speaker group. Every other language becomes OT.
GROUPS = {"Uzbek": "UZ", "Korean": "KR"}

# Fixed answers only. Do not rename them after recording starts.
OPTIONS = {
    "native_language": LANGUAGES,
    "country": ["Uzbekistan", "South Korea", "Russia", "Kazakhstan", "Kyrgyzstan", "Tajikistan",
                "Turkmenistan", "China", "Vietnam", "Mongolia", "Nepal", "Thailand", "Indonesia",
                "Cambodia", "Myanmar", "Bangladesh", "Sri Lanka", "Pakistan", "India",
                "Philippines", "United States", "Other"],
    "korean_level": ["Beginner", "Intermediate", "Advanced", "Native", "Prefer not to say"],
    "time_in_korea": ["Never lived there", "Less than 6 months", "6-12 months", "1-3 years",
                      "3-5 years", "More than 5 years", "Prefer not to say"],
    "age_group": ["18-29", "30-39", "40-49", "50+"],
    "gender": ["Female", "Male", "Other", "Prefer not to say"],
    "device": ["Phone", "Laptop or computer", "Tablet"],
    "microphone": ["Built-in microphone", "Wired headset", "Wireless headset", "Other"],
    "home_languages": LANGUAGES + ["Prefer not to say"],
}
FIELDS = list(OPTIONS)
lock = threading.Lock()
recent_joins = []


def load_sentences():
    with open(os.path.join(ROOT, "prompts", "sentences.csv"), encoding="utf-8-sig") as f:
        return [{"id": r["id"], "pair": r["pair"], "text": r["text"]} for r in csv.DictReader(f)]


def load_consent():
    with open(os.path.join(HERE, "consent.json"), encoding="utf-8") as f:
        consent = json.load(f)
    # Real recording opens only when the number, Uzbek and Korean texts are filled in.
    # Another language is offered only if its own approved text is filled in.
    filled = {k for k, v in consent.items() if str(v).strip() and "[" not in str(v)}
    consent["ready"] = {"approval_number", "uz", "ko"} <= filled
    consent["languages"] = [x for x in ("uz", "ru", "ko", "en") if x in filled or not consent["ready"]]
    return consent


def database():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def prepare():
    os.makedirs(AUDIO, exist_ok=True)
    os.chmod(DATA, 0o700)
    with database() as db:
        db.execute(f"""CREATE TABLE IF NOT EXISTS speakers (
            code TEXT PRIMARY KEY, token TEXT UNIQUE, joined TEXT, consent_version TEXT,
            withdrawn INTEGER DEFAULT 0, {", ".join(f + " TEXT" for f in FIELDS)})""")
        have = {row["name"] for row in db.execute("PRAGMA table_info(speakers)")}
        for field in FIELDS:                        # add questions that are new since last time
            if field not in have:
                db.execute(f"ALTER TABLE speakers ADD COLUMN {field} TEXT DEFAULT ''")


def hashed(token):
    return hashlib.sha256(token.encode()).hexdigest()


def free_mb():
    return shutil.disk_usage(DATA).free // 1_000_000


def write_csv():
    """speakers.csv is a readable copy without the secret tokens."""
    with database() as db:
        rows = [dict(r) for r in db.execute("SELECT * FROM speakers WHERE withdrawn=0 ORDER BY code")]
    with open(os.path.join(DATA, "speakers.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, ["speaker", "joined", "consent_version"] + FIELDS,
                                extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            r["speaker"] = r["code"]
            writer.writerow(r)


def add_speaker(group, answers, consent_version):
    """Find the next free number. A deleted speaker's number is never used again."""
    with lock, database() as db:
        codes = [r["code"] for r in db.execute("SELECT code FROM speakers WHERE code LIKE ?", (group + "%",))]
        number = max([int(c[2:]) for c in codes], default=0) + 1
        if number > MAX_PER_GROUP:
            return None, None
        code, token = f"{group}{number:02d}", secrets.token_urlsafe(24)
        columns = ["code", "token", "joined", "consent_version"] + FIELDS
        values = [code, hashed(token), time.strftime("%Y-%m-%d"), consent_version]
        values += [answers[f] for f in FIELDS]
        db.execute(f"INSERT INTO speakers ({','.join(columns)}) VALUES ({','.join('?' * len(columns))})", values)
    write_csv()
    return code, token


def delete_speaker(code):
    """Remove the recordings and answers. Keep only the used number."""
    with lock:
        for name in os.listdir(AUDIO):
            if name.startswith(code + "_"):
                os.remove(os.path.join(AUDIO, name))
        with database() as db:
            blank = ", ".join(f + "=''" for f in FIELDS)
            found = db.execute(f"UPDATE speakers SET withdrawn=1, token=NULL, {blank} WHERE code=?", (code,)).rowcount
    write_csv()
    return found > 0


def check_answers(info):
    """Return clean answers, or None if something is missing or not in OPTIONS."""
    clean = {}
    for field, allowed in OPTIONS.items():
        chosen = info.get(field)
        chosen = chosen if isinstance(chosen, list) else [chosen]
        if field != "home_languages" and len(chosen) != 1:
            return None
        if not chosen or any(c not in allowed for c in chosen):
            return None
        clean[field] = "|".join(a for a in allowed if a in chosen)
    return clean


def done_files(code):
    done = []
    for name in os.listdir(AUDIO):
        match = re.fullmatch(code + r"_(\d+)_(\d+)\.wav", name)
        if match:
            done.append(f"{int(match[1])}_{int(match[2])}")
    return done


class Handler(BaseHTTPRequestHandler):
    timeout = 60

    def reply(self, data, status=200, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        for key, value in {"Content-Type": kind + "; charset=utf-8", "Content-Length": str(len(body)),
                           "Cache-Control": "no-store", "X-Robots-Tag": "noindex", "X-Frame-Options": "DENY",
                           "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff"}.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def key_ok(self):
        return secrets.compare_digest(self.headers.get("X-Key", "").encode(), LINK_KEY.encode())

    def speaker(self):
        token = self.headers.get("X-Token", "")
        if not token:
            return None
        with database() as db:
            row = db.execute("SELECT code FROM speakers WHERE token=? AND withdrawn=0", (hashed(token),)).fetchone()
        return row["code"] if row else None

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.reply(f.read(), kind="text/html")
        if not self.key_ok():
            return self.reply({"error": "link"}, 403)
        if path == "/api/start":
            return self.reply({"options": OPTIONS, "consent": load_consent(), "takes": TAKES})
        if path == "/api/me":
            code = self.speaker()
            if not code:
                return self.reply({"error": "unknown"}, 401)
            sentences, takes = load_sentences(), TAKES
            if code.startswith("TT"):               # a short check, not the real study
                sentences, takes = sentences[:TEST_SENTENCES], 1
            return self.reply({"code": code, "sentences": sentences, "done": done_files(code), "takes": takes})
        self.reply({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            size = -1
        if not 0 <= size <= MAX_BYTES or not self.key_ok():
            self.close_connection = True
            return self.reply({"error": "link"}, 403)
        body = self.rfile.read(size)

        if url.path == "/api/join":
            return self.join(body)
        code = self.speaker()
        if not code:
            return self.reply({"error": "unknown"}, 401)
        if url.path == "/api/recording":
            return self.save(code, parse_qs(url.query), body)
        if url.path == "/api/withdraw":
            delete_speaker(code)
            return self.reply({"ok": True})
        self.reply({"error": "not found"}, 404)

    def join(self, body):
        try:
            info = json.loads(body)
            answers = check_answers(info)
        except (ValueError, AttributeError, TypeError):
            return self.reply({"error": "answers"}, 400)
        consent = load_consent()
        if answers is None or info.get("consent") is not True:
            return self.reply({"error": "answers"}, 400)
        if info.get("test") is True or not consent["ready"]:
            group = "TT"
        else:
            group = GROUPS.get(answers["native_language"], "OT")
        with lock:                                  # at most 20 new people per minute
            now = time.time()
            recent_joins[:] = [t for t in recent_joins if now - t < 60]
            if len(recent_joins) >= 20:
                return self.reply({"error": "busy"}, 429)
            recent_joins.append(now)
        if free_mb() < MIN_FREE_MB:
            return self.reply({"error": "full"}, 507)
        code, token = add_speaker(group, answers, consent["version"])
        if not code:
            return self.reply({"error": "full"}, 507)
        print("New speaker", code, flush=True)
        self.reply({"code": code, "token": token})

    def save(self, code, query, body):
        sentence, take = query.get("id", [""])[0], query.get("take", [""])[0]
        known = {s["id"] for s in load_sentences()}
        if sentence not in known or take not in [str(i + 1) for i in range(TAKES)]:
            return self.reply({"error": "recording"}, 400)
        if len(body) < 1000 or body[:4] != b"RIFF" or body[8:12] != b"WAVE":
            return self.reply({"error": "recording"}, 400)
        if free_mb() < MIN_FREE_MB:
            return self.reply({"error": "full"}, 507)
        final = os.path.join(AUDIO, f"{code}_{int(sentence):02d}_{take}.wav")
        part = f"{final}.{secrets.token_hex(4)}.part"
        with open(part, "wb") as f:                 # never leave a half-written .wav
            f.write(body)
        with lock:
            os.replace(part, final)
        self.reply({"ok": True})

    def log_message(self, *args):
        pass                                        # do not store visitors' IP addresses


if __name__ == "__main__":
    prepare()
    if len(sys.argv) == 3 and sys.argv[1] == "--delete":
        print("Deleted" if delete_speaker(sys.argv[2]) else "No such speaker")
        raise SystemExit
    if len(LINK_KEY) < 12:
        raise SystemExit("Set LINK_KEY to a secret of at least 12 characters first.")
    print(f"Listening on 127.0.0.1:{PORT} | free space {free_mb()} MB | "
          f"real speakers {'OPEN' if load_consent()['ready'] else 'CLOSED (test only)'}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
