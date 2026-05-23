// DOM Element Handles
const sidebar = document.getElementById('sidebar');
const hideSidebarBtn = document.getElementById('hide-sidebar-btn');
const showSidebarBtn = document.getElementById('show-sidebar-btn');
const welcomeScreen = document.getElementById('welcome-screen');
const messagesContainer = document.getElementById('messages-container');
const queryInput = document.getElementById('query-input');
const chatForm = document.getElementById('chat-form');
const documentList = document.getElementById('document-list');
const docSearch = document.getElementById('doc-search');
const pipelineVisualizer = document.getElementById('pipeline-visualizer');
const specialistLabel = document.getElementById('specialist-label');
const engineStatusText = document.getElementById('engine-status-text');
const engineStatusDot = document.querySelector('#engine-status-badge .status-dot');

// Modals
const settingsModal = document.getElementById('settings-modal');
const openSettingsBtn = document.getElementById('open-settings-btn');
const closeSettingsBtn = document.getElementById('close-settings-btn');
const saveSettingsBtn = document.getElementById('save-settings-btn');
const resetSettingsBtn = document.getElementById('reset-settings-btn');
const geminiKeyInput = document.getElementById('gemini-key-input');
const openaiKeyInput = document.getElementById('openai-key-input');
const statusGemini = document.getElementById('status-gemini');
const statusOpenai = document.getElementById('status-openai');

// Doc Modal
const documentModal = document.getElementById('document-modal');
const docModalTitle = document.getElementById('doc-modal-title');
const docModalBody = document.getElementById('doc-modal-body');
const closeDocBtn = document.getElementById('close-doc-btn');

let activeDocumentsRegistry = [];

// API Endpoint URLs
const API_BASE = window.location.origin;

// 1. Initial Load & Setup
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    fetchDocuments();
    loadSettingsState();
    setupEventListeners();
});

function setupEventListeners() {
    // Sidebar toggle
    hideSidebarBtn.addEventListener('click', () => sidebar.classList.add('hidden'));
    showSidebarBtn.addEventListener('click', () => sidebar.classList.remove('hidden'));

    // Settings Modal
    openSettingsBtn.addEventListener('click', openSettings);
    closeSettingsBtn.addEventListener('click', () => settingsModal.style.display = 'none');
    saveSettingsBtn.addEventListener('click', saveSettings);
    resetSettingsBtn.addEventListener('click', clearSettings);

    // Document Viewer modal close
    closeDocBtn.addEventListener('click', () => documentModal.style.display = 'none');

    // Chat submit
    chatForm.addEventListener('submit', handleChatSubmit);

    // Quick suggestion cards
    document.querySelectorAll('.suggestion-card').forEach(card => {
        card.addEventListener('click', () => {
            const query = card.getAttribute('data-query');
            queryInput.value = query;
            handleChatSubmit();
        });
    });

    // Document search
    docSearch.addEventListener('input', (e) => {
        filterDocumentSidebar(e.target.value);
    });

    // Close modals on background click
    window.addEventListener('click', (e) => {
        if (e.target === settingsModal) settingsModal.style.display = 'none';
        if (e.target === documentModal) documentModal.style.display = 'none';
    });
}

