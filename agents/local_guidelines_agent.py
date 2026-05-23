from agents.base_agent import BaseAgent

class LocalGuidelinesAgent(BaseAgent):
    name = "Local HR Guidelines Agent"
    category = "local_guidelines"
    source_documents = [
        "Local Employee Guidelines",
        "Mobile Phone Guidelines - 2026"
    ]
    escalation_contact = "Local India HRBP (hrbp.india@abc company.com)"
