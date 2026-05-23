from agents.base_agent import BaseAgent

class InsuranceAgent(BaseAgent):
    name = "Insurance & Benefits Agent"
    category = "insurance"
    source_documents = [
        "CARE Insurance - Excluded Hospital List",
        "Employee Insurance - Benefits Manual 2025-26"
    ]
    escalation_contact = "HR Benefits Desk (benefits.india@abc company.com)"
