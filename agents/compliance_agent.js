const BaseAgent = require('./base_agent');

class ComplianceAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Compliance & Ethics Agent";
        this.category = "compliance";
        this.sourceDocuments = [
            "ABC Company Code of Conduct",
            "ABC Company Core Values",
            "ABC Company Whistleblower Policy",
            "ABC Company PEP Policy",
            "ABC Company Handheld Device Directive",
            "ABC Company IT User Code"
        ];
        this.escalationContact = "Global Compliance Team (compliance@abc company.com)";
    }
}

module.exports = ComplianceAgent;
