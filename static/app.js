// DOM Element Handles
const sidebar = document.getElementById('sidebar');
const hideSidebarBtn = document.getElementById('hide-sidebar-btn');
const showSidebarBtn = document.getElementById('show-sidebar-btn');
const welcomeScreen = document.getElementById('welcome-screen');
const messagesContainer = document.getElementById('messages-container');
const queryInput = document.getElementById('query-input');
const chatForm = document.getElementById('chat-form');
const pipelineVisualizer = document.getElementById('pipeline-visualizer');
const specialistLabel = document.getElementById('specialist-label');
const engineStatusText = document.getElementById('engine-status-text');
const engineStatusDot = document.querySelector('#engine-status-badge .status-dot');
const chatHistoryList = document.getElementById('chat-history-list');
const noHistoryTip = document.getElementById('no-history-tip');
const newSessionBtn = document.getElementById('new-session-btn');

// Modals
const settingsModal = document.getElementById('settings-modal');
const openSettingsBtn = document.getElementById('open-settings-btn');
const closeSettingsBtn = document.getElementById('close-settings-btn');
const saveSettingsBtn = document.getElementById('save-settings-btn');
const resetSettingsBtn = document.getElementById('reset-settings-btn');
const resetSessionBtn = document.getElementById('reset-session-btn');
const ollamaHostInput = document.getElementById('ollama-host-input');
const ollamaModelInput = document.getElementById('ollama-model-input');
const statusOllama = document.getElementById('status-ollama');
const sessionIdText = document.getElementById('session-id-text');

// API Endpoint URLs
const API_BASE = window.location.origin;
const USER_SESSION_STORAGE_KEY = 'hr_policy_user_session_id';
const CHAT_SESSIONS_STORAGE_KEY = 'hr_policy_chat_sessions_v1';
const ACTIVE_CHAT_SESSION_KEY = 'hr_policy_active_chat_session_v1';
const MAX_STORED_SESSIONS = 25;
const MAX_HISTORY_CONTEXT_TURNS = 8;

let chatSessions = [];
let activeChatSessionId = null;