// 2. Health & Engine Status Check
async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/api/health`);
        const data = await res.json();
        
        // Update badge UI
        if (data.status === "online") {
            engineStatusDot.className = "status-dot pulsing";
            updateStatusText();
        }
    } catch (e) {
        engineStatusDot.className = "status-dot offline";
        engineStatusText.textContent = "Server Offline";
    }
}

async function updateStatusText() {
    try {
        const res = await fetch(`${API_BASE}/api/settings`);
        const settings = await res.json();
        if (settings.gemini_active) {
            engineStatusText.textContent = "Gemini LLM Active";
            engineStatusDot.className = "status-dot pulsing";
        } else if (settings.openai_active) {
            engineStatusText.textContent = "GPT-4o RAG Active";
            engineStatusDot.className = "status-dot pulsing";
        } else {
            engineStatusText.textContent = "Offline Simulator";
            engineStatusDot.className = "status-dot pulsing sim";
        }
    } catch (e) {
        engineStatusText.textContent = "Local Server";
    }
}

// 3. Settings Modal Management
async function openSettings() {
    settingsModal.style.display = 'flex';
    loadSettingsState();
}

async function loadSettingsState() {
    try {
        const res = await fetch(`${API_BASE}/api/settings`);
        const data = await res.json();
        
        statusGemini.className = data.gemini_active ? "badge success" : "badge";
        statusGemini.textContent = data.gemini_active ? "Active" : "Inactive";
        
        statusOpenai.className = data.openai_active ? "badge success" : "badge";
        statusOpenai.textContent = data.openai_active ? "Active" : "Inactive";
    } catch (e) {
        console.error("Failed to load settings registry:", e);
    }
}

async function saveSettings() {
    const payload = {
        gemini_key: geminiKeyInput.value ? geminiKeyInput.value : undefined,
        openai_key: openaiKeyInput.value ? openaiKeyInput.value : undefined
    };
    
    try {
        const res = await fetch(`${API_BASE}/api/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const result = await res.json();
        
        if (result.status === "updated") {
            geminiKeyInput.value = "";
            openaiKeyInput.value = "";
            settingsModal.style.display = 'none';
            checkHealth();
            alert("Security parameters and API credentials saved successfully!");
        }
    } catch (e) {
        alert("Failed to update API configurations.");
    }
}

