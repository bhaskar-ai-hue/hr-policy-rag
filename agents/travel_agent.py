from agents.base_agent import BaseAgent

class TravelAgent(BaseAgent):
    name = "Travel & Facilities Agent"
    category = "travel"
    source_documents = [
        "Travel Booking Guide",
        "FAQ - Creche Facility",
        "FAQ Series_Resignation and Exit Formalities",
        "Employee Travel Etiquettes"
    ]
    escalation_contact = "Travel Desk & Facilities Team (travel.desk@abc company.com)"
