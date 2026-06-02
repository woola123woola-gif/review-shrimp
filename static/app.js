// ============================================================
// 审核虾 · 前端逻辑
// ============================================================

let currentType = "text";
let selectedFile = null;
let selectedFileType = null;

// ---- 禁娱日数据 ----
const MEMORIAL_DAYS = {
    '03-27': '南航飞机意外事件',
    '04-05': '清明节',
    '05-12': '汶川大地震',
    '05-22': '袁隆平爷爷纪念日',
    '07-07': '卢沟桥事变',
    '07-28': '唐山大地震',
    '09-18': '九一八事变',
    '11-30': '江老逝世纪念日',
    '12-13': '国家公祭日',
};

// ---- 初始化禁娱日提醒 ----
(function initMemorialBar() {
    const now = new Date();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const key = `${month}-${day}`;

    const dateEl = document.getElementById('memorialDate');
    const statusEl = document.getElementById('memorialStatus');

    // 显示今天日期（含星期）
    const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
    dateEl.textContent = `📅 ${now.getFullYear()}年${now.getMonth() + 1}月${now.getDate()}日 ${weekdays[now.getDay()]}`;

    if (MEMORIAL_DAYS[key]) {
        // 今天是禁娱日 → 红色警告
        statusEl.className = 'memorial-status warning';
        statusEl.innerHTML = `🚫 <b>今日禁娱日</b>（${MEMORIAL_DAYS[key]}）—— 不宜发布营销内容`;
    } else {
        // 正常日期
        statusEl.className = 'memorial-status normal';
        statusEl.textContent = '✅ 今日可正常发布';
    }
})();

// 多图支持
let selectedFiles = []; // 存储多个图片文件
const MAX_IMAGES = 9;

// ---- 平台提示信息 ----
const PLATFORM_HINTS = {
    douyin: {
        text: "🎵 抖音标准：口播稿 200-400字 · 前3秒黄金法则 · 竖屏9:16",
        checks: ["极限用语", "时限用语", "权威性词语", "点击诱导", "刺激消费"]
    },
    xhs: {
        text: "📕 小红书标准：正文 300-500字 · 口语化分点 · 标题有情绪张力",
        checks: ["极限用语", "刺激消费", "迷信用语", "权威性词语", "点击诱导", "时限用语"]
    },
    gzh: {
        text: "📢 公众号标准：短文≤500字 · 长文1500-3000字 · ##标记小标题",
        checks: ["绝对禁区(P0)", "高危行为词(P1)"]
    }
};

// ---- 类型切换 ----
function switchType(type) {
    currentType = type;
    
    // 更新tab样式
    document.querySelectorAll('.type-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.type === type);
    });
    
    // 切换内容区
    document.getElementById('textArea').classList.toggle('hidden', type !== 'text');
    document.getElementById('imageArea').classList.toggle('hidden', type !== 'image');
    document.getElementById('videoArea').classList.toggle('hidden', type !== 'video');
}

// ---- 平台选择变化 ----
document.getElementById('platformSelect').addEventListener('change', function() {
    const hintEl = document.getElementById('platformHint');
    const val = this.value;
    
    if (val && PLATFORM_HINTS[val]) {
        const info = PLATFORM_HINTS[val];
        hintEl.textContent = info.text;
        hintEl.className = 'platform-hint active';
    } else {
        hintEl.textContent = '选择平台后显示专属标准';
        hintEl.className = 'platform-hint';
    }
});

// ---- 字数统计 ----
function updateCharCount() {
    const text = document.getElementById('textContent').value;
    document.getElementById('charCount').textContent = text.length;
}

