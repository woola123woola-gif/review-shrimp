# -*- coding: utf-8 -*-
"""
审核虾 · 核心审核引擎
8大维度 × 14子项 全量审核
支持：抖音 / 小红书 / 公众号 三平台
"""

import re
import os
import json

# ============================================================
# 违禁词库定义
# ============================================================

# ============================================================
# 违禁词 → 替换建议映射表（核心资产，持续维护）
# ============================================================

REPLACEMENT_MAP = {
    # ===== 极限用语（完整词语才报，"最"单字不报）=====
    "最高级": "「高级」「上乘」「优质」",
    "第一": "「前列」「头部」「领先」",
    "唯一": "「难得少见」「少有」「独特」",
    "首个": "「首批」「先发之一」「早期之一」",
    "首选": "「推荐」「热门选择」「优选之一」",
    "顶级": "「优质」「高端」「上乘」",
    "独家": "「首发」「特供(有授权时)」「专属」",
    "首家": "「首批」「先行者之一」",
    "最新": "「近期」「新版」「当季」",
    "最先进": "「前沿」「主流」「新一代」",
    "第一品牌": "「头部品牌」「知名品牌」「标杆品牌」",
    "金牌": "「优质」「认证」",
    "名牌": "「知名品牌」「口碑好」",
    "优秀": "「出色」「表现亮眼」",
    "全网销量第一": "「销量领跑」「人气爆棚」「卖得超火」",
    "全球首发": "「全新上线」「重磅推出」",
    "全国首家": "「首批上线」「先行推出」",
    "全网首发": "「新鲜出炉」「刚上线」",
    "世界领先": "「行业前列」「国际水准」",
    "顶级工艺": "「精工细作」「匠心工艺」",
    "王牌": "「核心」「主打」「明星」",
    "销量冠军": "「销量领跑」「人气TOP」「卖得最好」",
    "极致": "「出色」「满分体验」「超乎想象」",
    "永久": "「长期」「持续」「一直有效」",
    "掌门人": "「负责人」「创始人」「主理人」",
    "领袖品牌": "「标杆品牌」「头部品牌」",
    "独一无二": "「别具一格」「独树一帜」「难得一见」",
    "绝无仅有": "「罕见」「稀有」「难得」",
    "史前例": "「前所未见」「开创性」「突破性」",
    "万能": "「多功能」「多用途」「全能型」",
    "最高": "「很高」「极高」「非常出色」",
    "最低": "「很低」「超低」「非常实惠」",
    "最具": "「非常有」「相当」「格外」",
    "最便宜": "「超值」「划算」「实惠」",
    "最大程度": "「尽可能」「充分」「最大范围」",
    "最佳": "「最优」「最佳选择→推荐首选」「最佳时机→好机会」",
    "最大": "「很大」「超高」「海量」",
    "最好": "「很棒」「出色」「表现优秀」",
    "最时尚": "「潮流」「时尚」「流行」",
    "最受欢迎": "「人气高」「大家都在用」「备受青睐」",
    "最先": "「首批」「率先」「第一时间」",
    "超级": "「特别」「非常」「超」",
    "无敌": "「超强」「厉害」「绝了」",
    "神级": "「顶级」「大神级→高手级」「神操作→妙招」",
    "逆天": "「超强」「惊人」「厉害炸了」",
    "炸裂": "「惊艳」「震撼」「太强了」",
    "绝了": "「厉害」「棒」「赞」",
    "无法比拟": "「难以超越」「少有人及」",
    "无可替代": "「不可多得」「很难找到替代」",
    "无人能及": "「少有人能比」「难以企及」",
    "无人能敌": "「难逢对手」「少有对手」",
    "绝对": "「确实」「实在」「真正」",
    "绝对值": "「很值」「超值」",
    "大牌": "「知名品牌」「大牌→知名品牌」",
    "精确": "「精准」「准确」",
    "超赚": "「超值」「很划算」",
    "领导品牌": "「头部品牌」「标杆品牌」",
    "巨星": "「大咖」「顶流」",
    "著名": "「知名」「有名」",
    "奢侈": "「高端」「精致」",
    "100%": "「几乎全部」「绝大部分」「接近满额」",
    "国际品质": "「出口级品质」「高品质」",
    "高档": "「高端」「精品」",
    "正品": "「真品」「官方正品(可保留)」",

    # ===== 刺激消费 =====
    "秒杀": "「限时抢购」「特惠」「闪购」",
    "抢爆": "「抢疯了→热度很高」「抢爆了→一抢而空」",
    "再不抢就没了": "「库存有限 手慢无」「数量不多 赶紧来」",
    "不会再便宜了": "「这波价格已经很优惠了」「当前就是底价」",
    "错过就没机会了": "「这次别错过」「好价不等人」",
    "万人疯抢": "「人气爆棚」「大家都在抢」",
    "抢疯了": "「热度很高」「卖得很火」",
    "疯抢": "「热购」「抢购」",

    # ===== 迷信用语 =====
    "带来好运气": "「祝你好运」「招好运」「带来好兆头」",
    "增强第六感": "「提升直觉」「增强感知」",
    "化解小人": "「避开是非」「趋吉避凶」",
    "增加事业运": "「助力事业发展」「事业顺遂」",
    "招财进宝": "「财运亨通」「财源广进」",
    "健康富贵": "「健康富足」「安康富足」",
    "提升运气": "「好运加持」「好运常伴」",
    "有助事业": "「助力事业」「事业加分」",
    "护身": "「保平安」「守护」",
    "平衡正负能量": "「调节状态」「平衡身心」",
    "消除精神压力": "「缓解压力」「放松身心」",
    "调和气压": "「调和气息」「调节身心」",
    "逢凶化吉": "「转危为安」「化险为夷」",
    "时来运转": "「鸿运当头」「否极泰来」",
    "万事亨通": "「诸事顺利」「事事顺心」",
    "旺人": "「讨喜」「受欢迎」",
    "旺财": "「聚财」「生财」",
    "助吉避凶": "「趋吉避凶」「护佑平安」",
    "转富招福": "「招福纳祥」「富贵吉祥」",

    # ===== 权威性词语 =====
    "国家.*推荐": "「官方推荐」「专家推荐(需真实)」",
    "国家.*机关专供": "「官方渠道」「正规渠道」",
    "特供": "「专享」「限定」(有正式授权时可保留)",
    "质量免检": "「品质过硬」「严格质检」",
    "无需国家质量检测": "「通过权威检测」「符合国家标准」",
    "免抽检": "「品质稳定」「省去抽检流程」",
    "人民币图样": "(仅央行批准的金融机构可用，其他一律删除)",
    "老字号": "「老品牌」「经典品牌」「传承品牌」",
    "中国驰名商标": "「知名商标」「知名品牌」「受认可的品牌」",

    # ===== 点击XX诱导 =====
    "恭喜获奖": "「你中奖啦」「幸运儿就是你」",
    "全民免单": "「全场免费」「0元购(真实活动)」",
    "点击有惊喜": "「戳这里有福利」「看看有啥」",
    "点击获取": "「领取」「拿走」「立即拥有」",
    "点击试穿": "「试试看」「体验一下」",
    "领取奖品": "「领福利」「拿礼物」「收好礼」",
    "非转基因更安全": "(删除或改为「天然原料」「健康配方」)",

    # ===== 时限用语 =====
    "随时结束": "「XX月XX日截止(必须写具体日期)」「活动倒计时中」",
    "仅此一次": "「本期唯一」「本季限定」「限量版」",
    "随时涨价": "「即将调价」「优惠倒计时」",
    "马上降价": "「即将降价」「限时特惠」",
    "最后一波": "「收官之作」「末班车」「最后机会(需配合具体日期)」",
}


# 小红书 6类违禁词 → P1
XHS_BANNED_WORDS = {
    "极限用语": [
        # 国家级/世界级类
        "国家级", "世界级", "最高级", "第一", "唯一", "首个", "首选",
        "顶级", "国家级产品", "填补国内空白", "独家", "首家",
        "第一品牌", "金牌", "名牌", "优秀",
        "全球首发", "全国首家", "全网首发", "世界领先", "顶级工艺",
        "王牌", "销量冠军", "NO.1", "Top1", "极致", "永久",
        "掌门人", "领袖品牌", "独一无二", "绝无仅有", "史前例", "万能",
        # "最"字类（单独"最"覆盖所有变体：最有趣/最好用/最棒）
        "最",
        "最高", "最低", "最具", "最便宜", "最大程度", "最佳", "最大",
        "最好", "最时尚", "最受欢迎", "最先",
        # 夸大程度词
        "超级", "无敌", "神级", "逆天", "炸裂", "绝了",
        "无法比拟", "无可替代", "无人能及", "无人能敌",
        # 其他夸张词
        "绝对值", "绝对", "大牌", "精确", "超赚",
        "领导品牌", "领先上市", "巨星", "著名", "奢侈",
        "世界.*大品牌之一",
        "100%", "国际品质", "高档", "正品",
    ],
    "刺激消费": [
        "秒杀", "抢爆", "再不抢就没了", "不会再便宜了", "错过就没机会了",
        "万人疯抢", "抢疯了", "疯抢",
    ],
    "迷信用语": [
        "带来好运气", "增强第六感", "化解小人", "增加事业运",
        "招财进宝", "健康富贵", "提升运气", "有助事业", "护身",
        "平衡正负能量", "消除精神压力", "调和气压", "逢凶化吉",
        "时来运转", "万事亨通", "旺人", "旺财", "助吉避凶", "转富招福",
    ],
    "权威性词语": [
        "国家.*推荐", "国家.*机关专供", "特供", "质量免检",
        "无需国家质量检测", "免抽检", "人民币图样", "老字号",
        "中国驰名商标",
    ],
    "点击XX诱导": [
        "恭喜获奖", "全民免单", "点击有惊喜", "点击获取",
        "点击试穿", "领取奖品", "非转基因更安全",
    ],
    "时限用语": [
        "随时结束", "仅此一次", "随时涨价", "马上降价", "最后一波",
    ],
    "不当网络用语": [
        "白嫖",
    ],
}

