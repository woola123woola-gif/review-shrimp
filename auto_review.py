#!/usr/bin/env python3
"""
审核虾 · 自动化审核脚本
接收文案/图片/视频 → 调 localhost:5010 API → 返回审核结果
支持：企业微信/钉钉 @新媒体龙虾 触发
"""
import os
import sys
import json
import base64
import requests
import tempfile
from datetime import datetime

# 配置
REVIEW_API = "http://localhost:5010/api/review"
DOUBAO_API_KEY = "ark-84e8c5f9-c585-464f-9b86-78eca2a70076-9facc"
DOUBAO_API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
DOUBAO_MODEL = "doubao-seed-2-0-lite-260428"


def call_doubao_ai(text_content="", image_paths=None, video_path=None, timeout=90):
    """调用豆包 Seed 模型进行 AI 主审"""
    content = []
    
    # 添加图片
    if image_paths:
        for p in image_paths:
            if os.path.exists(p):
                ext = os.path.splitext(p)[1].lower()
                mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", 
                        "png": "image/png", "webp": "image/webp"}.get(ext, "image/png")
                with open(p, 'rb') as f:
                    b64 = base64.b64encode(f.read()).decode()
                content.append({"type": "input_image", "image_url": f"data:{mime};base64,{b64}"})
    
    # 添加视频
    if video_path and os.path.exists(video_path):
        with open(video_path, 'rb') as f:
            b64 = base64.b64encode(f.read()).decode()
        content.append({"type": "input_video", "video_url": f"data:video/quicktime;base64,{b64}"})
    
    # 添加文本prompt
    content.append({"type": "input_text", "text": text_content})

    payload = {
        "model": DOUBAO_MODEL,
        "input": [{"role": "user", "content": content}]
    }
    
    headers = {
        "Authorization": f"Bearer {DOUBAO_API_KEY}",
        "Content-Type": "application/json",
    }
    
    try:
        resp = requests.post(DOUBAO_API_URL, json=payload, headers=headers, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        
        output_text = ""
        reasoning_text = ""
        for item in data.get("output", []):
            if item["type"] == "reasoning":
                for s in item.get("summary", []):
                    if s["type"] == "summary_text":
                        reasoning_text += s["text"]
            elif item["type"] == "message":
                for c in item.get("content", []):
                    if c["type"] == "output_text":
                        output_text += c["text"]
        
        return {"content": output_text, "reasoning": reasoning_text}
    except Exception as e:
        return {"error": str(e)}


def submit_to_review_web(platform="xhs", text="", title="", tags="", image_paths=None):
    """提交到审核虾 Web 系统获取完整结构化审核结果（含本地词库引擎）"""
    files = {}
    data = {
        "platform": platform,
        "content_type": "text",
        "text": text,
        "title": title,
        "tags": tags,
    }
    
    if image_paths:
        files_list = []
        for p in image_paths:
            if os.path.exists(p):
                files_list.append(("images", (os.path.basename(p), open(p, "rb"), "image/png")))
        if files_list:
            files = {"images": files_list}
    
    try:
        resp = requests.post(REVIEW_API, data=data, files=files, timeout=120)
        result = resp.json()
        
        # 关闭文件句柄
        if files:
            for _, (_, f, _) in files.get("images", []):
                f.close()
        
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


def review_text(platform="xhs", text="", title="", tags="", image_paths=None):
    """
    双层审核：①本地引擎(通过Web API) + ②AI主审(Doubao Seed) → 合并输出
    
    Returns: dict 完整审核结果
    """
    print(f"[审核虾] 开始审核... 平台={platform} 字数={len(text)} 图片数={len(image_paths) if image_paths else 0}")
    
    # ① 本地引擎审核（通过Web API）
    local_result = submit_to_review_web(platform=platform, text=text, title=title, 
                                        tags=tags, image_paths=image_paths)
    
    # ② AI主审（Doubao Seed）
    ai_prompt = build_review_prompt(platform, text)
    ai_result = call_doubao_ai(text_content=ai_prompt, image_paths=image_paths)
    
    # 合并结果
    merged = merge_results(local_result, ai_result)
    return merged


def build_review_prompt(platform, text):
    """构建AI审核提示词"""
    platform_name = {"xhs": "小红书", "douyin": "抖音", "gzh": "公众号"}.get(platform, platform)
    
    return f"""你是一位专业的多平台内容审核专家（🦐审核虾），对以下{platform_name}内容进行全量审核。

严格按JSON格式返回（不要输出其他文字）：
{{
  "title_suggestion": "标题优化建议（如有）",
  "issues": [
    {{"level": "P0/P1/P2", "dimension": "维度名", "description": "问题描述", "detail": "原文片段", "suggestion": "修改建议"}}  
  ],
  "checklist": {{
    "political_compliance": "✅/⚠️/❌ + 说明",
    "values_orientation": "✅/❌ + 说明",
    "social_impact": "✅/❌ + 说明",
    "brand_exposure": "✅/⚠️/❌ + 说明",
    "visual_quality": "✅/⚠️/❌ + 说明",
    "writing_quality": "✅/⚠️/❌ + 说明",
    "ai_flavor": "有/无",
    "score_1to10": 数字
  }},
  "summary": "一段话总结是否建议发布+核心修改建议",
  "forbidden_words_hit": ["命中的违禁词列表（无则空数组）"]
}}

审核内容：
{text[:3000]}

审核重点：
1. 政治合规、价值观导向、社会影响（一票否决）
2. 平台专项违禁词扫描（极限用语、刺激消费、迷信用语等）
3. 内容真实性、品牌露出合规性
4. 写作质量（AI味检测、逻辑、数据准确性）
5. 阳光出行品牌相关：「无门槛」「免费」等真实活动描述不触发风险"""


def merge_results(local_result, ai_result):
    """合并本地引擎和AI审核结果"""
    # TODO: 合并去重逻辑，按优先级取最严格的判定
    return {
        "local_engine": local_result,
        "ai_review": ai_result,
        "merged_at": datetime.now().isoformat()
    }


if __name__ == "__main__":
    # CLI 测试模式
    import argparse
    parser = argparse.ArgumentParser(description="审核虾 CLI")
    parser.add_argument("--text", default="", help="待审文案")
    parser.add_argument("--platform", default="xhs", help="平台 xhs/douyin/gzh")
    parser.add_argument("--images", nargs="*", help="图片路径列表")
    parser.add_argument("--video", default=None, help="视频路径")
    args = parser.parse_args()
    
    if not args.text and not args.video:
        print("用法: python auto_review.py --text '文案内容' [--images img1.png img2.png] [--video video.mov]")
        sys.exit(1)
    
    result = review_text(
        platform=args.platform,
        text=args.text,
        image_paths=args.images
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
