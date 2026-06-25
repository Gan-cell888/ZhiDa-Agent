/**
 * 聊天功能模块
 */

// 加载角色列表
async function loadRoles() {
    try {
        const roles = await apiRequest('/api/roles');
        renderRoleList(roles);
    } catch (error) {
        console.error('加载角色失败:', error);
    }
}

// 渲染角色列表
function renderRoleList(roles) {
    DOM.roleList.innerHTML = roles.map(role => `
        <li class="role-item ${role.id === AppState.currentRoleId ? 'active' : ''}"
            data-role-id="${role.id}">
            <div class="role-item-name">${escapeHtml(role.name)}</div>
            <div class="role-item-desc">${escapeHtml(role.description || '暂无描述')}</div>
            <button class="btn-delete" data-role-id="${role.id}" title="删除角色">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M3 6H5H21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M8 6V4C8 3.46957 8.21071 2.96086 8.58579 2.58579C8.96086 2.21071 9.46957 2 10 2H14C14.5304 2 15.0391 2.21071 15.4142 2.58579C15.7893 2.96086 16 3.46957 16 4V6M19 6V20C19 20.5304 18.7893 21.0391 18.4142 21.4142C18.0391 21.7893 17.5304 22 17 22H7C6.46957 22 5.96086 21.7893 5.58579 21.4142C5.21071 21.0391 5 20.5304 5 20V6H19Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </button>
        </li>
    `).join('');

    // 绑定点击事件
    DOM.roleList.querySelectorAll('.role-item').forEach(item => {
        item.addEventListener('click', (e) => {
            if (e.target.closest('.btn-delete')) return;
            selectRole(item.dataset.roleId);
        });
    });

    // 绑定删除事件
    DOM.roleList.querySelectorAll('.btn-delete').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            deleteRole(btn.dataset.roleId);
        });
    });
}

// 选择角色
async function selectRole(roleId) {
    try {
        const role = await apiRequest(`/api/roles/${roleId}`);
        AppState.currentRoleId = roleId;
        AppState.currentConversationId = null;

        // 更新 UI
        DOM.currentRoleName.textContent = role.name;
        DOM.currentRoleDesc.textContent = role.description || '';

        // 更新角色列表选中状态
        DOM.roleList.querySelectorAll('.role-item').forEach(item => {
            item.classList.toggle('active', item.dataset.roleId === roleId);
        });

        // 清空对话区域
        clearChat();

        // 加载该角色的对话历史
        await loadConversations();

        // 移动端关闭侧边栏
        if (window.innerWidth <= 768) {
            DOM.sidebar.classList.remove('open');
        }
    } catch (error) {
        console.error('选择角色失败:', error);
    }
}

// 创建角色
async function createRole(event) {
    event.preventDefault();

    const formData = new FormData(DOM.formCreateRole);
    const tools = formData.getAll('tools');

    const roleData = {
        name: formData.get('name'),
        description: formData.get('description') || '',
        system_prompt: formData.get('system_prompt'),
        tools: tools,
    };

    try {
        await apiRequest('/api/roles', {
            method: 'POST',
            body: JSON.stringify(roleData),
        });

        closeModal(DOM.modalCreateRole);
        DOM.formCreateRole.reset();
        await loadRoles();
    } catch (error) {
        alert('创建角色失败: ' + error.message);
    }
}

// 删除角色
async function deleteRole(roleId) {
    if (!confirm('确定要删除此角色吗？')) return;

    try {
        await apiRequest(`/api/roles/${roleId}`, { method: 'DELETE' });

        if (roleId === AppState.currentRoleId) {
            AppState.currentRoleId = null;
            AppState.currentConversationId = null;
            DOM.currentRoleName.textContent = '请选择角色';
            DOM.currentRoleDesc.textContent = '';
            clearChat();
        }

        await loadRoles();
    } catch (error) {
        alert('删除角色失败: ' + error.message);
    }
}

// 加载对话历史
async function loadConversations() {
    try {
        const conversations = await apiRequest('/api/conversations');
        renderConversationList(conversations);
    } catch (error) {
        console.error('加载对话历史失败:', error);
    }
}

// 渲染对话列表
function renderConversationList(conversations) {
    DOM.conversationList.innerHTML = conversations.map(conv => {
        const firstMessage = conv.messages?.[0]?.content || '新对话';
        const preview = firstMessage.substring(0, 25) + (firstMessage.length > 25 ? '...' : '');
        return `
            <li class="conversation-item ${conv.id === AppState.currentConversationId ? 'active' : ''}"
                data-conversation-id="${conv.id}">
                ${escapeHtml(preview)}
                <button class="btn-delete" data-conversation-id="${conv.id}" title="删除对话">
                    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M3 6H5H21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M8 6V4C8 3.46957 8.21071 2.96086 8.58579 2.58579C8.96086 2.21071 9.46957 2 10 2H14C14.5304 2 15.0391 2.21071 15.4142 2.58579C15.7893 2.96086 16 3.46957 16 4V6M19 6V20C19 20.5304 18.7893 21.0391 18.4142 21.4142C18.0391 21.7893 17.5304 22 17 22H7C6.46957 22 5.96086 21.7893 5.58579 21.4142C5.21071 21.0391 5 20.5304 5 20V6H19Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </button>
            </li>
        `;
    }).join('');

    // 绑定点击事件
    DOM.conversationList.querySelectorAll('.conversation-item').forEach(item => {
        item.addEventListener('click', (e) => {
            if (e.target.closest('.btn-delete')) return;
            selectConversation(item.dataset.conversationId);
        });
    });

    // 绑定删除事件
    DOM.conversationList.querySelectorAll('.btn-delete').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            deleteConversation(btn.dataset.conversationId);
        });
    });
}

// 选择对话
async function selectConversation(conversationId) {
    try {
        const conversation = await apiRequest(`/api/conversations/${conversationId}`);
        AppState.currentConversationId = conversationId;

        DOM.conversationList.querySelectorAll('.conversation-item').forEach(item => {
            item.classList.toggle('active', item.dataset.conversationId === conversationId);
        });

        renderMessages(conversation.messages);

        if (window.innerWidth <= 768) {
            DOM.sidebar.classList.remove('open');
        }
    } catch (error) {
        console.error('选择对话失败:', error);
    }
}

// 删除对话
async function deleteConversation(conversationId) {
    if (!confirm('确定要删除此对话吗？')) return;

    try {
        await apiRequest(`/api/conversations/${conversationId}`, { method: 'DELETE' });

        if (conversationId === AppState.currentConversationId) {
            AppState.currentConversationId = null;
            clearChat();
        }

        await loadConversations();
    } catch (error) {
        alert('删除对话失败: ' + error.message);
    }
}

// 清空所有对话
async function clearAllConversations() {
    if (!confirm('确定要清空所有对话历史吗？此操作不可恢复。')) return;

    try {
        await apiRequest('/api/conversations', { method: 'DELETE' });
        AppState.currentConversationId = null;
        clearChat();
        await loadConversations();
        showToast('已清空所有对话');
    } catch (error) {
        alert('清空对话失败: ' + error.message);
    }
}

// 清空对话区域
function clearChat() {
    DOM.chatMessages.innerHTML = `
        <div class="welcome-screen">
            <div class="welcome-icon">
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M12 2L2 7L12 12L22 7L12 2Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M2 17L12 22L22 17" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M2 12L12 17L22 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            <h2>开始新对话</h2>
            <p>输入您的问题开始交流</p>
        </div>
    `;
}
