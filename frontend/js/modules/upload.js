/**
 * 文件上传模块
 */

// 处理文件选择
async function handleFileSelect(event) {
    const files = Array.from(event.target.files);
    if (files.length === 0) return;

    for (const file of files) {
        try {
            const result = await uploadFile(file);
            AppState.attachedFiles.push({
                id: result.id,
                name: result.name,
                type: result.type,
            });
        } catch (error) {
            alert(`上传失败: ${file.name} - ${error.message}`);
        }
    }

    DOM.fileInput.value = '';
    updateFilePreview();
}

// 更新文件预览
function updateFilePreview() {
    if (AppState.attachedFiles.length === 0) {
        DOM.filePreview.classList.add('hidden');
        DOM.filePreview.innerHTML = '';
        return;
    }

    DOM.filePreview.classList.remove('hidden');
    DOM.filePreview.innerHTML = AppState.attachedFiles.map((file, index) => `
        <div class="file-item">
            <span class="file-icon">${getFileIcon(file.type)}</span>
            <span class="file-name">${escapeHtml(file.name)}</span>
            <button class="file-remove" data-index="${index}" title="移除">×</button>
        </div>
    `).join('');

    DOM.filePreview.querySelectorAll('.file-remove').forEach(btn => {
        btn.addEventListener('click', () => {
            const index = parseInt(btn.dataset.index);
            AppState.attachedFiles.splice(index, 1);
            updateFilePreview();
        });
    });
}

// 获取文件图标
function getFileIcon(type) {
    if (type.startsWith('image/')) return '🖼️';
    if (type === 'application/pdf') return '📄';
    return '📎';
}

// 清空附件
function clearAttachedFiles() {
    AppState.attachedFiles = [];
    updateFilePreview();
}

// 切换网页搜索
function toggleWebSearch() {
    AppState.webSearchEnabled = !AppState.webSearchEnabled;
    DOM.btnWebSearch.classList.toggle('active', AppState.webSearchEnabled);
    showToast(AppState.webSearchEnabled ? '网页搜索已开启' : '网页搜索已关闭');
}
