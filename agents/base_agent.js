const https = require('https');

class BaseAgent {
    constructor() {
        this.name = "Base Specialist Agent";
        this.category = "general";
        this.sourceDocuments = [];
        this.escalationContact = "HR Helpdesk (hr.helpdesk@abc company.com)";
    }

    async runLLMOrSimulator(query, contextDocuments) {
        const geminiKey = process.env.GEMINI_API_KEY;
        const openaiKey = process.env.OPENAI_API_KEY;

        const docContextText = contextDocuments.map(doc => 
            `--- Document: ${doc.fileName} | Title: ${doc.title} ---\n${doc.content}`
        ).join("\n\n");

        const prompt = (
            `You are the ${this.name} of ABC Company. Your duty is to answer employee queries using ONLY the approved HR documents provided in the Context below. ` +
            `If the context does not contain the answer, state that you cannot find the answer in approved policies and decline to speculate. ` +
            `Format your response beautifully with markdown.\n\n` +
            `Escalation contact: ${this.escalationContact}\n\n` +
            `Context approved documents:\n${docContextText}\n\n` +
            `Employee Query: ${query}\n\n` +
            `Answer:`
        );

        if (geminiKey) {
            try {
                return await this.callGemini(prompt, geminiKey);
            } catch (e) {
                console.error("Gemini API call failed, falling back to simulator. Error:", e.message);
            }
        }

        if (openaiKey) {
            try {
                return await this.callOpenAI(prompt, openaiKey);
            } catch (e) {
                console.error("OpenAI API call failed, falling back to simulator. Error:", e.message);
            }
        }

        return this.simulateResponse(query, contextDocuments);
    }

    callGemini(prompt, apiKey) {
        return new Promise((resolve, reject) => {
            const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=${apiKey}`;
            const payload = JSON.stringify({
                contents: [{ parts: [{ text: prompt }] }]
            });

            const req = https.request(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Content-Length': Buffer.byteLength(payload)
                }
            }, (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', () => {
                    try {
                        const json = JSON.parse(data);
                        if (json.candidates && json.candidates[0].content && json.candidates[0].content.parts) {
                            resolve(json.candidates[0].content.parts[0].text);
                        } else {
                            reject(new Error("Malformed response from Gemini API: " + JSON.stringify(json)));
                        }
                    } catch (e) {
                        reject(e);
                    }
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
                temperature: 0.2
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
                        if (json.choices && json.choices[0] && json.choices[0].message) {
                            resolve(json.choices[0].message.content);
                        } else {
                            reject(new Error("Malformed response from OpenAI API: " + JSON.stringify(json)));
                        }
                    } catch (e) {
                        reject(e);
                    }
                });
            });

            req.on('error', reject);
            req.write(payload);
            req.end();
        });
    }

    simulateResponse(query, contextDocuments) {
        if (!contextDocuments || contextDocuments.length === 0) {
            return (
                `I am the **${this.name}**. I searched the approved policy documents for your query, but could not locate specific guidelines.\n\n` +
                `For further assistance, please contact the **${this.escalationContact}**.`
            );
        }

        const bestDoc = contextDocuments[0];
        const content = bestDoc.content;

        let response = (
            `### Policy Response from **${this.name}**\n\n` +
            `Retrieved Policy Source: \`${bestDoc.fileName}\`\n\n` +
            `Based on the approved ABC Company policy guidelines, here are the details for your request:\n\n`
        );

        const paragraphs = content.split('\n\n').map(p => p.trim()).filter(Boolean);
        const relevantParagraphs = [];

        // Extract key terms
        const queryLower = query.toLowerCase();
        const keywords = queryLower.split(/\s+/).filter(w => w.length > 3);

        paragraphs.forEach(para => {
            const paraLower = para.toLowerCase();
            const matchesKeywords = keywords.some(kw => paraLower.includes(kw));
            if (para.startsWith('#') || matchesKeywords) {
                const formattedPara = para.replace(/^(#{1,4}\s+)/, '#### ');
                relevantParagraphs.push(formattedPara);
            }
        });

        if (relevantParagraphs.length > 0) {
            response += relevantParagraphs.join('\n\n');
        } else {
            response += content.replace(/^(#{1,4}\s+)/gm, '#### ');
        }

        response += `\n\n---\n\n**Need additional support?**\n` +
                    `If this doesn't fully answer your question, please escalate your query to **${this.escalationContact}**.`;

        return response;
    }

    async process(query, context, ragEngine) {
        const docs = ragEngine.search(query, this.category, 2);
        const answer = await this.runLLMOrSimulator(query, docs);
        const retrievedDocsMeta = docs.map(doc => ({ fileName: doc.fileName, title: doc.title }));

        return {
            agent: this.name,
            category: this.category,
            answer: answer,
            documents_consulted: retrievedDocsMeta,
            escalation_path: this.escalationContact,
            trace_logs: [
                `Agent ${this.name} invoked.`,
                `Retrieved ${docs.length} documents under category '${this.category}': ${docs.length > 0 ? docs.map(d => d.fileName).join(', ') : 'None'}`,
                `Generated response based on policy matches.`
            ]
        };
    }
}

module.exports = BaseAgent;
