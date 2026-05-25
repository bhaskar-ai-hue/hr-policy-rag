import os
import re
import json
import urllib.request
import urllib.error
from typing import Dict, Any, List

class BaseAgent:
    name: str = "Base Specialist Agent"
    category: str = "general"
    source_documents: List[str] = []
    escalation_contact: str = "HR Helpdesk (hr.helpdesk@abc company.com)"

    def __init__(self):
        pass

    def run_llm_or_simulator(self, query: str, context_documents: List[Dict[str, Any]]) -> str:
        """Runs local Ollama LLM call, otherwise falls back to simulator."""
        ollama_host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        ollama_model = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")

        doc_context_text = "\n\n".join([
            f"--- Document: {doc['file_name']} | Title: {doc['title']} ---\n{doc['content']}"
            for doc in context_documents
        ])

        prompt = (
            f"You are the {self.name} of ABC Company. Your duty is to answer employee queries using ONLY the approved HR documents provided in the Context below. "
            f"If the context does not contain the answer, state that you cannot find the answer in approved policies and decline to speculate. "
            f"Format your response beautifully with markdown.\n\n"
            f"Escalation contact: {self.escalation_contact}\n\n"
            f"Context approved documents:\n{doc_context_text}\n\n"
            f"Employee Query: {query}\n\n"
            f"Answer:"
        )

        if ollama_model:
            try:
                return self.call_ollama(prompt, ollama_host, ollama_model)
            except Exception as e:
                print(f"Ollama call failed, falling back to simulator. Error: {e}")

        return self.simulate_response(query, context_documents)

    def call_ollama(self, prompt: str, host: str, model: str) -> str:
        url = f"{host}/api/generate"
        payload = json.dumps({
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2
            }
        }).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"}
        )

        with urllib.request.urlopen(req, timeout=15) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            if "response" in res_data:
                return res_data["response"]
            raise ValueError(f"Malformed response from Ollama: {res_data}")

    def simulate_response(self, query: str, context_documents: List[Dict[str, Any]]) -> str:
        """High-fidelity deterministic response simulator when no LLM API is available."""
        if not context_documents:
            return (
                f"I am the **{self.name}**. I searched the approved policy documents for your query, but could not locate specific guidelines.\n\n"
                f"For further assistance, please contact the **{self.escalation_contact}**."
            )

        best_doc = context_documents[0]
        content = best_doc['content']
        
        response = (
            f"### Policy Response from **{self.name}**\n\n"
            f"Retrieved Policy Source: `{best_doc['file_name']}`\n\n"
            f"Based on the approved ABC Company policy guidelines, here are the details for your request:\n\n"
        )
        
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        relevant_paragraphs = []
        
        keywords = [w for w in re.findall(r'\b\w{4,}\b', query.lower())]
        for para in paragraphs:
            para_lower = para.lower()
            if para.startswith('#') or any(kw in para_lower for kw in keywords):
                p_display = re.sub(r'^(#{1,4}\s+)', '#### ', para)
                relevant_paragraphs.append(p_display)

        if relevant_paragraphs:
            response += "\n\n".join(relevant_paragraphs)
        else:
            response += re.sub(r'^(#{1,4}\s+)', '#### ', content)

        response += f"\n\n---\n\n**Need additional support?**\n"
        response += f"If this doesn't fully answer your question, please escalate your query to **{self.escalation_contact}**."
        
        return response

    def process(self, query: str, context: Dict[str, Any], rag_engine) -> Dict[str, Any]:
        docs = rag_engine.search(query, category=self.category, top_k=2)
        answer = self.run_llm_or_simulator(query, docs)
        
        retrieved_docs_meta = [
            {"file_name": doc["file_name"], "title": doc["title"]} for doc in docs
        ]
        
        return {
            "agent": self.name,
            "category": self.category,
            "answer": answer,
            "documents_consulted": retrieved_docs_meta,
            "escalation_path": self.escalation_contact,
            "trace_logs": [
                f"Agent {self.name} invoked.",
                f"Retrieved {len(docs)} documents under category '{self.category}': {', '.join([d['file_name'] for d in docs]) if docs else 'None'}",
                f"Generated response based on policy matches."
            ]
        }
