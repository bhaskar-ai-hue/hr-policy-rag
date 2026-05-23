const https = require('https');

class RouterAgent {
    constructor() {
        this.name = "Central Router Agent";

        this.routingRules = {
            'career': [
                'career', 'framework', 'progression', 'promotion', 'competenc', 'competency', 'expectations', 'skill', 
                'ux track', 'quality control', 'qc testing', 'app dev', 'professional services', 'csm', 'ba'
            ],
            'insurance': [
                'insurance', 'medical cover', 'health insurance', 'hospital', 'apollo', 'fortis', 'max healthcare', 
                'aster cmi', 'cashless', 'reimbursement', 'claims', 'benefits manual', 'dependent', 'maternity'
            ],
            'incentive': [
                'sti', 'vp', 'variable pay', 'incentive', 'bonus', 'payout', 'operating profit', 'ebitda', 
                'sales growth', 'org parameter'
            ],
            'holiday': [
                'holiday', 'holidays', 'calendar', 'public holiday', 'restricted holiday', 'optional holiday', 
                'diwali', 'republic day', 'gandhi jayanti', 'independence day'
            ],
            'recruitment': [
                'recruit', 'hiring', 'selection', 'interview', 'evaluat', 'referral', 'refer', 'candidate'
            ],
            'compliance': [
                'conduct', 'ethics', 'whistleblower', 'pep', 'device directive', 'handheld', 'personal device', 
                'usb', 'it user', 'core values', 'anti-corruption', 'bribery'
            ],
            'posh': [
                'posh', 'harassment', 'sexual harassment', 'icc', 'complaint', 'ananya sharma', 'confidential report'
            ],
            'local_guidelines': [
                'mobile', 'reimbursement', 'local', 'india hr', 'guidelines', 'core hours', 'attendance', 
                'probation', 'wfh', 'home setup', 'allowance'
            ],
            'travel': [
                'travel', 'booking', 'flight', 'hotel', 'per diem', 'cwt', 'creche', 'day-care', 'resignation', 
                'exit formalities', 'clearance', 'notice period', 'lwd', 'settlement'
            ]
        };

        this.outOfScopeKeywords = [
            'cricket', 'bitcoin', 'crypto', 'price of', 'weather', 'recipe', 'cook', 'react.js', 'javascript', 
            'python programming', 'how to code', 'teach me', 'football', 'movie', 'song', 'joke', 'capital of'
        ];
    }

    async routeLLM(query) {
        const geminiKey = process.env.GEMINI_API_KEY;
        const openaiKey = process.env.OPENAI_API_KEY;

        const prompt = (
            `You are the central Router Agent for ABC Company's Enterprise HR Portal. Your primary tasks are:\n` +
            `1. Scope Verification: Determine if the query is an HR-related query. If not, mark 'is_hr' as false.\n` +
            `2. Completeness Check: If the employee is asking about insurance details but has not provided details like the insurance type, hospital name, or claim type, mark 'missing_input' as true.\n` +
            `3. Specialist Routing: Map valid queries to one of these categories: 'career', 'insurance', 'incentive', 'holiday', 'recruitment', 'compliance', 'posh', 'local_guidelines', 'travel'.\n\n` +
            `Format your response as a strict JSON with keys: 'is_hr' (bool), 'missing_input' (bool), 'category' (string or null), 'confidence' (float 0.0-1.0).\n\n` +
            `Query: ${query}\n\n` +
            `JSON Output:`
        );

        if (geminiKey) {
            try {
                const res = await this.callGemini(prompt, geminiKey);
                const jsonMatch = res.match(/\{.*\}/s);
                if (jsonMatch) return JSON.parse(jsonMatch[0]);
            } catch (e) {
                console.error("Router LLM (Gemini) failed:", e.message);
            }
        }

        if (openaiKey) {
            try {
                const res = await this.callOpenAI(prompt, openaiKey);
                const jsonMatch = res.match(/\{.*\}/s);
                if (jsonMatch) return JSON.parse(jsonMatch[0]);
            } catch (e) {
                console.error("Router LLM (OpenAI) failed:", e.message);
            }
        }

        return null;
    }

