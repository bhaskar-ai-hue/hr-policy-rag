const BaseAgent = require('./base_agent');

class IncentiveAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Incentive & Compensation Agent";
        this.category = "incentive";
        this.sourceDocuments = [
            "TSS - Annual STI (VP) Scheme & STI Targets 2025",
            "TSS STI 2025 - Org Parameter Achievement"
        ];
        this.escalationContact = "HR Operations & Payroll Team (payroll.india@abc company.com)";
    }
}

module.exports = IncentiveAgent;
