/**
 * 配置和状态管理模块
 */

// API 基础路径
const API_BASE = '';

// 应用状态
const AppState = {
    currentRoleId: null,
    currentConversationId: null,
    currentProvider: 'openai',
    attachedFiles: [],
    webSearchEnabled: false,
};

// DOM 元素缓存
const DOM = {};

// 初始化 DOM 元素缓存
function initDOMElements() {
    DOM.roleList = document.getElementById('role-list');
    DOM.conversationList = document.getElementById('conversation-list');
    DOM.currentRoleName = document.getElementById('current-role-name');
    DOM.currentRoleDesc = document.getElementById('current-role-desc');
    DOM.chatMessages = document.getElementById('chat-messages');
    DOM.messageInput = document.getElementById('message-input');
    DOM.btnSend = document.getElementById('btn-send');
    DOM.btnNewChat = document.getElementById('btn-new-chat');
    DOM.btnCreateRole = document.getElementById('btn-create-role');
    DOM.btnToggleSidebar = document.getElementById('btn-toggle-sidebar');
    DOM.btnSettings = document.getElementById('btn-settings');
    DOM.btnClearConversations = document.getElementById('btn-clear-conversations');
    DOM.btnToggleTheme = document.getElementById('btn-toggle-theme');
    DOM.btnAttach = document.getElementById('btn-attach');
    DOM.btnWebSearch = document.getElementById('btn-web-search');
    DOM.fileInput = document.getElementById('file-input');
    DOM.filePreview = document.getElementById('file-preview');
    DOM.themeLabel = document.getElementById('theme-label');
    DOM.themeIconLight = document.getElementById('theme-icon-light');
    DOM.themeIconDark = document.getElementById('theme-icon-dark');
    DOM.modalCreateRole = document.getElementById('modal-create-role');
    DOM.modalSettings = document.getElementById('modal-settings');
    DOM.modalProviders = document.getElementById('modal-providers');
    DOM.providerList = document.getElementById('provider-list');
    DOM.formCreateRole = document.getElementById('form-create-role');
    DOM.sidebar = document.querySelector('.sidebar');
    DOM.apiStatus = document.getElementById('api-status');
    DOM.btnManageProviders = document.getElementById('btn-manage-providers');
    DOM.btnAddProvider = document.getElementById('btn-add-provider');
    DOM.openaiApiKey = document.getElementById('openai-api-key');
    DOM.openaiBaseUrl = document.getElementById('openai-base-url');
    DOM.openaiModel = document.getElementById('openai-model');
    DOM.claudeApiKey = document.getElementById('claude-api-key');
    DOM.claudeModel = document.getElementById('claude-model');
    DOM.customApiKey = document.getElementById('custom-api-key');
    DOM.customBaseUrl = document.getElementById('custom-base-url');
    DOM.customModel = document.getElementById('custom-model');
    DOM.btnTestConnection = document.getElementById('btn-test-connection');
    DOM.btnSaveSettings = document.getElementById('btn-save-settings');
    DOM.testResult = document.getElementById('test-result');
}

// 配置 marked.js
function initMarked() {
    if (typeof marked !== 'undefined') {
        marked.setOptions({
            highlight: function(code, lang) {
                if (typeof hljs !== 'undefined' && lang && hljs.getLanguage(lang)) {
                    try {
                        return hljs.highlight(code, { language: lang }).value;
                    } catch (e) {}
                }
                return code;
            },
            breaks: true,
            gfm: true,
        });
    }
}
