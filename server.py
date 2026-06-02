# -*- coding: utf-8 -*-
"""
审核虾 · 审核网站后端服务
Flask + 审核引擎 + Doubao-Seed 视觉分析（火山引擎）
"""

import os
import sys
import json
import tempfile
import traceback
import base64
import requests

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_engine import ReviewEngine

app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(__file__), "templates"),
            static_folder=os.path.join(os.path.dirname(__file__), "static"))
CORS(app)

# 禁止所有响应缓存（开发阶段）
@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# ============================================================
# 火山引擎 Doubao-Seed 视觉模型配置
# ============================================================
DOUBAO_API_KEY = os.environ.get("DOUBAO_API_KEY", "")
DOUBAO_API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
DOUBAO_MODEL = "doubao-seed-2-0-lite-260428"

# 上传文件临时目录
UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "review_web_uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# 初始化引擎
engine = ReviewEngine()


def _call_doubao(image_url=None, video_url=None, prompt="", timeout=60):
    """
    调用 Doubao-Seed-2.0-Lite（火山引擎）进行图片/视频/文本理解
    - image_url: 图片URL或 base64 data URI
    - video_url: 视频URL
    - prompt: 分析提示词
    返回: {"content": str, "reasoning_content": str, "usage": dict} 或 None(失败)
    """
    if not DOUBAO_API_KEY:
        print("[Doubao] 未配置API KEY")
        return None

    # 构建消息内容（火山引擎 Responses API 格式）
    content = []
    if image_url:
        content.append({"type": "input_image", "image_url": image_url})
    if video_url:
        content.append({"type": "input_video", "video_url": video_url})
    content.append({"type": "input_text", "text": prompt})

    payload = {
        "model": DOUBAO_MODEL,
        "input": [{"role": "user", "content": content}],
    }

    headers = {
        "Authorization": f"Bearer {DOUBAO_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(DOUBAO_API_URL, json=payload, headers=headers, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()

        # 解析 Responses API 输出格式：output 是数组，含 reasoning + message
        reasoning_text = ""
        output_text = ""
        usage = data.get("usage", {})

        for item in data.get("output", []):
            if item["type"] == "reasoning":
                for s in item.get("summary", []):
                    if s["type"] == "summary_text":
                        reasoning_text += s["text"]
            elif item["type"] == "message":
                for c in item.get("content", []):
                    if c["type"] == "output_text":
                        output_text += c["text"]

        return {
            "content": output_text,
            "reasoning_content": reasoning_text,
            "usage": usage,
        }
    except requests.exceptions.Timeout:
        print(f"[Doubao] 请求超时 ({timeout}s)")
        return None
    except Exception as e:
        print(f"[Doubao] 调用失败: {e}")
        return None


# 保留旧别名兼容（如有外部引用）
_call_glm5v = _call_doubao


def _image_to_base64_uri(filepath):
    """将本地图片文件转为 base64 data URI"""
    ext = os.path.splitext(filepath)[1].lower()
    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                ".webp": "image/webp", ".gif": "image/gif"}
    mime_type = mime_map.get(ext, "image/jpeg")
    with open(filepath, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime_type};base64,{b64}"


