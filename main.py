import os
import json
import re
import urllib.parse
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler

# Append current directory to sys.path for portable python embed imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import RAG and Agents
from rag_engine import RAGEngine
from agents.router_agent import RouterAgent
from agents.base_agent import BaseAgent
from agents.career_agent import CareerAgent
from agents.insurance_agent import InsuranceAgent
from agents.incentive_agent import IncentiveAgent
from agents.holiday_agent import HolidayAgent
from agents.recruitment_agent import RecruitmentAgent
from agents.compliance_agent import ComplianceAgent
from agents.posh_agent import POSHAgent
from agents.local_guidelines_agent import LocalGuidelinesAgent
from agents.travel_agent import TravelAgent

PORT = 8000
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POLICIES_DIR = os.path.join(BASE_DIR, "policies")
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Initialise RAG Engine and Agents
rag_engine = RAGEngine(POLICIES_DIR)
router_agent = RouterAgent()

specialist_agents = {
    "career": CareerAgent(),
    "insurance": InsuranceAgent(),
    "incentive": IncentiveAgent(),
    "holiday": HolidayAgent(),
    "recruitment": RecruitmentAgent(),
    "compliance": ComplianceAgent(),
    "posh": POSHAgent(),
    "local_guidelines": LocalGuidelinesAgent(),
    "travel": TravelAgent(),
    "general": BaseAgent()
}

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

class HRHTTPRequestHandler(BaseHTTPRequestHandler):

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
            self.end_headers()
            response = {
                "gemini_active": bool(os.environ.get("GEMINI_API_KEY")),
                "openai_active": bool(os.environ.get("OPENAI_API_KEY"))
            }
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
                gemini_key = payload.get("gemini_key")
                openai_key = payload.get("openai_key")
                
                if gemini_key is not None:
                    if gemini_key.strip() == "":
                        if "GEMINI_API_KEY" in os.environ:
                            del os.environ["GEMINI_API_KEY"]
                    else:
                        os.environ["GEMINI_API_KEY"] = gemini_key.strip()
                        
                if openai_key is not None:
                    if openai_key.strip() == "":
                        if "OPENAI_API_KEY" in os.environ:
                            del os.environ["OPENAI_API_KEY"]
                    else:
                        os.environ["OPENAI_API_KEY"] = openai_key.strip()

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                response = {
                    "status": "updated",
                    "gemini_active": bool(os.environ.get("GEMINI_API_KEY")),
                    "openai_active": bool(os.environ.get("OPENAI_API_KEY"))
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

                trace = ["User Query received at Input Validation Layer."]
                trace.append("Routing Agent analyzing scope, intent, and parameter completeness...")

                router_analysis = router_agent.analyze_query(query)
                is_hr = router_analysis["is_hr"]
                missing_input = router_analysis["missing_input"]
                category = router_analysis["category"]
                method = router_analysis["method"]

                trace.append(f"Router Decision: HR Scope = {is_hr} | Category = '{category}' | Method = {method}")

                # Reject Out of Scope query
                if not is_hr:
                    rejection_message = (
                        "I can assist only with HR-related policies, employee procedures, insurance, compliance, "
                        "career framework, recruitment, travel, and company HR guidelines.\n\n"
                        "Please ask a valid HR-related question."
                    )
                    trace.append("Detected non-HR/irrelevant query. Rejecting request.")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    response = {
                        "answer": rejection_message,
                        "agent": "Router Agent (Safety Layer)",
                        "category": "out_of_scope",
                        "documents_consulted": [],
                        "escalation_path": "HR General Desk (hr.india@abc company.com)",
                        "trace_logs": trace,
                        "router_metrics": router_analysis
                    }
                    self.wfile.write(json.dumps(response).encode("utf-8"))
                    return

                # Check Incomplete insurance queries
                if missing_input:
                    clarification_message = (
                        "Please provide additional details:\n\n"
                        "1. **Insurance query type** (e.g., Cashless, Reimbursement, Maternity)\n"
                        "2. **Hospital name** (if applicable)\n"
                        "3. **Claim or benefit information needed**"
                    )
                    trace.append("Detected missing critical parameters for insurance query. Requesting clarifications.")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    response = {
                        "answer": clarification_message,
                        "agent": "Router Agent (Validation)",
                        "category": "insurance_incomplete",
                        "documents_consulted": [],
                        "escalation_path": "HR Benefits Desk (benefits.india@abc company.com)",
                        "trace_logs": trace,
                        "router_metrics": router_analysis
                    }
                    self.wfile.write(json.dumps(response).encode("utf-8"))
                    return

                # Specialist Routing logic
                agent = specialist_agents.get(category, specialist_agents["general"])
                trace.append(f"Routing task to specialist: '{agent.name}'.")

                agent_response = agent.process(query, context, rag_engine)
                trace.extend(agent_response.get("trace_logs", []))
                trace.append("Response compiled successfully.")

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                response = {
                    "answer": agent_response["answer"],
                    "agent": agent.name,
                    "category": category,
                    "documents_consulted": agent_response["documents_consulted"],
                    "escalation_path": agent_response["escalation_path"],
                    "trace_logs": trace,
                    "router_metrics": router_analysis
                }
                self.wfile.write(json.dumps(response).encode("utf-8"))

            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": f"Agent reasoning failed: {str(e)}"}).encode("utf-8"))
            return

        # Unsupported POST route
        self.send_response(404)
        self.end_headers()

def run_server():
    print("Starting ABC Company Pure-Python Multi-Agent HR Portal...")
    server_address = ("", PORT)
    httpd = HTTPServer(server_address, HRHTTPRequestHandler)
    print(f"Server listening on http://localhost:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
