const BaseAgent = require('./base_agent');

class InsuranceAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Insurance & Benefits Agent";
        this.category = "insurance";
        this.sourceDocuments = [
            "CARE Insurance - Excluded Hospital List",
            "Employee Insurance - Benefits Manual 2025-26"
        ];
        this.escalationContact = "HR Benefits Desk (benefits.india@abc company.com)";
    }
}

module.exports = InsuranceAgent;
