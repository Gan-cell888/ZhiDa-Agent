/**
 * 消息渲染和操作模块
 */

// 渲染消息列表
function renderMessages(messages) {
    DOM.chatMessages.innerHTML = messages.map(msg => {
        const roleClass = msg.role === 'user' ? 'user' : 'assistant';
        const time = new Date(msg.created_at).toLocaleTimeString();
        const contentHtml = msg.role === 'user'
            ? escapeHtml(msg.content)
            : renderMarkdown(msg.content);
        return `
            <div class="message ${roleClass}" data-message-id="${escapeHtml(msg.id || '')}">
                <div class="message-bubble">
                    <div class="message-content">${contentHtml}</div>
                    <div class="message-meta">${time}</div>
                </div>
            </div>
        `;
    }).join('');

    scrollToBottom();
}

// 追加消息
function appendMessage(role, content, toolsUsed = []) {
    const welcome = DOM.chatMessages.querySelector('.welcome-screen');
    if (welcome) {
        welcome.remove();
    }

    const time = new Date().toLocaleTimeString();
    const toolsHtml = toolsUsed.length > 0
        ? `<div class="tools-used">使用的工具: ${toolsUsed.map(t => `<span>${escapeHtml(t)}</span>`).join('')}</div>`
        : '';

    const contentHtml = role === 'user'
        ? escapeHtml(content)
        : renderMarkdown(content);

    const actionsHtml = role === 'assistant' ? `
        <div class="message-actions">
            <button class="btn-action-msg" title="复制" onclick="copyMessage(this)">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </button>
            <button class="btn-action-msg" title="删除" onclick="deleteMessage(this)">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M3 6H5H21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M8 6V4C8 3.46957 8.21071 2.96086 8.58579 2.58579C8.96086 2.21071 9.46957 2 10 2H14C14.5304 2 15.0391 2.21071 15.4142 2.58579C15.7893 2.96086 16 3.46957 16 4V6M19 6V20C19 20.5304 18.7893 21.0391 18.4142 21.4142C18.0391 21.7893 17.5304 22 17 22H7C6.46957 22 5.96086 21.7893 5.58579 21.4142C5.21071 21.0391 5 20.5304 5 20V6H19Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </button>
            <button class="btn-action-msg" title="重新生成" onclick="regenerateMessage(this)">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M1 4v6h6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </button>
        </div>
    ` : '';

    const messageHtml = `
        <div class="message ${role}">
            <div class="message-bubble">
                <div class="message-content">${contentHtml}</div>
                ${toolsHtml}
                ${actionsHtml}
                <div class="message-meta">${time}</div>
            </div>
        </div>
    `;

    DOM.chatMessages.insertAdjacentHTML('beforeend', messageHtml);
    scrollToBottom();
    return DOM.chatMessages.lastElementChild;
}

// 复制消息内容
function copyMessage(btn) {
    const bubble = btn.closest('.message-bubble');
    const contentEl = bubble.querySelector('.message-content');
    const text = contentEl.innerText || contentEl.textContent;

    navigator.clipboard.writeText(text).then(() => {
        showToast('已复制到剪贴板');
    }).catch(() => {
        const textarea = document.createElement('textarea');
        textarea.value = text;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        showToast('已复制到剪贴板');
    });
}

// 删除消息（同步删除数据库记录）
async function deleteMessage(btn) {
    if (!confirm('确定要删除这条消息吗？')) return;

    const messageEl = btn.closest('.message');
    if (!messageEl) return;

    const messageId = messageEl.dataset.messageId;
    if (messageId && AppState.currentConversationId) {
        try {
            await apiRequest(
                `/api/conversations/${AppState.currentConversationId}/messages/${messageId}`,
                { method: 'DELETE' }
            );
        } catch (error) {
            showToast('删除失败: ' + error.message);
            return;
        }
    }

    messageEl.remove();
    showToast('消息已删除');
}

