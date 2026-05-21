/* ==========================================================================
   script.js - DocuMind AI Frontend Logic Client
   Handles state management, fetch API requests, UI updates, and polling.
   ========================================================================== */

const API_BASE = `${window.location.origin}/api`;

// ── UTILITIES & HELPERS ──────────────────────────────────────────────────────

/**
 * Creates and displays a toast notification in the UI.
 * @param {string} message - Text message to show
 * @param {'info' | 'success' | 'warning' | 'error'} type - Style type
 */
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    // Icon selection based on type
    let icon = '';
    if (type === 'success') {
        icon = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>`;
    } else if (type === 'error') {
        icon = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>`;
    } else if (type === 'warning') {
        icon = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>`;
    } else {
        icon = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>`;
    }

    toast.innerHTML = `
        ${icon}
        <div>${message}</div>
    `;

    container.appendChild(toast);

    // Fade and slide out toast
    setTimeout(() => {
        toast.style.animation = 'toastSlideIn 0.3s cubic-bezier(0.16, 1, 0.3, 1) reverse forwards';
        setTimeout(() => toast.remove(), 350);
    }, 4000);
}

/**
 * Format bytes into human readable sizes.
 */
function formatBytes(bytes, decimals = 2) {
    if (!bytes || bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

/**
 * Returns document status HTML.
 */
function getStatusBadge(status) {
    switch (status) {
        case 'pending':
            return `<span class="status-badge status-pending">Pending</span>`;
        case 'processing':
            return `<span class="status-badge status-processing"><span class="spinner" style="width: 10px; height: 10px; border-width: 1px; margin-right: 4px;"></span>Analyzing...</span>`;
        case 'done':
            return `<span class="status-badge status-done">Ready</span>`;
        case 'failed':
            return `<span class="status-badge status-failed">Failed</span>`;
        default:
            return `<span class="status-badge">${status}</span>`;
    }
}


// ── HOMEPAGE LOGIC (index.html) ──────────────────────────────────────────────

function initHomepage() {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileDetails = document.getElementById('file-details');
    const selectedFileName = document.getElementById('selected-file-name');
    const selectedFileSize = document.getElementById('selected-file-size');
    const btnCancelUpload = document.getElementById('btn-cancel-upload');
    const uploadForm = document.getElementById('upload-form');
    const btnSubmitUpload = document.getElementById('btn-submit-upload');
    const uploadSpinner = document.getElementById('upload-spinner');
    const documentGrid = document.getElementById('document-grid');

    let selectedFile = null;

    // Load Documents Library
    async function loadDocuments() {
        try {
            const res = await fetch(`${API_BASE}/pdf/documents`);
            if (!res.ok) throw new Error('Failed to load documents');
            const data = await res.json();
            renderDocumentsList(data.documents);
        } catch (err) {
            console.error(err);
            documentGrid.innerHTML = `
                <div class="empty-state" style="border-color: var(--error); color: var(--error);">
                    <h3>Unable to Load Documents</h3>
                    <p>Make sure the backend FastAPI service is running and PostgreSQL is accessible.</p>
                </div>
            `;
        }
    }

    // Render documents list grid
    function renderDocumentsList(docs) {
        if (!docs || docs.length === 0) {
            documentGrid.innerHTML = `
                <div class="empty-state">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                        <line x1="9" y1="15" x2="15" y2="15"></line>
                        <line x1="9" y1="12" x2="15" y2="12"></line>
                    </svg>
                    <h3>No PDF Documents Yet</h3>
                    <p>Upload your first PDF document to get started chatting with AI.</p>
                </div>
            `;
            return;
        }

        documentGrid.innerHTML = '';
        let hasProcessing = false;

        docs.forEach(doc => {
            const isDone = doc.is_processed === 'done';
            if (doc.is_processed === 'processing' || doc.is_processed === 'pending') {
                hasProcessing = true;
            }

            const card = document.createElement('div');
            card.className = 'doc-card';
            card.innerHTML = `
                <div class="doc-info">
                    <div class="doc-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"></path>
                            <polyline points="14 2 14 8 20 8"></polyline>
                        </svg>
                    </div>
                    <div class="doc-details">
                        <div class="doc-name" title="${doc.filename}">${doc.filename}</div>
                        <div class="doc-meta">
                            Size: ${formatBytes(doc.file_size)} &bull; ${doc.page_count ? doc.page_count + ' Pages' : 'Calculating pages'}
                        </div>
                        ${getStatusBadge(doc.is_processed)}
                    </div>
                </div>
                <div class="doc-actions">
                    <button class="btn btn-primary" onclick="window.location.href='/chat?doc_id=${doc.id}'" ${!isDone ? 'disabled' : ''}>
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                        </svg>
                        Chat
                    </button>
                    <button class="btn btn-secondary btn-danger btn-icon" onclick="deleteDocument(event, ${doc.id})">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                            <polyline points="3 6 5 6 21 6"></polyline>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                        </svg>
                    </button>
                </div>
            `;
            documentGrid.appendChild(card);
        });

        // If there's document analysis pending or processing, poll the list
        if (hasProcessing) {
            setTimeout(loadDocuments, 4000);
        }
    }

    // Exposed to grid events
    window.deleteDocument = async function(e, id) {
        e.stopPropagation();
        if (!confirm('Are you sure you want to delete this document and its entire conversation history?')) return;
        try {
            const res = await fetch(`${API_BASE}/pdf/documents/${id}`, { method: 'DELETE' });
            if (!res.ok) throw new Error('Deletion failed');
            showToast('Document deleted successfully', 'success');
            loadDocuments();
        } catch (err) {
            showToast('Failed to delete document', 'error');
        }
    };

    // Drag-and-drop triggers
    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    ['dragleave', 'dragend'].forEach(evt => {
        dropZone.addEventListener(evt, () => {
            dropZone.classList.remove('dragover');
        });
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            handleFileSelection(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length) {
            handleFileSelection(fileInput.files[0]);
        }
    });

    function handleFileSelection(file) {
        if (!file.name.toLowerCase().endsWith('.pdf')) {
            showToast('Only PDF files are supported', 'warning');
            return;
        }
        selectedFile = file;
        selectedFileName.innerText = file.name;
        selectedFileSize.innerText = formatBytes(file.size);
        dropZone.style.display = 'none';
        fileDetails.style.display = 'block';
    }

    btnCancelUpload.addEventListener('click', () => {
        selectedFile = null;
        fileInput.value = '';
        dropZone.style.display = 'flex';
        fileDetails.style.display = 'none';
    });

    // Form Submission / Upload
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!selectedFile) return;

        const formData = new FormData();
        formData.append('file', selectedFile);

        btnSubmitUpload.disabled = true;
        uploadSpinner.style.display = 'block';

        try {
            const res = await fetch(`${API_BASE}/pdf/upload`, {
                method: 'POST',
                body: formData
            });

            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || 'Upload failed');
            }

            showToast('PDF uploaded successfully! Embedding and indexing chunks in background...', 'success');
            
            // Clean state
            selectedFile = null;
            fileInput.value = '';
            dropZone.style.display = 'flex';
            fileDetails.style.display = 'none';

            loadDocuments();
        } catch (err) {
            showToast(err.message, 'error');
        } finally {
            btnSubmitUpload.disabled = false;
            uploadSpinner.style.display = 'none';
        }
    });

    // Initialize document listing
    loadDocuments();
}


