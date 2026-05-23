const fs = require('fs');
const path = require('path');

class RAGEngine {
    constructor(policiesDir) {
        this.policiesDir = policiesDir;
        this.chunks = [];
        this.vocab = new Set();
        this.docFrequencies = {};
        this.totalDocs = 0;
        this.loadAndIndexPolicies();
    }

    _cleanText(text) {
        if (!text) return [];
        // Simple tokenization: lowercase, remove non-alphanumeric, split by space
        const words = text.toLowerCase().match(/\b\w+\b/g) || [];
        // Stop words list
        const stopwords = new Set([
            'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any', 'are', 'arent',
            'as', 'at', 'be', 'because', 'been', 'before', 'being', 'below', 'between', 'both', 'but', 'by', 'cant',
            'cannot', 'could', 'couldnt', 'did', 'didnt', 'do', 'does', 'doesnt', 'doing', 'dont', 'down', 'during',
            'each', 'few', 'for', 'from', 'further', 'had', 'hadnt', 'has', 'hasnt', 'have', 'havent', 'having',
            'he', 'hed', 'hell', 'hes', 'her', 'here', 'heres', 'hers', 'herself', 'him', 'himself', 'his', 'how',
            'hows', 'i', 'id', 'ill', 'im', 'ive', 'if', 'in', 'into', 'is', 'isnt', 'it', 'its', 'itself', 'lets',
            'me', 'more', 'most', 'mustnt', 'my', 'myself', 'no', 'nor', 'not', 'of', 'off', 'on', 'once', 'only',
            'or', 'other', 'ought', 'our', 'ours', 'ourselves', 'out', 'over', 'own', 'same', 'shant', 'she',
            'shed', 'shell', 'shes', 'should', 'shouldnt', 'so', 'some', 'such', 'than', 'that', 'thats', 'the',
            'their', 'theirs', 'them', 'themselves', 'then', 'there', 'theres', 'these', 'they', 'theyd', 'theyll',
            'theyre', 'theyve', 'this', 'those', 'through', 'to', 'too', 'under', 'until', 'up', 'very', 'was',
            'wasnt', 'we', 'wed', 'well', 'were', 'weve', 'werent', 'what', 'whats', 'when', 'whens', 'where',
            'wheres', 'which', 'while', 'who', 'whos', 'whom', 'why', 'whys', 'with', 'wont', 'would', 'wouldnt',
            'you', 'youd', 'youll', 'youre', 'youve', 'your', 'yours', 'yourself', 'yourselves'
        ]);
        return words.filter(w => !stopwords.has(w));
    }

    loadAndIndexPolicies() {
        if (!fs.existsSync(this.policiesDir)) {
            console.warn(`Warning: Policies directory ${this.policiesDir} not found.`);
            return;
        }

        const categoryMap = {
            'career_framework.txt': 'career',
            'insurance_benefits.txt': 'insurance',
            'compensation_sti.txt': 'incentive',
            'holiday_lists.txt': 'holiday',
            'recruitment_hiring.txt': 'recruitment',
            'compliance_ethics.txt': 'compliance',
            'posh_safety.txt': 'posh',
            'local_guidelines.txt': 'local_guidelines',
            'travel_facilities.txt': 'travel'
        };

        this.chunks = [];
        const files = fs.readdirSync(this.policiesDir);

        files.forEach(fileName => {
            if (!fileName.endsWith('.txt')) return;

            const filePath = path.join(this.policiesDir, fileName);
            const category = categoryMap[fileName] || 'general';
            const content = fs.readFileSync(filePath, 'utf-8');

            // Split document by markdown headers
            const rawSections = content.split(/\n(?=#{1,4} )/);
            
            let currentMainHeader = "General Policy Guidelines";
            rawSections.forEach(section => {
                const sectionTrimmed = section.trim();
                if (!sectionTrimmed) return;

                const firstLine = sectionTrimmed.split('\n')[0];
                const headerMatch = firstLine.match(/^(#{1,4})\s+(.+)$/);
                if (headerMatch) {
                    currentMainHeader = headerMatch[2].trim();
                }

                const tokens = this._cleanText(sectionTrimmed);
                const chunkInfo = {
                    id: `${category}_${this.chunks.length}`,
                    fileName: fileName,
                    category: category,
                    title: currentMainHeader,
                    content: sectionTrimmed,
                    tokens: tokens,
                    tokenCounts: {}
                };

                tokens.forEach(token => {
                    chunkInfo.tokenCounts[token] = (chunkInfo.tokenCounts[token] || 0) + 1;
                    this.vocab.add(token);
                });

                this.chunks.push(chunkInfo);
            });
        });

        // Compute Document Frequencies
        this.totalDocs = this.chunks.length;
        this.docFrequencies = {};
        this.vocab.forEach(token => {
            let df = 0;
            this.chunks.forEach(chunk => {
                if (chunk.tokenCounts[token]) df++;
            });
            this.docFrequencies[token] = df;
        });
    }

    search(query, category = null, topK = 3) {
        const queryTokens = this._cleanText(query);
        if (queryTokens.length === 0) {
            return this._fallbackMatch(query, category, topK);
        }

        const scoredChunks = [];
        this.chunks.forEach(chunk => {
            if (category && chunk.category !== category) return;

            let score = 0.0;
            let matchedWords = 0;

            queryTokens.forEach(token => {
                if (chunk.tokenCounts[token]) {
                    matchedWords++;
                    const tf = chunk.tokenCounts[token] / chunk.tokens.length;
                    const df = this.docFrequencies[token] || 1;
                    const idf = Math.log((this.totalDocs + 1) / (df + 0.5)) + 1;
                    score += tf * idf;
                }
            });

            const keywordCoverage = matchedWords / queryTokens.length;
            score += keywordCoverage * 2.0;

            const queryLower = query.toLowerCase();
            const contentLower = chunk.content.toLowerCase();
            if (contentLower.includes(queryLower)) {
                score += 5.0;
            } else {
                // Sub-phrase matching
                let matches = 0;
                let subPhrases = [];
                for (let i = 0; i < queryLower.length - 8; i += 4) {
                    subPhrases.push(queryLower.substring(i, i + 8));
                }
                subPhrases.forEach(sp => {
                    if (contentLower.includes(sp)) matches++;
                });
                if (subPhrases.length > 0) {
                    score += (matches / subPhrases.length) * 2.0;
                }
            }

            const titleLower = chunk.title.toLowerCase();
            queryTokens.forEach(token => {
                if (titleLower.includes(token)) score += 1.0;
            });

            if (score > 0.0) {
                scoredChunks.push({ chunk, score });
            }
        });

        scoredChunks.sort((a, b) => b.score - a.score);
        let results = scoredChunks.slice(0, topK).map(item => item.chunk);

        if (results.length === 0) {
            return this._fallbackMatch(query, category, topK);
        }

        return results;
    }

    _fallbackMatch(query, category = null, topK = 3) {
        const queryLower = query.toLowerCase();
        const scored = [];
        this.chunks.forEach(chunk => {
            if (category && chunk.category !== category) return;

            let score = 0;
            if (chunk.content.toLowerCase().includes(queryLower)) score += 10;
            if (chunk.title.toLowerCase().includes(queryLower)) score += 5;

            queryLower.split(/\s+/).forEach(word => {
                if (word.length > 2 && chunk.content.toLowerCase().includes(word)) {
                    score += 1;
                }
            });

            if (score > 0) {
                scored.push({ chunk, score });
            }
        });

        scored.sort((a, b) => b.score - a.score);
        return scored.slice(0, topK).map(item => item.chunk);
    }
}

module.exports = RAGEngine;
