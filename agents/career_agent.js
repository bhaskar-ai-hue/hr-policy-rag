const BaseAgent = require('./base_agent');

class CareerAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Career Framework Agent";
        this.category = "career";
        this.sourceDocuments = [
            "Career Framework",
            "Career Path Progression_India IT",
            "Behavioural & Functional Competency Definition",
            "Competency Applicability",
            "Technical Competency Definition - Appl. Dev & Prof Services",
            "Technical Competency Definition - CSM&BA",
            "Technical Competency Definition - Quality Control",
            "Technical Competency Definition - UX"
        ];
        this.escalationContact = "IT Career Progression Board (career.progression@abc company.com)";
    }
}

module.exports = CareerAgent;
