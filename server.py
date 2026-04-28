"""
ATS Dashboard Server — full REST API for the job application dashboard.
Run: python3 server.py
Dashboard: http://localhost:5055
"""
import json
import os
import re
import io
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, unquote

PORT = 8055
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "dashboard_data.json")
APPLICATIONS_DIR = os.path.join(BASE_DIR, "applications")

MIME_TYPES = {
    ".html": "text/html",
    ".css": "text/css",
    ".js": "application/javascript",
    ".json": "application/json",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".md": "text/markdown",
    ".txt": "text/plain",
}


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"version": 1, "jobs": []}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def find_job(data, job_id):
    for job in data["jobs"]:
        if job["id"] == job_id:
            return job
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"  {self.address_string()} — {fmt % args}")

    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, filepath, content_type=None):
        if not os.path.exists(filepath):
            self.send_json(404, {"error": "file not found"})
            return
        ext = os.path.splitext(filepath)[1].lower()
        if not content_type:
            content_type = MIME_TYPES.get(ext, "application/octet-stream")
        with open(filepath, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        # Allow PDF embedding in iframes
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Content-Disposition", "inline")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = unquote(urlparse(self.path).path)

        # Dashboard HTML
        if path == "/" or path == "/index.html":
            self.send_file(os.path.join(BASE_DIR, "ats_dashboard.html"), "text/html; charset=utf-8")
            return

        # Static assets
        if path == "/dashboard.css":
            self.send_file(os.path.join(BASE_DIR, "dashboard.css"), "text/css; charset=utf-8")
            return
        if path == "/dashboard.js":
            self.send_file(os.path.join(BASE_DIR, "dashboard.js"), "application/javascript; charset=utf-8")
            return

        # API: get all jobs
        if path == "/api/jobs":
            data = load_data()
            self.send_json(200, data)
            return

        # Serve uploaded files: /files/applications/...
        if path.startswith("/files/"):
            rel_path = path[7:]  # strip /files/
            abs_path = os.path.join(BASE_DIR, rel_path)
            # Security: ensure path doesn't escape BASE_DIR
            abs_path = os.path.realpath(abs_path)
            if not abs_path.startswith(os.path.realpath(BASE_DIR)):
                self.send_json(403, {"error": "forbidden"})
                return
            self.send_file(abs_path)
            return

        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        path = unquote(urlparse(self.path).path)

        # Route: /api/jobs/:id/approve
        m = re.match(r"^/api/jobs/([^/]+)/approve$", path)
        if m:
            job_id = m.group(1)
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return
            job["status"] = "approved"
            job["approved"] = True
            save_data(data)
            self.send_json(200, {"ok": True, "job": job})
            return

        # Route: /api/jobs/:id/disapprove
        m = re.match(r"^/api/jobs/([^/]+)/disapprove$", path)
        if m:
            job_id = m.group(1)
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return
            job["status"] = "archived"
            job["approved"] = False
            job["archived_at"] = datetime.now().isoformat()
            save_data(data)
            self.send_json(200, {"ok": True, "job": job})
            return

        # Route: /api/jobs/:id/restore
        m = re.match(r"^/api/jobs/([^/]+)/restore$", path)
        if m:
            job_id = m.group(1)
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return
            job["status"] = "active"
            job["approved"] = None
            job["archived_at"] = None
            save_data(data)
            self.send_json(200, {"ok": True, "job": job})
            return

        # Route: /api/jobs/:id/applied
        m = re.match(r"^/api/jobs/([^/]+)/applied$", path)
        if m:
            job_id = m.group(1)
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return
            job["applied"] = not job.get("applied", False)
            save_data(data)
            self.send_json(200, {"ok": True, "job": job})
            return

        # Route: /api/jobs/:id/description
        m = re.match(r"^/api/jobs/([^/]+)/description$", path)
        if m:
            job_id = m.group(1)
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                self.send_json(400, {"error": "invalid json"})
                return
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return
            job["description"] = payload.get("description", "")
            save_data(data)
            self.send_json(200, {"ok": True, "job": job})
            return

        # Route: /api/jobs/:id/upload
        m = re.match(r"^/api/jobs/([^/]+)/upload$", path)
        if m:
            job_id = m.group(1)
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return

            content_type_header = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type_header:
                self.send_json(400, {"error": "expected multipart/form-data"})
                return

            # Parse multipart manually (cgi module removed in Python 3.13)
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)

            # Extract boundary from content type
            boundary = None
            for part in content_type_header.split(";"):
                part = part.strip()
                if part.startswith("boundary="):
                    boundary = part[9:].strip('"')
                    break
            if not boundary:
                self.send_json(400, {"error": "no boundary in content-type"})
                return

            boundary_bytes = boundary.encode()
            parts = body.split(b"--" + boundary_bytes)

            file_type = "resume"
            file_data = None
            original_filename = None

            for part in parts:
                part = part.strip()
                if not part or part == b"--":
                    continue
                # Split headers from body
                header_end = part.find(b"\r\n\r\n")
                if header_end == -1:
                    continue
                headers_raw = part[:header_end].decode("utf-8", errors="replace")
                part_body = part[header_end + 4:]
                # Strip trailing \r\n
                if part_body.endswith(b"\r\n"):
                    part_body = part_body[:-2]

                # Parse Content-Disposition
                name = None
                fname = None
                for hdr_line in headers_raw.split("\r\n"):
                    if "Content-Disposition" in hdr_line:
                        for token in hdr_line.split(";"):
                            token = token.strip()
                            if token.startswith('name="'):
                                name = token[6:].rstrip('"')
                            elif token.startswith('filename="'):
                                fname = token[10:].rstrip('"')

                if name == "type":
                    file_type = part_body.decode("utf-8").strip()
                elif name == "file" and fname:
                    file_data = part_body
                    original_filename = fname

            if file_type not in ("resume", "cover_letter"):
                self.send_json(400, {"error": "type must be 'resume' or 'cover_letter'"})
                return

            if not file_data or not original_filename:
                self.send_json(400, {"error": "no file uploaded"})
                return

            # Save file
            ext = os.path.splitext(original_filename)[1].lower()
            if ext not in (".pdf", ".docx", ".doc", ".md", ".txt"):
                self.send_json(400, {"error": f"unsupported file type: {ext}"})
                return

            job_dir = os.path.join(APPLICATIONS_DIR, job_id)
            os.makedirs(job_dir, exist_ok=True)

            filename = f"{file_type}{ext}"
            filepath = os.path.join(job_dir, filename)

            with open(filepath, "wb") as f:
                f.write(file_data)

            rel_path = f"applications/{job_id}/{filename}"
            job[f"{file_type}_file"] = rel_path
            save_data(data)

            self.send_json(200, {
                "ok": True,
                "file_type": file_type,
                "path": rel_path,
                "filename": original_filename,
            })
            return

        self.send_json(404, {"error": "not found"})

    def do_DELETE(self):
        path = unquote(urlparse(self.path).path)

        # Route: /api/jobs/:id/file/:type
        m = re.match(r"^/api/jobs/([^/]+)/file/(resume|cover_letter)$", path)
        if m:
            job_id = m.group(1)
            file_type = m.group(2)
            data = load_data()
            job = find_job(data, job_id)
            if not job:
                self.send_json(404, {"error": "job not found"})
                return

            rel_path = job.get(f"{file_type}_file")
            if rel_path:
                abs_path = os.path.join(BASE_DIR, rel_path)
                if os.path.exists(abs_path):
                    os.remove(abs_path)

            job[f"{file_type}_file"] = None
            save_data(data)
            self.send_json(200, {"ok": True, "file_type": file_type})
            return

        self.send_json(404, {"error": "not found"})


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Dashboard → http://localhost:{PORT}")
    print("Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
