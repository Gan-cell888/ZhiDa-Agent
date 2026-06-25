/**
 * 主题管理模块
 */

// 主题切换
function toggleTheme() {
    const isLight = document.documentElement.getAttribute('data-theme') === 'light';
    const newTheme = isLight ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('zhida_theme', newTheme);
    updateThemeUI(newTheme);
}

// 更新主题 UI
function updateThemeUI(theme) {
    const isLight = theme === 'light';
    if (DOM.themeLabel) {
        DOM.themeLabel.textContent = isLight ? '深色模式' : '浅色模式';
    }
    if (DOM.themeIconLight) {
        DOM.themeIconLight.style.display = isLight ? 'none' : 'block';
    }
    if (DOM.themeIconDark) {
        DOM.themeIconDark.style.display = isLight ? 'block' : 'none';
    }
}

// 加载主题
function loadTheme() {
    const savedTheme = localStorage.getItem('zhida_theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeUI(savedTheme);
}
