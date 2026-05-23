from agents.base_agent import BaseAgent

class POSHAgent(BaseAgent):
    name = "POSH & Employee Safety Agent"
    category = "posh"
    source_documents = [
        "Internal Complaints Committee - 2025"
    ]
    escalation_contact = "Internal Complaints Committee (tss.blr.icc@abc company.com)"
