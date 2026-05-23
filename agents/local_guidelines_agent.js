const BaseAgent = require('./base_agent');

class LocalGuidelinesAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Local HR Guidelines Agent";
        this.category = "local_guidelines";
        this.sourceDocuments = [
            "Local Employee Guidelines",
            "Mobile Phone Guidelines - 2026"
        ];
        this.escalationContact = "Local India HRBP (hrbp.india@abc company.com)";
    }
}

module.exports = LocalGuidelinesAgent;