async function clearSettings() {
    const payload = {
        gemini_key: "",
        openai_key: ""
    };
    try {
        await fetch(`${API_BASE}/api/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        geminiKeyInput.value = "";
        openaiKeyInput.value = "";
        settingsModal.style.display = 'none';
        checkHealth();
        alert("All custom API credentials flushed. Fallback to Local Simulator enabled.");
    } catch (e) {
        alert("Clear command failed.");
    }
}

// 4. Fetch and render document Explorer in Sidebar
async function fetchDocuments() {
    try {
        const res = await fetch(`${API_BASE}/api/documents`);
        activeDocumentsRegistry = await res.json();
        renderDocumentsSidebar(activeDocumentsRegistry);
    } catch (e) {
        documentList.innerHTML = `<div class="error">Failed to load policy index.</div>`;
    }
}

function renderDocumentsSidebar(docs) {
    if (docs.length === 0) {
        documentList.innerHTML = `<div class="error">No indexed files.</div>`;
        return;
    }
    
    documentList.innerHTML = "";
    docs.forEach(doc => {
        const item = document.createElement('div');
        item.className = "doc-item";
        
        // Clean display names
        const cleanName = doc.file_name.replace('.txt', '').replace(/_/g, ' ').toUpperCase();
        
        item.innerHTML = `
            <div class="doc-title">${cleanName}</div>
            <div class="doc-cat">${doc.category}</div>
        `;
        
        item.addEventListener('click', () => openDocViewer(doc));
        documentList.appendChild(item);
    });
}

function filterDocumentSidebar(term) {
    const filtered = activeDocumentsRegistry.filter(doc => 
        doc.file_name.toLowerCase().includes(term.toLowerCase()) || 
        doc.category.toLowerCase().includes(term.toLowerCase())
    );
    renderDocumentsSidebar(filtered);
}

// Open the beautifully compiled PDF policy document in a new tab
async function openDocViewer(doc) {
    try {
        const pdfFileName = doc.file_name.replace('.txt', '.pdf');
        const pdfUrl = `${API_BASE}/policies/${pdfFileName}`;
        window.open(pdfUrl, '_blank');
    } catch (e) {
        console.error("Failed to open PDF document:", e);
    }
}

// 5. Chat Flow and Multi-Agent Visual Piping
async function handleChatSubmit(e) {
    if (e) e.preventDefault();
    
    const query = queryInput.value.trim();
    if (!query) return;
    
    // UI Transitions
    welcomeScreen.style.display = 'none';
    messagesContainer.style.style = 'block';
    messagesContainer.style.display = 'flex';
    queryInput.value = "";
    
    // Add user bubble
    appendMessage(query, "user");
    
    // Trigger visual multi-agent trace steps
    pipelineVisualizer.style.display = 'flex';
    resetPipelineVisuals();
    
    // Create AI bubble placeholder
    const aiBubbleId = `ai-msg-${Date.now()}`;
    appendMessagePlaceholder(aiBubbleId);
    
    // Scroll
    scrollToBottom();
    
    try {
        // Step 1: Input Validation
        await animatePipelineStep('step-validation', 500);
        
        // Step 2: Router Agent
        await animatePipelineStep('step-router', 400);
        
        // Shoot API request in parallel
        const responsePromise = fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query })
        });
        
        const res = await responsePromise;
        if (!res.ok) throw new Error("Backend Agent routing failed.");
        const data = await res.json();
        
        // Update Specialist UI Step Label with actual Agent
        specialistLabel.textContent = data.agent;
        
        // Step 3: Specialist Agent
        await animatePipelineStep('step-specialist', 600);
        
        // Step 4: RAG retrieval
        if (data.documents_consulted && data.documents_consulted.length > 0) {
            await animatePipelineStep('step-rag', 600);
        } else {
            // Bypass RAG visually if out of scope or clarification
            document.getElementById('step-rag').style.opacity = 0.2;
        }
        
        // Step 5: Generated Answer
        await animatePipelineStep('step-generate', 300);
        
        // Populate AI bubble with content
        populateAIBubble(aiBubbleId, data);
        
    } catch (err) {
        console.error(err);
        populateAIBubbleError(aiBubbleId);
    } finally {
        // Auto hide pipeline after a small gap
        setTimeout(() => {
            pipelineVisualizer.style.display = 'none';
        }, 3000);
    }
}

// 6. Visual Timeline Animations
function resetPipelineVisuals() {
    const steps = ['step-validation', 'step-router', 'step-specialist', 'step-rag', 'step-generate'];
    steps.forEach(id => {
        const el = document.getElementById(id);
        el.className = "pipeline-step";
        el.style.opacity = "0.4";
    });
    
    // Clear connectors
    document.querySelectorAll('.pipeline-connector').forEach(c => {
        c.className = "pipeline-connector";
    });
    
    specialistLabel.textContent = "Specialist Agent";
}

function animatePipelineStep(stepId, duration) {
    return new Promise(resolve => {
        const el = document.getElementById(stepId);
        
        // Deactivate previous active
        document.querySelectorAll('.pipeline-step.active').forEach(activeStep => {
            activeStep.classList.remove('active');
            activeStep.classList.add('completed');
        });
        
        // Light up connector if applicable
        const steps = ['step-validation', 'step-router', 'step-specialist', 'step-rag', 'step-generate'];
        const index = steps.indexOf(stepId);
        if (index > 0) {
            const connectors = document.querySelectorAll('.pipeline-connector');
            if (connectors[index - 1]) {
                connectors[index - 1].classList.add('active');
            }
        }
        
        el.style.opacity = "1";
        el.classList.add('active');
        
        setTimeout(() => {
            resolve();
        }, duration);
    });
}

// 7. Message Rendering Engines
function appendMessage(text, sender) {
    const msg = document.createElement('div');
    msg.className = `message ${sender}`;
    
    const avatar = sender === 'user' ? 'U' : '✨';
    
    msg.innerHTML = `
        <div class="avatar">${avatar}</div>
        <div class="message-content-wrapper">
            <div class="message-bubble">${formatMarkdown(text)}</div>
        </div>
    `;
    
    messagesContainer.appendChild(msg);
}

function appendMessagePlaceholder(id) {
    const msg = document.createElement('div');
    msg.className = `message ai`;
    msg.id = id;
    
    msg.innerHTML = `
        <div class="avatar">✨</div>
        <div class="message-content-wrapper">
            <div class="message-bubble">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        </div>
    `;
    
    messagesContainer.appendChild(msg);
}

function populateAIBubble(id, data) {
    const msgEl = document.getElementById(id);
    if (!msgEl) return;
    
    const wrapper = msgEl.querySelector('.message-content-wrapper');
    
    // 1. Render main response
    const bubble = wrapper.querySelector('.message-bubble');
    bubble.innerHTML = formatMarkdown(data.answer);
    
    // 2. Render RAG metadata pills
    const metaContainer = document.createElement('div');
    metaContainer.className = "agent-metadata-badge";
    
    let pillsHTML = `
        <div class="meta-pill">Agent: <strong>${data.agent}</strong></div>
    `;
    
    // Consulted Documents
    if (data.documents_consulted && data.documents_consulted.length > 0) {
        const uniqueDocs = [...new Set(data.documents_consulted.map(d => d.file_name))];
        uniqueDocs.forEach(docName => {
            const cleanDoc = docName.replace('.txt', '').replace(/_/g, ' ').toUpperCase();
            pillsHTML += `<div class="meta-pill">Source: <strong>${cleanDoc}</strong></div>`;
        });
    }
    
    // Escalation Path
    if (data.escalation_path) {
        const emailMatch = data.escalation_path.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/);
        const emailLink = emailMatch ? `mailto:${emailMatch[0]}` : "#";
        
        pillsHTML += `
            <a href="${emailLink}" class="meta-pill escalate">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path><polyline points="22,6 12,13 2,6"></polyline></svg>
                Escalate: <strong>${data.escalation_path}</strong>
            </a>
        `;
    }
    
    metaContainer.innerHTML = pillsHTML;
    wrapper.appendChild(metaContainer);
    
    // 3. Render Collapsible Telemetry
    const telemetry = document.createElement('div');
    telemetry.className = "collapsible-telemetry";
    
    const logsId = `logs-${Date.now()}`;
    telemetry.innerHTML = `
        <div class="telemetry-header" onclick="toggleLogs('${logsId}')">
            <span>🔍 Agent Pipeline Telemetry Log</span>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="6 9 12 15 18 9"></polyline></svg>
        </div>
        <div class="telemetry-content" id="${logsId}">
            <ul>
                ${data.trace_logs.map(log => `<li>&gt; ${log}</li>`).join('')}
            </ul>
        </div>
    `;
    
    wrapper.appendChild(telemetry);
    scrollToBottom();
}

function populateAIBubbleError(id) {
    const msgEl = document.getElementById(id);
    if (!msgEl) return;
    
    const bubble = msgEl.querySelector('.message-bubble');
    bubble.innerHTML = `<span style="color:var(--danger)">An error occurred. The HR routing engine could not resolve your query at this moment. Please try again.</span>`;
}

// Global toggle for trace logs
window.toggleLogs = function(id) {
    const el = document.getElementById(id);
    if (el.style.display === 'block') {
        el.style.display = 'none';
    } else {
        el.style.display = 'block';
    }
};

// Extremely simple and fast markdown parser for lists and headers
function formatMarkdown(text) {
    if (!text) return "";
    let html = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    // Headers
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');

    // Bold
    html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');

    // Horizontal Rule
    html = html.replace(/^---$/gim, '<hr style="border: 0; border-top: 1px solid var(--border-color); margin: 15px 0;">');

    // Bullet Lists (convert single * or - bullets)
    html = html.replace(/^\s*[\*\-]\s+(.*$)/gim, '<li>$1</li>');
    // Wrap consecutive list items in <ul>
    html = html.replace(/(<li>.*<\/li>)/gim, '<ul>$1</ul>');
    // Remove nested duplicates (hacky but works for standard agent markdowns)
    html = html.replace(/<\/ul>\s*<ul>/gim, '');

    // Ordered Lists
    html = html.replace(/^\s*\d+\.\s+(.*$)/gim, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>)/gim, '<ol>$1</ol>');
    html = html.replace(/<\/ol>\s*<ol>/gim, '');

    // Multi-line spacing
    html = html.replace(/\n\n/g, '<br><br>');

    return html;
}

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    // Scroll window/viewport if smaller
    window.scrollTo({
        top: document.body.scrollHeight,
        behavior: 'smooth'
    });
}