// ── CHAT WORKSPACE LOGIC (chat.html) ─────────────────────────────────────────

function initChatWorkspace() {
    const urlParams = new URLSearchParams(window.location.search);
    const docId = urlParams.get('doc_id');

    if (!docId) {
        window.location.href = '/';
        return;
    }

    const chatDocName = document.getElementById('chat-doc-name');
    const chatDocSize = document.getElementById('chat-doc-size');
    const chatHistoryArea = document.getElementById('chat-history-area');
    const chatHistoryItems = document.getElementById('chat-history-items');
    const chatInput = document.getElementById('chat-input');
    const chatForm = document.getElementById('chat-form');
    const btnSendMessage = document.getElementById('btn-send-message');
    const btnClearHistory = document.getElementById('btn-clear-history');
    const welcomePlaceholder = document.getElementById('chat-welcome-placeholder');

    let documentMetadata = null;

    // Load Document Metadata
    async function loadDocumentMeta() {
        try {
            const res = await fetch(`${API_BASE}/pdf/documents/${docId}`);
            if (!res.ok) throw new Error('Document not found');
            documentMetadata = await res.json();
            
            chatDocName.innerText = documentMetadata.filename;
            chatDocSize.innerHTML = `${documentMetadata.page_count || '?'} Pages &bull; ${formatBytes(documentMetadata.file_size)}`;
            
            if (documentMetadata.is_processed !== 'done') {
                showToast('This document is not ready yet. Redirecting to home...', 'warning');
                setTimeout(() => window.location.href = '/', 2000);
            }
        } catch (err) {
            showToast('Error loading active document.', 'error');
            setTimeout(() => window.location.href = '/', 1500);
        }
    }

    // Load Chats history list
    async function loadChats() {
        try {
            const res = await fetch(`${API_BASE}/chat/history/${docId}`);
            if (!res.ok) throw new Error('Failed to retrieve history');
            const data = await res.json();
            renderChatHistory(data.chats);
        } catch (err) {
            console.error(err);
            showToast('Unable to fetch history chats list.', 'error');
        }
    }

    function renderChatHistory(chats) {
        if (!chats || chats.length === 0) {
            welcomePlaceholder.style.display = 'block';
            chatHistoryItems.innerHTML = `
                <div style="font-size: 0.8rem; color: var(--text-muted); padding: 1rem 0.5rem;">
                    No questions asked yet.
                </div>
            `;
            return;
        }

        welcomePlaceholder.style.display = 'none';
        
        // Reverse array to display oldest first in scroll viewport
        const reversedChats = [...chats].reverse();
        
        // Main view content clear and render
        chatHistoryArea.innerHTML = '';
        reversedChats.forEach(chat => {
            appendMessageBubble(chat.question, 'user');
            appendMessageBubble(chat.answer, 'ai');
        });

        // Sidebar list questions links render
        chatHistoryItems.innerHTML = '';
        chats.forEach(chat => {
            const item = document.createElement('div');
            item.className = 'history-item';
            item.title = chat.question;
            item.innerText = chat.question;
            item.addEventListener('click', () => {
                // Focus / find query visual trigger
                showToast('Chat dialogue focused', 'info');
            });
            chatHistoryItems.appendChild(item);
        });

        scrollToBottom();
    }

    // Append standard bubble HTML
    function appendMessageBubble(text, sender) {
        const bubble = document.createElement('div');
        bubble.className = `message-bubble message-${sender}`;
        
        const avatarChar = sender === 'user' ? 'U' : 'AI';
        
        bubble.innerHTML = `
            <div class="avatar avatar-${sender}">${avatarChar}</div>
            <div class="message-content">${escapeHTML(text)}</div>
        `;
        
        chatHistoryArea.appendChild(bubble);
        scrollToBottom();
    }

    function escapeHTML(str) {
        return str
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // Auto scroll bottom
    function scrollToBottom() {
        chatHistoryArea.scrollTop = chatHistoryArea.scrollHeight;
    }

    // Dynamic sizing and validation for text area
    chatInput.addEventListener('input', () => {
        // Adjust text height dynamically
        chatInput.style.height = '24px';
        chatInput.style.height = `${chatInput.scrollHeight - 16}px`;

        // Enable or disable send button
        btnSendMessage.disabled = chatInput.value.trim().length === 0;
    });

    // Chat submit
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const question = chatInput.value.trim();
        if (!question) return;

        // Clear input state
        chatInput.value = '';
        chatInput.style.height = '24px';
        btnSendMessage.disabled = true;

        welcomePlaceholder.style.display = 'none';

        // Add user question to viewport
        appendMessageBubble(question, 'user');

        // Add dummy typing indicator bubble for AI
        const typingBubble = document.createElement('div');
        typingBubble.className = 'message-bubble message-ai';
        typingBubble.id = 'ai-typing-indicator';
        typingBubble.innerHTML = `
            <div class="avatar avatar-ai">AI</div>
            <div class="message-content">
                <div class="typing-indicator">
                    <span class="typing-dot"></span>
                    <span class="typing-dot"></span>
                    <span class="typing-dot"></span>
                </div>
            </div>
        `;
        chatHistoryArea.appendChild(typingBubble);
        scrollToBottom();

        try {
            const res = await fetch(`${API_BASE}/chat/ask`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    document_id: parseInt(docId),
                    question: question
                })
            });

            // Remove indicator
            document.getElementById('ai-typing-indicator')?.remove();

            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || 'Failed to query AI');
            }

            const data = await res.json();
            appendMessageBubble(data.answer, 'ai');
            loadChats(); // refresh lists
        } catch (err) {
            document.getElementById('ai-typing-indicator')?.remove();
            showToast(err.message, 'error');
            appendMessageBubble(`Error: ${err.message}`, 'ai');
        }
    });

    // Handle typing keyboard Enter submit (without Shift+Enter)
    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm.dispatchEvent(new Event('submit'));
        }
    });

    // Clear document dialogue history
    btnClearHistory.addEventListener('click', async () => {
        if (!confirm('Are you sure you want to clear the entire chat history for this document?')) return;
        try {
            const res = await fetch(`${API_BASE}/chat/history/${docId}`, { method: 'DELETE' });
            if (!res.ok) throw new Error('Clear failed');
            showToast('Chat history cleared', 'success');
            loadChats();
        } catch (err) {
            showToast('Failed to clear chat history', 'error');
        }
    });

    // Initialize Workspace
    loadDocumentMeta();
    loadChats();
}


// ── ENTRY ROUTER ─────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;
    if (path.includes('/chat')) {
        initChatWorkspace();
    } else {
        initHomepage();
    }
});