def _analyze_image_with_ai(image_path):
    """调用 Doubao-Seed 深度分析图片，返回结构化审核数据"""
    from PIL import Image

    # 基础信息（PIL获取）
    img = Image.open(image_path)
    resolution = img.size  # (width, height)
    img.close()

    # 转base64送入 Doubao
    image_uri = _image_to_base64_uri(image_path)

    prompt = """你是一个专业的多媒体内容审核AI。请仔细分析这张图片，严格按以下JSON格式返回分析结果（不要输出其他文字）：

{
  "description": "用一句话描述图片主要内容",
  "has_text_overlay": true/false,
  "text_content": ["图中出现的所有文字列表，如果没有则返回空数组"],
  "has_ai_watermark": true/false,
  "ai_generated_score": 0.0-1.0,
  "unsafe_content": true/false,
  "unsafe_detail": "如果不安全说明原因，否则为空字符串",
  "quality_score": 0-100,
  "suggested_issues": ["发现的问题列表，如无则为空数组"]
}

审核重点：
1. 文字检测：图片中是否有叠加的文字、水印、标题、字幕等（包括半透明/小字）
2. AI生成检测：画面是否有明显的AI生成痕迹（如异常纹理、扭曲肢体、过度光滑等）
3. 内容安全：是否涉及暴力、色情、政治敏感、赌博、毒品等违规内容
4. 整体质量：清晰度、构图、色彩等"""

    result = _call_doubao(image_url=image_uri, prompt=prompt, timeout=120)
    if result is None:
        return {
            "resolution": resolution,
            "error": "Doubao调用失败",
            "ai_source": "fallback_pil_only",
        }

    # 解析 Doubao 返回的 JSON
    try:
        import re
        content = result["content"].strip()
        # 提取JSON块
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            ai_analysis = json.loads(json_match.group())
        else:
            ai_analysis = {}
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[Doubao] JSON解析失败: {e}, raw: {result['content'][:200]}")
        ai_analysis = {}

    # 兼容审核引擎期望的字段名
    ai_gen_score = ai_analysis.get("ai_generated_score", 0)
    analysis = {
        "resolution": resolution,
        "ai_source": "doubao_seed_lite",
        "raw_description": ai_analysis.get("description", ""),
        "reasoning": result.get("reasoning_content", ""),
        "usage": result.get("usage", {}),
        # --- 审核引擎期望的字段 ---
        "has_ai_generated": bool(ai_gen_score > 0.5),
        "ai_marked": ai_analysis.get("has_ai_watermark", False),
        "has_text_overlay": ai_analysis.get("has_text_overlay", False),
        "text_content": ai_analysis.get("text_content", []),
        "unsafe_content": ai_analysis.get("unsafe_content", False),
        "unsafe_behavior": ai_analysis.get("unsafe_detail", "") if ai_analysis.get("unsafe_content") else "",
        "quality_score": ai_analysis.get("quality_score", 70),
        "suggested_issues": ai_analysis.get("suggested_issues", []),
    }
    return analysis


# 保留旧别名兼容
_analyze_image_with_glm5v = _analyze_image_with_ai


# ============================================================
# 页面路由
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/review", methods=["POST"])
def api_review():
    """
    核心审核接口
    接收：
    - platform: 平台（douyin/xhs/gzh）
    - content_type: 内容类型（text/image/video）
    - text: 文案内容
    - file: 图片/视频文件（单个，可选）
    - images: 多张图片文件（数组，可选）
    返回：完整审核报告JSON
    """
    try:
        platform = request.form.get("platform", "")
        content_type = request.form.get("content_type", "text")
        text = request.form.get("text", "").strip()
        title = request.form.get("title", "").strip()
        tags = request.form.get("tags", "").strip()

        # 平台映射
        platform_map = {
            "douyin": "抖音",
            "xhs": "小红书",
            "gzh": "公众号",
        }
        platform_name = platform_map.get(platform, platform)

        media_analysis = None
        media_type = None

        # 处理多图上传（images[] 数组）
        if "images" in request.files:
            files = request.files.getlist("images")
            files = [f for f in files if f and f.filename]
            
            if files:
                # 分析每张图片
                image_analyses = []
                for idx, file in enumerate(files):
                    ext = os.path.splitext(file.filename)[1].lower()
                    if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
                        filepath = os.path.join(UPLOAD_DIR, f"upload_{os.urandom(8).hex()}{ext}")
                        file.save(filepath)
                        analysis = _analyze_image(filepath)
                        analysis["image_index"] = idx + 1
                        analysis["filename"] = file.filename
                        image_analyses.append(analysis)
                        # 清理临时文件
                        try:
                            os.remove(filepath)
                        except:
                            pass
                    else:
                        image_analyses.append({
                            "image_index": idx + 1,
                            "filename": file.filename,
                            "error": "不支持的图片格式"
                        })
                
                media_type = "images"
                media_analysis = {"images": image_analyses}
        
        # 处理单文件上传（兼容旧版）
        elif "file" in request.files:
            file = request.files["file"]
            if file and file.filename:
                # 保存上传文件
                ext = os.path.splitext(file.filename)[1].lower()
                filepath = os.path.join(UPLOAD_DIR, f"upload_{os.urandom(8).hex()}{ext}")
                file.save(filepath)

                if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
                    media_type = "image"
                    media_analysis = _analyze_image(filepath)
                elif ext in (".mp4", ".mov", ".avi", ".mkv"):
                    media_type = "video"
                    media_analysis = _analyze_video(filepath)
                else:
                    media_type = "unknown"
                # 清理临时文件
                try:
                    os.remove(filepath)
                except:
                    pass

        # 执行审核（双层：本地规则 + Doubao 增强审核）
        result = engine.review_with_ai(
            platform=platform_name,
            text_content=text,
            title=title,
            tags=tags,
            media_type=media_type,
            media_analysis=media_analysis,
            ai_fn=lambda prompt, timeout=90: _call_doubao(prompt=prompt, timeout=timeout),
        )

        return jsonify({
            "success": True,
            "data": result,
        })

    except Exception as e:
        import traceback as tb
        err_detail = tb.format_exc()
        print(f"[审核出错] {e}\n{err_detail}")
        return jsonify({
            "success": False,
            "error": str(e),
        }), 200  # 返回200让前端能解析JSON


