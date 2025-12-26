document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('file-input');
    const dropZone = document.getElementById('drop-zone');
    const sendBtn = document.getElementById('send-btn');
    const userInput = document.getElementById('user-input');
    const messagesContainer = document.getElementById('messages');
    const uploadStatus = document.getElementById('upload-status');

    // Modal elements
    const modal = document.getElementById('feedback-modal');
    const closeModal = document.querySelector('.close-modal');
    const submitCorrectionBtn = document.getElementById('submit-correction');
    const correctionInput = document.getElementById('correction-input');
    const modalQuery = document.getElementById('modal-query');
    const clearBtn = document.getElementById('clear-btn');

    let currentQueryForCorrection = "";

    // --- Clear Chat ---
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            if (confirm("Are you sure you want to clear the chat history?")) {
                fetch('/clear', { method: 'POST' })
                    .then(res => res.json())
                    .then(data => {
                        messagesContainer.innerHTML = `
                        <div class="message bot-message">
                            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
                            <div class="content">
                                <p>Chat history cleared. How can I help you now?</p>
                            </div>
                        </div>
                    `;
                    });
            }
        });
    }
    // --- Reset Knowledge Base ---
    const resetBtn = document.getElementById('reset-btn');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (confirm("Are you sure you want to delete all documents and reset the knowledge base? This cannot be undone.")) {
                fetch('/reset', { method: 'POST' })
                    .then(res => res.json())
                    .then(data => {
                        alert(data.message);
                        location.reload();
                    });
            }
        });
    }

    // --- File Upload ---
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = 'var(--primary-color)';
    });

    dropZone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = 'var(--border-color)';
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = 'var(--border-color)';
        if (e.dataTransfer.files.length) {
            handleUpload(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleUpload(e.target.files[0]);
        }
    });

    function handleUpload(file) {
        if (file.type !== 'application/pdf') {
            uploadStatus.textContent = "Error: Only PDF files are supported.";
            uploadStatus.style.color = 'var(--error-color)';
            return;
        }

        uploadStatus.textContent = "Uploading & Indexing...";
        uploadStatus.style.color = 'var(--text-secondary)';

        const formData = new FormData();
        formData.append('file', file);

        fetch('/upload', {
            method: 'POST',
            body: formData
        })
            .then(res => res.json())
            .then(data => {
                if (data.error) {
                    uploadStatus.textContent = `Error: ${data.error}`;
                    uploadStatus.style.color = 'var(--error-color)';
                } else {
                    uploadStatus.textContent = "Success! Document indexed.";
                    uploadStatus.style.color = 'var(--success-color)';
                }
            })
            .catch(err => {
                uploadStatus.textContent = "Upload failed.";
                uploadStatus.style.color = 'var(--error-color)';
            });
    }

    // --- Chat Logic ---
    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    function sendMessage() {
        const query = userInput.value.trim();
        if (!query) return;

        appendMessage('user', query);
        userInput.value = '';

        // Loading state
        const loadingId = appendLoading();

        fetch('/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query })
        })
            .then(res => res.json())
            .then(data => {
                removeLoading(loadingId);
                appendMessage('bot', data.answer, data.sources, query);
            })
            .catch(err => {
                removeLoading(loadingId);
                appendMessage('bot', "Sorry, something went wrong.");
            });
    }

    function appendMessage(sender, text, sources = [], query = "") {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${sender}-message`;

        const avatar = document.createElement('div');
        avatar.className = 'avatar';
        avatar.innerHTML = sender === 'user' ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';

        const contentDiv = document.createElement('div');
        contentDiv.className = 'content';

        // Convert newlines to <br> for basic formatting
        let formattedText = text.replace(/\n/g, '<br>');
        contentDiv.innerHTML = `<p>${formattedText}</p>`;

        if (sender === 'bot' && sources.length > 0) {
            const sourcesList = document.createElement('div');
            sourcesList.className = 'sources-list';
            sourcesList.innerHTML = '<strong>Sources:</strong>';

            sources.forEach(src => {
                const srcItem = document.createElement('div');
                srcItem.className = 'source-item';
                srcItem.innerHTML = `
                    <span>${src.source} ${src.type === 'feedback' ? '(User Correction)' : ''}</span>
                    <div class="source-actions">
                        <button onclick="vote('${src.id}', 'up')" title="Helpful"><i class="fa-solid fa-thumbs-up"></i></button>
                        <button onclick="vote('${src.id}', 'down')" title="Not Helpful"><i class="fa-solid fa-thumbs-down"></i></button>
                    </div>
                `;
                sourcesList.appendChild(srcItem);
            });
            contentDiv.appendChild(sourcesList);
        }

        if (sender === 'bot' && query) {
            const correctBtn = document.createElement('button');
            correctBtn.className = 'correction-btn';
            correctBtn.innerText = 'Report Issue / Provide Correction';
            correctBtn.onclick = () => openCorrectionModal(query);
            contentDiv.appendChild(correctBtn);
        }

        if (sender === 'user') {
            msgDiv.appendChild(contentDiv);
            msgDiv.appendChild(avatar);
        } else {
            msgDiv.appendChild(avatar);
            msgDiv.appendChild(contentDiv);
        }

        messagesContainer.appendChild(msgDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    function appendLoading() {
        const id = 'loading-' + Date.now();
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message bot-message';
        msgDiv.id = id;
        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="content"><p><i class="fa-solid fa-spinner fa-spin"></i> Thinking...</p></div>
        `;
        messagesContainer.appendChild(msgDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
        return id;
    }

    function removeLoading(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    // --- Correction Modal ---
    window.openCorrectionModal = (query) => {
        currentQueryForCorrection = query;
        modalQuery.textContent = query;
        modal.classList.remove('hidden');
    };

    closeModal.addEventListener('click', () => {
        modal.classList.add('hidden');
    });

    submitCorrectionBtn.addEventListener('click', () => {
        const correction = correctionInput.value.trim();
        if (!correction) return;

        fetch('/correct', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: currentQueryForCorrection, correction: correction })
        })
            .then(res => res.json())
            .then(data => {
                alert("Thank you! Your feedback has been recorded and the system will improve.");
                modal.classList.add('hidden');
                correctionInput.value = '';
            });
    });

    // --- Voting ---
    window.vote = (docId, type) => {
        fetch('/vote', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ doc_id: docId, vote: type })
        })
            .then(res => res.json())
            .then(data => {
                // Optional: Visual feedback
                console.log("Voted:", data);
            });
    };
});
