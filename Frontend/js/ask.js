// MedAsk - Ask Page JavaScript

const API_BASE = window.location.origin;

let currentChatId = null;
let chats = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    loadChats();
    createNewChat();
});

function setupEventListeners() {
    const chatInput = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    const newChatBtn = document.getElementById('newChatBtn');

    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    sendBtn.addEventListener('click', sendMessage);
    newChatBtn.addEventListener('click', createNewChat);
}

async function loadChats() {
    try {
        const response = await fetch(`${API_BASE}/chats`);
        if (!response.ok) throw new Error('Failed to load chats');
        
        chats = await response.json();
        displayChats();
    } catch (error) {
        console.error('Error loading chats:', error);
    }
}

function displayChats() {
    const chatList = document.getElementById('chatList');
    chatList.innerHTML = '';

    chats.forEach(chat => {
        const li = document.createElement('li');
        li.className = 'chat-item';
        if (currentChatId === chat.chat_id) {
            li.classList.add('active');
        }
        
        const date = new Date(chat.created_at);
        const formattedDate = date.toLocaleDateString();
        
        li.innerHTML = `
            <div class="chat-title">${chat.title || 'New Chat'}</div>
            <div class="chat-meta">${chat.message_count} messages • ${formattedDate}</div>
        `;
        
        li.addEventListener('click', () => {
            loadChat(chat.chat_id);
        });
        
        chatList.appendChild(li);
    });
}

async function createNewChat() {
    try {
        const response = await fetch(`${API_BASE}/chats`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ title: 'New Chat' })
        });

        if (!response.ok) throw new Error('Failed to create chat');
        
        const chat = await response.json();
        currentChatId = chat.chat_id;
        document.getElementById('chatTitle').textContent = chat.title || 'New Chat';
        document.getElementById('chatMessages').innerHTML = `
            <div class="message-bubble assistant">
                <div class="message-content">Hello! I'm MedAsk. How can I help you today?</div>
            </div>
        `;
        
        loadChats();
    } catch (error) {
        console.error('Error creating chat:', error);
        showMessage('Failed to create new chat', 'error');
    }
}

async function loadChat(chatId) {
    currentChatId = chatId;
    
    try {
        // Load messages
        const messagesResponse = await fetch(`${API_BASE}/chats/${chatId}/messages`);
        if (!messagesResponse.ok) throw new Error('Failed to load messages');
        
        const messages = await messagesResponse.json();
        
        // Update UI
        const chat = chats.find(c => c.chat_id === chatId);
        if (chat) {
            document.getElementById('chatTitle').textContent = chat.title || 'New Chat';
        }
        
        displayMessages(messages);
        displayChats(); // Update active chat
    } catch (error) {
        console.error('Error loading chat:', error);
        showMessage('Failed to load chat', 'error');
    }
}

function displayMessages(messages) {
    const chatMessages = document.getElementById('chatMessages');
    chatMessages.innerHTML = '';

    if (messages.length === 0) {
        chatMessages.innerHTML = `
            <div class="message-bubble assistant">
                <div class="message-content">Hello! I'm MedAsk. How can I help you today?</div>
            </div>
        `;
        return;
    }

    messages.forEach(msg => {
        addMessageToUI(msg.content, msg.role, new Date(msg.created_at));
    });
    
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addMessageToUI(content, role, timestamp) {
    const chatMessages = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message-bubble ${role}`;
    
    // Convert newlines to <br>
    const safeContent = String(content).replace(/\n/g, '<br>');
    const timeStr = timestamp.toLocaleTimeString();
    
    messageDiv.innerHTML = `
        <div class="message-content">${safeContent}</div>
        <div class="timestamp">${timeStr}</div>
    `;
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function sendMessage() {
    const chatInput = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    
    const question = chatInput.value.trim();
    if (!question) return;

    // Ensure we have a chat
    if (!currentChatId) {
        await createNewChat();
    }

    // Disable input
    chatInput.disabled = true;
    sendBtn.disabled = true;

    // Add user message to UI
    addMessageToUI(question, 'user', new Date());
    chatInput.value = '';

    // Show loading indicator
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message-bubble assistant';
    loadingDiv.id = 'loadingMessage';
    loadingDiv.innerHTML = '<div class="message-content">Thinking...</div>';
    document.getElementById('chatMessages').appendChild(loadingDiv);
    document.getElementById('chatMessages').scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch(`${API_BASE}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                question: question,
                chat_id: currentChatId
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get answer');
        }

        const result = await response.json();
        
        // Remove loading message
        const loadingMsg = document.getElementById('loadingMessage');
        if (loadingMsg) loadingMsg.remove();
        
        // Add assistant message
        addMessageToUI(result.answer, 'assistant', new Date());
        
        // Reload chats to update message count
        loadChats();
        
    } catch (error) {
        console.error('Error sending message:', error);
        
        // Remove loading message
        const loadingMsg = document.getElementById('loadingMessage');
        if (loadingMsg) loadingMsg.remove();
        
        // Show error message
        addMessageToUI('Sorry, I encountered an error. Please try again.', 'assistant', new Date());
        showMessage(error.message || 'Failed to get answer', 'error');
    } finally {
        // Re-enable input
        chatInput.disabled = false;
        sendBtn.disabled = false;
        chatInput.focus();
    }
}

function showMessage(message, type) {
    // Simple alert for errors (can be improved with a toast system)
    if (type === 'error') {
        alert(message);
    }
}

