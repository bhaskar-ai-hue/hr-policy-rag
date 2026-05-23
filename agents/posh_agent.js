const BaseAgent = require('./base_agent');

class POSHAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "POSH & Employee Safety Agent";
        this.category = "posh";
        this.sourceDocuments = [
            "Internal Complaints Committee - 2025"
        ];
        this.escalationContact = "Internal Complaints Committee (tss.blr.icc@abc company.com)";
    }
}

module.exports = POSHAgent;
