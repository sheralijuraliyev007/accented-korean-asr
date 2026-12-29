import csv
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = 8000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "recorder", "index.html")
SENTENCES = os.path.join(ROOT, "prompts", "sentences.csv")
OUT = os.path.join(ROOT, "data", "recordings")      
SPEAKERS = os.path.join(OUT, "speakers.csv")
FIELDS = ["speaker", "korean_level", "home_languages", "time_in_korea",
          "age_group", "gender", "device", "date"]
MAX_BYTES = 20_000_000

OPTIONS = {
    "korean_level": ["Beginner", "Intermediate", "Advanced", "Native", "Prefer not to say"],
    "home_languages": ["Uzbek", "Russian", "Tajik", "Karakalpak", "Kazakh", "Kyrgyz",
                       "Korean", "Other", "Prefer not to say"],
    "time_in_korea": ["Never lived there", "Less than 6 months", "6-12 months", "1-3 years",
                      "3-5 years", "More than 5 years", "Prefer not to say"],
    "age_group": ["18-29", "30-39", "40-49", "50+", "Prefer not to say"],
    "gender": ["Female", "Male", "Other", "Prefer not to say"],
    "device": ["Laptop microphone", "USB microphone", "Headset", "Phone", "Other"],
}


def load_sentences():
    with open(SENTENCES, encoding="utf-8-sig") as f:
        return [{"id": r["id"], "pair": r["pair"], "text": r["text"]}
                for r in csv.DictReader(f)]


def valid_speaker(code):
    
    return re.fullmatch(r"(UZ|KR|TT)\d{2}", code or "") is not None


def bad_answers(info):
    
    bad = []
    for field, allowed in OPTIONS.items():
        answers = [a for a in info.get(field, "").split("|") if a]
        if not answers and not info["speaker"].startswith("TT"):
            bad.append(field)
        elif any(a not in allowed for a in answers):
            bad.append(field)
    return bad


def finished_ids(speaker):
    
    ids = []
    for name in os.listdir(OUT):
        match = re.fullmatch(speaker + r"_(\d+)\.wav", name)
        if match:
            ids.append(str(int(match.group(1))))
    return ids


def save_speaker(info):
    """Add the speaker to speakers.csv, or replace the old line."""
    rows = []
    if os.path.exists(SPEAKERS):
        with open(SPEAKERS, encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["speaker"] != info["speaker"]]
    rows.append({k: str(info.get(k, "")) for k in FIELDS})
    with open(SPEAKERS, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, status=200, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local_only(self):
        return self.headers.get("Host", "").split(":")[0] in ("localhost", "127.0.0.1")

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if not self.local_only():
            return self.reply({"error": "local only"}, 403)
        if url.path == "/":
            with open(PAGE, "rb") as f:
                return self.reply(f.read(), kind="text/html")
        if url.path == "/api/sentences":
            return self.reply(load_sentences())
        if url.path == "/api/options":
            return self.reply(OPTIONS)
        if url.path == "/api/done":
            speaker = query.get("speaker", [""])[0]
            if not valid_speaker(speaker):
                return self.reply({"error": "bad speaker code"}, 400)
            return self.reply(finished_ids(speaker))
        self.reply({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        size = int(self.headers.get("Content-Length") or 0)
        kind = self.headers.get("Content-Type", "")
        if not self.local_only() or size > MAX_BYTES:
            self.close_connection = True
            return self.reply({"error": "refused"}, 403)
        body = self.rfile.read(size)

        if url.path == "/api/speaker" and kind.startswith("application/json"):
            info = json.loads(body)
            if not valid_speaker(info.get("speaker")):
                return self.reply({"error": "bad speaker code"}, 400)
            bad = bad_answers(info)
            if bad:
                return self.reply({"error": "check these answers: " + ", ".join(bad)}, 400)
            save_speaker(info)
            return self.reply({"ok": True})

        if url.path == "/api/recording" and kind.startswith("audio/wav"):
            speaker = query.get("speaker", [""])[0]
            sentence_id = query.get("id", [""])[0]
            known = {s["id"] for s in load_sentences()}
            if not valid_speaker(speaker) or sentence_id not in known or body[:4] != b"RIFF":
                return self.reply({"error": "bad recording"}, 400)
            name = f"{speaker}_{int(sentence_id):02d}.wav"
            with open(os.path.join(OUT, name), "wb") as f:
                f.write(body)
            print("Saved", name)
            return self.reply({"ok": True, "name": name})

        self.reply({"error": "not found"}, 404)

    def log_message(self, *args):
        pass                                        


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print(f"Open http://localhost:{PORT} in Chrome. Press Ctrl+C to stop.")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()