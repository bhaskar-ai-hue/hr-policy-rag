from agents.base_agent import BaseAgent

class IncentiveAgent(BaseAgent):
    name = "Incentive & Compensation Agent"
    category = "incentive"
    source_documents = [
        "TSS - Annual STI (VP) Scheme & STI Targets 2025",
        "TSS STI 2025 - Org Parameter Achievement"
    ]
    escalation_contact = "HR Operations & Payroll Team (payroll.india@abc company.com)"
