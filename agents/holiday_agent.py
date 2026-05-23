from agents.base_agent import BaseAgent

class HolidayAgent(BaseAgent):
    name = "Holiday & Leave Agent"
    category = "holiday"
    source_documents = [
        "Holiday List - 2025",
        "Holiday List - 2026"
    ]
    escalation_contact = "HR Administration (admin.india@abc company.com)"
