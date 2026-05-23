const BaseAgent = require('./base_agent');

class TravelAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Travel & Facilities Agent";
        this.category = "travel";
        this.sourceDocuments = [
            "Travel Booking Guide",
            "FAQ - Creche Facility",
            "FAQ Series_Resignation and Exit Formalities",
            "Employee Travel Etiquettes"
        ];
        this.escalationContact = "Travel Desk & Facilities Team (travel.desk@abc company.com)";
    }
}

module.exports = TravelAgent;
