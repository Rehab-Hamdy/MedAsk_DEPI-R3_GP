// MedAsk - Upload Page JavaScript

const API_BASE = window.location.origin;

let selectedFiles = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    loadUploadedDocuments();
});

function setupEventListeners() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');

    // Click to browse
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });

    // File selection
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        handleFiles(e.dataTransfer.files);
    });

    // Upload button
    uploadBtn.addEventListener('click', uploadFiles);
}

function handleFiles(files) {
    selectedFiles = Array.from(files);
    
    // Filter valid file types
    const validTypes = ['.pdf', '.docx', '.txt', '.csv'];
    selectedFiles = selectedFiles.filter(file => {
        const ext = '.' + file.name.split('.').pop().toLowerCase();
        return validTypes.includes(ext);
    });

    const uploadBtn = document.getElementById('uploadBtn');
    uploadBtn.disabled = selectedFiles.length === 0;
    
    if (selectedFiles.length === 0) {
        showMessage('Please select valid files (PDF, DOCX, TXT, or CSV)', 'error');
    }
}

async function uploadFiles() {
    if (selectedFiles.length === 0) return;

    const uploadBtn = document.getElementById('uploadBtn');
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading...';

    try {
        for (const file of selectedFiles) {
            const formData = new FormData();
            formData.append('file', file);

            const response = await fetch(`${API_BASE}/upload`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Upload failed');
            }

            const result = await response.json();
            console.log(`Uploaded ${file.name}:`, result);
        }

        showMessage(`Successfully uploaded ${selectedFiles.length} file(s)!`, 'success');
        selectedFiles = [];
        fileInput.value = '';
        uploadBtn.disabled = true;
        uploadBtn.textContent = 'Upload Files';
        
        // Reload document list
        loadUploadedDocuments();
    } catch (error) {
        console.error('Upload error:', error);
        showMessage(error.message || 'Upload failed. Please try again.', 'error');
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload Files';
    }
}

async function loadUploadedDocuments() {
    try {
        const response = await fetch(`${API_BASE}/documents`);
        if (!response.ok) throw new Error('Failed to load documents');
        
        const data = await response.json();
        const documents = data.documents || [];
        
        displayDocuments(documents);
    } catch (error) {
        console.error('Error loading documents:', error);
    }
}

function displayDocuments(documents) {
    const uploadedFiles = document.getElementById('uploadedFiles');
    const fileList = document.getElementById('fileList');
    
    if (documents.length === 0) {
        uploadedFiles.style.display = 'none';
        return;
    }

    uploadedFiles.style.display = 'block';
    fileList.innerHTML = '';

    documents.forEach(doc => {
        const li = document.createElement('li');
        li.className = 'file-item';
        
        const date = new Date(doc.uploaded_at);
        const formattedDate = date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
        
        li.innerHTML = `
            <div>
                <div class="file-name">${doc.filename}</div>
                <div class="file-meta">${doc.chunk_count} chunks • ${formattedDate}</div>
            </div>
            <button class="delete-btn" onclick="deleteDocument('${doc.id}')">Delete</button>
        `;
        
        fileList.appendChild(li);
    });
}

async function deleteDocument(documentId) {
    if (!confirm('Are you sure you want to delete this document?')) return;

    try {
        const response = await fetch(`${API_BASE}/documents/${documentId}`, {
            method: 'DELETE'
        });

        if (!response.ok) throw new Error('Failed to delete document');
        
        showMessage('Document deleted successfully', 'success');
        loadUploadedDocuments();
    } catch (error) {
        console.error('Error deleting document:', error);
        showMessage('Failed to delete document', 'error');
    }
}

function showMessage(message, type) {
    const container = document.getElementById('messageContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    messageDiv.textContent = message;
    
    container.innerHTML = '';
    container.appendChild(messageDiv);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        messageDiv.remove();
    }, 5000);
}