    callGemini(prompt, apiKey) {
        return new Promise((resolve, reject) => {
            const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=${apiKey}`;
            const payload = JSON.stringify({ contents: [{ parts: [{ text: prompt }] }] });

            const req = https.request(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(payload) }
            }, (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', () => {
                    try {
                        const json = JSON.parse(data);
                        resolve(json.candidates[0].content.parts[0].text);
                    } catch (e) { reject(e); }
                });
            });
            req.on('error', reject);
            req.write(payload);
            req.end();
        });
    }

    callOpenAI(prompt, apiKey) {
        return new Promise((resolve, reject) => {
            const url = 'https://api.openai.com/v1/chat/completions';
            const payload = JSON.stringify({
                model: "gpt-4o-mini",
                messages: [{ role: "user", content: prompt }],
                temperature: 0.0
            });

            const req = https.request(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${apiKey}`,
                    'Content-Length': Buffer.byteLength(payload)
                }
            }, (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', () => {
                    try {
                        const json = JSON.parse(data);
                        resolve(json.choices[0].message.content);
                    } catch (e) { reject(e); }
                });
            });
            req.on('error', reject);
            req.write(payload);
            req.end();
        });
    }

    async analyzeQuery(query) {
        const cleanedQuery = query.toLowerCase().trim();

        // 1. Try LLM Routing first if available
        const llmResult = await this.routeLLM(query);
        if (llmResult) {
            return {
                is_hr: llmResult.is_hr !== undefined ? llmResult.is_hr : true,
                missing_input: llmResult.missing_input !== undefined ? llmResult.missing_input : false,
                category: llmResult.category || "general",
                confidence: llmResult.confidence || 0.95,
                method: "LLM Router"
            };
        }

        // 2. Rule-based offline routing
        let isHR = true;
        for (const oos of this.outOfScopeKeywords) {
            if (cleanedQuery.includes(oos)) {
                isHR = false;
                break;
            }
        }

        const hrIndicators = ['policy', 'hr', 'leave', 'holiday', 'insurance', 'pay', 'compensat', 'salary', 'work', 'job', 'competenc', 'office', 'reimburse', 'benefit', 'whistleblower', 'ethics', 'travel', 'exit', 'notice', 'probation', 'career', 'progress', 'hiring', 'referral', 'posh', 'harassment', 'icc', 'creche', 'daycare'];
        const hasHRTerms = hrIndicators.some(ind => cleanedQuery.includes(ind));
        
        if (!isHR || (!hasHRTerms && cleanedQuery.split(/\s+/).length < 4)) {
            // Allow friendly hellos
            const greetings = ['hello', 'hi', 'hey', 'good morning', 'good afternoon'];
            const isGreeting = greetings.some(g => cleanedQuery.includes(g));
            if (!isGreeting) {
                isHR = false;
            }
        }

        let missingInput = false;
        if (cleanedQuery.includes('insurance')) {
            const words = cleanedQuery.split(/\s+/);
            const hasDetails = ['apollo', 'fortis', 'max', 'aster', 'claim', 'hospital', 'coverage', 'limit', 'maternity'].some(k => cleanedQuery.includes(k));
            if (words.length <= 4 && !hasDetails) {
                missingInput = true;
            }
        }

        let assignedCategory = "general";
        let highestScore = 0;

        for (const [category, keywords] of Object.entries(this.routingRules)) {
            let score = 0;
            keywords.forEach(kw => {
                const regex = new RegExp('\\b' + kw + '\\w*', 'gi');
                const matches = (cleanedQuery.match(regex) || []).length;
                if (matches > 0) {
                    score += matches * 2;
                } else if (cleanedQuery.includes(kw)) {
                    score += 1;
                }
            });

            if (score > highestScore) {
                highestScore = score;
                assignedCategory = category;
            }
        }

        if (!isHR) {
            return {
                is_hr: false,
                missing_input: false,
                category: null,
                confidence: 0.99,
                method: "Rule-based Router"
            };
        }

        return {
            is_hr: true,
            missing_input: missingInput,
            category: assignedCategory,
            confidence: highestScore > 0 ? 0.85 : 0.50,
            method: "Rule-based Router"
        };
    }
}

module.exports = RouterAgent;
