from agents.base_agent import BaseAgent

class CareerAgent(BaseAgent):
    name = "Career Framework Agent"
    category = "career"
    source_documents = [
        "Career Framework",
        "Career Path Progression_India IT",
        "Behavioural & Functional Competency Definition",
        "Competency Applicability",
        "Technical Competency Definition - Appl. Dev & Prof Services",
        "Technical Competency Definition - CSM&BA",
        "Technical Competency Definition - Quality Control",
        "Technical Competency Definition - UX"
    ]
    escalation_contact = "IT Career Progression Board (career.progression@abc company.com)"
