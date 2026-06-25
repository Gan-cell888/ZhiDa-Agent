/**
 * ZhiDa-Agent 前端应用 - 主入口
 */

// 发送消息（流式）
async function sendMessage() {
    const message = DOM.messageInput.value.trim();
    if (!message && AppState.attachedFiles.length === 0) return;

    if (!AppState.currentRoleId) {
        alert('请先选择一个角色');
        return;
    }

    if (!(await isApiConfigured())) {
        openSettingsModal();
        return;
    }

    const displayMessage = message || '(发送附件)';

    DOM.messageInput.value = '';
    DOM.messageInput.style.height = 'auto';

    appendMessage('user', displayMessage);

    const assistantMsgId = createStreamingMessage();

    try {
        const response = await fetch('/api/chat/stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                role_id: AppState.currentRoleId,
                message: message || '请分析附件内容',
                conversation_id: AppState.currentConversationId,
                files: AppState.attachedFiles.map(f => f.id),
                use_web_search: AppState.webSearchEnabled,
            }),
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: '请求失败' }));
            throw new Error(error.detail || '请求失败');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullContent = '';
        let toolsUsed = [];

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const text = decoder.decode(value, { stream: true });
            const lines = text.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = line.slice(6).trim();

                    if (data === '[DONE]') break;

                    try {
                        const parsed = JSON.parse(data);

                        if (parsed.type === 'meta') {
                            AppState.currentConversationId = parsed.conversation_id;
                            toolsUsed = parsed.tools_used || [];
                        } else if (parsed.type === 'content') {
                            fullContent += parsed.content;
                            updateStreamingMessage(assistantMsgId, fullContent);
                        }
                    } catch (e) {
                        // 忽略解析错误
                    }
                }
            }
        }

        finalizeStreamingMessage(assistantMsgId, fullContent, toolsUsed);
        clearAttachedFiles();
        await loadConversations();
    } catch (error) {
        finalizeStreamingMessage(assistantMsgId, `抱歉，发生错误: ${error.message}`, []);
        console.error('发送消息失败:', error);
    }
}

// 绑定事件
function bindEvents() {
    // 发送按钮
    DOM.btnSend.addEventListener('click', sendMessage);

    // 输入框
    DOM.messageInput.addEventListener('input', autoResizeTextarea);
    DOM.messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // 新对话按钮
    DOM.btnNewChat.addEventListener('click', () => {
        AppState.currentConversationId = null;
        clearChat();
        loadConversations();
    });

    // 导出对话按钮
    const btnExport = document.getElementById('btn-export');
    if (btnExport) {
        btnExport.addEventListener('click', exportConversation);
    }

    // 创建角色按钮
    DOM.btnCreateRole.addEventListener('click', () => openModal(DOM.modalCreateRole));

    // 清空所有对话按钮
    DOM.btnClearConversations.addEventListener('click', clearAllConversations);

    // 主题切换按钮
    DOM.btnToggleTheme.addEventListener('click', toggleTheme);

    // 附件按钮
    DOM.btnAttach.addEventListener('click', () => DOM.fileInput.click());
    DOM.fileInput.addEventListener('change', handleFileSelect);

    // 网页搜索按钮
    DOM.btnWebSearch.addEventListener('click', toggleWebSearch);

    // 设置按钮
    DOM.btnSettings.addEventListener('click', openSettingsModal);

    // 供应商管理按钮
    DOM.btnManageProviders.addEventListener('click', openProvidersModal);
    DOM.btnAddProvider.addEventListener('click', () => {
        closeModal(DOM.modalProviders);
        openSettingsModal();
    });

    // 关闭供应商管理模态框
    DOM.modalProviders.querySelectorAll('.btn-close, .btn-cancel').forEach(btn => {
        btn.addEventListener('click', () => closeModal(DOM.modalProviders));
    });
    DOM.modalProviders.querySelector('.modal-overlay').addEventListener('click', () => closeModal(DOM.modalProviders));

    // 侧边栏切换（移动端）
    const sidebarOverlay = document.getElementById('sidebar-overlay');
    DOM.btnToggleSidebar.addEventListener('click', () => {
        DOM.sidebar.classList.toggle('open');
    });
    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', () => {
            DOM.sidebar.classList.remove('open');
        });
    }

    // 关闭创建角色模态框
    DOM.modalCreateRole.querySelectorAll('.btn-close, .btn-cancel').forEach(btn => {
        btn.addEventListener('click', () => closeModal(DOM.modalCreateRole));
    });
    DOM.modalCreateRole.querySelector('.modal-overlay').addEventListener('click', () => closeModal(DOM.modalCreateRole));

    // 关闭设置模态框
    DOM.modalSettings.querySelectorAll('.btn-close, .btn-cancel').forEach(btn => {
        btn.addEventListener('click', () => closeModal(DOM.modalSettings));
    });
    DOM.modalSettings.querySelector('.modal-overlay').addEventListener('click', () => closeModal(DOM.modalSettings));

    // 创建角色表单提交
    DOM.formCreateRole.addEventListener('submit', createRole);

    // 保存设置
    DOM.btnSaveSettings.addEventListener('click', saveSettings);

    // 测试连接
    DOM.btnTestConnection.addEventListener('click', testConnection);

    // 提供商选项卡
    document.querySelectorAll('.provider-tab').forEach(tab => {
        tab.addEventListener('click', () => switchProvider(tab.dataset.provider));
    });

    // ESC 键关闭模态框
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            if (!DOM.modalCreateRole.classList.contains('hidden')) {
                closeModal(DOM.modalCreateRole);
            }
            if (!DOM.modalSettings.classList.contains('hidden')) {
                closeModal(DOM.modalSettings);
            }
            if (!DOM.modalProviders.classList.contains('hidden')) {
                closeModal(DOM.modalProviders);
            }
        }
    });
}

// 初始化
async function init() {
    initDOMElements();
    initMarked();
    loadTheme();
    bindEvents();
    await loadSettings();
    await loadRoles();
}

// 启动应用
init();
