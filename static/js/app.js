let selectedFiles = [];

// File selection handler
document.getElementById('fileInput').addEventListener('change', function(e) {
    selectedFiles = Array.from(e.target.files);
    const uploadBtn = document.getElementById('uploadBtn');
    
    if (selectedFiles.length > 0) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = `Process ${selectedFiles.length} File(s)`;
    } else {
        uploadBtn.disabled = true;
        uploadBtn.textContent = 'Process Documents';
    }
});

// Upload files
async function uploadFiles() {
    if (selectedFiles.length === 0) {
        alert('Please select files first');
        return;
    }

    const formData = new FormData();
    selectedFiles.forEach(file => {
        formData.append('files', file);
    });

    const uploadBtn = document.getElementById('uploadBtn');
    const progressDiv = document.getElementById('uploadProgress');
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');

    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<div class="loader mx-auto"></div>';
    progressDiv.classList.remove('hidden');
    progressText.textContent = 'Uploading and processing...';

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.error) {
            alert('Error: ' + data.error);
            return;
        }

        progressBar.style.width = '100%';
        progressText.textContent = `✅ Processed ${data.documents.length} document(s) with ${data.total_chunks} chunks`;

        // Update UI
        updateDocumentList(data.documents);
        document.getElementById('chunkCount').textContent = `${data.total_chunks} chunks`;
        document.getElementById('clearBtn').classList.remove('hidden');

        // Add system message
        addMessage('system', `✅ Successfully processed ${data.documents.length} document(s). You can now ask questions!`);

        // Reset
        setTimeout(() => {
            progressDiv.classList.add('hidden');
            progressBar.style.width = '0%';
            selectedFiles = [];
            document.getElementById('fileInput').value = '';
            uploadBtn.disabled = true;
            uploadBtn.textContent = 'Process Documents';
        }, 2000);

    } catch (error) {
        alert('Upload failed: ' + error.message);
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Process Documents';
    }
}

// Update document list
function updateDocumentList(documents) {
    const docItems = document.getElementById('docItems');
    docItems.innerHTML = documents.map(doc => `
        <div class="bg-gray-50 p-3 rounded-lg">
            <p class="font-medium text-gray-900 truncate">📄 ${doc.name}</p>
            <p class="text-xs text-gray-500 mt-1">
                ${(doc.size / 1024).toFixed(1)} KB • ${doc.words.toLocaleString()} words • ${doc.chunks} chunks
            </p>
        </div>
    `).join('');
}

// Send query
async function sendQuery() {
    const input = document.getElementById('queryInput');
    const apiKey = document.getElementById('apiKey').value;
    const query = input.value.trim();

    if (!query) {
        alert('Please enter a question');
        return;
    }

    if (!apiKey) {
        alert('Please enter your Anthropic API key');
        return;
    }

    // Add user message
    addMessage('user', query);
    input.value = '';

    // Add loading message
    const loadingId = addMessage('assistant', '<div class="flex items-center gap-2"><div class="loader"></div><span>Searching documents and generating answer...</span></div>');

    try {
        const response = await fetch('/api/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                query: query,
                api_key: apiKey
            })
        });

        const data = await response.json();

        // Remove loading message
        document.getElementById(loadingId).remove();

        if (data.error) {
            addMessage('system', '❌ Error: ' + data.error);
            return;
        }

        // Add assistant message
        addMessage('assistant', data.answer, data.sources, data.relevance_scores);

    } catch (error) {
        document.getElementById(loadingId).remove();
        addMessage('system', '❌ Error: ' + error.message);
    }
}

// Add message to chat
function addMessage(role, content, sources = [], scores = []) {
    const messagesDiv = document.getElementById('chatMessages');
    const messageId = 'msg-' + Date.now();
    
    let messageClass = '';
    if (role === 'user') {
        messageClass = 'bg-gradient-to-r from-purple-600 to-blue-600 text-white ml-auto';
    } else if (role === 'assistant') {
        messageClass = 'bg-white border-2 border-blue-100';
    } else {
        messageClass = 'bg-yellow-100 border border-yellow-300 text-yellow-900';
    }

    const sourcesHtml = sources && sources.length > 0 ? `
        <div class="mt-3 pt-3 border-t border-gray-200">
            <p class="text-xs font-bold text-gray-600">📚 Sources:</p>
            <p class="text-xs text-gray-500 mt-1">${sources.join(', ')}</p>
            ${scores && scores.length > 0 ? `
                <p class="text-xs text-blue-600 mt-2">Top relevance: ${scores.join(' • ')}</p>
            ` : ''}
        </div>
    ` : '';

    const messageHtml = `
        <div id="${messageId}" class="message flex ${role === 'user' ? 'justify-end' : 'justify-start'}">
            <div class="max-w-3xl rounded-2xl px-5 py-3 shadow-lg ${messageClass}">
                <div class="whitespace-pre-wrap leading-relaxed">${content}</div>
                ${sourcesHtml}
            </div>
        </div>
    `;

    messagesDiv.insertAdjacentHTML('beforeend', messageHtml);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;

    return messageId;
}

// Clear documents
async function clearDocuments() {
    if (!confirm('Are you sure you want to clear all documents?')) {
        return;
    }

    try {
        await fetch('/api/clear', {
            method: 'POST'
        });

        document.getElementById('docItems').innerHTML = '<p>No documents uploaded</p>';
        document.getElementById('chunkCount').textContent = '0 chunks';
        document.getElementById('clearBtn').classList.add('hidden');
        document.getElementById('chatMessages').innerHTML = `
            <div class="text-center text-gray-500 mt-20">
                <div class="text-6xl mb-4">🧠</div>
                <p class="text-xl font-bold text-gray-700">Welcome to RAG Chatbot</p>
                <p class="text-sm mt-2">Upload documents to get started</p>
            </div>
        `;
    } catch (error) {
        alert('Error clearing documents: ' + error.message);
    }
}