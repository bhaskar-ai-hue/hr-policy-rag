const BaseAgent = require('./base_agent');

class HolidayAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Holiday & Leave Agent";
        this.category = "holiday";
        this.sourceDocuments = [
            "Holiday List - 2025",
            "Holiday List - 2026"
        ];
        this.escalationContact = "HR Administration (admin.india@abc company.com)";
    }
}

module.exports = HolidayAgent;