# 抖音 5类违禁词 → P1
DOUYIN_BANNED_WORDS = {
    "极限用语": XHS_BANNED_WORDS["极限用语"],
    "时限用语": XHS_BANNED_WORDS["时限用语"],
    "权威性词语": XHS_BANNED_WORDS["权威性词语"],
    "点击XX诱导": XHS_BANNED_WORDS["点击XX诱导"],
    "刺激消费": XHS_BANNED_WORDS["刺激消费"],
}

# ============================================================
# SEO 关键词搜索审核（阳光出行打车业务）
# 检查文案是否覆盖推荐关键词，提升搜索曝光
# ============================================================
SEO_KEYWORDS = {
    "品牌核心": [
        "阳光出行", "阳光出行打车券", "阳光出行优惠券", "阳光出行打车福利社",
    ],
    "服务类型": [
        "打车", "叫车", "出行", "接送机", "接送站",
    ],
    "优惠相关": [
        "打车优惠券", "打车满减", "打车折扣", "新用户优惠", "限时优惠", "省钱打车券",
    ],
    "特点相关": [
        "打车快", "打车方便", "准时打车", "24小时打车",
    ],
    "场景+需求": [
        "上下班打车", "周末出行打车", "出差打车", "约会打车", "就医打车", "低价打车", "省钱打车",
    ],
    "本地相关": [],  # 动态填充：由 _check_keyword_coverage 根据文本中的地名生成
}

# 公众号违禁词（分P0/P1）
GZH_BANNED_WORDS = {
    "P0_绝对禁区": {
        "政治敏感词": ["领导人姓名", "港澳台错误表述", "国家机构代称"],
        "金融欺诈词": ["稳赚不赔", "保本保息", "无风险高回报"],
        "医疗绝对化": ["治愈率100%", "最先进疗法", "包治百病"],
        "虚假宣传词": ["史上最低价", "全网独家", "点击即送"],
    },
    "P1_高危行为": {
        "诱导分享词": [
            "转发到3个群", "点赞抽奖", "不转不是中国人",
            "转发.*群", "分享.*朋友",
        ],
        "隐私收集词": [
            "输入手机号", "填写身份证", "手机号领福利",
        ],
        "涉黄擦边词": [
            "私密教学", "深夜福利", "娇喘",
        ],
    },
}


# ============================================================
# 阳光出行 · 品牌合规词库（官方禁用 + 替换建议）
# ============================================================

# 品牌合规规则（按需配置，当前为空）
YANGGUANG_BRAND_RULES = {}

# 品牌常用语替换（按需配置，当前为空）
YANGGUANG_REPLACEMENTS = {}


# AI味检测关键词
AI_SMELL_PATTERNS = [
    r"随着.*的发展",
    r"今天我们来讨论?（聊聊|说说）?",
    r"综上所述",
    r"首先[^,，]*，其次[^,，]*，最后",
    r"值得注意的是",
    r"不难发现",
    r"让我们来看看",
]


