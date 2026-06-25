/**
 * UI 工具模块
 */

// HTML 转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 渲染 Markdown 内容
function renderMarkdown(content) {
    if (typeof marked === 'undefined') {
        return escapeHtml(content);
    }
    return marked.parse(content);
}

// 打开模态框
function openModal(modal) {
    modal.classList.remove('hidden');
}

// 关闭模态框
function closeModal(modal) {
    modal.classList.add('hidden');
}

// 显示提示消息
function showToast(message) {
    const toast = document.createElement('div');
    toast.style.cssText = `
        position: fixed;
        bottom: 24px;
        right: 24px;
        background: var(--accent-gradient);
        color: white;
        padding: 12px 24px;
        border-radius: 10px;
        font-size: 0.9rem;
        z-index: 10000;
        animation: fadeIn 0.3s ease;
    `;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

// 滚动到底部
function scrollToBottom() {
    if (DOM.chatMessages) {
        DOM.chatMessages.scrollTop = DOM.chatMessages.scrollHeight;
    }
}

// 自动调整文本框高度
function autoResizeTextarea() {
    if (DOM.messageInput) {
        DOM.messageInput.style.height = 'auto';
        DOM.messageInput.style.height = Math.min(DOM.messageInput.scrollHeight, 120) + 'px';
    }
}

// 获取本地设置
function getLocalSettings() {
    const settings = {};
    for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key.startsWith('zhida_')) {
            settings[key.replace('zhida_', '')] = localStorage.getItem(key);
        }
    }
    return settings;
}

// 保存本地设置
function saveLocalSettings(settings) {
    for (const [key, value] of Object.entries(settings)) {
        localStorage.setItem(`zhida_${key}`, value);
    }
}
