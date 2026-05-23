const BaseAgent = require('./base_agent');

class RecruitmentAgent extends BaseAgent {
    constructor() {
        super();
        this.name = "Recruitment & Hiring Agent";
        this.category = "recruitment";
        this.sourceDocuments = [
            "ABC Company Recruitment & Selection (Group)"
        ];
        this.escalationContact = "Talent Acquisition Team (careers.india@abc company.com)";
    }
}

module.exports = RecruitmentAgent;
