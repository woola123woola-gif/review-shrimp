# 审核虾 (Review Shrimp) - 内容审核工具

多维度文章质量审核系统，支持公众号/小红书/抖音三大平台，涵盖政治合规、内容真实、语言规范、版权原创、导向价值观、技术多媒体、社会影响、写作质量共 8 大维度。

## 技术栈

- **后端**: Python + Flask
- **前端**: 原生 HTML/CSS/JS
- **AI 审核**: 火山引擎 Doubao-Seed-2.0-Lite（ARK Responses API）
- **本地引擎**: 正则 + 词库精确匹配（极限词、违禁词、隐私信息等）

## 快速开始

### 1. 安装依赖

```bash
pip install flask flask-cors requests pillow opencv-python
```

### 2. 配置 AI 审核密钥（可选）

本地正则引擎可直接使用，AI 语义审核需要配置火山引擎 API Key：

```bash
export DOUBAO_API_KEY="your-api-key-here"
```

### 3. 启动服务

```bash
python server.py
```

默认运行在 `http://localhost:5010`

## 功能特性

- 双引擎审核：本地正则词库 + AI 语义理解，交叉验证
- 14 个子维度检查项，P0/P1/P2 三级问题分级
- 标题自动参与关键词审核（含港澳台城市）
- 标签自动识别与填充
- 违禁词上下文豁免（避免"最想"等正常用法误报）
- 关键词覆盖分析（品牌词库 6 大分类检测）
- 图片/视频 AI 视觉审核（OCR + 内容安全）