function generateClientId(prefix) {
    return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

function generateUserSessionId() {
    return (window.crypto && window.crypto.randomUUID)
        ? window.crypto.randomUUID()
        : generateClientId('u');
}

function setUserSessionId(id) {
    try {
        localStorage.setItem(USER_SESSION_STORAGE_KEY, id);
    } catch (e) {
        // Ignore localStorage write failures.
    }
}

function getOrCreateUserSessionId() {
    try {
        const existing = localStorage.getItem(USER_SESSION_STORAGE_KEY);
        if (existing && existing.trim()) {
            return existing;
        }

        const generated = generateUserSessionId();

        setUserSessionId(generated);
        return generated;
    } catch (e) {
        return generateUserSessionId();
    }
}

function loadChatSessions() {
    try {
        const raw = localStorage.getItem(CHAT_SESSIONS_STORAGE_KEY);
        const parsed = raw ? JSON.parse(raw) : [];
        if (!Array.isArray(parsed)) {
            return [];
        }

        return parsed
            .filter(s => s && typeof s === 'object' && s.id)
            .map(s => ({
                id: s.id,
                title: (s.title || 'New session').toString(),
                userSessionId: s.userSessionId || generateUserSessionId(),
                createdAt: Number(s.createdAt) || Date.now(),
                updatedAt: Number(s.updatedAt) || Date.now(),
                messages: Array.isArray(s.messages) ? s.messages : []
            }))
            .sort((a, b) => b.updatedAt - a.updatedAt);
    } catch (e) {
        return [];
    }
}

function saveChatSessions() {
    try {
        chatSessions = chatSessions
            .sort((a, b) => b.updatedAt - a.updatedAt)
            .slice(0, MAX_STORED_SESSIONS);
        localStorage.setItem(CHAT_SESSIONS_STORAGE_KEY, JSON.stringify(chatSessions));
        if (activeChatSessionId) {
            localStorage.setItem(ACTIVE_CHAT_SESSION_KEY, activeChatSessionId);
        }
    } catch (e) {
        // Ignore persistence failures and continue in memory.
    }
}

function getActiveSession() {
    return chatSessions.find(s => s.id === activeChatSessionId) || null;
}

function createSessionTitle(query) {
    if (!query) {
        return 'New session';
    }
    const clean = query.trim().replace(/\s+/g, ' ');
    return clean.length > 56 ? `${clean.slice(0, 56)}...` : clean;
}

function formatSessionTime(ts) {
    try {
        return new Date(ts).toLocaleString([], {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    } catch (e) {
        return '';
    }
}

function renderHistorySidebar() {
    if (!chatHistoryList || !noHistoryTip) {
        return;
    }

    chatHistoryList.innerHTML = '';

    if (!chatSessions.length) {
        noHistoryTip.style.display = 'block';
        return;
    }

    noHistoryTip.style.display = 'none';

    chatSessions.forEach(session => {
        const item = document.createElement('div');
        item.className = `history-item${session.id === activeChatSessionId ? ' active' : ''}`;
        item.dataset.sessionId = session.id;

        const lastUserMessage = [...session.messages].reverse().find(m => m.role === 'user');
        const preview = lastUserMessage ? lastUserMessage.content : 'No queries yet';

        item.innerHTML = `
            <div class="history-item-title">${escapeHtml(session.title || 'New session')}</div>
            <div class="history-item-preview">${escapeHtml(preview)}</div>
            <div class="history-item-meta">${formatSessionTime(session.updatedAt)}</div>
        `;

        item.addEventListener('click', () => switchSession(session.id));
        chatHistoryList.appendChild(item);
    });
}

function createNewSession(options = {}) {
    const session = {
        id: generateClientId('session'),
        title: 'New session',
        userSessionId: generateUserSessionId(),
        createdAt: Date.now(),
        updatedAt: Date.now(),
        messages: []
    };

    chatSessions.unshift(session);
    activeChatSessionId = session.id;
    setUserSessionId(session.userSessionId);

    saveChatSessions();
    renderHistorySidebar();
    renderSessionId();

    if (!options.skipUIReset) {
        renderActiveSessionMessages();
    }

    return session;
}

function ensureActiveSession() {
    let session = getActiveSession();
    if (!session) {
        session = createNewSession({ skipUIReset: true });
    }
    return session;
}

function switchSession(sessionId) {
    const target = chatSessions.find(s => s.id === sessionId);
    if (!target) {
        return;
    }

    activeChatSessionId = target.id;
    setUserSessionId(target.userSessionId || generateUserSessionId());
    if (!target.userSessionId) {
        target.userSessionId = getOrCreateUserSessionId();
    }

    saveChatSessions();
    renderSessionId();
    renderHistorySidebar();
    renderActiveSessionMessages();
}

function extractStorableResponseData(data) {
    return {
        agent: data.agent,
        documents_consulted: data.documents_consulted || [],
        escalation_path: data.escalation_path || null,
        trace_logs: data.trace_logs || [],
        cache: data.cache || null,
        router_metrics: data.router_metrics || null
    };
}

function buildHistoryTurns(messages) {
    const turns = [];
    let pendingUser = null;

    for (const msg of messages) {
        if (msg.role === 'user') {
            pendingUser = msg.content;
            continue;
        }

        if (msg.role === 'assistant' && pendingUser) {
            turns.push({ user: pendingUser, assistant: msg.content || '' });
            pendingUser = null;
        }
    }

    return turns.slice(-MAX_HISTORY_CONTEXT_TURNS);
}

function renderActiveSessionMessages() {
    const session = getActiveSession();
    messagesContainer.innerHTML = '';

    if (!session || !Array.isArray(session.messages) || session.messages.length === 0) {
        welcomeScreen.style.display = 'flex';
        messagesContainer.style.display = 'none';
        return;
    }

    welcomeScreen.style.display = 'none';
    messagesContainer.style.display = 'flex';

    session.messages.forEach(msg => {
        if (msg.role === 'user') {
            appendMessage(msg.content, 'user');
            return;
        }

        if (msg.role === 'assistant') {
            const restoredId = generateClientId('ai-msg');
            appendMessagePlaceholder(restoredId);

            const stored = msg.responseData || {};
            populateAIBubble(restoredId, {
                answer: msg.content,
                agent: stored.agent || 'HR Assistant',
                documents_consulted: stored.documents_consulted || [],
                escalation_path: stored.escalation_path || null,
                trace_logs: stored.trace_logs || ['Restored from session history.'],
                cache: stored.cache || null,
                router_metrics: stored.router_metrics || null
            });
        }
    });

    scrollToBottom();
}

function initializeSessionHistory() {
    chatSessions = loadChatSessions();

    try {
        activeChatSessionId = localStorage.getItem(ACTIVE_CHAT_SESSION_KEY);
    } catch (e) {
        activeChatSessionId = null;
    }

    if (!activeChatSessionId || !chatSessions.some(s => s.id === activeChatSessionId)) {
        if (chatSessions.length) {
            activeChatSessionId = chatSessions[0].id;
        } else {
            createNewSession({ skipUIReset: true });
        }
    }

    const active = ensureActiveSession();
    if (active && active.userSessionId) {
        setUserSessionId(active.userSessionId);
    }

    saveChatSessions();
    renderHistorySidebar();
    renderSessionId();
    renderActiveSessionMessages();
}

function escapeHtml(text) {
    return String(text || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function renderSessionId() {
    if (!sessionIdText) return;
    sessionIdText.textContent = getOrCreateUserSessionId();
}

function resetUserSessionId() {
    createNewSession();
    const active = ensureActiveSession();
    alert(`New session started. Session ID: ${active.userSessionId}`);
}

// 1. Initial Load & Setup
document.addEventListener('DOMContentLoaded', () => {
    initializeSessionHistory();
    checkHealth();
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
    if (resetSessionBtn) {
        resetSessionBtn.addEventListener('click', resetUserSessionId);
    }
    if (newSessionBtn) {
        newSessionBtn.addEventListener('click', () => createNewSession());
    }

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

    // Close modals on background click
    window.addEventListener('click', (e) => {
        if (e.target === settingsModal) settingsModal.style.display = 'none';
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
        if (settings.ollama_active) {
            engineStatusText.textContent = `Ollama Active (${settings.ollama_model || 'llama3.1:8b'})`;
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
        renderSessionId();

        statusOllama.className = data.ollama_active ? "badge success" : "badge";
        statusOllama.textContent = data.ollama_active ? "Active" : "Inactive";

        if (ollamaHostInput) {
            ollamaHostInput.value = data.ollama_host || "http://localhost:11434";
        }
        if (ollamaModelInput) {
            ollamaModelInput.value = data.ollama_model || "llama3.1:8b";
        }
    } catch (e) {
        console.error("Failed to load settings registry:", e);
        renderSessionId();
    }
}

async function saveSettings() {
    const payload = {
        ollama_host: ollamaHostInput.value ? ollamaHostInput.value : undefined,
        ollama_model: ollamaModelInput.value ? ollamaModelInput.value : undefined
    };
    
    try {
        const res = await fetch(`${API_BASE}/api/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const result = await res.json();
        
        if (result.status === "updated") {
            settingsModal.style.display = 'none';
            checkHealth();
            alert("Ollama configuration saved successfully!");
        }
    } catch (e) {
        alert("Failed to update Ollama configuration.");
    }
}

async function clearSettings() {
    const payload = {
        ollama_host: "http://localhost:11434",
        ollama_model: "llama3.1:8b"
    };
    try {
        await fetch(`${API_BASE}/api/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        ollamaHostInput.value = "http://localhost:11434";
        ollamaModelInput.value = "llama3.1:8b";
        settingsModal.style.display = 'none';
        checkHealth();
        alert("Ollama settings reset. Fallback simulator remains available.");
    } catch (e) {
        alert("Clear command failed.");
    }
}

// 4. Chat Flow and Multi-Agent Visual Piping
async function handleChatSubmit(e) {
    if (e) e.preventDefault();
    
    const query = queryInput.value.trim();
    if (!query) return;
    
    // UI Transitions
    welcomeScreen.style.display = 'none';
    messagesContainer.style.display = 'flex';
    queryInput.value = "";

    const activeSession = ensureActiveSession();
    if (activeSession.title === 'New session' && (!activeSession.messages || activeSession.messages.length === 0)) {
        activeSession.title = createSessionTitle(query);
    }
    
    // Add user bubble
    appendMessage(query, "user");
    activeSession.messages.push({
        role: 'user',
        content: query,
        at: Date.now()
    });
    activeSession.updatedAt = Date.now();
    saveChatSessions();
    renderHistorySidebar();
    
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
            body: JSON.stringify({
                query: query,
                context: {
                    user_session_id: activeSession.userSessionId || getOrCreateUserSessionId(),
                    history: buildHistoryTurns(activeSession.messages)
                }
            })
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

        activeSession.messages.push({
            role: 'assistant',
            content: data.answer || '',
            responseData: extractStorableResponseData(data),
            at: Date.now()
        });
        activeSession.updatedAt = Date.now();
        saveChatSessions();
        renderHistorySidebar();
        
    } catch (err) {
        console.error(err);
        populateAIBubbleError(aiBubbleId);

        activeSession.messages.push({
            role: 'assistant',
            content: 'An error occurred while generating the response.',
            responseData: {
                agent: 'System',
                documents_consulted: [],
                escalation_path: null,
                trace_logs: ['Error response generated on client.'],
                cache: null,
                router_metrics: null
            },
            at: Date.now()
        });
        activeSession.updatedAt = Date.now();
        saveChatSessions();
        renderHistorySidebar();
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

    const responseSource = getResponseSourceMeta(data);
    
    let pillsHTML = `
        <div class="meta-pill source-pill ${responseSource.cssClass}">
            <span class="source-dot"></span>
            Response: <strong>${responseSource.label}</strong>
        </div>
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

function getResponseSourceMeta(data) {
    const cache = data && data.cache ? data.cache : null;
    const firstTrace = data && Array.isArray(data.trace_logs) && data.trace_logs.length > 0
        ? String(data.trace_logs[0])
        : "";

    if (firstTrace.toLowerCase().includes("cache hit")) {
        const cacheMatch = firstTrace.match(/served from\s+([a-z0-9_\-]+)/i);
        const backend = cacheMatch ? cacheMatch[1].toUpperCase() : "CACHE";
        return {
            label: `CACHE HIT (${backend})`,
            cssClass: "source-cache-hit"
        };
    }

    if (cache && cache.hit === true) {
        const backend = (cache.backend || "cache").toString().toUpperCase();
        return {
            label: `CACHE HIT (${backend})`,
            cssClass: "source-cache-hit"
        };
    }

    if (cache && cache.hit === false) {
        return {
            label: "FRESH GENERATION (CACHE MISS)",
            cssClass: "source-cache-miss"
        };
    }

    const method = data && data.router_metrics && data.router_metrics.method
        ? data.router_metrics.method
        : "Unknown";

    return {
        label: `FRESH GENERATION (${method})`,
        cssClass: "source-unknown"
    };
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
