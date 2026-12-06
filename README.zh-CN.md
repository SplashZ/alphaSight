<div align="center">

# AlphaSight

**A 股多维度智能投研终端**

[![License: MIT](https://img.shields.io/badge/License-MIT-cyan.svg)](./LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![ECharts](https://img.shields.io/badge/ECharts-5.6-AA344D.svg)](https://echarts.apache.org/)

[English](./README.md) | **简体中文**

</div>

输入任意 A 股代码（如 `600519`）、股票名称（如 `贵州茅台`）或拼音首字母（如 `gzmt`），自动完成多源数据采集、纯 Python 量化硬计算、五维 AI 并行解读（**王牌产品与关键事件 / 基本面 / 技术面 / 资金面 / 消息面**）与首席策略师交叉验证，输出结构化全景投研报告、交互式 ECharts 金融图表与分周期策略建议。

## 界面预览

<p align="center">
  <img src="./docs/screenshots/01-decision-cockpit.png" alt="AlphaSight 综合决策驾驶舱" width="96%" />
  <br />
  <sub><b>综合决策驾驶舱</b> — 实时行情估值、综合评分评级、ATR 锚定支撑/压力/止损标尺与四维度能力雷达</sub>
</p>

| 前复权日 K 线 · 成交量 · MACD 联动 | 营收净利趋势 · 近 20 日主力资金 · 核心量化维度 |
| :---: | :---: |
| ![日K线与技术指标](./docs/screenshots/02-kline-chart.png) | ![财务与主力资金图表](./docs/screenshots/03-finance-capital.png) |

---

## 核心特性

### 1. 多源容错 A 股数据层
- 基于 `BaseMarketProvider` 抽象（预留扩展港股 / 美股接口），内置 **5,900+ 沪深京全量 A 股词典**，支持代码、名称、拼音首字母毫秒级模糊联想与复合输入解析。
- **行情与估值**：东方财富 / 腾讯行情双源互补；前复权日 K 线支持 AKShare / 东方财富直连 / 新浪财经 / `Baostock` 四级自动容错降级。
- **深度业务与同业数据**：接入东方财富 F10 公司概况、多产品细拆主营构成（自动回溯多产品口径并计算分业务同比增速）、国内/海外地区营收敞口、核心竞争力原文披露、最新财报「董事会经营评述」、所属大类行业市值头部对标（ROE / 净利率 / PE 行业均值）以及近期机构研报跟踪。
- **资金筹码与舆情**：近 20 日主力资金净流入（超大单/大单/中单/小单）、换手率与量比、融资融券余额变动、近 30 日龙虎榜记录、个股新闻与上市公司公告；支持可选配置 **Tavily / 博查 Bocha** 联网搜索增强消息面。
- **局部缺失降级**：单模块接口限流或次新股缺财报时自动标注「数据完整度」并继续生成完整报告，不中断体验。

### 2. 量化硬计算 + 五维并行 AI 分析引擎
- **纯 Python 量化硬计算层**：精确计算 MA5/10/20/60/120、MACD、RSI(6/12/24)、KDJ、布林带、ATR(14)、近期枢轴支撑/压力位与风控止损参考位、近 3 年 PE/PB 历史分位、现金流质量及主力 5/10/20 日累计净流入，彻底杜绝大模型算术幻觉。
- **五位专业 AI 分析师并行运行 + 首席策略师综合决策**：
  - **王牌产品与关键事件分析师**：深挖公司**技术含量最高 / 利润率最高**的核心产品（技术代际与壁垒、高毛利来源、国内竞争地位与市占率、全球梯队与国际龙头对标），拆解主营压舱石与高增长第二曲线业务现状，并输出**未来关键事件与节点提醒**（地缘进出口禁令与国产替代审查窗口、国内外大厂资本开支周期、国内政策监管、公司财报与产能爬坡节点，附传导机制与盯盘信号）。
  - **基本面 / 技术面 / 资金面 / 消息面分析师**：分别输出 0~100 维度评分、多空立场、积极信号、关注风险与结构化研报正文，并自动标注每条新闻/公告的利好/利空情绪。
  - **首席策略师**：综合全部维度执行共振/背离交叉验证，给出 0~100 综合评分与评级、短/中/长线分周期策略以及基于技术面与 ATR 锚定的参考支撑/压力/风控止损价位标尺。
- **统一兼容 OpenAI 协议 & 零配置开箱体验**：内置 DeepSeek、通义千问、OpenAI、Google Gemini、本地 Ollama 一键预设与常用模型点选；暂未配置 API Key 或勾选「纯量化」时，自动以本地量化基准引擎完整呈现图表与指标评估。

### 3. 深色金融终端交互体验
- **SSE 实时流式推送**：边采边算边渲染，支持随时点击「取消」中断分析；决策驾驶舱加载阶段带骨架屏消除页面跳动。
- **交互式 ECharts 图表**：红涨绿跌前复权日 K 线（支持 MA / BOLL 切换、`30日 / 60日 / 90日 / 全部` 快捷缩放、成交量与 MACD 副图联动、自定义金融终端 Tooltip）、营收净利柱折趋势图、近 20 日主力资金流向图、主营结构占比图与四维能力雷达图。
- **高频投研提效**：吸顶页内锚点导航栏、大类同业对标表点击直达同行分析、一键「刷新重算」与「导出 MD（完整 Markdown 报告）」、SQLite 本地存档（同只股票自动覆盖去重并置顶，支持代码/名称筛选与 `AI` / `量化` 来源标识）。

---

## 安全与隐私机制

- **API Key 加密落库**：在 Windows 环境下通过原生 **DPAPI（`CryptProtectData`）** 绑定当前系统用户加密后写入本地 SQLite（`dpapi:v1:`），不以明文落盘，且前端不向 `localStorage` / `sessionStorage` 存储密钥，表单开启 `autoComplete="new-password"`。
- **防跨域名窃取与 SSRF 校验**：修改 `Base URL` 或切换搜索服务商时**严禁复用已保存的旧 API Key**；强制远程网关使用 `https://`（仅 `localhost` / `127.0.0.1` / `::1` 允许 `http://` 供本地 Ollama 使用），拦截非 HTTP(S) 协议与云元数据 IP（如 `169.254.169.254`）。
- **全链路密钥脱敏与防注入**：所有日志、连通性测试报错与降级提示均自动擦除 `sk-...`、`Bearer ...`、`tvly-...`、`AIza...` 及已配置密钥原文；提示词显式隔离外部新闻与 F10 不可信文本，且 AI 角色无任何本地命令或工具调用权限。
- **自托管建议**：默认仅监听本机 `127.0.0.1:8000`；如需部署至局域网或公网，务必在反向代理层配置 HTTPS + 访问鉴权，并在大模型厂商后台为本工具分配带月度消费上限的独立子 Key。

---

## 快速启动

### 环境要求
- Python 3.11+（已安装 [`uv`](https://docs.astral.sh/uv/)）
- Node.js 20+（已安装 `npm`）

### 方式一：一键脚本启动（Windows PowerShell）
```powershell
.\start.ps1
```
若尚未构建前端，脚本会自动执行 `npm run build` 并启动 FastAPI 单进程自托管服务，浏览器访问 **http://127.0.0.1:8000** 即可使用。

### 方式二：前后端分离开发模式

1. **启动后端（端口 `8000`）**：
   ```powershell
   cd backend
   copy .env.example .env   # 可选：填写默认 LLM 配置，也可启动后在网页设置弹窗中配置
   uv sync
   uv run uvicorn app.main:app --reload --port 8000
   ```

2. **启动前端（端口 `5173`，自动代理 `/api` 到 `8000`）**：
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

3. 浏览器打开 **http://localhost:5173**（或单进程模式的 **http://127.0.0.1:8000**），点击右上角 **「配置模型」** 选择厂商预设并填入 API Key，测试连通性通过保存后即可开始五维 AI 深度分析。

---

## 测试与构建

```powershell
# 运行后端单元测试（量化计算 / SQLite 去重 / API / DPAPI 与防 SSRF 安全测试）
cd backend
uv run pytest -v

# 前端 TypeScript 类型检查与生产打包
cd frontend
npm run build
```

---

## 目录结构

```text
alphaSight/
├── LICENSE                       # MIT 开源协议
├── README.md                     # 英文说明文档（默认）
├── README.zh-CN.md               # 中文说明文档
├── docs/screenshots/             # 文档展示截图
├── start.ps1                     # Windows 一键构建与启动脚本
├── backend/
│   ├── pyproject.toml            # uv 依赖配置
│   ├── .env.example              # 环境变量配置示例
│   ├── app/
│   │   ├── main.py               # FastAPI 入口与静态资源托管
│   │   ├── config.py             # 环境配置与主流大模型预设
│   │   ├── security.py           # Windows DPAPI 加密、URL/SSRF 校验与密钥脱敏
│   │   ├── db/                   # SQLite 建表、词典/TTL 缓存/同股去重报告 CRUD
│   │   ├── providers/            # BaseMarketProvider / AShareProvider / 联网搜索
│   │   ├── quant/                # 技术面 / 基本面 / 资金面纯 Python 硬计算
│   │   ├── agents/               # OpenAI 兼容客户端 / 五维提示词 / 并行编排 / 量化兜底
│   │   ├── schemas/              # Pydantic 全量数据结构
│   │   └── api/                  # REST + SSE 流式接口
│   └── tests/                    # 量化、存储、API 与安全专项测试
└── frontend/
    └── src/
        ├── api/                  # REST 与 SSE 流式客户端
        ├── utils/                # A 股红涨绿跌格式化与 Markdown 报告导出
        └── components/           # 搜索框、历史边栏、决策驾驶舱、王牌产品与事件看板、ECharts 图表、设置弹窗
```

---

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源，欢迎自由使用、修改与二次开发。

## 免责声明

本工具输出的所有数据、量化指标与 AI 投资分析均基于公开市场信息自动生成，仅供投资研究与信息参考，不构成任何具体的证券买卖建议或收益承诺。股市有风险，投资需结合自身风险承受能力独立决策。