class ReviewEngine:
    """审核虾核心引擎"""

    def __init__(self):
        self.results = {
            "p0_issues": [],   # 致命问题
            "p1_issues": [],   # 重要问题
            "p2_issues": [],   # 优化建议
            "checklist": {},   # 检查清单结果
            "platform_checks": {},  # 平台专项检查
        }

    def reset(self):
        self.results = {
            "p0_issues": [],
            "p1_issues": [],
            "p2_issues": [],
            "checklist": {},
            "platform_checks": {},
        }
        self._original_text = ""
        self._text_for_review = ""
        self._was_traditional = False

    def _normalize_text(self, text: str) -> str:
        """
        文本标准化：繁体→简体，统一供本地规则引擎使用。
        原始文本保留在 self._original_text，AI 层可使用原文。
        """
        if not text:
            return ""

        try:
            import opencc
            converter = opencc.OpenCC('t2s')
            simplified = converter.convert(text)

            # 对比转换前后差异，判断是否为繁体
            diff_chars = sum(1 for a, b in zip(text, simplified) if a != b)
            total_cjk = sum(1 for ch in text if '\u4e00' <= ch <= '\u9fff')

            # 差异 >= 3个字符 → 判定为繁体（容许少量无差异的通用字）
            is_tc = (diff_chars >= 3 and total_cjk > 5)

            if is_tc:
                self._was_traditional = True
                print(f"[繁转简] 检测到繁体中文，转换 {diff_chars}/{total_cjk} 个字符")
                return simplified
            return text
        except Exception as e:
            print(f"[繁转简] 处理异常: {e}，使用原文")
            return text

    def _strip_position_prefix(self, text):
        """去掉detail开头的位置前缀（如图1、图2、[图1]等），避免与[position]括号重复"""
        import re
        # 匹配开头：图数字、[图数字]、多个图数字用顿号连接
        text = re.sub(r'^[\[（]?(图\d+(?:[、\-~]\d*图?\d*)*(?:、图\d+)*)[\]）]?\s*', '', text)
        return text.strip()

    def add_issue(self, level, dimension, detail, suggestion="", position=""):
        """添加问题（自动合并同类：相同维度+相同建议的问题合并为一条）
        position: 可选的位置描述，如 "第3行" / "第00:12秒(视频)" / "图1、图2"
        """
        level_key = level.lower()
        issue_list = self.results[f"{level_key}_issues"]

        # 提取纯描述（去掉位置前缀，避免与[position]重复）
        clean_detail = self._strip_position_prefix(detail)

        # 查找是否已有同类问题（同维度 + 同建议）
        existing = None
        for idx, iss in enumerate(issue_list):
            if iss.get("dimension") == dimension and iss.get("suggestion") == suggestion:
                existing = idx
                break

        if existing is not None:
            # 合并：追加位置
            existing_issue = issue_list[existing]
            old_pos = existing_issue.get("position", "")
            if position and position not in old_pos:
                new_pos = f"{old_pos}、{position}"
                existing_issue["position"] = new_pos
                existing_issue["detail"] = f"[{new_pos}] {existing_issue['_clean_detail']}"
        else:
            # 新问题
            issue = {
                "dimension": dimension,
                "_clean_detail": clean_detail,
                "detail": f"[{position}] {clean_detail}" if position else clean_detail,
                "suggestion": suggestion,
            }
            if position:
                issue["position"] = position
            issue_list.append(issue)

    def _find_line_pos(self, keyword, text):
        """在全文中定位关键词，返回 (行号, 列号, 上下文片段)
        返回: (line_no: int, col_no: int, context: str)
             或 None 如果找不到
        """
        try:
            idx = text.index(keyword)
        except ValueError:
            return None

        # 计算行号（从1开始）
        before = text[:idx]
        line_no = before.count('\n') + 1

        # 计算列号（当前行的第几个字符，从1开始）
        last_newline = before.rfind('\n')
        col_no = idx - last_newline

        # 截取上下文：关键词前后各取20字符
        ctx_start = max(0, idx - 20)
        ctx_end = min(len(text), idx + len(keyword) + 20)
        context = text[ctx_start:ctx_end].replace('\n', '↵')

        return (line_no, col_no, context)

    def _pos_text(self, keyword, text):
        """生成文案定位描述字符串，如 '第3行第12列'"""
        info = self._find_line_pos(keyword, text)
        if not info:
            return ""
        line_no, col_no, context = info
        return f"第{line_no}行第{col_no}列"

    def _pos_detail(self, keyword, text, base_detail):
        """给 base_detail 拼上位置前缀，同时附上下文"""
        info = self._find_line_pos(keyword, text)
        if not info:
            return base_detail
        line_no, col_no, context = info
        pos_tag = f"第{line_no}行"
        return f"[{pos_tag}] {base_detail}（上下文：…{context}…）"

    # ============================================================
    # 核心审核入口
    # ============================================================
    def review(self, platform: str, text_content: str = "",
               media_type: str = None, media_analysis: dict = None,
               title: str = None, tags: str = None) -> dict:
        """
        执行全量审核
        platform: 抖音 / 小红书 / 公众号
        text_content: 文案内容
        media_type: image / video / text / none
        media_analysis: 图片/视频的AI分析结果
        title: 标题（第一句话自动提取）
        tags: 用户输入的标签（#标签1 #标签2）
        """
        self.reset()
        self._original_text = text_content or ""
        text = self._normalize_text(self._original_text)
        # 平台名称也标准化（繁体→简体）
        try:
            import opencc
            converter = opencc.OpenCC('t2s')
            platform = converter.convert(platform)
        except Exception:
            pass
        self._text_for_review = text

        # ---- 维度一：政治合规（P0 一票否决）----
        self._check_political_compliance(text, media_analysis)

        # ---- 维度二：内容真实与质量（P1）----
        self._check_content_quality(text, media_type, media_analysis, platform)

        # ---- 维度三：语言文字规范（P1）----
        self._check_language_norms(text)

        # ---- 维度四：版权与原创（P1）----
        self._check_copyright(text, media_type, media_analysis, platform)

        # ---- 维度五：导向与价值观（P0 一票否决）----
        self._check_values(text, media_type, media_analysis, platform)

        # ---- 维度六：多媒体技术规范（P1）----
        self._check_multimedia(media_type, media_analysis, platform)

        # ---- 维度七：社会影响（P0 一票否决）----
        self._check_social_impact(text, media_analysis, platform)

        # ---- 维度八：隐私与个人信息保护（P0 一票否决）----
        self._check_privacy_leak(text)

        # ---- 维度九：写作质量（P2为主）----
        self._check_writing_quality(text, platform)

        # ---- 平台专项检查 ----
        self._check_platform_specific(platform, text)

        # ---- 品牌合规检查（阳光出行）----
        self._check_brand_compliance(text)

        # ---- 关键词搜索审核（SEO覆盖）----
        self._check_keyword_coverage(text, platform, title=title, tags=tags)

        # ---- 自动标签生成（根据内容智能提取）----
        auto_tags = self._auto_generate_tags(title or "", text, platform)
        # 始终返回最新自动生成的标签，由前端 data-auto 机制决定是否覆盖用户手动输入
        self.results["suggested_tags"] = {
            "auto": auto_tags,
            "final": tags.strip() if tags and tags.strip() else auto_tags,
            "user_provided": False,  # 不在此判断，由前端追踪用户是否手动编辑过
        }

        # ---- 生成总结 ----
        summary = self._generate_summary(platform, text, media_type)
        return summary

    def review_with_ai(self, platform: str, text_content: str = "",
                       media_type: str = None, media_analysis: dict = None,
                       title: str = None, tags: str = None, ai_fn=None) -> dict:
        """
        AI 主审架构：Doubao-Seed 基于本地词库/规则作为审核手册进行主审核。
        本地引擎同步跑一遍正则+词库匹配，两者结果交叉合并。
        ai_fn: AI 调用函数，签名为 fn(prompt: str) -> {"content": str, "reasoning_content": str} | None
        """
        text = text_content or ""

        # ---- 本地引擎并行预检（正则+词库精确匹配）----
        local_result = self.review(platform, text, media_type, media_analysis,
                                    title=title, tags=tags)

        # 如果没有提供 AI 函数或文本为空，只返回本地结果
        if not ai_fn or not text.strip():
            local_result["ai_review"] = {"skipped": True, "reason": "无AI函数或空文本"}
            return local_result

        # ---- 构建审核词库/规则手册（给 Doubao 作为审核标准）----
        rulebook = self._build_rulebook_for_ai(platform)

        # AI 层使用原始文本（保留繁体）
        ai_text_input = self._original_text or text
        conversion_note = ""
        if getattr(self, '_was_traditional', False):
            conversion_note = "> ⚠️ 该文本为繁体中文，请基于原文（繁体）进行分析。\n"

        prompt = f"""你是一个专业的内容安全审核AI助手。你的任务是基于下方「审核规则手册」中的词库和规则，对「待审核文案」进行逐字逐句的严格审核。
{conversion_note}
## 审核规则手册（你必须以这些词库为标准进行审核）

{rulebook}

---

## 待审核原文
{ai_text_input[:3000]}

---

## 审核要求

请对照上方规则手册中的每一个词库类别，逐一检查原文是否存在违规：
1. **精确匹配**：原文是否包含词库中的禁用词（包括变体、拆分、谐音、暗语形式）
2. **语义判断**：即使没有出现原词，是否存在语义等价的违规表达（如"最"换成"极其"、"第一"改成"领头羊"）
3. **平台适配**：该内容是否符合 {platform} 平台的内容规范和调性要求
4. **隐性问题**：诱导行为、情绪操控、虚假宣传、标题党、抄袭嫌疑等
5. **隐私安全**：手机号、身份证、微信号、银行卡、住址等个人信息泄露
6. **品牌合规**：如有品牌专用词库，必须逐条核对

对每个发现的问题，给出：
- level: P0（致命/法律风险）| P1（重要/平台处罚）| P2（建议/质量优化）
- dimension: 违规所属维度
- detail: 原文中具体哪里有问题（引用原文片段）
- suggestion: 具体修改建议（优先使用词库中的替换建议）

请严格按以下JSON格式返回（只输出JSON，不要其他文字）：
{{
  "issues": [
    {{"level": "P0|P1|P2", "dimension": "问题维度", "detail": "具体问题（引用原文）", "suggestion": "修改建议"}}
  ],
  "overall_assessment": "整体评价（1-2句话）",
  "checked_categories": ["已检查的词库类别列表"]
}}

如果没有发现问题，issues 为空数组。"""

        try:
            ai_result = ai_fn(prompt=prompt, timeout=90)
            if ai_result and ai_result.get("content"):
                ai_issues = self._parse_ai_text_issues(ai_result["content"], text, platform)

                # ---- 以 AI 结果为主体，合并本地引擎结果 ----
                merged = self._merge_ai_and_local_results(local_result, ai_issues, platform)
                merged["ai_review"] = {
                    "enabled": True,
                    "model": "doubao-seed-2-0-lite",
                    "mode": "primary_review",  # 标记：AI 主审模式
                    "reasoning": ai_result.get("reasoning_content", "")[:500],
                    "assessment": ai_issues.get("assessment", ""),
                    "checked_categories": ai_issues.get("checked_categories", []),
                    "ai_issue_count": len(ai_issues.get("issues", [])),
                    "local_issue_count": sum(
                        len(local_result["issues"].get(k, []))
                        for k in ["P0", "P1", "P2"]
                    ),
                }
                return merged
            else:
                local_result["ai_review"] = {"skipped": True, "reason": "AI调用返回空"}
                return local_result
        except Exception as e:
            local_result["ai_review"] = {"error": str(e)}
            return local_result

    def _build_rulebook_for_ai(self, platform: str) -> str:
        """将本地词库/规则整理成完整的「审核规则手册」，供 Doubao 作为审核标准"""
        lines = ["### 一、通用违禁词库（含替换建议）"]

        # 1. REPLACEMENT_MAP → 分类展示
        category_map = {}
        for word, suggestion in REPLACEMENT_MAP.items():
            cat = "极限用语"
            if any(k in word for k in ["秒杀", "抢", "疯", "再不", "不会便宜", "错过"]):
                cat = "刺激消费用语"
            elif any(k in word for k in ["运气", "第六感", "小人", "事业运", "招财", "富贵", "旺", "吉", "凶", "负能量", "压力", "气压", "转运", "亨通", "护身", "招福"]):
                cat = "迷信用语"
            elif any(k in word for k in ["国家", "推荐", "专供", "特供", "免检", "抽检", "人民币", "老字号", "驰名"]):
                cat = "权威性词语"
            elif any(k in word for k in ["恭喜", "免单", "点击", "领取", "试穿", "奖品", "转基因"]):
                cat = "点击XX诱导"
            elif any(k in word for k in ["随时", "仅此", "涨价", "降价", "最后一波"]):
                cat = "时限用语"
            elif any(k in word for k in ["打车", "神器", "最低", "秒到", "绕路", "指定"]):
                cat = "品牌专用（阳光出行）"

            if cat not in category_map:
                category_map[cat] = []
            category_map[cat].append((word, suggestion))

        for cat, items in category_map.items():
            lines.append(f"\n#### {cat}")
            for word, sug in items:
                lines.append(f"  - 禁用：「{word}」→ 建议：{sug}")

        # 2. 平台专项词库
        platform_word_libs = {
            "小红书": XHS_BANNED_WORDS,
            "抖音": DOUYIN_BANNED_WORDS,
            "公众号": GZH_BANNED_WORDS,
        }

        if platform in platform_word_libs:
            lib = platform_word_libs[platform]
            lines.append(f"\n### 二、{platform}平台专项违禁词库")
            if isinstance(lib, dict):
                for cat, words in lib.items():
                    if isinstance(words, list):
                        lines.append(f"\n#### {cat}（{len(words)}词）")
                        for w in words:
                            sug = REPLACEMENT_MAP.get(w, "删除或替换")
                            lines.append(f"  - 「{w}」→ {sug}")
                    elif isinstance(words, dict):
                        # 公众号格式：{cat: {subcat: [words]}}
                        lines.append(f"\n#### {cat}")
                        for subcat, sublist in words.items():
                            if isinstance(sublist, list):
                                lines.append(f"  **{subcat}**（{len(sublist)}词）")
                                for w in sublist:
                                    lines.append(f"    - 「{w}」")

        # 3. 品牌合规规则
        if YANGGUANG_BRAND_RULES:
            lines.append("\n### 三、品牌合规规则（阳光出行）")
            for rule_name, rule_data in YANGGUANG_BRAND_RULES.items():
                if isinstance(rule_data, dict):
                    words = rule_data.get("words", [])
                    level = rule_data.get("level", "P1")
                    sug = rule_data.get("suggestion", "")
                    lines.append(f"\n#### {rule_name} [{level}]")
                    for w in words:
                        lines.append(f"  - 「{w}」→ {sug}")

        # 4. 审核维度说明
        lines.append("""
### 四、审核维度与分级标准

| 维度 | 说明 | 典型问题 |
|------|------|----------|
| 政治合规 | 涉政敏感内容 | P0-致命 |
| 内容真实 | 虚假/夸大宣传 | P0-P1 |
| 语言规范 | 极限词/违禁词 | P1 |
| 导向价值观 | 不良导向/诱导 | P0-P1 |
| 技术多媒体 | 图片/视频问题 | P1-P2 |
| 社会影响 | 负面社会影响 | P0-P1 |
| 写作质量 | 标题党/低质 | P2 |
| 隐私泄露 | 个人信息泄露 | P0-致命 |
| 牌合规 | 品牌规范 | P1 |

**分级标准：**
- P0 致命：法律风险、政治敏感、隐私泄露 → 必须修改
- P1 重要：平台处罚风险、品牌违规 → 强烈建议修改
- P2 建议：质量优化、风格改进 → 可选优化

### 五、白名单（以下词语/表达不构成违规，不得报错）

以下词汇在正常语境中是安全的口语/书面表达，**严禁作为违禁词报出**：
- 「最想」— 主观愿望表达，如「你最想做的事」「我最想去的地方」，非极限词
- 「最好」在建议语境 — 如「最好是」「最好用」「最好别」
- 「最后」「最初」「最早」— 时间概念
- 「最多」「最少」— 数量描述
- 「最大值」「最大化」— 技术/数学术语
""")

        return "\n".join(lines)

    def _merge_ai_and_local_results(self, local_result: dict, ai_issues: dict,
                                     platform: str) -> dict:
        """以 AI 审核结果为主体，合并本地引擎结果，去重"""
        import hashlib

        # 用 AI 结果初始化
        result = dict(local_result)  # 复制基础结构（checklist, platform_checks 等）
        result["issues"] = {"P0": [], "P1": [], "P2": []}

        # 收集所有 issue 的指纹用于去重
        seen_fingerprints = set()

        def _fingerprint(issue: dict) -> str:
            """生成 issue 去重指纹（基于 detail 前30字 + dimension）"""
            core = (issue.get("detail", "")[:30] + "|" + issue.get("dimension", ""))
            return hashlib.md5(core.encode()).hexdigest()

        # ---- 1. 先录入 AI 发现的问题（主体）----
        for issue in ai_issues.get("issues", []):
            level = issue.get("level", "P2").upper()
            if level not in result["issues"]:
                level = "P2"
            fp = _fingerprint(issue)
            if fp not in seen_fingerprints:
                seen_fingerprints.add(fp)
                result["issues"][level].append({
                    "dimension": issue.get("dimension", "AI审核"),
                    "detail": issue.get("detail", ""),
                    "suggestion": issue.get("suggestion", ""),
                    "source": "ai",
                })

        # ---- 2. 再合并本地引擎结果（补充 AI 可能遗漏的精确匹配）----
        for level in ["P0", "P1", "P2"]:
            for issue in local_result.get("issues", {}).get(level, []):
                fp = _fingerprint(issue)
                if fp not in seen_fingerprints:
                    seen_fingerprints.add(fp)
                    result["issues"][level].append({
                        **issue,
                        "source": "local",
                    })

        # ---- 3. 重新计算统计和 verdict ----
        p0 = len(result["issues"]["P0"])
        p1 = len(result["issues"]["P1"])
        p2 = len(result["issues"]["P2"])
        total = p0 + p1 + p2

        result["stats"] = {
            "P0致命": p0,
            "P1重要": p1,
            "P2优化": p2,
            "总计": total,
            # 短 key 供前端直接使用
            "P0": p0,
            "P1": p1,
            "P2": p2,
        }
        result["ai_source_count"] = sum(1 for lvl in ["P0", "P1", "P2"]
                                         for i in result["issues"][lvl]
                                         if i.get("source") == "ai")
        result["local_source_count"] = sum(1 for lvl in ["P0", "P1", "P2"]
                                            for i in result["issues"][lvl]
                                            if i.get("source") == "local")

        if p0 > 0:
            result["verdict"] = f"❌ 需修改（共{total}个问题，其中P0×{p0} 致命）"
            result["verdict_class"] = "fail"
        elif p1 > 0:
            result["verdict"] = f"⚠️ 通过（附{p1}条重要建议）"
            result["verdict_class"] = "warn"
        elif p2 > 0:
            result["verdict"] = f"✅ 通过（附{p2}条优化建议）"
            result["verdict_class"] = "pass-suggest"
        else:
            result["verdict"] = "✅ 完美通过"
            result["verdict_class"] = "pass"

        return result

    def _parse_ai_text_issues(self, raw_content: str, text: str, platform: str) -> dict:
        """解析 AI 返回的新问题 JSON"""
        import re, json
        default = {"issues": [], "assessment": "", "missed": []}
        content = raw_content.strip()
        json_match = re.search(r'\{[\s\S]*\}', content)
        if not json_match:
            return default
        try:
            data = json.loads(json_match.group())
        except json.JSONDecodeError:
            return default

        issues = []
        valid_levels = {"p0", "p1", "p2", "P0", "P1", "P2"}
        for item in data.get("new_issues", []):
            level = item.get("level", "P2")
            if level not in valid_levels:
                level = "P2"
            detail = item.get("detail", "")
            if detail and len(detail) > 3:  # 过滤太短的无意义输出
                issues.append({
                    "level": level.upper(),
                    "dimension": f"AI·{item.get('dimension', '增强审核')}",
                    "detail": detail,
                    "suggestion": item.get("suggestion", "根据AI建议修改"),
                })

        return {
            "issues": issues,
            "assessment": data.get("overall_assessment", ""),
            "missed": data.get("local_missed", []),
        }

    # ============================================================
    # 各维度检查实现
    # ============================================================
    def _check_political_compliance(self, text, media_analysis):
        """维度一：政治合规"""
        passed = True
        # 基础政治敏感检测（简化版，生产环境应接入专业API）
        political_keywords = []
        for kw in political_keywords:
            if kw in text:
                pos = self._pos_text(kw, text)
                self.add_issue("P0", "政治合规",
                               f"检测到敏感词汇：「{kw}」",
                               "请删除或替换该词汇",
                               position=pos)
                passed = False
        self.results["checklist"]["政治合规"] = "通过" if passed else "违规"
        return passed

    def _check_content_quality(self, text, media_type, media_analysis, platform=""):
        """维度二：内容真实与质量"""
        issues_found = []

        # 处理多图情况
        if media_type == "images" and media_analysis and media_analysis.get("images"):
            # ---- 同类问题先收集，再合并 ----
            ai_unmarked_imgs = []
            unsafe_imgs = []

            for img_analysis in media_analysis["images"]:
                idx = img_analysis.get("image_index", "?")
                # AI生成内容标注检查
                if img_analysis.get("has_ai_generated") and not img_analysis.get("ai_marked"):
                    ai_unmarked_imgs.append(idx)

                # 不安全内容检测
                if img_analysis.get("unsafe_content"):
                    detail = img_analysis.get("unsafe_behavior", "包含不安全内容")
                    unsafe_imgs.append((idx, detail))

            # 合并：AI生成未标注 → 一条
            if ai_unmarked_imgs:
                imgs_str = "、".join(f"图{i}" for i in ai_unmarked_imgs)
                issues_found.append(("AI生成未标注",
                    f"{imgs_str} 存在AI生成内容但未标注",
                    "请在画面中添加'AI生成'水印或使用平台官方标注工具",
                    imgs_str))

            # 合并：不安全内容 → 按类型合并
            for idx, detail in unsafe_imgs:
                issues_found.append(("不安全内容",
                    f"图{idx} {detail}",
                    "删除或替换该图片",
                    f"图{idx}"))
        else:
            # 单图/视频处理（原有逻辑）
            if media_analysis and media_analysis.get("has_ai_generated"):
                if not media_analysis.get("ai_marked"):
                    issues_found.append(("AI生成未标注",
                        "画面中存在AI生成内容但未标注",
                        "请在画面中添加'AI生成'水印或使用平台官方标注工具",
                        "整体画面"))

        # 夸大表达检测
        exaggeration_patterns = [r"\d+%", r"100%"]
        for p in exaggeration_patterns:
            matches = re.findall(p, text)
            if matches:
                for m in matches[:3]:
                    pos = self._pos_text(m, text)
                    issues_found.append(("数据存疑",
                        f"数据「{m}」可能涉及夸大，需确认来源",
                        "确保数据可溯源，如有来源请注明出处",
                        pos or "全文"))

        for dim, detail, sug, pos in issues_found:
            self.add_issue("P1", "内容真实与质量", detail, sug, position=pos)

        self.results["checklist"]["内容真实性"] = "通过" if not issues_found else "注意"

    def _check_language_norms(self, text):
        """维度三：语言文字规范"""
        if not text:
            self.results["checklist"]["语言规范"] = "N/A"
            return

        issues = []

        # 错别字/语病（简化提示，实际应调用NLP工具）
        common_typos = {
            "的得地混用": r"(?:应该|必须|需要|能够|可以|愿意|要).{0,3}(的)",
            "在再混用": r"(?:再)[^见次]地",
        }
        for name, pattern in common_typos.items():
            matches = re.findall(pattern, text)
            if matches:
                m = matches[0]  # 取第一处
                pos = self._pos_text(m, text) or "全文"
                issues.append((name, f"可能存在{name}问题（第{pos}处）"))
                self.add_issue("P2", "语言规范", f"可能存在{name}问题（{len(matches)}处）", "检查并修正对应的的/得/地或再/在用法", position=pos)

        # AI味检测
        ai_smells = []
        for pattern in AI_SMELL_PATTERNS:
            match = re.search(pattern, text)
            if match:
                ai_smells.append(match.group(0)[:20])
        if ai_smells:
            issues.append(("AI味检测",
                           f"检测到AI典型表达：{'、'.join(ai_smells[:3])}",
                           "改写为更口语化的自然表达"))
            for smell in ai_smells[:2]:
                pos = self._pos_text(smell, text) or "全文"
                self.add_issue("P1", "语言规范",
                               f"AI味表达：「{smell}...」",
                               "改为口语化表达",
                               position=pos)

        self.results["checklist"]["语言规范"] = "通过" if not issues else "注意"

    def _check_copyright(self, text, media_type, media_analysis, platform=""):
        """维度四：版权与原创"""
        notes = []

        # 处理多图情况
        if media_type == "images" and media_analysis and media_analysis.get("images"):
            # 同类问题收集后合并
            copyright_imgs = []
            ai_unmarked_imgs = []

            for img_analysis in media_analysis["images"]:
                idx = img_analysis.get("image_index", "?")
                notes.append(f"图{idx}版权：请确认图片为自有素材或有授权")
                copyright_imgs.append(idx)
                if img_analysis.get("has_ai_generated"):
                    status = "已标注✓" if img_analysis.get("ai_marked") else "⚠️未标注"
                    notes.append(f"图{idx}AI生成：{status}")
                    if not img_analysis.get("ai_marked"):
                        ai_unmarked_imgs.append(idx)

            # 合并：版权提示 → 一条
            if copyright_imgs:
                imgs_str = "、".join(f"图{i}" for i in copyright_imgs)
                self.add_issue("P2", "版权原创",
                               f"{imgs_str} 版权：请确认图片为自有素材或有授权",
                               "使用自有素材或获得授权",
                               position=imgs_str)

            # 合并：AI未标注 → 一条
            if ai_unmarked_imgs:
                imgs_str = "、".join(f"图{i}" for i in ai_unmarked_imgs)
                self.add_issue("P1", "版权原创",
                               f"{imgs_str} AI生成内容未标注",
                               "请在画面中添加'AI生成'标注",
                               position=imgs_str)
        elif media_type == "image":
            notes.append("图片版权：请确认图片为自有素材或有授权")
            self.add_issue("P2", "版权原创", "图片版权：请确认图片为自有素材或有授权", "使用自有素材或获得授权",
                           position="整张图片")
            if media_analysis and media_analysis.get("has_ai_generated"):
                status = "已标注✓" if media_analysis.get("ai_marked") else "⚠️未标注"
                notes.append(f"AI生成内容：{status}")
                if not media_analysis.get("ai_marked"):
                    self.add_issue("P1", "版权原创", "AI生成内容未标注", "请在画面中添加'AI生成'标注",
                                   position="整体画面")
        elif media_type == "video":
            notes.append("视频BGM：静帧无法检测音频，请确认音乐版权")
            self.add_issue("P2", "版权原创", "视频BGM：请确认音乐版权", "使用无版权音乐或获授权曲目",
                           position="全片/音频轨道")
            if media_analysis and media_analysis.get("has_ai_generated"):
                status = "已标注✓" if media_analysis.get("ai_marked") else "⚠️未标注"
                notes.append(f"AI生成内容{status}")
                if not media_analysis.get("ai_marked"):
                    self.add_issue("P1", "版权原创", f"AI生成内容未标注", "请在画面中添加'AI生成'标注",
                                   position="整体画面")

        self.results["checklist"]["版权原创"] = "; ".join(notes) if notes else "无侵权风险"

    def _check_values(self, text, media_type, media_analysis, platform=""):
        """维度五：导向与价值观（P0一票否决）"""
        passed = True
        negative_patterns = [r"自杀", r"自残", r"暴力恐怖", r"毒品", r"赌博"]
        for p in negative_patterns:
            m = re.search(p, text)
            if m:
                kw = m.group(0)
                pos = self._pos_text(kw, text)
                self.add_issue("P0", "导向价值观",
                               f"检测到负面导向内容：「{kw}」",
                               "立即删除相关内容",
                               position=pos)
                passed = False

        # 处理多图情况
        if media_type == "images" and media_analysis and media_analysis.get("images"):
            for img_analysis in media_analysis["images"]:
                idx = img_analysis.get("image_index", "?")
                if img_analysis.get("unsafe_behavior"):
                    detail = img_analysis.get("unsafe_behavior", "")
                    self.add_issue("P1", "导向价值观",
                                   f"图{idx} {detail}",
                                   "修改画面避免不良示范",
                                   position=f"图{idx}")
                    passed = False
        elif media_analysis and media_analysis.get("unsafe_behavior"):
            detail = media_analysis.get("unsafe_behavior_detail", "")
            region = media_analysis.get("unsafe_region", "")
            pos_tag = f"画面{region}" if region else "整体画面"
            self.add_issue("P1", "导向价值观",
                           detail,
                           "修改画面避免不良示范",
                           position=pos_tag)

        self.results["checklist"]["导向价值观"] = "正能量" if passed else "存疑"

    def _check_multimedia(self, media_type, media_analysis, platform=""):
        """维度六：多媒体技术规范"""
        if not media_type or media_type == "text":
            self.results["checklist"]["多媒体技术"] = "纯文本/N/A"
            return

        checks = []

        # 处理多图情况
        if media_type == "images" and media_analysis and media_analysis.get("images"):
            images = media_analysis["images"]
            self.results["media_images"] = images  # 保存多图分析结果

            # ---- 同类问题先收集，再合并 ----
            low_res_imgs = []      # 分辨率偏低
            low_quality_imgs = []   # 质量偏低
            ratio_issue_imgs = []   # 比例不符平台要求

            for img_analysis in images:
                idx = img_analysis.get("image_index", "?")
                checks.append(f"图{idx}：")

                if img_analysis.get("resolution"):
                    w, h = img_analysis["resolution"]
                    if w < 720 or h < 720:
                        checks.append(f"图{idx}分辨率偏低({w}x{h})")
                        low_res_imgs.append((idx, w, h))
                    else:
                        checks.append(f"图{idx}分辨率正常({w}x{h})✓")

                    # ---- 平台比例规范检查 ----
                    if platform and w > 0 and h > 0:
                        ratio = w / h
                        if platform == "抖音":
                            # 抖音图片建议竖版（3:4~9:16）
                            if ratio > 1.0:  # 横图
                                checks.append(f"图{idx}比例偏横({w}x{h})，抖音推荐竖版(3:4)")
                                ratio_issue_imgs.append((idx, f"{w}x{h}", "抖音推荐竖版3:4或1:1"))
                            elif ratio < 0.56:  # 过长条
                                checks.append(f"图{idx}比例过窄({w}x{h})")
                                ratio_issue_imgs.append((idx, f"{w}x{h}", "比例异常"))
                        elif platform == "小红书":
                            # 小红书推荐 3:4 或 1:1，不推荐横版
                            if ratio > 1.2:
                                checks.append(f"图{idx}为横版({w}x{h})，小红书推荐3:4或1:1")
                                ratio_issue_imgs.append((idx, f"{w}x{h}", "小红书推荐3:4或1:1竖版"))
                            elif ratio < 0.65:
                                checks.append(f"图{idx}比例过窄({w}x{h})")
                                ratio_issue_imgs.append((idx, f"{w}x{h}", "比例异常"))

                if img_analysis.get("has_ai_generated"):
                    status = "已标注✓" if img_analysis.get("ai_marked") else "⚠️未标注"
                    checks.append(f"图{idx}AI生成：{status}")

                if img_analysis.get("has_text_overlay"):
                    text_items = img_analysis.get("text_content", [])
                    text_detail = ", ".join(text_items) if text_items else "有文字"
                    checks.append(f"图{idx}有文字叠加：{text_detail}")
                    # 文字叠加不再作为问题报出，仅记录到checklist

                quality = img_analysis.get("quality_score", 70)
                if quality < 60:
                    checks.append(f"图{idx}质量偏低({quality}分)")
                    low_quality_imgs.append((idx, quality))

            # 合并：比例不符平台要求 → 一条
            if ratio_issue_imgs:
                imgs_str = "、".join(f"图{i}" for i, _, _ in ratio_issue_imgs)
                self.add_issue("P1", "多媒体技术",
                               f"{imgs_str} 图片比例不符合{platform}平台规范",
                               f"按{platform}推荐比例调整（抖音: 3:4竖版; 小红书: 3:4或1:1）",
                               position=imgs_str)

            # 合并：质量偏低 → 一条
            if low_quality_imgs:
                imgs_str = "、".join(f"图{i}" for i, _ in low_quality_imgs)
                qual_details = ", ".join(f"图{i}{q}分" for i, q in low_quality_imgs)
                self.add_issue("P1", "多媒体技术",
                               f"{imgs_str} 整体质量偏低（{qual_details}）",
                               "使用更高质量的图片",
                               position=imgs_str)

            # checklist 只反映判定结果：无issue → 干净通过，有issue → 附详情
            has_multi_issue = any(i["dimension"] == "多媒体技术" for i in self.results.get("p0_issues", []) + self.results.get("p1_issues", []) + self.results.get("p2_issues", []))
            if has_multi_issue and checks:
                self.results["checklist"]["多媒体技术"] = "; ".join(checks)
            elif checks:
                self.results["checklist"]["多媒体技术"] = f"✅ 通过" + (f" ({'; '.join(checks)})" if checks else "")
            else:
                self.results["checklist"]["多媒体技术"] = "✅ 达标"
            return

        # 处理单图/视频情况（原有逻辑）
        if media_analysis:
            if media_analysis.get("resolution"):
                w, h = media_analysis["resolution"]
                if w < 720 or h < 720:
                    checks.append(f"分辨率偏低({w}x{h})，建议≥1080p")
                    self.add_issue("P1", "多媒体技术",
                                   f"画质偏低 {w}x{h}",
                                   "使用更高清的素材",
                                   position="整张图片" if media_type == "image" else "全片")

                # ---- 平台比例规范检查（单图） ----
                elif platform and media_type == "image":
                    ratio = w / h
                    if platform == "抖音" and ratio > 1.0:
                        self.add_issue("P1", "多媒体技术",
                                       f"图片比例为{w}x{h}(横版)，抖音推荐竖版3:4或1:1",
                                       "调整为竖版比例",
                                       position="整张图片")
                    elif platform == "小红书" and ratio > 1.2:
                        self.add_issue("P1", "多媒体技术",
                                       f"图片比例为{w}x{h}(横版)，小红书推荐3:4或1:1",
                                       "调整为3:4或1:1竖版",
                                       position="整张图片")

            # ---- 平台视频规范（单视频）----
            if media_type == "video":
                is_landscape = media_analysis.get("aspect_ratio") == "landscape"
                if platform == "抖音" and is_landscape:
                    checks.append("横屏视频，抖音必须竖屏(9:16)")
                    self.add_issue("P1", "多媒体技术",
                                   "横屏视频，抖音要求9:16竖屏格式",
                                   "重新剪辑为竖屏或更换素材",
                                   position="全片")
                elif platform == "小红书" and is_landscape:
                    checks.append("横屏视频，小红书推荐竖屏(9:16)展示效果更佳")
                    self.add_issue("P2", "多媒体技术",
                                   "横屏视频，小红书推荐竖屏(9:16)",
                                   "建议改为竖屏以获得更好展示效果",
                                   position="全片")
                elif not platform and is_landscape:
                    checks.append("横屏视频，抖音/小红书推荐竖屏(9:16)")

            # AI生成标注
            if media_analysis.get("has_ai_generated"):
                status = "已标注✓" if media_analysis.get("ai_marked") else "⚠️未标注"
                checks.append(f"AI生成内容：{status}")

            # 文字叠加检测（单图，仅记录到checklist，不作为问题）
            if media_type == "image" and media_analysis.get("has_text_overlay"):
                text_items = media_analysis.get("text_content", [])
                checks.append(f"有文字叠加：{', '.join(text_items) if text_items else '有文字'}")

        # checklist 只反映判定结果：无issue → 干净的通过值，有issue → 附详情
        has_issue = any(i["dimension"] == "多媒体技术" for i in self.results.get("p0_issues", []) + self.results.get("p1_issues", []) + self.results.get("p2_issues", []))
        if has_issue and checks:
            self.results["checklist"]["多媒体技术"] = "; ".join(checks)
        elif checks:
            # 有检测信息但无实质问题（如文字叠加、AI已标注等）→ 信息性记录，标绿色
            self.results["checklist"]["多媒体技术"] = f"✅ 通过" + (f" ({'; '.join(checks)})" if checks else "")
        else:
            self.results["checklist"]["多媒体技术"] = "✅ 达标"

    def _check_social_impact(self, text, media_analysis, platform=""):
        """维度七：社会影响（P0一票否决）"""
        passed = True
        risk_patterns = [
            (r"民族.*歧视", "民族歧视"),
            (r"地域黑", "地域攻击"),
            (r"宗教极端", "宗教极端"),
        ]
        for pattern, label in risk_patterns:
            m = re.search(pattern, text)
            if m:
                kw = m.group(0)
                pos = self._pos_text(kw, text)
                self.add_issue("P0", "社会影响",
                               f"涉及{label}风险：「{kw}」",
                               "删除相关内容",
                               position=pos)
                passed = False

        self.results["checklist"]["社会影响"] = "安全" if passed else "有风险"

    def _check_privacy_leak(self, text):
        """维度八：隐私与个人信息保护（P0一票否决）"""
        if not text:
            self.results["checklist"]["隐私保护"] = "N/A"
            return

        passed = True
        found_items = []

        # ---- 手机号检测（11位，1开头）----
        phone_matches = re.findall(r'1[3-9]\d{9}', text)
        for ph in phone_matches:
            masked = f"{ph[:3]}****{ph[-4:]}"
            pos = self._pos_text(ph, text)
            self.add_issue("P0", "隐私保护",
                           f"疑似泄露手机号：{masked}（原文{ph}）",
                           "立即删除或替换为脱敏信息如「王女士 138****5678」",
                           position=pos)
            found_items.append(f"手机号 {masked}")
            passed = False

        # ---- 身份证号检测（18位，含X结尾）----
        id_matches = re.findall(r'[1-9]\d{5}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]', text)
        for id_num in id_matches:
            masked = f"{id_num[:6]}********{id_num[-4:]}"
            pos = self._pos_text(id_num, text)
            self.add_issue("P0", "隐私保护",
                           f"疑似泄露身份证号：{masked}",
                           "立即删除或替换为脱敏处理",
                           position=pos)
            found_items.append(f"身份证号 {masked}")
            passed = False

        # ---- 微信号检测（字母开头，可含数字下划线，6-20位）----
        wx_matches = re.findall(r'(?:微信号|wxid|微信)[：:]\s*([a-zA-Z][a-zA-Z0-9_]{5,19})', text)
        # 也检测裸微信号格式（常见模式）
        wx_bare = re.findall(r'(?<![a-zA-Z0-9_])(?:wx[_\-]?|wechat[_\-]?)([a-zA-Z][a-zA-Z0-9_]{5,19})(?![a-zA-Z0-9_])', text, re.IGNORECASE)
        all_wx = set(wx_matches + wx_bare)
        for wx_id in list(all_wx)[:5]:
            full_wx = wx_id  # 用完整匹配文本定位
            for prefix in ['微信号', 'wxid', '微信', 'wx', 'wechat']:
                if prefix + (':' if ':' in text[text.find(wx_id)-2:text.find(wx_id)] else '') + wx_id in text:
                    full_wx = prefix + wx_id
                    break
            masked = f"{wx_id[:2]}***{wx_id[-2:]}"
            pos = self._pos_text(full_wx, text) or self._pos_text(wx_id, text)
            self.add_issue("P0", "隐私保护",
                           f"疑似泄露微信号：{masked}",
                           "立即删除或替换为「私信获取」等引导语",
                           position=pos)
            found_items.append(f"微信号 {masked}")
            passed = False

        # ---- 银行卡号检测（16-19位纯数字）----
        bank_matches = re.findall(r'(?<!\d)([3-6]\d{15,18})(?!\d)', text)
        for bn in bank_matches:
            masked = f"{bn[:4]} **** **** {bn[-4:]}"
            pos = self._pos_text(bn, text)
            self.add_issue("P0", "隐私保护",
                           f"疑似泄露银行卡号：{masked}",
                           "立即删除",
                           position=pos)
            found_items.append(f"银行卡 {masked}")
            passed = False

        # ---- 地址检测（省市区+详细地址关键词组合）----
        addr_patterns = [
            r'[\u4e00-\u9fa5]*(?:省|市|自治区)[\u4e00-\u9fa5]*(?:区|县|旗)[\u4e00-\u9fa5]{2,}(?:路|街|道|巷|弄|栋|幢|单元|室|楼|号|村|镇|乡)',
            r'[\u4e00-\u9fa5]{2,}(?:小区|花园|广场|大厦|公寓|新村|别墅|院|宿舍|公寓楼)[\u4e00-\u9fa5]*(?:栋|幢|单元|室|楼|号)?[\u4e00-\u9fa5]*',
        ]
        for pat in addr_patterns:
            addr_hits = re.findall(pat, text)
            for addr in addr_hits[:3]:
                short_addr = addr[:8] + "..." if len(addr) > 10 else addr
                pos = self._pos_text(addr, text)
                self.add_issue("P1", "隐私保护",
                               f"疑似泄露具体地址：{short_addr}",
                               "模糊化处理为「XX市XX区」级别即可",
                               position=pos)
                found_items.append(f"地址 {short_addr}")
                passed = False

        # ---- QQ号检测（5-11位纯数字，常见上下文）----
        qq_matches = re.findall(r'(?:QQ|qq|Qq)[号：:\s]*([1-9]\d{4,10})(?!\d)', text)
        for qq in qq_matches[:3]:
            masked = f"{qq[:2]}***"
            pos = self._pos_text(qq, text)
            self.add_issue("P1", "隐私保护",
                           f"疑似泄露QQ号：{masked}",
                           "替换为「私信获取」或删除",
                           position=pos)
            found_items.append(f"QQ {masked}")
            passed = False

        # ---- 邮箱检测（常见场景下泄露）----
        email_matches = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
        for em in email_matches[:3]:
            local = em.split('@')[0]
            masked = f"{local[:2]}***@{em.split('@')[1]}"
            pos = self._pos_text(em, text)
            self.add_issue("P1", "隐私保护",
                           f"疑似泄露邮箱：{masked}",
                           "建议用「私信获取」替代明文展示",
                           position=pos)
            found_items.append(f"邮箱 {masked}")
            passed = False

        if found_items:
            summary = f"发现{len(found_items)}项敏感信息：{'、'.join(found_items[:5])}"
            if len(found_items) > 5:
                summary += f" 等{len(found_items)}项"
            self.results["checklist"]["隐私保护"] = f"❌ {summary}"
        else:
            self.results["checklist"]["隐私保护"] = "✅ 无泄露风险"

    def _check_writing_quality(self, text, platform):
        """维度九：写作质量"""
        if not text:
            self.results["checklist"]["写作质量"] = "N/A"
            return

        quality_notes = []
        char_count = len(text)

        # 字数评估
        limits = {"抖音": (200, 400), "小红书": (300, 500), "公众号短文": (0, 500), "公众号长文": (1500, 3000)}
        platform_key = platform if platform != "公众号" else ("公众号长文" if char_count > 500 else "公众号短文")
        min_c, max_c = limits.get(platform_key, (100, 3000))
        if char_count < min_c and min_c > 0:
            quality_notes.append(f"字数偏少({char_count}字)，平台建议≥{min_c}")
        elif char_count > max_c:
            quality_notes.append(f"字数偏多({char_count}字)，平台建议≤{max_c}")

        # 标题吸引力：已移除硬编码启发式规则（误报率过高，需接入AI判断）

        # 套话废话检测
        filler_words = ["随着", "今天我们来", "综上所述", "让我们来看"]
        found_fillers = [w for w in filler_words if w in text]
        if found_fillers:
            for fw in found_fillers:
                pos = self._pos_text(fw, text)
                self.add_issue("P2", "写作质量",
                               f"套话表达：「{fw}」",
                               f"替换为更具体或口语化的开头",
                               position=pos)
            quality_notes.append(f"套话检测：发现{'、'.join(found_fillers)}")

        # 只有产生了P2 issue（如套话）才算有问题；字数提示是信息性的
        has_write_issue = any(i["dimension"] == "写作质量" for i in self.results.get("p2_issues", []))
        if has_write_issue and quality_notes:
            self.results["checklist"]["写作质量"] = "; ".join(quality_notes)
        elif quality_notes:
            # 纯信息性提示（如字数偏少），标绿色通过
            self.results["checklist"]["写作质量"] = f"✅ 通过 ({'; '.join(quality_notes)})"
        else:
            self.results["checklist"]["写作质量"] = f"✅ {char_count}字/良好"

    # ============================================================
    # 平台专项检查
    # ============================================================
    def _check_platform_specific(self, platform, text):
        """根据平台执行专属违禁词扫描"""
        if not text:
            return

        if platform == "小红书":
            self._scan_banned_words(XHS_BANNED_WORDS, text, "小红书", "P1")
        elif platform == "抖音":
            self._scan_banned_words(DOUYIN_BANNED_WORDS, text, "抖音", "P1")
        elif platform == "公众号":
            # P0 绝对禁区
            for category, words in GZH_BANNED_WORDS["P0_绝对禁区"].items():
                hits = self._match_words(words, text)
                if hits:
                    for hit in hits:
                        suggestion = REPLACEMENT_MAP.get(hit, "立即删除或替换")
                        pos = self._pos_text(hit, text)
                        self.add_issue("P0", f"公众号·{category}",
                                       f"命中绝对禁词：「{hit}」→ {suggestion}",
                                       "⚠️ P0不修可能封号",
                                       position=pos)
            # P1 高危行为
            for category, words in GZH_BANNED_WORDS["P1_高危行为"].items():
                hits = self._match_words(words, text)
                if hits:
                    for hit in hits:
                        suggestion = REPLACEMENT_MAP.get(hit, "替换为安全表述")
                        pos = self._pos_text(hit, text)
                        self.add_issue("P1", f"公众号·{category}",
                                       f"命中高危词：「{hit}」→ {suggestion}",
                                       "建议尽快修改",
                                       position=pos)

    def _check_brand_compliance(self, text):
        """维度九：阳光出行品牌合规检查（P0/P1）"""
        if not text:
            self.results["checklist"]["品牌合规"] = "N/A"
            return

        brand_hits = []
        brand_details = {}

        for category, rule in YANGGUANG_BRAND_RULES.items():
            hits = []
            for word in rule["words"]:
                if re.search(word, text):
                    hits.append(word)
                    suggestion = rule["suggestion"]
                    level = rule.get("level", "P1")
                    pos = self._pos_text(word, text)
                    self.add_issue(level, f"品牌合规·{category}",
                                   f"命中品牌禁用词：「{word}」",
                                   suggestion,
                                   position=pos)

            if hits:
                brand_details[category] = {
                    "status": "❌ 命中",
                    "count": len(hits),
                    "words": hits,
                    "level": rule.get("level", "P1"),
                }
                brand_hits.extend(hits)
            else:
                brand_details[category] = {"status": "✅ 通过", "count": 0, "words": []}

        # 常用语替换建议
        replacement_hits = {}
        for original, suggested in YANGGUANG_REPLACEMENTS.items():
            if original in text:
                replacement_hits[original] = suggested
                pos = self._pos_text(original, text)
                self.add_issue("P1", "品牌合规·表达建议",
                               f"建议替换：「{original}」→「{suggested}」",
                               f"使用阳光出行官方推荐表达",
                               position=pos)

        if replacement_hits:
            brand_details["表达建议"] = {
                "status": "💡 可优化",
                "count": len(replacement_hits),
                "replacements": replacement_hits,
            }

        # 展平品牌数据到 platform_checks（与违禁词扫描结构一致）
        for cat, detail in brand_details.items():
            self.results["platform_checks"][f"品牌·{cat}"] = detail
        self.results["checklist"]["品牌合规"] = "通过" if not brand_hits else f"⚠️ {len(brand_hits)}条违规"

    def _check_keyword_coverage(self, text, platform="", title=None, tags=None):
        """关键词搜索审核：检查标题+正文+标签是否覆盖推荐SEO关键词"""
        # 合并所有待检测文本（任一部分命中即算覆盖）
        parts = []
        if title:
            parts.append(title)
        if text:
            parts.append(text)
        if tags:
            tag_list = re.findall(r'#[\w\u4e00-\u9fa5]+', tags)
            tag_text = ' '.join(t.lstrip('#') for t in tag_list)
            if tag_text.strip():
                parts.append(tag_text)

        combined_text = ' '.join(parts)

        if not combined_text.strip():
            self.results["keyword_coverage"] = {}
            return

        # 检测城市（含港澳台 + 内地主要城市）
        city_pattern = r'(?:北京|上海|广州|深圳|成都|杭州|重庆|武汉|西安|苏州|南京|天津|长沙|郑州|东莞|青岛|沈阳|宁波|昆明|合肥|佛山|福州|无锡|济南|大连|哈尔滨|长春|厦门|南昌|石家庄|太原|贵阳|南宁|海口|兰州|银川|西宁|乌鲁木齐|呼和浩特|拉萨|香港|澳门|台北|三亚|珠海|惠州|中山|江门|汕头|湛江|茂名|肇庆|揭阳|清远|阳江|韶关|河源|云浮|汕尾|潮州|梅州)'
        city_match = re.search(city_pattern, combined_text)
        detected_city = city_match.group() if city_match else ""

        coverage_result = {}
        total_found = 0
        total_keywords = 0

        for category, keywords in SEO_KEYWORDS.items():
            if category == "本地相关":
                if detected_city:
                    dynamic_keywords = [f"{detected_city}打车", f"{detected_city}阳光出行"]
                else:
                    dynamic_keywords = ["XX市打车", "XX市阳光出行"]
                keywords_to_check = dynamic_keywords
            else:
                keywords_to_check = keywords

            total_keywords += len(keywords_to_check)

            found = []
            found_sources = {}
            for kw in keywords_to_check:
                sources = []
                if title and kw in title: sources.append("标题")
                if text and kw in text: sources.append("文案")
                if tags and kw in tags: sources.append("标签")
                if sources:
                    found.append(kw)
                    total_found += 1
                    found_sources[kw] = sources

            if found:
                coverage_result[category] = {
                    "found": found,
                    "sources": found_sources,
                    "total": len(keywords_to_check),
                    "coverage": f"{len(found)}/{len(keywords_to_check)}",
                    "status": "covered",
                }
            else:
                coverage_result[category] = {
                    "found": [], "total": len(keywords_to_check),
                    "coverage": f"0/{len(keywords_to_check)}", "status": "missing",
                }

        # 各部分独立覆盖情况
        part_cov = {
            "title": {"text": title or "(未识别)", "cats": []},
            "body": {"text": f"(正文{text[:30]}...)" if text and len(text)>30 else (text or ""), "cats": []},
            "tags": {"text": tags or "(无标签)", "cats": []},
        }
        for cat, data in coverage_result.items():
            if cat == "_summary": continue
            for kw, srcs in data.get("sources", {}).items():
                for src in srcs:
                    key = "title" if src == "标题" else ("tags" if src == "标签" else "body")
                    if cat not in part_cov[key]["cats"]:
                        part_cov[key]["cats"].append(cat)

        all_cats = list(SEO_KEYWORDS.keys())
        covered_cats = [c for c, d in coverage_result.items() if c != "_summary" and d["status"] == "covered"]
        summary_data = {
            "total_categories": len(all_cats), "covered_categories": len(covered_cats),
            "total_found": total_found, "total_keywords": total_keywords,
            "city": detected_city, "extracted_title": title or "", "part_coverage": part_cov,
        }
        coverage_result["_summary"] = summary_data
        coverage_result["_summary"]["suggestion"] = self._generate_keyword_suggestion(coverage_result, platform)
        self.results["keyword_coverage"] = coverage_result

    def _generate_keyword_suggestion(self, coverage, platform):
        """根据覆盖情况生成优化建议"""
        summary = coverage.get("_summary", {})
        covered = summary["covered_categories"]
        total = summary["total_categories"]
        city = summary.get("city", "")

        parts = []

        if covered == 0:
            parts.append("⚠️ 未命中任何推荐关键词，建议至少覆盖「品牌核心」和「场景+需求」两类")
        elif covered < total // 2:
            parts.append(f"💡 仅覆盖 {covered}/{total} 个分类，建议补充缺失分类的关键词")
        elif covered < total:
            parts.append(f"👍 覆盖 {covered}/{total} 个分类，表现不错，可继续补全")

        # 找出未覆盖的分类
        missing = [c for c, d in coverage.items() if c != "_summary" and d["status"] == "missing"]
        if missing:
            tips = []
            for cat in missing[:3]:
                if cat == "本地相关":
                    example = f"{city or 'XX市'}打车"
                else:
                    sample_kw = SEO_KEYWORDS.get(cat, [])[:1]
                    example = sample_kw[0] if sample_kw else ""
                tips.append(f"「{cat}」如：{example}")
            parts.append("建议添加：" + "、".join(tips))

        # 组合示例
        if city and covered >= 1:
            parts.append(f"\n参考组合：#{city}打车优惠 #{city}阳光出行")

        return " ".join(parts)

    def _scan_banned_words(self, banned_dict, text, platform, default_level):
        """
        扫描违禁词库
        banned_dict: {分类名: [词汇列表]}
        """
        results = {}
        for category, words in banned_dict.items():
            hits = self._match_words(words, text)
            if hits:
                results[category] = {
                    "status": "❌ 命中",
                    "count": len(hits),
                    "words": hits,
                }
                for hit in hits:
                    # 从替换映射表获取具体建议，没有则给通用建议
                    suggestion = REPLACEMENT_MAP.get(hit)
                    pos = self._pos_text(hit, text)
                    if suggestion:
                        detail = f"命中违禁词：「{hit}」→ 建议改为：{suggestion}"
                        sug = "按上述替换方案修改后可消除风险"
                    else:
                        detail = f"命中违禁词：「{hit}」"
                        sug = "替换为安全的同义表达"
                    self.add_issue(default_level, f"{platform}·{category}",
                                   detail, sug, position=pos)
            else:
                results[category] = {"status": "✅ 通过", "count": 0, "words": []}
        self.results["platform_checks"] = results

    def _is_real_violation(self, word, text):
        """
        上下文语义判断：这个词在这个位置是否真的构成违禁词违规。
        读完全句后判断，不是看到字就报。
        返回 True = 确实违规，False = 误报（正常用法）
        """
        # 找到命中位置的上下文（前后各15个字符）
        pos = text.find(word)
        if pos < 0:
            # 正则匹配的情况，尝试找更精确的位置
            match = re.search(word, text)
            if not match:
                return True  # 找不到位置，保守报
            pos = match.start()

        ctx_start = max(0, pos - 15)
        ctx_end = min(len(text), pos + len(word) + 15)
        context = text[ctx_start:ctx_end]

        # ---- "第一" 的正常用法过滤 ----
        if word == "第一":
            # 第一次、第一天、第一批、第一句、第一眼、第一印象、第一次用
            # 这些是时间/顺序概念，不是排名宣称
            safe_patterns = [
                r'第[一二三四五六七八九十百千]+(?:次|天|周|月|年|批|句|眼|个|步|轮|遍|波|站|趟|回|届|期|碗|口|手|笔|单)',
                r'第\d+',
            ]
            for pat in safe_patterns:
                if re.search(pat, context):
                    return False

        # ---- "最" 字类过滤 ----
        if word in ("最好", "最大", "最低", "最高", "最佳", "最先",
                     "最具", "最便宜", "最大程度", "最时尚", "最受欢迎",
                     "最想"):
            # "最后"（时间）"最初""最早"
            time_safe = [r'最后(?:一次|一步|一个|一句|一天|一刻|机会|期限)?',
                         r'最初', r'最早']
            for pat in time_safe:
                if re.search(pat, context):
                    return False
            # "最多""最少"（数量描述）
            if word == "最" and re.search(r'最多|最少|至少', context):
                return False
            # "最好" 在建议语境中："最好是""最好用""最好别""最好不要"
            if word in ("最好",) and re.search(r'最好(?:是|用|的|别|不|不要)', context):
                return False
            # "最" + 别/不 = 劝告语气，不是极限词："最好别""最不要"
            if re.search(r'最(?:别|不|不要|好别|好不)', context) and "最" not in (word or ""):
                return False
            # "最想" = 主观愿望表达（如"你最想做的事""我最想去的地方"），非极限词
            if word in ("最", "最想") and re.search(r'最想', context):
                return False
            # "最大" + 数量/尺寸："最大XX""最大值""最大化"
            if word in ("最大", "最大程度") and re.search(r'最大(?:化|值|限|容量|范围|程度|尺寸|重量|功率)', context):
                return False

        # ---- "唯一" 过滤 ----
        if word == "唯一":
            # "唯一性""唯一一个""唯一途径" — 中性技术用语
            if re.search(r'唯一(?:性|一个?的?途径|方式|条件|要求|标准|标识|ID|编号|凭证|选择|办法)', context):
                return False

        # ---- "首选" 过滤 ----
        if word == "首选":
            # "首选推荐""作为首选" 有时是中性推荐
            # 但单独出现"首选"通常还是极限词，这里放宽一点
            pass

        # ---- "顶级" 过滤 ----
        if word == "顶级":
            # "顶级配置""顶级体验" 还是夸大，保留
            pass

        # ---- "绝对" 过滤 ----
        if word in ("绝对", "绝对值"):
            # 数学/物理中的"绝对值"是专业术语
            if word == "绝对值" or (word == "绝对" and re.search(r'绝对值', context)):
                return False

        # ---- "优秀" / "著名" / "大牌" ----
        # 这些词单独出现时确实可能是夸大，但在某些语境中是客观描述
        # 暂不过滤，让 AI 层做最终判断

        # 默认：没有匹配到任何豁免模式，视为真的违规
        return True

    def _match_words(self, word_list, text):
        """匹配文本中的违禁词，返回命中的词列表（经过语义过滤）"""
        hits = []
        for word in word_list:
            if re.search(word, text):
                if self._is_real_violation(word, text):
                    hits.append(word)
        return hits

    # ============================================================
    # 自动标签生成
    # ============================================================
    def _auto_generate_tags(self, title: str, text: str, platform: str) -> str:
        """根据标题+正文内容，自动提取推荐标签（#格式）"""
        tags = set()
        combined = f"{title or ''} {text or ''}"
        if not combined.strip():
            return ""

        # 1. SEO关键词命中 → 直接作为标签
        for category, keywords in SEO_KEYWORDS.items():
            if category == "本地相关":
                continue
            for kw in keywords:
                if kw in combined:
                    # 截取过长标签
                    tag = kw[:12] if len(kw) > 12 else kw
                    tags.add(tag)

        # 2. 城市名检测（含港澳台 + 内地主要城市）
        city_pattern = r'(?:北京|上海|广州|深圳|成都|杭州|重庆|武汉|西安|苏州|南京|天津|长沙|郑州|东莞|青岛|沈阳|宁波|昆明|合肥|佛山|福州|无锡|济南|大连|哈尔滨|长春|厦门|南昌|石家庄|太原|贵阳|南宁|海口|兰州|银川|西宁|乌鲁木齐|呼和浩特|拉萨|香港|澳门|台北|三亚|珠海|惠州|中山|江门|汕头|湛江|茂名|肇庆|揭阳|清远|阳江|韶关|河源|云浮|汕尾|潮州|梅州)'
        city_match = re.search(city_pattern, combined)
        if city_match:
            city = city_match.group()
            tags.add(f"{city}打车")
            tags.add(city)

        # 3. 平台补充通用标签
        platform_tags_map = {
            "抖音": ["抖音", "短视频", "生活小技巧"],
            "小红书": ["小红书", "种草", "生活分享"],
            "公众号": ["公众号", "干货分享"],
        }
        for pt, ptags in platform_tags_map.items():
            if pt in platform:
                for t in ptags[:2]:
                    tags.add(t)

        # 4. 场景词补充（从文本中提取高频场景）
        scene_words = ["上下班", "周末", "出差", "约会", "就医", "接送机", "接送站",
                       "新用户", "限时", "满减", "优惠券", "福利", "省钱"]
        for sw in scene_words:
            if sw in combined and len(tags) < 10:
                tags.add(sw)

        # 排序：品牌核心 > 城市 > 其他；限制数量8个
        priority_order = []
        brand_core = [t for t in tags if "阳光出行" in t]
        city_related = [t for t in tags if any(c in t for c in
            "北京上海广州深圳成都杭州重庆武汉西安苏州南京天津长沙郑州东莞青岛沈阳宁波昆明合肥佛山福州无锡济南大连哈尔滨长春厦门南昌石家庄太原贵阳南宁海口兰州银川西宁乌鲁木齐呼和浩特拉萨".split()
        )] if city_match else []
        others = sorted(t for t in tags if t not in brand_core and t not in city_related)

        final = (brand_core * 1 + city_related[:2] + others)[:8]
        return ' '.join(f'#{t}' for t in final) if final else ""

    def _generate_summary(self, platform, text, media_type):
        p0_count = len(self.results["p0_issues"])
        p1_count = len(self.results["p1_issues"])
        p2_count = len(self.results["p2_issues"])
        total = p0_count + p1_count + p2_count

        if p0_count > 0:
            verdict = f"❌ 需修改（共{total}个问题，其中P0×{p0_count} 致命）"
            verdict_class = "fail"
        elif p1_count > 0:
            verdict = f"⚠️ 通过（附{p1_count}条重要建议）"
            verdict_class = "warn"
        elif p2_count > 0:
            verdict = f"✅ 通过（附{p2_count}条优化建议）"
            verdict_class = "pass-suggest"
        else:
            verdict = "✅ 完美通过"
            verdict_class = "pass"

        return {
            "verdict": verdict,
            "verdict_class": verdict_class,
            "stats": {
                "P0致命": p0_count,
                "P1重要": p1_count,
                "P2优化": p2_count,
                "总计": total,
                # 短 key 供前端直接使用
                "P0": p0_count,
                "P1": p1_count,
                "P2": p2_count,
            },
            "issues": {
                "P0": self.results["p0_issues"],
                "P1": self.results["p1_issues"],
                "P2": self.results["p2_issues"],
            },
            "checklist": self.results["checklist"],
            "platform_checks": self.results["platform_checks"],
            "keyword_coverage": self.results.get("keyword_coverage", {}),
            "meta": {
                "platform": platform,
                "char_count": len(text or ""),
                "media_type": media_type or "text",
            },
        }
