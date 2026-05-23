const http = require('http');
const fs = require('fs');
const path = require('path');
const url = require('url');

// Import RAG and Agents
const RAGEngine = require('./rag_engine');
const RouterAgent = require('./agents/router_agent');
const BaseAgent = require('./agents/base_agent');
const CareerAgent = require('./agents/career_agent');
const InsuranceAgent = require('./agents/insurance_agent');
const IncentiveAgent = require('./agents/incentive_agent');
const HolidayAgent = require('./agents/holiday_agent');
const RecruitmentAgent = require('./agents/recruitment_agent');
const ComplianceAgent = require('./agents/compliance_agent');
const POSHAgent = require('./agents/posh_agent');
const LocalGuidelinesAgent = require('./agents/local_guidelines_agent');
const TravelAgent = require('./agents/travel_agent');

const PORT = 8000;
const POLICIES_DIR = path.join(__dirname, 'policies');
const STATIC_DIR = path.join(__dirname, 'static');

// Singletons
const ragEngine = new RAGEngine(POLICIES_DIR);
const routerAgent = new RouterAgent();

const specialistAgents = {
    "career": new CareerAgent(),
    "insurance": new InsuranceAgent(),
    "incentive": new IncentiveAgent(),
    "holiday": new HolidayAgent(),
    "recruitment": new RecruitmentAgent(),
    "compliance": new ComplianceAgent(),
    "posh": new POSHAgent(),
    "local_guidelines": new LocalGuidelinesAgent(),
    "travel": new TravelAgent(),
    "general": new BaseAgent()
};

// MIME Types mapping
const MIME_TYPES = {
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.json': 'application/json',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.ico': 'image/x-icon',
    '.svg': 'image/svg+xml'
};

