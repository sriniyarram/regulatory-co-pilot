import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(ROOT, "static")
DATA_PATH = os.path.join(ROOT, "data", "mock_data.json")


def load_data():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class AppHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self.send_static_file("static/index.html")
            return

        if path.startswith("/api/"):
            self.handle_api(path)
            return

        if path.startswith("/"):
            requested = os.path.join(ROOT, path.lstrip("/"))
            if os.path.isfile(requested):
                self.send_static_file(requested)
                return

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/assistant/query":
            content_length = int(self.headers.get("Content-Length", "0"))
            payload = self.rfile.read(content_length).decode("utf-8") or "{}"
            body = json.loads(payload)
            query_text = (body.get("query") or "").strip()

            answer = self.build_assistant_answer(query_text)
            self.send_json({"answer": answer, "sources": ["EU CRD Clause 3.2", "Internal Policy P-17"]})
            return

        self.send_error(404, "Not Found")

    def handle_api(self, path):
        data = load_data()
        if path == "/api/dashboard":
            self.send_json(data["dashboard"])
        elif path == "/api/regulations":
            self.send_json(data["regulations"])
        elif path.startswith("/api/regulations/"):
            regulation_id = path.split("/")[-1]
            regulation = next((item for item in data["regulations"] if item["id"] == regulation_id), None)
            if regulation:
                self.send_json(regulation)
            else:
                self.send_error(404, "Regulation not found")
        elif path == "/api/gaps":
            self.send_json(data["gaps"])
        elif path == "/api/work-orders":
            self.send_json(data["workOrders"])
        elif path == "/api/audit":
            self.send_json(data["audit"])
        elif path == "/api/assistant/insights":
            self.send_json(data["assistant"])
        else:
            self.send_error(404, "Not Found")

    def build_assistant_answer(self, query_text):
        text = query_text.lower()
        if "work order" in text or "remediation" in text:
            return "I recommend creating a work order for the high-risk gap in capital monitoring and assigning it to the policy owner within 48 hours."
        if "source" in text or "evidence" in text:
            return "The answer is grounded in the uploaded regulation, linked policy clauses, and the latest control mapping record."
        if "risk" in text:
            return "The current highest risk item is the missing ownership evidence for control CR-221."
        return "I can summarize the latest obligations, propose control mappings, or create a work order from the current risk view."

    def send_static_file(self, path):
        absolute_path = os.path.abspath(path)
        content_type, _ = mimetypes.guess_type(absolute_path)
        if not content_type:
            content_type = "application/octet-stream"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        with open(absolute_path, "rb") as file_handle:
            self.wfile.write(file_handle.read())

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def main():
    host = "127.0.0.1"
    port = 8000
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"Regulatory Co-Pilot MVP is running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
