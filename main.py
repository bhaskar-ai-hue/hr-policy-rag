import os
import json
import re
import urllib.parse
import urllib.request
import urllib.error
import sys
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler

# Append current directory to sys.path for portable python embed imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import RAG and Agents
from rag_engine import RAGEngine
from agents import SPECIALIST_AGENT_SPECS
from agents.router_agent import RouterAgent
from agent_graph import ChatOrchestrator

PORT = 8000
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POLICIES_DIR = os.path.join(BASE_DIR, "policies")
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Initialise RAG Engine and Agents
rag_engine = RAGEngine(POLICIES_DIR)
router_agent = RouterAgent()

agent_specs = [
    *SPECIALIST_AGENT_SPECS,
    {
        "name": "Base Specialist Agent",
        "category": "general",
        "source_documents": [],
        "escalation_contact": "HR Helpdesk (hr.helpdesk@abc company.com)",
    },
]

chat_orchestrator = ChatOrchestrator(router_agent, agent_specs, rag_engine)

MIME_TYPES = {
    ".html": "text/html",
    ".css": "text/css",
    ".js": "application/javascript",
    ".json": "application/json",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".ico": "image/x-icon",
    ".svg": "image/svg+xml"
}


def check_ollama_available() -> bool:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    try:
        req = urllib.request.Request(f"{host}/api/tags", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=2) as response:
            return 200 <= response.status < 300
    except Exception:
        return False

class HRHTTPRequestHandler(BaseHTTPRequestHandler):

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            # Client disconnected before response fully flushed; ignore noisy socket errors.
            return

    def end_headers(self):
        # Enable CORS for local development
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        # --- API ENDPOINTS ---
        
        # 1. Health Endpoint
        if path == "/api/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            response = {
                "status": "online",
                "indexed_documents": len(rag_engine.chunks)
            }
            self.wfile.write(json.dumps(response).encode("utf-8"))
            return

        # 2. Document Library List Endpoint
        if path == "/api/documents":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            
            policy_files = []
            for chunk in rag_engine.chunks:
                existing = next((f for f in policy_files if f["file_name"] == chunk["file_name"]), None)
                if not existing:
                    policy_files.append({
                        "file_name": chunk["file_name"],
                        "category": chunk["category"],
                        "headings": [chunk["title"]]
                    })
                else:
                    if chunk["title"] not in existing["headings"]:
                        existing["headings"].append(chunk["title"])
            
            self.wfile.write(json.dumps(policy_files).encode("utf-8"))
            return

        # 3. Settings Getter Endpoint
        if path == "/api/settings":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            response = {
                "ollama_host": os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
                "ollama_model": os.environ.get("OLLAMA_MODEL", "llama3.1:8b"),
                "ollama_active": check_ollama_available()
            }
            self.wfile.write(json.dumps(response).encode("utf-8"))
            return

        # 4. Cache Stats Endpoint
        if path == "/api/cache/stats":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            response = chat_orchestrator.response_cache.stats()
            self.wfile.write(json.dumps(response).encode("utf-8"))
            return

        # --- POLICIES FILE SERVER ---
        if path.startswith("/policies/"):
            filename = os.path.basename(path)
            file_path = os.path.join(POLICIES_DIR, filename)
            normalized_path = os.path.normpath(file_path)
            if not normalized_path.startswith(POLICIES_DIR):
                self.send_response(403)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Forbidden: Access restricted.")
                return

            if os.path.exists(normalized_path) and os.path.isfile(normalized_path):
                self.send_response(200)
                ext = os.path.splitext(normalized_path)[1]
                mime_type = "application/pdf" if ext == ".pdf" else MIME_TYPES.get(ext, "application/octet-stream")
                self.send_header("Content-Type", mime_type)
                self.end_headers()
                with open(normalized_path, "rb") as f:
                    self.wfile.write(f.read())
                return
            else:
                self.send_response(404)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Policy file not found.")
                return

        # --- STATIC FILE SERVER ---
        safe_path = "/index.html" if path == "/" else path
        file_path = os.path.join(STATIC_DIR, safe_path.lstrip("/"))

        # Security check: ensure path is within static directory
        normalized_path = os.path.normpath(file_path)
        if not normalized_path.startswith(STATIC_DIR):
            self.send_response(403)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"Forbidden: Access restricted.")
            return

        if os.path.exists(normalized_path) and os.path.isfile(normalized_path):
            self.send_response(200)
            ext = os.path.splitext(normalized_path)[1]
            mime_type = MIME_TYPES.get(ext, "application/octet-stream")
            self.send_header("Content-Type", mime_type)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with open(normalized_path, "rb") as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"File not found.")

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        # Get request payload
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length).decode("utf-8")
        
        # 1. Settings Update Endpoint
        if path == "/api/settings":
            try:
                payload = json.loads(post_data)
                ollama_host = payload.get("ollama_host")
                ollama_model = payload.get("ollama_model")

                if ollama_host is not None:
                    host_value = ollama_host.strip()
                    os.environ["OLLAMA_HOST"] = host_value if host_value else "http://localhost:11434"

                if ollama_model is not None:
                    model_value = ollama_model.strip()
                    os.environ["OLLAMA_MODEL"] = model_value if model_value else "llama3.1:8b"

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                response = {
                    "status": "updated",
                    "ollama_host": os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
                    "ollama_model": os.environ.get("OLLAMA_MODEL", "llama3.1:8b"),
                    "ollama_active": check_ollama_available()
                }
                self.wfile.write(json.dumps(response).encode("utf-8"))
            except Exception as e:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2. Chat Processing Endpoint
        if path == "/api/chat":
            try:
                payload = json.loads(post_data)
                query = payload.get("query", "").strip()
                context = payload.get("context", {})

                if not query:
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Empty query provided."}).encode("utf-8"))
                    return

                response = chat_orchestrator.handle_chat(query, context)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(response).encode("utf-8"))

            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": f"Agent reasoning failed: {str(e)}"}).encode("utf-8"))
            return

        # 3. Cache Clear Endpoint
        if path == "/api/cache/clear":
            try:
                chat_orchestrator.response_cache.clear()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                response = {
                    "status": "cleared",
                    "cache": chat_orchestrator.response_cache.stats(),
                }
                self.wfile.write(json.dumps(response).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # Unsupported POST route
        self.send_response(404)
        self.end_headers()

def run_server():
    print("Starting ABC Company Pure-Python Multi-Agent HR Portal...")
    cache_stats = chat_orchestrator.response_cache.stats()
    print(
        "Cache backend: "
        f"{cache_stats.get('backend')} | enabled={cache_stats.get('enabled')} | "
        f"ttl={cache_stats.get('ttl_seconds')}s"
    )
    server_address = ("", PORT)
    httpd = ThreadingHTTPServer(server_address, HRHTTPRequestHandler)
    print(f"Server listening on http://localhost:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
