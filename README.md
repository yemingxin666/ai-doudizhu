# AI Dou Di Zhu (AI 斗地主)

> 让 AI 模型坐上牌桌，来一局斗地主。

一个让多个大语言模型（Claude、GPT、Gemini、智谱 GLM）自动对战斗地主的 Web 应用。三个 AI 玩家各自独立思考、叫分、出牌，全程实时可视化，支持观看 AI 的思考过程。

![AI 斗地主直播对决](ai.png)

## 特性

- **多模型对战** — 支持 Claude、GPT-4o、Gemini 2.5 Flash、智谱 GLM-4，自由组合三人牌局
- **完整规则引擎** — 实现了斗地主全部牌型（单张、对子、顺子、连对、飞机、炸弹、火箭等）的识别与比较
- **AI 思考可视化** — 实时流式展示每个 AI 的策略分析过程
- **记牌器 & 局势分析** — 自动为 AI 提供已出牌统计、对手手牌数量、手牌结构分析
- **策略记忆** — AI 能回顾自己上一手的策略思路，保持出牌连贯性
- **自动纠错** — AI 出牌不合法时自动重试，最终 fallback 保证游戏不卡死
- **多局积分赛** — 默认 5 局，含叫分倍数、炸弹加倍、春天判定
- **音效 & 动画** — 发牌、出牌、炸弹、胜利等音效，牌桌动画
- **模型连通性测试** — 开局前一键测试各模型 API 是否可用

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12+, FastAPI, WebSocket, uvicorn |
| 前端 | 原生 HTML/CSS/JS（无框架） |
| AI 接入 | Anthropic SDK (Claude), OpenAI SDK (GPT/Gemini/兼容接口), 智谱 SDK |
| 通信 | WebSocket 实时双向推送 |

## 项目结构

```
.
├── backend/
│   ├── main.py              # FastAPI 入口，WebSocket 路由
│   ├── config.py            # 模型注册表 & 环境变量配置
│   ├── ai/
│   │   ├── base.py          # AI 玩家抽象基类（流式调用、决策解析、重试）
│   │   ├── claude_player.py # Anthropic Claude 接入
│   │   ├── gpt_player.py    # OpenAI GPT 接入
│   │   ├── gemini_player.py # Google Gemini 接入
│   │   ├── zhipu_player.py  # 智谱 GLM 接入
│   │   └── prompt.py        # 系统提示词 & 出牌/叫分模板
│   ├── game/
│   │   ├── engine.py        # 游戏主引擎（发牌、叫分、出牌循环、计分）
│   │   ├── cards.py         # 扑克牌数据结构
│   │   ├── constants.py     # 牌型枚举、大小映射
│   │   ├── hand.py          # 牌型识别
│   │   ├── comparator.py    # 牌型比较
│   │   └── rules.py         # 出牌合法性校验 & 可出牌搜索
│   └── ws/
│       └── manager.py       # WebSocket 连接管理
├── frontend/
│   ├── index.html           # 主页面
│   ├── css/                 # 样式（牌桌、扑克牌、玩家、动画）
│   ├── js/                  # 前端逻辑（游戏状态、渲染、音效、动画）
│   └── audio/               # 音效资源
├── .env.example             # 环境变量模板
├── requirements.txt         # Python 依赖
└── start.bat                # Windows 一键启动脚本
```

## 快速开始

### 1. 环境要求

- Python 3.12+
- 至少一个 AI 模型的 API Key

### 2. 安装

```bash
git clone https://github.com/yemingxin666/ai-doudizhu.git
cd ai-doudizhu
pip install -r requirements.txt
```

### 3. 配置 API Key

复制 `.env.example` 为 `.env`，填入你的 API Key：

```bash
cp .env.example .env
```

```env
# 至少配置一个模型（可以三个席位都用同一个模型）
CLAUDE_API_KEY=sk-ant-xxx
GPT_API_KEY=sk-xxx
GEMINI_API_KEY=xxx
ZHIPU_API_KEY=xxx.xxx
```

支持自定义 Base URL，方便使用代理或兼容接口：

```env
GPT_BASE_URL=https://your-proxy.com/v1
GPT_MODEL=gpt-4o-mini
```

### 4. 启动

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

或在 Windows 上双击 `start.bat`。

打开浏览器访问 `http://localhost:8080`。

### 5. 开始对局

1. 页面底部选择三个席位的模型（左/上/右）
2. 点击「测试连接」确认 API 可用
3. 点击「开始对局」，观看 AI 博弈

## 游戏配置

在 `.env` 中可调整游戏参数：

| 变量 | 说明 | 默认值 |
|---|---|---|
| `THINK_DELAY_MIN` | AI 思考最短时间（秒） | 5 |
| `THINK_DELAY_MAX` | AI 思考最长时间（秒） | 10 |
| `AUTO_START` | 连接后自动开始 | true |
| `HAND_VISIBLE` | 是否展示所有玩家手牌 | true |

## 扩展新模型

1. 在 `backend/config.py` 的 `MODEL_REGISTRY` 中添加模型配置
2. 如果使用 OpenAI 兼容接口，直接复用 `GPTPlayer`；否则继承 `BaseAIPlayer` 实现 `call_stream` 方法
3. 在 `backend/main.py` 的 `MODEL_PLAYER_MAP` 中注册

## 工作原理

1. **发牌** — 标准 54 张牌洗牌，每人 17 张，3 张底牌
2. **叫分** — 三个 AI 依次叫分（0-3），最高分者成为地主，获得底牌
3. **出牌** — 从地主开始，轮流出牌。引擎将当前手牌、已出牌记录、对手信息组装成 prompt 发给 AI
4. **决策解析** — AI 返回自然语言分析 + JSON 决策，引擎从中提取结构化动作
5. **规则校验** — 引擎验证出牌合法性，不合法则自动重试或 fallback
6. **实时推送** — 所有事件通过 WebSocket 推送到前端，实时渲染牌桌

## License

MIT
