# -*- coding: utf-8 -*-
from fpdf import FPDF
from fpdf.enums import XPos, YPos

# --- Design constants ---
PRIMARY   = (30, 33, 36)
SECONDARY = (65, 70, 78)
ACCENT    = (41, 98, 255)
SIDEBAR_BG   = (30, 33, 36)
SIDEBAR_TEXT = (180, 186, 193)
SIDEBAR_HEAD = (255, 255, 255)
TECH_GRAY = (125, 130, 138)
LIGHT_LINE = (222, 226, 232)

LEFT_W  = 58
RIGHT_X = 68
RIGHT_W = 135
PAGE_H  = 297


class ResumePDF(FPDF):
    def __init__(self):
        super().__init__("P", "mm", "A4")
        self.set_auto_page_break(True, 12)
        fd = "C:/Windows/Fonts"
        self.add_font("Hei", "", f"{fd}/simhei.ttf")
        self.add_font("YaHei", "", f"{fd}/msyh.ttc")
        self.add_font("YaHei", "B", f"{fd}/msyhbd.ttc")

    def header(self):
        self.set_fill_color(*SIDEBAR_BG)
        self.rect(0, 0, LEFT_W, PAGE_H, "F")

    def footer(self):
        self.set_y(-10)
        self.set_font("YaHei", "", 7)
        self.set_text_color(180, 180, 180)
        self.cell(0, 5, str(self.page_no()), align="C")

    # ---- Sidebar helpers ----
    def _sb_sec(self, title):
        self.set_font("Hei", "", 11)
        self.set_text_color(*SIDEBAR_HEAD)
        self.set_x(8)
        self.set_draw_color(*ACCENT)
        self.set_line_width(0.8)
        y = self.get_y()
        self.line(8, y + 4, 22, y + 4)
        self.set_xy(8, y + 5.5)
        self.cell(LEFT_W - 14, 6, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)

    def _sb_group(self, cat, items):
        self.set_x(10)
        self.set_font("YaHei", "B", 8.5)
        self.set_text_color(*SIDEBAR_HEAD)
        self.cell(LEFT_W - 18, 5, cat)
        self.ln(5)
        self.set_x(10)
        self.set_font("YaHei", "", 7.8)
        self.set_text_color(*SIDEBAR_TEXT)
        self.multi_cell(LEFT_W - 18, 4.5, items, align="L")
        self.ln(3)

    def _sb_txt(self, text):
        self.set_x(10)
        self.set_font("YaHei", "", 7.8)
        self.set_text_color(*SIDEBAR_TEXT)
        self.multi_cell(LEFT_W - 18, 4.5, text, align="L")
        self.ln(1)

    # ---- Main content helpers ----
    def _exp_hdr(self, company, role, period):
        self.ln(1)
        self.set_font("YaHei", "B", 10.5)
        self.set_text_color(*PRIMARY)
        self.set_x(RIGHT_X)
        self.cell(RIGHT_W - 35, 5.5, company)
        self.set_font("YaHei", "", 8.5)
        self.set_text_color(*SECONDARY)
        self.cell(35, 5.5, period, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("YaHei", "", 9)
        self.set_text_color(*ACCENT)
        self.set_x(RIGHT_X)
        self.cell(0, 5, role, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)

    def _proj(self, title):
        self.set_font("YaHei", "B", 9.5)
        self.set_text_color(*PRIMARY)
        self.set_x(RIGHT_X + 4)
        self.cell(0, 5.5, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(0.5)

    def _desc(self, text):
        self.set_font("YaHei", "", 8.8)
        self.set_text_color(*SECONDARY)
        self.set_x(RIGHT_X + 8)
        self.multi_cell(RIGHT_W - 8, 4.8, text, align="L")
        self.ln(0.3)

    def _b(self, text, indent=4):
        self.set_font("YaHei", "", 8.8)
        self.set_text_color(*SECONDARY)
        x = RIGHT_X + 4 + indent
        self.set_x(x)
        self.cell(3.5, 4.8, "-")
        w = RIGHT_W - 4 - indent - 3.5
        self.multi_cell(w, 4.8, text, align="L")
        self.ln(0.1)

    def _tech(self, text):
        self.set_font("YaHei", "", 8)
        self.set_text_color(*TECH_GRAY)
        self.set_x(RIGHT_X + 8)
        self.cell(0, 4.5, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1.5)

    def _sep(self):
        self.set_draw_color(*LIGHT_LINE)
        self.set_line_width(0.3)
        y = self.get_y()
        self.line(RIGHT_X, y + 1, RIGHT_X + RIGHT_W, y + 1)
        self.ln(3)


# ===== BUILD PDF =====
pdf = ResumePDF()
pdf.add_page()

# ---------- SIDEBAR ----------
pdf.set_y(12)
pdf.set_x(8)
pdf.set_font("Hei", "", 18)
pdf.set_text_color(*SIDEBAR_HEAD)
pdf.cell(LEFT_W - 14, 8, "任运辉", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_x(8)
pdf.set_font("YaHei", "", 9)
pdf.set_text_color(*ACCENT)
pdf.cell(LEFT_W - 14, 5, "Java / AI 开发工程师", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

pdf._sb_sec("联系方式")
for line in ["18281511768", "1365305148@qq.com", "成都", "juejin.cn/user/2995094..."]:
    pdf.set_x(10)
    pdf.set_font("YaHei", "", 8)
    pdf.set_text_color(*SIDEBAR_TEXT)
    pdf.cell(LEFT_W - 18, 4.5, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

pdf._sb_sec("专业技能")
pdf._sb_group("语言", "Java (主力, 虚拟线程)\nPython")
pdf._sb_group("Java 生态", "Spring Boot / Spring AI\nMyBatis / Netty\nJVM 调优 / 并发编程\n设计模式")
pdf._sb_group("AI 框架", "LangChain / LangGraph\nSpring AI")
pdf._sb_group("AI 范式", "ReAct Agent / RAG\nTool Calling / VLM\nPrompt Engineering")
pdf._sb_group("Agent 协议", "MCP (Model Context Protocol)\nSkills / A2A")
pdf._sb_group("消息与缓存", "Kafka / Redis")
pdf._sb_group("实时通信", "WebRTC / WebSocket / SSE")
pdf._sb_group("服务治理", "Nacos / Sentinel / Zookeeper")
pdf._sb_group("数据库与搜索", "MySQL / ElasticSearch\nMilvus 向量数据库")
pdf._sb_group("视觉与语音", "讯飞 ASR/TTS / VAD\nCV 算法集成")
pdf._sb_group("DevOps", "Docker / Kubernetes\nSkyWalking")

pdf._sb_sec("教育背景")
pdf.set_x(10)
pdf.set_font("YaHei", "B", 8)
pdf.set_text_color(*SIDEBAR_HEAD)
pdf.cell(LEFT_W - 18, 4.5, "西南科技大学", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf._sb_txt("信息与计算科学 本科\n2015.08 - 2019.05\nGPA 专业前 10%\n数学建模小美赛三等奖")

pdf._sb_sec("工作经验")
pdf._sb_txt("7 年 (2019 年毕业)")

# ---------- MAIN CONTENT ----------
pdf.set_y(12)

# --- 考拉悠然 ---
pdf._exp_hdr("成都考拉悠然科技有限公司", "AI 应用开发工程师", "2024.08 - 至今")

pdf._proj("深汕智能体平台 - 政务 AI 综合平台")
pdf._desc("面向深汕政府的完整智能体平台，含用户权限、后台管理、技能与工具市场 (MCP/Skills)、大模型网关、审计系统等。")
pdf._b("设计两种数字员工：专精型基于毕升工作流编排执行确定性业务；多精型基于 hermes-agent 深度改造，具备自主推理与持续学习能力")
pdf._b("从 0 到 1 交付 AgentFactory，自然语言即可创建毕升复杂工作流，替代拖拽节点编排")
pdf._b("AgentFactory 基于 LangGraph 构建 6 Agent 架构 + 6 节点管线，支持平台全节点类型 (20+ 种)，准确率约 85%")
pdf._b("改造 hermes-agent：新增 API Server 推理接口与 HITL 审批、对接定时任务调度中心、浏览器持久化双镜像构建")
pdf._b("自研 Langfuse LLM 可观测性插件 (tracing/generation/span 三级追踪)，将毕升、AgentFactory、hermes-agent 三系统统一接入，支持 x-user JWT 按用户/租户维度追溯")
pdf._tech("Python | LangGraph | LangChain | FastAPI | SQLAlchemy | Redis | Docker")
pdf._sep()

pdf._proj("Video-Agent - 智能视频分析代理系统")
pdf._desc("基于 ReAct 范式的智能视频分析系统，LLM 与 CV 算法结合，用户自然语言驱动视频检索、分析、布控等任务。")
pdf._b("设计并实现 UranToolCallingManager 核心调度器，将 ReAct 思考-行动-观察-循环流程工程化，统一管理 7 大工具的定义解析、执行协调和上下文传递")
pdf._b("实现 7 大工具多轮编排串联 (检索->算法匹配->分析->布控->报告)，resultId/taskIdList 上下文传递机制支撑 ReAct 循环间数据衔接")
pdf._b("主导 bind_ability 算法匹配工具：自动匹配或动态生成 CV 算法能力，覆盖匹配/部分匹配/无匹配三分支，无匹配时触发自动能力生成")
pdf._b("Spring Event + Kafka 解耦工具层与 SSE 推送层 (5 种事件类型)，Redis 状态轮询实现人机协同确认")
pdf._tech("Java 21 | Spring Boot 3.x | Spring AI | MySQL | Redis | Kafka | ElasticSearch")
pdf._sep()

pdf._proj("UU Holo - AR 智能助手系统")
pdf._desc("融合 WebRTC、ASR、VLM、RAG 的 AR 智能助手，所见即所问的语音交互，支持 AR 眼镜、手机 APP、H5、小程序多端接入。")
pdf._b("设计 4 层微服务架构 (接入/应用/能力/智能层)，主导核心链路方案设计与后端实现")
pdf._b("全链路流式处理：VAD -> 讯飞 ASR -> WarmupChain 垫片 -> VisionChain 分析 -> RAG 检索 -> 回答生成，端到端 < 2s")
pdf._b("WarmupChain 与 VisionChain 并行执行，先出即时反馈再出结果；多路 RAG 检索 (稀疏+稠密+图片向量三路召回 + 加权融合 + Rerank)")
pdf._b("单节点支撑 100+ WebRTC 并发连接，30fps 实时视频流")
pdf._tech("Python | Java | WebRTC (FastRTC) | 讯飞 ASR/TTS | VLM | Milvus | Redis | MySQL")
pdf._sep()

pdf._proj("OSMAGIC 智慧城市 AI 算法平台 - 城市治理事件管理")
pdf._desc("公司旗舰产品，面向园区安防、明厨亮灶、工地安全等场景，对接海康/大华摄像头，小模型实时视频分析 + 告警全流程闭环。")
pdf._b("[学习中心 - 独立负责] 构建用户自助训练小模型的完整平台，算法上线周期从数周缩短至天级，涵盖数据集管理、标注分配、训练调度、模型评估、镜像打包发布全流程 (6 模块)")
pdf._b("训练完成后一键发布为算法能力直接绑定摄像头；管理 GPU 训练任务调度、多人标注协作与审计追溯")
pdf._b("[事件中心 & 大模型智能研判] 引入 VLM 替代纯规则研判：告警图片 + CV 检测框 + 用户预设框输入大模型判定真实告警，误报率显著下降")
pdf._b("通过 Prompt 工程为 6 种告警类型定制研判规则，结构化 JSON 输出；与规则引擎并行运行")
pdf._tech("Spring Boot | MyBatis Plus | MySQL | MinIO | K8s | Docker | Kafka | Redis | WebSocket")

# --- 致远 ---
pdf._exp_hdr("北京致远互联软件股份有限公司", "Java 开发工程师 / 小组长", "2021.05 - 2024.08")

pdf._proj("协同云-云设计平台 - 开发小组长")
pdf._desc("面向企业用户的 SaaS 云平台，提供应用包在线定制、设计、试用、售卖等一站式服务。")
pdf._b("参与技术选型，主导分布式服务架构设计 (Spring Boot + Nacos + Kafka)；带领 3-4 人小组管控开发进度，定期组织 Code Review")
pdf._b("主导多轮性能优化：热点预热 + Caffeine/Redis 多级缓存 + 异步编排，整体性能提升 20%+")
pdf._b("慢 SQL 治理：Explain + 索引重建 + 批量执行，核心接口耗时从 1500ms 降至 80ms")
pdf._b("多次线上应急：定位 OOM、频繁 Full GC、死锁等 JVM 及基础设施级问题；基于 Kafka + 本地消息表实现分布式事务最终一致性")

pdf._proj("CAP 设计器多版本兼容 & 云端融合")
pdf._b("主导 v8.1~v8.2 三版本基座升级，模板方法模式抽象公共流程；解决跨数据库应用包导入超 65535 字节兼容问题，交付效率提升 30%+")

# --- 华宇 ---
pdf._exp_hdr("北京华宇信息科技有限公司", "Java 开发工程师", "2020.07 - 2021.04")
pdf._proj("政法委协同平台")
pdf._b("主导平台核心模块需求分析、设计文档编写及后端开发")
pdf._b("主导国产化数据库适配：Oracle -> 达梦 DM8 / 神通 ShenTong，处理 SQL 方言差异，保障迁移后功能等价且性能不退化")

# --- 海康 ---
pdf._exp_hdr("杭州海康威视数字技术股份有限公司", "Java 开发工程师", "2019.05 - 2020.07")
pdf._proj("智慧内保组件 & 静态人像比对看板")
pdf._b("主导数据接入模块全流程开发，适配多源异构数据协议 (REST API / FTP / 数据库同步)，日均处理近千万条数据")
pdf._b("Kafka 削峰解耦 + 线程池并发 + HTTP/FTP 连接池；入职首季度绩效优秀并提前转正")

# ===== SAVE =====
out = r"D:\ryh\personal\interview\任运辉_简历.pdf"
pdf.output(out)
print(f"OK  pages={pdf.pages_count}  {out}")
