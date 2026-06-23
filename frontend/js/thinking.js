let thinkingBuffer = '';

function startThinking(playerName) {
    thinkingBuffer = '';
    const nameEl = document.getElementById('thinking-name');
    const textEl = document.getElementById('thinking-text');
    if (nameEl) nameEl.textContent = `${playerName} 正在思考...`;
    if (textEl) {
        textEl.innerHTML = '';
        textEl.classList.remove('done');
    }
}

function appendThinking(text) {
    thinkingBuffer += text;
    const textEl = document.getElementById('thinking-text');
    if (textEl) {
        textEl.innerHTML = renderThinkingContent(thinkingBuffer);
        const panel = document.getElementById('thinking-panel');
        if (panel) panel.scrollTop = panel.scrollHeight;
    }
}

function finishThinking() {
    const textEl = document.getElementById('thinking-text');
    if (textEl) {
        textEl.innerHTML = renderThinkingContent(thinkingBuffer);
        textEl.classList.add('done');
    }
    const nameEl = document.getElementById('thinking-name');
    if (nameEl) {
        const current = nameEl.textContent.replace(' 正在思考...', '');
        nameEl.textContent = `${current} 思考完成`;
    }
}

function clearThinking() {
    thinkingBuffer = '';
    const nameEl = document.getElementById('thinking-name');
    const textEl = document.getElementById('thinking-text');
    if (nameEl) nameEl.textContent = '等待中';
    if (textEl) {
        textEl.innerHTML = '';
        textEl.classList.add('done');
    }
}

function renderThinkingContent(raw) {
    const jsonPattern = /\{[\s]*"action"[\s]*:[\s\S]*\}[\s]*$/;
    let display = raw;
    let jsonBlock = '';

    const match = raw.match(jsonPattern);
    if (match) {
        display = raw.slice(0, match.index).trim();
        jsonBlock = match[0].trim();
    }

    let html = miniMarkdown(display);

    if (jsonBlock) {
        html += `<div class="thinking-json"><code>${escapeHtml(jsonBlock)}</code></div>`;
    }

    return html;
}

function miniMarkdown(text) {
    let html = escapeHtml(text);
    // bold
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // headers
    html = html.replace(/^### (.+)$/gm, '<div class="think-h3">$1</div>');
    html = html.replace(/^## (.+)$/gm, '<div class="think-h2">$1</div>');
    // list items
    html = html.replace(/^[-*] (.+)$/gm, '<div class="think-li">$1</div>');
    // numbered list
    html = html.replace(/^\d+\. (.+)$/gm, '<div class="think-li">$1</div>');
    // line breaks
    html = html.replace(/\n/g, '<br>');
    return html;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
