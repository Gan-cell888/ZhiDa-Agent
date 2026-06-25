/**
 * 设置管理模块
 */

// 打开设置模态框
function openSettingsModal() {
    loadSettings();
    openModal(DOM.modalSettings);
}

// 加载设置
async function loadSettings() {
    const settings = getLocalSettings();

    AppState.currentProvider = settings.provider || 'openai';
    document.querySelectorAll('.provider-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.provider === AppState.currentProvider);
    });
    document.querySelectorAll('.provider-config').forEach(config => {
        config.classList.toggle('active', config.id === `provider-${AppState.currentProvider}`);
    });

    try {
        const [openaiConfig, claudeConfig, customConfig] = await Promise.all([
            getApiKeyFromBackend('openai'),
            getApiKeyFromBackend('claude'),
            getApiKeyFromBackend('custom'),
        ]);

        if (openaiConfig.configured) {
            DOM.openaiApiKey.value = openaiConfig.api_key || '';
            DOM.openaiBaseUrl.value = openaiConfig.base_url || '';
            DOM.openaiModel.value = openaiConfig.model || 'gpt-4o';
        } else {
            DOM.openaiApiKey.value = '';
            DOM.openaiBaseUrl.value = settings.openai_base_url || '';
            DOM.openaiModel.value = settings.openai_model || 'gpt-4o';
        }

        if (claudeConfig.configured) {
            DOM.claudeApiKey.value = claudeConfig.api_key || '';
            DOM.claudeModel.value = claudeConfig.model || 'claude-sonnet-4-20250514';
        } else {
            DOM.claudeApiKey.value = '';
            DOM.claudeModel.value = settings.claude_model || 'claude-sonnet-4-20250514';
        }

        if (customConfig.configured) {
            DOM.customApiKey.value = customConfig.api_key || '';
            DOM.customBaseUrl.value = customConfig.base_url || '';
            DOM.customModel.value = customConfig.model || '';
        } else {
            DOM.customApiKey.value = '';
            DOM.customBaseUrl.value = settings.custom_base_url || '';
            DOM.customModel.value = settings.custom_model || '';
        }
    } catch (error) {
        console.error('加载 API 配置失败:', error);
        DOM.openaiApiKey.value = settings.openai_api_key || '';
        DOM.openaiBaseUrl.value = settings.openai_base_url || '';
        DOM.openaiModel.value = settings.openai_model || 'gpt-4o';
        DOM.claudeApiKey.value = settings.claude_api_key || '';
        DOM.claudeModel.value = settings.claude_model || 'claude-sonnet-4-20250514';
        DOM.customApiKey.value = settings.custom_api_key || '';
        DOM.customBaseUrl.value = settings.custom_base_url || '';
        DOM.customModel.value = settings.custom_model || '';
    }

    updateApiStatus();
}

// 保存设置
async function saveSettings() {
    let config = {};
    if (AppState.currentProvider === 'openai') {
        config = {
            provider: 'openai',
            api_key: DOM.openaiApiKey.value,
            base_url: DOM.openaiBaseUrl.value || 'https://api.openai.com/v1',
            model: DOM.openaiModel.value || 'gpt-4o',
        };
    } else if (AppState.currentProvider === 'claude') {
        config = {
            provider: 'claude',
            api_key: DOM.claudeApiKey.value,
            base_url: '',
            model: DOM.claudeModel.value || 'claude-sonnet-4-20250514',
        };
    } else if (AppState.currentProvider === 'custom') {
        config = {
            provider: 'custom',
            api_key: DOM.customApiKey.value,
            base_url: DOM.customBaseUrl.value,
            model: DOM.customModel.value || 'mimo-v2.5-pro',
        };
    }

    if (!config.api_key) {
        alert('请输入 API Key');
        return;
    }

    if (AppState.currentProvider === 'custom' && !config.base_url) {
        alert('请输入 API Base URL');
        return;
    }

    try {
        await saveApiKeyToBackend(AppState.currentProvider, config);
        const result = await saveApiConfig(config);

        if (result.success) {
            const settings = {
                provider: AppState.currentProvider,
                openai_base_url: DOM.openaiBaseUrl.value,
                openai_model: DOM.openaiModel.value,
                claude_model: DOM.claudeModel.value,
                custom_base_url: DOM.customBaseUrl.value,
                custom_model: DOM.customModel.value,
            };
            saveLocalSettings(settings);
            updateApiStatus();
            closeModal(DOM.modalSettings);
            showToast('设置已保存，AI 引擎已就绪');
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        alert('保存失败: ' + error.message);
    }
}

// 更新 API 状态显示
async function updateApiStatus() {
    if (await isApiConfigured()) {
        DOM.apiStatus.textContent = '已配置';
        DOM.apiStatus.style.color = 'var(--success)';
    } else {
        DOM.apiStatus.textContent = '未配置';
        DOM.apiStatus.style.color = '';
    }
}

// 测试连接
async function testConnection() {
    DOM.testResult.textContent = '测试中...';
    DOM.testResult.className = 'test-result loading';
    DOM.btnTestConnection.disabled = true;

    let config = {};
    if (AppState.currentProvider === 'openai') {
        config = {
            api_key: DOM.openaiApiKey.value,
            base_url: DOM.openaiBaseUrl.value || 'https://api.openai.com/v1',
            model: DOM.openaiModel.value,
        };
    } else if (AppState.currentProvider === 'claude') {
        config = {
            api_key: DOM.claudeApiKey.value,
            model: DOM.claudeModel.value,
        };
    } else if (AppState.currentProvider === 'custom') {
        config = {
            api_key: DOM.customApiKey.value,
            base_url: DOM.customBaseUrl.value,
            model: DOM.customModel.value,
        };
    }

    if (!config.api_key) {
        DOM.testResult.textContent = '请输入 API Key';
        DOM.testResult.className = 'test-result error';
        DOM.btnTestConnection.disabled = false;
        return;
    }

    if (AppState.currentProvider === 'custom' && !config.base_url) {
        DOM.testResult.textContent = '请输入 API Base URL';
        DOM.testResult.className = 'test-result error';
        DOM.btnTestConnection.disabled = false;
        return;
    }

    try {
        const data = await testApiConnection(AppState.currentProvider, config);

        if (data.success) {
            DOM.testResult.textContent = '✓ 连接成功';
            DOM.testResult.className = 'test-result success';
        } else {
            let errorMsg = data.error || '连接失败';
            if (data.details) {
                errorMsg += '\n' + data.details;
            }
            DOM.testResult.textContent = `✗ ${errorMsg}`;
            DOM.testResult.className = 'test-result error';
        }
    } catch (error) {
        DOM.testResult.textContent = `✗ 请求失败: ${error.message}`;
        DOM.testResult.className = 'test-result error';
    } finally {
        DOM.btnTestConnection.disabled = false;
    }
}

// 切换提供商
function switchProvider(provider) {
    AppState.currentProvider = provider;

    document.querySelectorAll('.provider-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.provider === provider);
    });

    document.querySelectorAll('.provider-config').forEach(config => {
        config.classList.toggle('active', config.id === `provider-${provider}`);
    });

    DOM.testResult.textContent = '';
    DOM.testResult.className = 'test-result';
}