const server = http.createServer(async (req, res) => {
    // Enable CORS for development
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');

    if (req.method === 'OPTIONS') {
        res.writeHead(204);
        res.end();
        return;
    }

    const parsedUrl = url.parse(req.url, true);
    const pathname = parsedUrl.pathname;

    // --- API ENDPOINTS ---

    // 1. Health Status check
    if (pathname === '/api/health' && req.method === 'GET') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
            status: "online",
            indexed_documents: ragEngine.chunks.length
        }));
        return;
    }

    // 2. Chat Processing Multi-agent Pipeline
    if (pathname === '/api/chat' && req.method === 'POST') {
        let body = '';
        req.on('data', chunk => body += chunk);
        req.on('end', async () => {
            try {
                const payload = JSON.parse(body);
                const query = (payload.query || '').trim();
                if (!query) {
                    res.writeHead(400, { 'Content-Type': 'application/json' });
                    res.end(JSON.stringify({ error: "Query parameters cannot be empty." }));
                    return;
                }

                const trace = ["User Query received at Input Validation Layer."];
                trace.push("Routing Agent analyzing scope, intent, and parameter completeness...");

                const routerAnalysis = await routerAgent.analyzeQuery(query);
                const { is_hr, missing_input, category, method } = routerAnalysis;

                trace.push(`Router Decision: HR Scope = ${is_hr} | Category = '${category}' | Method = ${method}`);

                // Out of Scope rejection
                if (!is_hr) {
                    const rejectionMessage = (
                        "I can assist only with HR-related policies, employee procedures, insurance, compliance, " +
                        "career framework, recruitment, travel, and company HR guidelines.\n\n" +
                        "Please ask a valid HR-related question."
                    );
                    trace.push("Detected non-HR/irrelevant query. Rejecting request.");
                    res.writeHead(200, { 'Content-Type': 'application/json' });
                    res.end(JSON.stringify({
                        answer: rejectionMessage,
                        agent: "Router Agent (Safety Layer)",
                        category: "out_of_scope",
                        documents_consulted: [],
                        escalation_path: "HR General Desk (hr.india@abc company.com)",
                        trace_logs: trace,
                        router_metrics: routerAnalysis
                    }));
                    return;
                }

                // Incomplete input checking
                if (missing_input) {
                    const clarificationMessage = (
                        "Please provide additional details:\n\n" +
                        "1. **Insurance query type** (e.g., Cashless, Reimbursement, Maternity)\n" +
                        "2. **Hospital name** (if applicable)\n" +
                        "3. **Claim or benefit information needed**"
                    );
                    trace.push("Detected missing critical parameters for insurance query. Requesting clarifications.");
                    res.writeHead(200, { 'Content-Type': 'application/json' });
                    res.end(JSON.stringify({
                        answer: clarificationMessage,
                        agent: "Router Agent (Validation)",
                        category: "insurance_incomplete",
                        documents_consulted: [],
                        escalation_path: "HR Benefits Desk (benefits.india@abc company.com)",
                        trace_logs: trace,
                        router_metrics: routerAnalysis
                    }));
                    return;
                }

                // Invoke Specialist Agent
                const agent = specialistAgents[category] || specialistAgents["general"];
                trace.push(`Routing task to specialist: '${agent.name}'.`);

                const agentResponse = await agent.process(query, payload.context || {}, ragEngine);
                trace.push(...agentResponse.trace_logs);
                trace.push("Response compiled successfully.");

                res.writeHead(200, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({
                    answer: agentResponse.answer,
                    agent: agent.name,
                    category: category,
                    documents_consulted: agentResponse.documents_consulted,
                    escalation_path: agentResponse.escalation_path,
                    trace_logs: trace,
                    router_metrics: routerAnalysis
                }));

            } catch (e) {
                console.error(e);
                res.writeHead(500, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({ error: "Failed to coordinate routing: " + e.message }));
            }
        });
        return;
    }

    // 3. Document Sidebar List Endpoint
    if (pathname === '/api/documents' && req.method === 'GET') {
        const policyFiles = [];
        ragEngine.chunks.forEach(chunk => {
            const existing = policyFiles.find(f => f.file_name === chunk.fileName);
            if (!existing) {
                policyFiles.push({
                    file_name: chunk.fileName,
                    category: chunk.category,
                    headings: [chunk.title]
                });
            } else {
                if (!existing.headings.includes(chunk.title)) {
                    existing.headings.push(chunk.title);
                }
            }
        });

        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify(policyFiles));
        return;
    }

    // 4. Settings Keys Management Endpoints
    if (pathname === '/api/settings' && req.method === 'GET') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
            gemini_active: !!process.env.GEMINI_API_KEY,
            openai_active: !!process.env.OPENAI_API_KEY
        }));
        return;
    }

    if (pathname === '/api/settings' && req.method === 'POST') {
        let body = '';
        req.on('data', chunk => body += chunk);
        req.on('end', () => {
            try {
                const payload = JSON.parse(body);
                if (payload.gemini_key !== undefined) {
                    if (payload.gemini_key.trim() === "") {
                        delete process.env.GEMINI_API_KEY;
                    } else {
                        process.env.GEMINI_API_KEY = payload.gemini_key.trim();
                    }
                }
                if (payload.openai_key !== undefined) {
                    if (payload.openai_key.trim() === "") {
                        delete process.env.OPENAI_API_KEY;
                    } else {
                        process.env.OPENAI_API_KEY = payload.openai_key.trim();
                    }
                }

                res.writeHead(200, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({
                    status: "updated",
                    gemini_active: !!process.env.GEMINI_API_KEY,
                    openai_active: !!process.env.OPENAI_API_KEY
                }));
            } catch (e) {
                res.writeHead(400, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({ error: "Invalid JSON body structure." }));
            }
        });
        return;
    }

    // --- STATIC FILES SERVER ---
    
    // Default route to index.html
    let safePathname = pathname === '/' ? '/index.html' : pathname;
    const filePath = path.join(STATIC_DIR, safePathname);

    // Security check: ensure file is inside the static directory
    if (!filePath.startsWith(STATIC_DIR)) {
        res.writeHead(403);
        res.end("Forbidden: Access restricted.");
        return;
    }

    fs.exists(filePath, (exists) => {
        if (!exists) {
            res.writeHead(404);
            res.end("File not found.");
            return;
        }

        const ext = path.extname(filePath);
        const mimeType = MIME_TYPES[ext] || 'application/octet-stream';

        res.writeHead(200, { 'Content-Type': mimeType });
        fs.createReadStream(filePath).pipe(res);
    });
});

server.listen(PORT, () => {
    console.log(`ABC Company Multi-Agent HR Portal listening on http://localhost:${PORT}`);
});