// ---- 文件选择处理 ----
function handleFileSelect(input, fileType) {
    if (fileType === 'image') {
        // 多图处理
        const files = Array.from(input.files);
        if (files.length === 0) return;
        
        // 检查数量限制
        const remaining = MAX_IMAGES - selectedFiles.length;
        if (files.length > remaining) {
            alertShake(`最多只能上传${MAX_IMAGES}张图片！`);
            input.value = '';
            return;
        }
        
        // 添加新文件（去重）
        files.forEach(file => {
            const exists = selectedFiles.some(f => f.name === file.name && f.size === file.size);
            if (!exists) {
                selectedFiles.push(file);
            }
        });
        
        // 更新预览
        renderImagePreviews();
        
        // 清空 input 以允许重新选择相同文件
        input.value = '';
        
        selectedFile = selectedFiles.length > 0 ? selectedFiles[0] : null;
        selectedFileType = 'image';
        
    } else {
        // 单文件处理（视频）
        const file = input.files[0];
        if (!file) return;
        
        selectedFile = file;
        selectedFileType = fileType;
        
        const url = URL.createObjectURL(file);
        const video = document.getElementById('videoPreview');
        video.src = url;
        
        video.onloadedmetadata = function() {
            const duration = Math.round(video.duration);
            const width = video.videoWidth;
            const height = video.videoHeight;
            const aspect = width > height ? '横屏 ⚠️' : '竖屏 ✓';
            
            document.getElementById('videoInfo').innerHTML = 
                `⏱ ${formatDuration(duration)} · 📐 ${width}×${height} · ${aspect}`;
        };
        
        document.getElementById('videoPlaceholder').classList.add('hidden');
        document.getElementById('videoPreviewContainer').classList.remove('hidden');
    }
}

// ---- 多图预览渲染 ----
function renderImagePreviews() {
    const container = document.getElementById('imagePreviewContainer');
    const placeholder = document.getElementById('imagePlaceholder');
    const countEl = document.getElementById('imageCount');
    
    if (selectedFiles.length === 0) {
        placeholder.classList.remove('hidden');
        container.classList.add('hidden');
        container.innerHTML = '';
        countEl.textContent = '';
        return;
    }
    
    placeholder.classList.add('hidden');
    container.classList.remove('hidden');
    countEl.textContent = `已选择 ${selectedFiles.length}/${MAX_IMAGES} 张图片`;
    
    // 创建占位元素
    let html = '';
    selectedFiles.forEach((file, index) => {
        html += `<div class="preview-item" style="display:none;" id="previewItem${index}">
            <img src="" alt="图片${index + 1}" id="previewImg${index}">
            <span class="preview-number">${index + 1}</span>
            <button class="remove-btn" onclick="removeImage(${index})">×</button>
        </div>`;
    });
    container.innerHTML = html;
    
    // 异步加载图片
    selectedFiles.forEach((file, index) => {
        const reader = new FileReader();
        reader.index = index;
        reader.onload = function(e) {
            const item = document.getElementById(`previewItem${index}`);
            const img = document.getElementById(`previewImg${index}`);
            if (item && img) {
                img.src = e.target.result;
                item.style.display = 'block';
            }
        };
        reader.readAsDataURL(file);
    });
}

// ---- 移除单张图片 ----
function removeImage(index) {
    selectedFiles.splice(index, 1);
    if (selectedFiles.length > 0) {
        selectedFile = selectedFiles[0];
    } else {
        selectedFile = null;
    }
    document.getElementById('imageFile').value = '';
    renderImagePreviews();
}

function removeFile(fileType) {
    if (fileType === 'image') {
        // 多图模式：清空所有图片
        selectedFiles = [];
        selectedFile = null;
        selectedFileType = null;
        document.getElementById('imageFile').value = '';
        document.getElementById('imagePreviewContainer').classList.add('hidden');
        document.getElementById('imagePreviewContainer').innerHTML = '';
        document.getElementById('imagePlaceholder').classList.remove('hidden');
        document.getElementById('imageCount').textContent = '';
    } else if (fileType === 'video') {
        selectedFile = null;
        selectedFileType = null;
        document.getElementById('videoFile').value = '';
        document.getElementById('videoPreview').src = '';
        document.getElementById('videoPreviewContainer').classList.add('hidden');
        document.getElementById('videoPlaceholder').classList.remove('hidden');
        document.getElementById('videoInfo').textContent = '';
    }
}

