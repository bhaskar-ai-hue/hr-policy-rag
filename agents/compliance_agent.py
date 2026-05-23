from agents.base_agent import BaseAgent

class ComplianceAgent(BaseAgent):
    name = "Compliance & Ethics Agent"
    category = "compliance"
    source_documents = [
        "ABC Company Code of Conduct",
        "ABC Company Core Values",
        "ABC Company Whistleblower Policy",
        "ABC Company PEP Policy",
        "ABC Company Handheld Device Directive",
        "ABC Company IT User Code"
    ]
    escalation_contact = "Global Compliance Team (compliance@abc company.com)"