// 重新生成消息
async function regenerateMessage(btn) {
    if (!AppState.currentRoleId || !AppState.currentConversationId) {
        showToast('无法重新生成');
        return;
    }

    if (!(await isApiConfigured())) {
        openSettingsModal();
        return;
    }

    const messageEl = btn.closest('.message');
    const contentEl = messageEl.querySelector('.message-content');
    const originalContent = contentEl.innerText || contentEl.textContent;

    contentEl.innerHTML = `
        <div class="thinking-indicator">
            <span class="thinking-text">thinking</span>
            <div class="thinking-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;

    try {
        const messages = DOM.chatMessages.querySelectorAll('.message.user');
        const lastUserMessage = messages[messages.length - 1];
        const userContent = lastUserMessage.querySelector('.message-content').innerText;

        // regenerate: 后端不重复写入用户消息，只替换上一条助手消息
        const response = await apiRequest('/api/chat', {
            method: 'POST',
            body: JSON.stringify({
                role_id: AppState.currentRoleId,
                message: userContent,
                conversation_id: AppState.currentConversationId,
                regenerate: true,
            }),
        });

        contentEl.innerHTML = renderMarkdown(response.answer);
        if (response.message_id) {
            messageEl.dataset.messageId = response.message_id;
        }
        showToast('已重新生成');
    } catch (error) {
        contentEl.innerHTML = renderMarkdown(originalContent);
        showToast('重新生成失败: ' + error.message);
    }
}

// 显示加载状态
function showLoading() {
    const id = 'loading-' + Date.now();
    const loadingHtml = `
        <div id="${id}" class="message assistant loading">
            <div class="message-bubble">
                <div class="thinking-indicator">
                    <span class="thinking-text">thinking</span>
                    <div class="thinking-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </div>
            </div>
        </div>
    `;
    DOM.chatMessages.insertAdjacentHTML('beforeend', loadingHtml);
    scrollToBottom();
    return id;
}

// 移除加载状态
function removeLoading(id) {
    const loading = document.getElementById(id);
    if (loading) {
        loading.remove();
    }
}

// 创建流式消息容器
function createStreamingMessage() {
    const welcome = DOM.chatMessages.querySelector('.welcome-screen');
    if (welcome) {
        welcome.remove();
    }

    const id = 'streaming-' + Date.now();
    const time = new Date().toLocaleTimeString();
    const messageHtml = `
        <div id="${id}" class="message assistant">
            <div class="message-bubble">
                <div class="message-content">
                    <div class="thinking-indicator">
                        <span class="thinking-text">thinking</span>
                        <div class="thinking-dots">
                            <span></span>
                            <span></span>
                            <span></span>
                        </div>
                    </div>
                </div>
                <div class="message-meta">${time}</div>
            </div>
        </div>
    `;

    DOM.chatMessages.insertAdjacentHTML('beforeend', messageHtml);
    scrollToBottom();
    return id;
}

// 更新流式消息内容
function updateStreamingMessage(id, content) {
    const msgEl = document.getElementById(id);
    if (!msgEl) return;

    const contentEl = msgEl.querySelector('.message-content');
    if (contentEl) {
        contentEl.innerHTML = renderMarkdown(content);
    }
    scrollToBottom();
}

// 完成流式消息
function finalizeStreamingMessage(id, content, toolsUsed, messageId = null) {
    const msgEl = document.getElementById(id);
    if (!msgEl) return;

    if (messageId) {
        msgEl.dataset.messageId = messageId;
    }

    const contentEl = msgEl.querySelector('.message-content');
    if (contentEl) {
        contentEl.innerHTML = renderMarkdown(content);
    }

    if (toolsUsed.length > 0) {
        const toolsHtml = `<div class="tools-used">使用的工具: ${toolsUsed.map(t => `<span>${escapeHtml(t)}</span>`).join('')}</div>`;
        const bubbleEl = msgEl.querySelector('.message-bubble');
        const metaEl = msgEl.querySelector('.message-meta');
        if (bubbleEl && metaEl) {
            metaEl.insertAdjacentHTML('beforebegin', toolsHtml);
        }
    }
}

// 导出对话
function exportConversation() {
    const messages = DOM.chatMessages.querySelectorAll('.message');
    if (messages.length === 0) {
        showToast('没有可导出的对话');
        return;
    }

    let markdown = `# 对话导出\n\n`;
    markdown += `**导出时间**: ${new Date().toLocaleString()}\n\n`;
    markdown += `---\n\n`;

    messages.forEach(msg => {
        const isUser = msg.classList.contains('user');
        const contentEl = msg.querySelector('.message-content');
        const metaEl = msg.querySelector('.message-meta');
        const content = contentEl.innerText || contentEl.textContent;
        const time = metaEl ? metaEl.innerText : '';

        markdown += `### ${isUser ? '👤 用户' : '🤖 助手'}\n`;
        if (time) {
            markdown += `*${time}*\n\n`;
        }
        markdown += `${content}\n\n`;
        markdown += `---\n\n`;
    });

    const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `对话_${new Date().toISOString().slice(0, 10)}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    showToast('对话已导出为 Markdown 文件');
}
