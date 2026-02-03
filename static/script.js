const chatContainer = document.getElementById('chatContainer');
const welcomeScreen = document.getElementById('welcomeScreen');
const messagesArea = document.getElementById('messagesArea');
const userInput = document.getElementById('userInput');
const sendBtn = document.getElementById('sendBtn');

let isFirstMessage = true;
let isProcessing = false;

// Auto-focus input
userInput.focus();

// Event Listeners
sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text || isProcessing) return;

    // UI Updates
    userInput.value = '';
    isProcessing = true;
    sendBtn.disabled = true;

    if (isFirstMessage) {
        welcomeScreen.classList.add('hidden');
        isFirstMessage = false;
    }

    addMessage(text, 'user');

    // Show Loading
    const loadingId = addLoadingMessage();
    scrollToBottom();

    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });

        const data = await response.json();

        // Remove Loading
        removeMessage(loadingId);

        if (response.ok) {
            addMessage(data.response, 'bot', data.sources);
        } else {
            addMessage(`Error: ${data.detail || 'Something went wrong'}`, 'bot');
        }

    } catch (err) {
        removeMessage(loadingId);
        addMessage(`Network Error: ${err.message}`, 'bot');
    } finally {
        isProcessing = false;
        sendBtn.disabled = false;
        userInput.focus();
        scrollToBottom();
    }
}

function addMessage(text, sender, sources = []) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${sender}`;

    let contentHtml = `<div class="message-bubble">${formatText(text)}</div>`;

    if (sources && sources.length > 0) {
        contentHtml += `<div class="sources">Sources: ${sources.join(', ')}</div>`;
    }

    msgDiv.innerHTML = contentHtml;
    messagesArea.appendChild(msgDiv);
}

function addLoadingMessage() {
    const id = 'loading-' + Date.now();
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message bot';
    msgDiv.id = id;
    msgDiv.innerHTML = `<div class="message-bubble">...</div>`;
    messagesArea.appendChild(msgDiv);
    return id;
}

function removeMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function formatText(text) {
    // Simple formatting for newlines
    return text.replace(/\n/g, '<br>');
}
