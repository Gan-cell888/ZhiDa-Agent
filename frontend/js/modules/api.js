/**
 * API 请求模块
 */

// API 请求封装
async function apiRequest(path, options = {}) {
    const url = `${API_BASE}${path}`;
    const response = await fetch(url, {
        headers: {
            'Content-Type': 'application/json',
            ...options.headers,
        },
        ...options,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: '请求失败' }));
        throw new Error(error.detail || '请求失败');
    }

    // 204 No Content
    if (response.status === 204) {
        return null;
    }

    return response.json();
}

// 文件上传
async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: '上传失败' }));
        throw new Error(error.detail || '上传失败');
    }

    return response.json();
}

// 测试 API 连接
async function testApiConnection(provider, config) {
    const response = await fetch('/api/test-connection', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, ...config }),
    });

    return response.json();
}

// 保存 API 配置
async function saveApiConfig(config) {
    const response = await fetch('/api/save-config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
    });

    return response.json();
}

// 保存 API Key 到后端
async function saveApiKeyToBackend(provider, config) {
    const response = await fetch(`/api/api-keys/${provider}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
    });

    return response.json();
}

// 从后端获取 API Key（掩码）
async function getApiKeyFromBackend(provider) {
    try {
        const response = await fetch(`/api/api-keys/${provider}`);
        return await response.json();
    } catch (error) {
        return { configured: false };
    }
}

// 断开 API 连接
async function disconnectApi() {
    try {
        await fetch('/api/disconnect', { method: 'POST' });
    } catch (e) {
        // 忽略错误
    }
}

// 检查 API 是否已配置
async function isApiConfigured() {
    try {
        const response = await fetch(`/api/api-keys/${AppState.currentProvider}`);
        const data = await response.json();
        return data.configured === true;
    } catch (error) {
        // 降级到本地检查
        const settings = getLocalSettings();
        if (AppState.currentProvider === 'openai') {
            return !!settings.openai_api_key;
        } else if (AppState.currentProvider === 'claude') {
            return !!settings.claude_api_key;
        } else if (AppState.currentProvider === 'custom') {
            return !!settings.custom_api_key && !!settings.custom_base_url;
        }
        return false;
    }
}