// ---- 自动提取第一句话为标题 ----
function autoExtractTitle() {
    const text = document.getElementById('textContent').value.trim();
    const preview = document.getElementById('titlePreview');
    const titleEl = document.getElementById('extractedTitle');

    if (!text) {
        preview.classList.add('hidden');
        return;
    }

    // 按换行、句号、感叹号、问号分割，取第一个非空片段
    const firstSentence = text.split(/[\n。！？!?\r]/)[0].trim();
    if (firstSentence && firstSentence.length >= 2) {
        titleEl.textContent = firstSentence;
        preview.classList.remove('hidden');
    } else {
        preview.classList.add('hidden');
    }
}

function updateTagPreview() {
    const input = document.getElementById('tagInput').value.trim();
    const preview = document.getElementById('tagPreview');

    if (!input) {
        preview.classList.add('hidden');
        return;
    }

    // 解析 #标签
    const tags = input.match(/#[\w\u4e00-\u9fa5]+/g) || [];
    if (tags.length > 0) {
        preview.innerHTML = tags.map(t =>
            `<span class="tag-pill">${escapeHtml(t)}</span>`
        ).join('');
        preview.classList.remove('hidden');
    } else {
        preview.classList.add('hidden');
    }
}

function getExtractedTitle() {
    const text = document.getElementById('textContent').value.trim();
    if (!text) return '';
    const firstSentence = text.split(/[\n。！？!?]/)[0].trim();
    return firstSentence || '';
}

function getInputTags() {
    return document.getElementById('tagInput').value.trim();
}

// ---- 标签输入：用户手动编辑时标记为非自动填充，后续不再覆盖 ----
(function() {
    const ti = document.getElementById('tagInput');
    if (ti) {
        ti.addEventListener('input', () => { ti.dataset.auto = 'false'; });
        // 清空也视为用户主动操作
        ti.addEventListener('change', () => { if (!ti.value.trim()) ti.dataset.auto = 'false'; });
    }
})();

function formatDuration(seconds) {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
}

// ---- 提交审核 ----
async function submitReview() {
    const platform = document.getElementById('platformSelect').value;
    const text = document.getElementById('textContent').value.trim();
    
    // 校验
    if (!platform) {
        alertShake('请先选择目标平台！');
        return;
    }
    
    if (currentType === 'text' && !text) {
        alertShake('请输入文案内容！');
        return;
    }
    
    if (currentType === 'image' && selectedFiles.length === 0) {
        alertShake('请上传图片文件！');
        return;
    }
    
    if (currentType === 'video' && !selectedFile) {
        alertShake('请上传视频文件！');
        return;
    }
    
    // 显示加载状态
    showLoading();
    
    try {
        const formData = new FormData();
        formData.append('platform', platform);
        formData.append('content_type', currentType);
        formData.append('text', text);
        formData.append('title', getExtractedTitle());
        formData.append('tags', getInputTags());
        
        if (currentType === 'image' && selectedFiles.length > 0) {
            // 多图：逐个添加文件
            selectedFiles.forEach((file, index) => {
                formData.append('images', file); // 使用 images[] 后端会收集为数组
            });
        } else if (selectedFile) {
            formData.append('file', selectedFile);
        }
        
        const response = await fetch('/api/review', {
            method: 'POST',
            body: formData,
        });
        
        const result = await response.json();
        
        if (!result.success) {
            throw new Error(result.error || '审核请求失败');
        }
        
        renderResult(result.data, platform);
        
    } catch (error) {
        console.error('审核错误:', error);
        showError(error.message);
    }
}

// ---- 显示加载状态 ----
function showLoading() {
    document.getElementById('resultEmpty').classList.add('hidden');
    document.getElementById('resultContent').classList.add('hidden');
    document.getElementById('resultLoading').classList.remove('hidden');
    
    // 步骤动画
    const steps = ['step1', 'step2', 'step3', 'step4', 'step5'];
    steps.forEach((id, i) => {
        setTimeout(() => {
            const el = document.getElementById(id);
            el.classList.remove('pending');
        }, i * 400 + 200);
    });
}

// ---- 渲染结果 ----
function renderResult(data, platform) {
    document.getElementById('resultLoading').classList.add('hidden');
    document.getElementById('resultContent').classList.remove('hidden');
    
    // Verdict Card
    const verdictCard = document.getElementById('verdictCard');
    verdictCard.className = `verdict-card ${data.verdict_class}`;
    // Badge 判定：P0/P1 有问题 → 整改，仅 P2 → 附建议通过，全无 → 完美
    const hasIssues = data.stats.P0 > 0 || data.stats.P1 > 0;
    document.getElementById('verdictBadge').textContent =
        hasIssues ? '❌ 有问题请整改' :
        data.stats.P2 > 0 ? '✅ 附建议通过' : '✅ 完美通过';
    document.getElementById('verdictText').textContent = data.verdict;
    
    // Stats
    document.querySelector('#statP0 .stat-num').textContent = data.stats.P0;
    document.querySelector('#statP1 .stat-num').textContent = data.stats.P1;
    document.querySelector('#statP2 .stat-num').textContent = data.stats.P2;
    
    // 高亮非零的统计
    highlightStats(data);
    
    // Issues List
    renderIssues(data.issues);
    
    // Checklist
    renderChecklist(data.checklist);
    
    // Platform Checks
    renderPlatformChecks(data.platform_checks, platform);

    // Keyword Search Coverage (SEO)
    renderKeywordCoverage(data.keyword_coverage);

    // Auto-fill suggested tags（用户未手动输入时，每次都跟随文案更新）
    const sugTags = data.suggested_tags;
    if (sugTags && !sugTags.user_provided && sugTags.auto) {
        const tagInput = document.getElementById('tagInput');
        if (tagInput) {
            // 判断是否需要覆盖：空输入 或 上次也是自动填充的（data-auto="true"）
            const isAutoFilled = tagInput.dataset.auto === 'true';
            if (!tagInput.value.trim() || isAutoFilled) {
                tagInput.value = sugTags.auto;
                tagInput.dataset.auto = 'true';  // 标记为自动填充
                updateTagPreview();
                // 显示提示条
                const hintEl = document.getElementById('autoTagHint');
                if (!hintEl) {
                    const hint = document.createElement('div');
                    hint.id = 'autoTagHint';
                    hint.style.cssText = 'background:#EFF6FF;color:#2563EB;padding:6px 12px;border-radius:8px;font-size:12px;margin-top:4px;animation:fadeIn 0.3s';
                    hint.innerHTML = '🏷️ 已根据文案内容自动生成标签，可手动修改';
                    tagInput.parentNode.insertBefore(hint, tagInput.nextSibling);
                    setTimeout(() => { if (hint.parentNode) hint.remove(); }, 5000);
                }
            }
        }
    }
}

function highlightStats(data) {
    ['P0', 'P1', 'P2'].forEach(level => {
        const count = data.stats[level];
        const el = document.querySelector(`#stat${level}`);
        if (count > 0) {
            el.style.animation = 'pulse 0.6s ease 3';
        }
    });
}

// 添加脉冲动画
const styleSheet = document.createElement('style');
styleSheet.textContent = `
@keyframes pulse {
    0%,100% { transform: scale(1); }
    50% { transform: scale(1.08); }
}
`;
document.head.appendChild(styleSheet);

// ---- 问题列表渲染（展开详细模式）----
function renderIssues(issues) {
    const container = document.getElementById('issuesList');
    const section = document.getElementById('issuesSection');
    const allIssues = [
        ...issues.P0.map(i => ({...i, level: 'P0'})),
        ...issues.P1.map(i => ({...i, level: 'P1'})),
        ...issues.P2.map(i => ({...i, level: 'P2'})),
    ];

    if (allIssues.length === 0) {
        section.classList.add('hidden');
        return;
    }

    section.classList.remove('hidden');

    // 展开详细：标签 + 维度 + 详情 + 建议
    let html = '';
    allIssues.forEach((issue, idx) => {
        html += `
            <div class="issue-card ${issue.level.toLowerCase()}" style="animation-delay:${idx * 0.08}s">
                <div class="issue-header">
                    <span class="issue-tag">${issue.level}</span>
                    <span class="issue-dimension">${escapeHtml(issue.dimension)}</span>
                </div>
                <div class="issue-detail">${escapeHtml(issue.detail)}</div>
                ${issue.suggestion ? `<div class="issue-suggestion">${escapeHtml(issue.suggestion)}</div>` : ''}
            </div>`;
    });

    container.innerHTML = html;
}

// ---- 检查清单渲染（可折叠，默认收起，通过的不展开）----
function renderChecklist(checklist) {
    const section = document.getElementById('checklistSection');
    const table = document.getElementById('checklistTable');
    const entries = Object.entries(checklist);

    if (entries.length === 0) {
        section.classList.add('hidden');
        return;
    }

    section.classList.remove('hidden');

    // 全部打标：每个维度根据状态独立着色
    let html = '';
    entries.forEach(([key, value]) => {
        const sc = getStatusClass(value);
        let icon, colorStyle;

        if (sc === 'status-fail') {
            icon = '❌';
            colorStyle = 'color:#DC2626;font-weight:700;background:#FEF2F2;padding:3px 8px;border-radius:4px;';
        } else if (sc === 'status-warn') {
            icon = '⚠️';
            colorStyle = 'color:#D97706;font-weight:700;background:#FFFBEB;padding:3px 8px;border-radius:4px;';
        } else {
            icon = '✅';
            colorStyle = 'color:#059669;font-weight:600;';
        }

        html += `<span style="${colorStyle}margin-right:10px;display:inline-block;">${icon} ${escapeHtml(key)}</span>`;
    });

    table.innerHTML = `<tr><td>${html}</td></tr>`;

    // 给表格加折叠容器
    if (!table.classList.contains('section-body')) {
        const wrapper = document.createElement('div');
        wrapper.className = 'section-body';
        table.parentNode.insertBefore(wrapper, table);
        wrapper.appendChild(table);
    }

    makeCollapsible(section);
}

// ---- 平台专项渲染（可折叠，默认收起）----
function renderPlatformChecks(platformChecks, platform) {
    const section = document.getElementById('platformSection');
    const container = document.getElementById('platformChecks');
    const titleEl = document.getElementById('platformTitle');

    const titles = { douyin: '📌 抖音专项', xhs: '📌 小红书专项', gzh: '📌 公众号专项' };
    titleEl.textContent = titles[platform] || '📌 平台专项';

    // 防御：空值/非对象 → 显示全通过
    const checks = (platformChecks && typeof platformChecks === 'object') ? platformChecks : {};
    const entries = Object.entries(checks);

    // 始终显示（不再隐藏）
    section.classList.remove('hidden');

    if (entries.length === 0) {
        // 无数据时显示默认通过标签
        container.innerHTML = `<span style="color:#059669;font-weight:600;margin-right:10px;display:inline-block;">✅ 违禁词扫描</span>`;
        container.classList.add('section-body');
        makeCollapsible(section);
        return;
    }

    // 横排标签样式（与全量检查清单一致）
    let html = '';
    entries.forEach(([category, data]) => {
        const statusText = String(data.status || '');
        const isPassed = statusText.includes('通过');
        let icon, colorStyle;

        if (!isPassed) {
            icon = '❌';
            colorStyle = 'color:#DC2626;font-weight:700;background:#FEF2F2;padding:3px 8px;border-radius:4px;';
        } else {
            icon = '✅';
            colorStyle = 'color:#059669;font-weight:600;';
        }

        html += `<span style="${colorStyle}margin-right:10px;display:inline-block;">${icon} ${escapeHtml(category)}</span>`;
    });

    container.innerHTML = html;

    if (!container.classList.contains('section-body')) {
        container.classList.add('section-body');
    }

    makeCollapsible(section);
}

function renderKeywordCoverage(keywordData) {
    const section = document.getElementById('keywordSection');
    const container = document.getElementById('keywordCoverage');

    if (!keywordData || Object.keys(keywordData).length === 0 ||
        (Object.keys(keywordData).length === 1 && keywordData._summary)) {
        section.classList.add('hidden');
        return;
    }

    section.classList.remove('hidden');

    const summary = keywordData._summary || {};
    const covered = summary.covered_categories || 0;
    const total = summary.total_categories || 0;
    const foundTotal = summary.total_found || 0;
    const kwTotal = summary.total_keywords || 0;
    const suggestion = summary.suggestion || '';
    const city = summary.city || '';
    const extractedTitle = summary.extracted_title || '';
    const partCov = summary.part_coverage || {};

    // 汇总条（含标题信息）
    let html = `<div class="keyword-summary">`;
    html += `<strong>📊 覆盖情况：</strong>${covered}/${total} 个分类，命中 ${foundTotal}/${kwTotal} 个关键词`;
    if (city) html += `（检测到城市：<b>${escapeHtml(city)}</b>）`;

    // 显示识别出的标题
    if (extractedTitle) {
        html += `<br><strong>📌 识别标题：</strong><span style="color:#EA580C;font-weight:600">${escapeHtml(extractedTitle)}</span>`;
    }

    // 各部分覆盖概览
    if (partCov.title) {
        const srcLabels = { title: '📌 标题', body: '📝 文案', tags: '🏷️ 标签' };
        for (const [key, val] of Object.entries(partCov)) {
            if (val.cats.length > 0) {
                html += `<br>${srcLabels[key] || key} 覆盖：<b style="color:#059669">${val.cats.join('、')}</b>`;
            }
        }
    }

    if (suggestion) html += `<br><div style="margin-top:4px;font-size:12px;color:#6B7280;">${suggestion.replace(/\n/g, '<br>')}</div>`;
    html += `</div>`;

    // 各分类标签（带来源标注）
    html += '<div class="keyword-grid">';
    for (const [category, data] of Object.entries(keywordData)) {
        if (category === '_summary') continue;

        const isCovered = data.status === 'covered';
        const foundWords = data.found || [];
        const sources = data.sources || {};
        const totalKw = data.total || 0;
        const cls = isCovered ? 'covered' : 'missing';

        let wordsHtml = '';
        if (foundWords.length > 0) {
            const parts = foundWords.map(w => {
                const srcList = sources[w] || [];
                const srcTag = srcList.length > 0
                    ? `<small style="color:#888;font-size:10px;margin-left:2px;">(${srcList.join('/')})</small>`
                    : '';
                return `<span class="kw-found">✓ ${escapeHtml(w)}${srcTag}</span>`;
            });
            wordsHtml = parts.join(' ');
        } else {
            wordsHtml = `<span class="kw-miss">✗ 未命中（${totalKw}个推荐词）</span>`;
        }

        html += `
            <div class="keyword-cat ${cls}">
                <span class="keyword-cat-name">${isCovered ? '✅' : '❌'} ${escapeHtml(category)} ${data.coverage}</span>
                <span class="keyword-cat-words" style="display:block;flex-wrap:wrap;gap:3px;">${wordsHtml}</span>
            </div>`;
    }
    html += '</div>';

    container.innerHTML = html;
    makeCollapsible(section);
}

function getStatusClass(value) {
    const v = String(value);
    const vl = v.toLowerCase();

    // P0：明确标记为失败（❌符号最高优先级）
    if (v.includes('❌')) return 'status-fail';

    // 明确标记为通过（只有这些才给绿色）—— 覆盖所有后端"没问题"的返回值
    if (v.includes('✅') ||
        vl === '通过' || vl === '达标' || vl === '良好' || vl === '安全' ||
        vl === '正能量' || vl === '无侵权风险' || vl.includes('无泄露风险') ||
        vl === '纯文本/n/a' || vl === 'n/a' ||
        vl.match(/^\d+字\/良好$/) ||
        vl === '无侵权') {
        return 'status-pass';
    }

    // 明确失败：违规、风险、命中、敏感信息等
    if (vl.includes('违规') || vl.includes('风险') || vl.includes('命中') ||
        vl.includes('敏感') || (vl.includes('泄露') && !vl.includes('无泄露')) ||
        (vl.includes('疑似') && !vl.includes('无疑似'))) {
        return 'status-fail';
    }

    // 其余全部视为有问题（黄色警告），不再默认放行
    return 'status-warn';
}

// 折叠按钮通用逻辑
function makeCollapsible(section) {
    if (section.dataset.collapsible) return;
    section.dataset.collapsible = 'true';

    const title = section.querySelector('h3');
    if (!title) return;

    // 添加箭头按钮
    const btn = document.createElement('button');
    btn.className = 'collapse-btn';
    btn.innerHTML = '▶';
    title.insertBefore(btn, title.firstChild);

    // 点击标题切换
    title.addEventListener('click', () => {
        const body = section.querySelector('.section-body');
        if (body) {
            body.classList.toggle('collapsed');
            btn.innerHTML = body.classList.contains('collapsed') ? '▶' : '▼';
        }
    });

    // 默认收起
    const body = section.querySelector('.section-body');
    if (body && !body.dataset.expanded) {
        body.classList.add('collapsed');
        btn.innerHTML = '▶';
    }
}



// ---- 错误状态 ----
function showError(message) {
    document.getElementById('resultLoading').classList.add('hidden');
    document.getElementById('resultEmpty').innerHTML = `
        <div class="empty-icon">⚠️</div>
        <h3>审核出错</h3>
        <p style="color:#DC2626;font-weight:600;">${escapeHtml(message)}</p>
        <p style="margin-top:8px;font-size:13px;">请检查网络连接或重试</p>
    `;
    document.getElementById('resultEmpty').classList.remove('hidden');
}

// ---- 简单抖动提示 ----
function alertShake(msg) {
    // 创建toast
    const toast = document.createElement('div');
    toast.textContent = msg;
    toast.style.cssText = `
        position: fixed; top: 80px; left: 50%; transform: translateX(-50%);
        background: #DC2626; color: white; padding: 10px 24px;
        border-radius: 8px; font-size: 14px; font-weight: 600;
        z-index: 9999; animation: shakeToast 0.5s ease;
        box-shadow: 0 4px 16px rgba(220,38,38,0.4);
    `;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2500);
}