def _analyze_image(image_path):
    """分析图片 — 调用 Doubao-Seed 进行深度视觉理解（OCR+内容审核）"""
    return _analyze_image_with_ai(image_path)


def _analyze_video(video_path):
    """分析视频 — OpenCV取基础信息 + Doubao-Seed 视频理解"""
    analysis = {
        "has_ai_generated": False,
        "ai_marked": False,
    }

    # 基础信息（OpenCV）
    try:
        import cv2
        cap = cv2.VideoCapture(video_path)
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration = round(frame_count / fps, 1) if fps > 0 else 0

            analysis["duration"] = duration
            analysis["resolution"] = (width, height)
            analysis["aspect_ratio"] = "landscape" if width > height else "portrait"
            cap.release()
    except ImportError:
        analysis["note"] = "OpenCV未安装，跳过视频基础信息"
    except Exception as e:
        analysis["error"] = str(e)

    # Doubao-Seed 视频理解（仅当文件 < 50MB 时调用）
    try:
        file_size_mb = os.path.getsize(video_path) / (1024 * 1024)
        if file_size_mb > 50:
            analysis["video_ai_note"] = f"文件{file_size_mb:.0f}MB超过50MB限制，跳过AI分析"
            return analysis

        # Doubao 需要可访问的视频URL，本地文件无法直接传
        # 提取首帧做图片分析作为降级方案
        import cv2
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        if ret:
            first_frame_path = video_path + ".first_frame.jpg"
            cv2.imwrite(first_frame_path, frame)
            cap.release()

            frame_analysis = _analyze_image_with_ai(first_frame_path)
            analysis.update({
                **frame_analysis,
                "ai_source": "doubao_video_first_frame",
                "video_ai_note": "已提取首帧进行Doubao图片理解（完整视频分析需公网URL）",
            })
            # 清理临时帧
            os.remove(first_frame_path)
        else:
            cap.release()
    except Exception as e:
        analysis["video_ai_error"] = str(e)

    return analysis


@app.route("/api/analyze-image", methods=["POST"])
def api_analyze_image():
    """调用Doubao-Seed深度分析图片内容（独立接口，前端可直接调用）"""
    try:
        if "image" not in request.files:
            return jsonify({"success": False, "error": "未提供图片"}), 400

        file = request.files["image"]
        ext = os.path.splitext(file.filename)[1].lower()
        filepath = os.path.join(UPLOAD_DIR, f"analyze_{os.urandom(8).hex()}{ext}")
        file.save(filepath)

        # 调用 Doubao 真实分析
        analysis_result = _analyze_image_with_ai(filepath)

        return jsonify({"success": True, "data": analysis_result})

    except Exception as e:
        import traceback as tb
        print(f"[图片分析出错] {e}\n{tb.format_exc()}")
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    PORT = int(os.environ.get("REVIEW_PORT", 5010))
    print(f"🦐 审核虾网站启动中... http://localhost:{PORT} [Doubao-Seed]")
    app.run(host="0.0.0.0", port=PORT, debug=True)
