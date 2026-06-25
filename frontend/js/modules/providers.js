/**
 * 供应商管理模块
 */

// 打开供应商管理模态框
function openProvidersModal() {
    renderProviderList();
    openModal(DOM.modalProviders);
}

// 渲染供应商列表
function renderProviderList() {
    const settings = getLocalSettings();
    const providers = [
        {
            id: 'openai',
            name: 'OpenAI',
            icon: '🤖',
            configured: false,
            model: settings.openai_model || 'gpt-4o',
            baseUrl: settings.openai_base_url || 'https://api.openai.com/v1',
        },
        {
            id: 'claude',
            name: 'Claude',
            icon: '🧠',
            configured: false,
            model: settings.claude_model || 'claude-sonnet-4-20250514',
            baseUrl: 'https://api.anthropic.com',
        },
        {
            id: 'custom',
            name: '自定义 API',
            icon: '⚙️',
            configured: false,
            model: settings.custom_model || '未配置',
            baseUrl: settings.custom_base_url || '未配置',
        },
    ];

    // 异步获取配置状态
    Promise.all(providers.map(async p => {
        const config = await getApiKeyFromBackend(p.id);
        p.configured = config.configured === true;
        if (config.configured) {
            p.model = config.model || p.model;
            p.baseUrl = config.base_url || p.baseUrl;
        }
        return p;
    })).then(configuredProviders => {
        DOM.providerList.innerHTML = configuredProviders.map(provider => `
            <div class="provider-card ${provider.configured ? 'configured' : ''} ${AppState.currentProvider === provider.id ? 'active' : ''}" data-provider="${provider.id}">
                <div class="provider-card-header">
                    <div class="provider-card-info">
                        <span class="provider-icon">${provider.icon}</span>
                        <div>
                            <div class="provider-name">${provider.name}</div>
                            <div class="provider-model">${provider.model}</div>
                        </div>
                    </div>
                    <div class="provider-status">
                        ${AppState.currentProvider === provider.id
                            ? '<span class="status-badge active">当前使用</span>'
                            : provider.configured
                                ? '<span class="status-badge configured">已配置</span>'
                                : '<span class="status-badge unconfigured">未配置</span>'
                        }
                    </div>
                </div>
                <div class="provider-card-actions">
                    <button class="btn btn-sm btn-test" data-provider="${provider.id}" ${!provider.configured ? 'disabled' : ''}>
                        测试连接
                    </button>
                    ${AppState.currentProvider === provider.id
                        ? `<button class="btn btn-sm btn-disconnect" data-provider="${provider.id}">断开连接</button>`
                        : provider.configured
                            ? `<button class="btn btn-sm btn-connect" data-provider="${provider.id}">切换使用</button>`
                            : `<button class="btn btn-sm btn-config" data-provider="${provider.id}">去配置</button>`
                    }
                </div>
                <div class="provider-test-result" id="test-result-${provider.id}"></div>
            </div>
        `).join('');

        bindProviderCardEvents();
    });
}

// 绑定供应商卡片事件
function bindProviderCardEvents() {
    DOM.providerList.querySelectorAll('.btn-test').forEach(btn => {
        btn.addEventListener('click', async () => {
            await testProviderConnection(btn.dataset.provider);
        });
    });

    DOM.providerList.querySelectorAll('.btn-disconnect').forEach(btn => {
        btn.addEventListener('click', () => {
            disconnectProvider(btn.dataset.provider);
        });
    });

    DOM.providerList.querySelectorAll('.btn-connect').forEach(btn => {
        btn.addEventListener('click', () => {
            switchToProvider(btn.dataset.provider);
        });
    });

    DOM.providerList.querySelectorAll('.btn-config').forEach(btn => {
        btn.addEventListener('click', () => {
            closeModal(DOM.modalProviders);
            AppState.currentProvider = btn.dataset.provider;
            loadSettings();
            openModal(DOM.modalSettings);
        });
    });
}

// 测试供应商连接
async function testProviderConnection(provider) {
    const resultEl = document.getElementById(`test-result-${provider}`);
    resultEl.textContent = '测试中...';
    resultEl.className = 'provider-test-result loading';

    const settings = getLocalSettings();
    let config = {};

    if (provider === 'openai') {
        config = {
            api_key: settings.openai_api_key,
            base_url: settings.openai_base_url || 'https://api.openai.com/v1',
            model: settings.openai_model || 'gpt-4o',
        };
    } else if (provider === 'claude') {
        config = {
            api_key: settings.claude_api_key,
            model: settings.claude_model || 'claude-sonnet-4-20250514',
        };
    } else if (provider === 'custom') {
        config = {
            api_key: settings.custom_api_key,
            base_url: settings.custom_base_url,
            model: settings.custom_model,
        };
    }

    if (!config.api_key) {
        resultEl.textContent = '✗ 未配置 API Key';
        resultEl.className = 'provider-test-result error';
        return;
    }

    if (provider === 'custom' && !config.base_url) {
        resultEl.textContent = '✗ 未配置 Base URL';
        resultEl.className = 'provider-test-result error';
        return;
    }

    try {
        const data = await testApiConnection(provider, config);

        if (data.success) {
            resultEl.textContent = '✓ 连接成功';
            resultEl.className = 'provider-test-result success';
        } else {
            resultEl.textContent = `✗ ${data.error || '连接失败'}`;
            resultEl.className = 'provider-test-result error';
        }
    } catch (error) {
        resultEl.textContent = `✗ 请求失败: ${error.message}`;
        resultEl.className = 'provider-test-result error';
    }
}

// 断开供应商连接
async function disconnectProvider(provider) {
    if (!confirm(`确定要断开 ${getProviderName(provider)} 的连接吗？`)) return;

    localStorage.removeItem(`zhida_${provider}_api_key`);
    localStorage.removeItem(`zhida_${provider}_base_url`);
    localStorage.removeItem(`zhida_${provider}_model`);

    if (AppState.currentProvider === provider) {
        await disconnectApi();
        AppState.currentProvider = 'openai';
        localStorage.setItem('zhida_provider', 'openai');
    }

    updateApiStatus();
    renderProviderList();
    showToast(`已断开 ${getProviderName(provider)}`);
}

// 切换到指定供应商
function switchToProvider(provider) {
    AppState.currentProvider = provider;
    localStorage.setItem('zhida_provider', provider);
    updateApiStatus();
    renderProviderList();
    showToast(`已切换到 ${getProviderName(provider)}`);
}

// 获取供应商名称
function getProviderName(provider) {
    const names = { openai: 'OpenAI', claude: 'Claude', custom: '自定义 API' };
    return names[provider] || provider;
}