// 抖动动画
const shakeStyle = document.createElement('style');
shakeStyle.textContent = `
@keyframes shakeToast {
    0% { transform: translateX(-50%) translateY(0); opacity: 0; }
    20% { transform: translateX(-50%) translateY(-4px); opacity: 1; }
    40% { transform: translateX(calc(-50% + 6px)); }
    60% { transform: translateX(calc(-50% - 6px)); }
    80% { transform: translateX(calc(-50% + 3px)); }
    100% { transform: translateX(-50%) translateY(0); }
}
`;
document.head.appendChild(shakeStyle);

// ---- 工具函数 ----
function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ---- 拖拽上传支持 ----
['imageUploadZone', 'videoUploadZone'].forEach(zoneId => {
    const zone = document.getElementById(zoneId);
    if (!zone) return;

    let dragCounter = 0; // 计数器解决子元素 dragleave 误触发

    ['dragenter', 'dragover'].forEach(evt => {
        zone.addEventListener(evt, e => {
            e.preventDefault();
            e.stopPropagation();
            if (evt === 'dragenter') {
                dragCounter++;
            }
            zone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(evt => {
        zone.addEventListener(evt, e => {
            e.preventDefault();
            e.stopPropagation();
            if (evt === 'dragleave') {
                dragCounter--;
                if (dragCounter > 0) return; // 还在子元素内，不移除样式
            }
            dragCounter = 0;
            zone.classList.remove('dragover');

            if (evt === 'drop' && e.dataTransfer.files.length > 0) {
                const inputId = zoneId.replace('UploadZone', 'File');
                const input = document.getElementById(inputId);

                const dataTransfer = new DataTransfer();
                Array.from(e.dataTransfer.files).forEach(file => {
                    dataTransfer.items.add(file);
                });
                input.files = dataTransfer.files;

                const type = zoneId.startsWith('image') ? 'image' : 'video';
                handleFileSelect(input, type);
            }
        });
    });
});

// ---- 快捷键支持 ----
document.addEventListener('keydown', e => {
    // Ctrl+Enter / Cmd+Enter 提交审核
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        submitReview();
    }
});

// ---- 生成长图（使用 html-to-image 库） ----
async function generateLongImage(btn) {
    if (!window.htmlToImage && !window.h2i) {
        // 兼容不同 CDN 导出名
        alertShake('截图库加载中，请稍后再试');
        return;
    }

    const captureArea = document.getElementById('captureArea');
    if (!captureArea) return;

    const originalText = btn.innerHTML;
    btn.innerHTML = '⏳ 生成中...';
    btn.disabled = true;

    try {
        // 展开所有折叠区域
        const collapsed = captureArea.querySelectorAll('.section-body.collapsed');
        collapsed.forEach(el => el.classList.remove('collapsed'));
        captureArea.querySelectorAll('.collapse-btn').forEach(b => b.innerHTML = '▼');

        await new Promise(r => setTimeout(r, 300));

        // html-to-image 使用浏览器原生渲染（SVG foreignObject），CSS 变量自动支持！
        const h2i = window.htmlToImage || window.h2i;
        const dataUrl = await h2i.toPng(captureArea, {
            quality: 1.0,           // 最高画质
            pixelRatio: 2,          // 2x 高清
            cacheBust: true,        // 禁止缓存图片
            backgroundColor: '#ffffff',
            width: captureArea.scrollWidth,
            height: captureArea.scrollHeight,
            // 注入额外样式确保颜色正确（保险措施）
            style: {
                transform: 'none',   // 清除可能的 transform 影响
                opacity: '1',
            },
        });

        // 恢复折叠状态
        collapsed.forEach(el => el.classList.add('collapsed'));
        captureArea.querySelectorAll('.collapse-btn').forEach(b => b.innerHTML = '▶');

        // 下载
        const link = document.createElement('a');
        const timestamp = new Date().toLocaleString('zh-CN').replace(/[:/]/g, '-');
        link.download = `审核报告_${timestamp}.png`;
        link.href = dataUrl;
        link.click();

        btn.innerHTML = '✅ 已保存';
        setTimeout(() => { btn.innerHTML = originalText; btn.disabled = false; }, 2000);

    } catch (err) {
        console.error('长图生成失败:', err);
        alertShake('长图生成失败：' + err.message);
        
        // 恢复折叠状态
        const collapsed = captureArea.querySelectorAll('.section-body.collapsed');
        collapsed.forEach(el => el.classList.remove('collapsed')); // 先清除再收起
        captureArea.querySelectorAll('.section-body:not(.collapsed)').forEach(el => {
            if (el !== captureArea.querySelector('.section-body')) el.classList.add('collapsed');
        });
        captureArea.querySelectorAll('.collapse-btn').forEach(b => b.innerHTML = '▶');

        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}
