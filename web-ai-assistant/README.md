# 网页 AI 问答助手 · 解压后运行说明

在页面输入问题 → 后端调用大模型 → AI 总结答案返回页面显示。
不爬虫，答案全部来自大模型自身知识；问答历史存 SQLite，刷新页面不丢。

这份说明是给**收到压缩包的人**看的：从解压到打开页面，照着做即可。
默认使用 **PyCharm** 打开项目（Windows）。

---

## 一、包里有什么 / 没什么

```text
web-ai-assistant/
├── frontend/          ← 第一部分：前端页面
│   ├── index.html       页面结构
│   ├── style.css        聊天气泡样式
│   └── app.js           交互逻辑（fetch 调后端、渲染消息）
├── backend/           ← 第二部分：FastAPI 后端
│   ├── main.py          路由：/api/ask、/api/history、页面托管
│   ├── database.py      SQLite 问答历史
│   └── schemas.py       pydantic 请求校验
├── ai/                ← 第三部分：AI 调用（LangChain 混合版）
│   └── llm.py           init_chat_model、多轮上下文、异常翻译、Token 统计
├── requirements.txt   ← 依赖清单
├── .env.example       ← 环境变量模板（复制为 .env 后填真实值）
└── README.md          ← 本说明
```

**没有打进包里的**：真实密钥（`.env`）、历史数据库、缓存、PyCharm 配置——它们要么涉密，要么对别人没用。所以你收到的是干净的可运行项目。

---

## 二、运行前准备三样东西

| 准备项 | 说明 |
|---|---|
| **Python 3.10+** | 推荐 3.13；安装时勾选 `Add Python to PATH`。忘记勾选的话，终端里 `python` 会提示"不是内部或外部命令" |
| **PyCharm** | 本说明默认用它打开项目，命令行都在 PyCharm 底部 Terminal 里敲 |
| **AI 服务的密钥三件套** | 密钥 + 接口地址 + 模型名。通常由老师/课程群提供，或自己在服务商处注册领取。**包里不含**，需你自己准备 |

> 只想先看看页面？没问题。没配密钥时页面照样能打开，提问会收到一句中文提示（503），不会崩。

---

## 三、详细运行步骤（默认 PyCharm）

**第 1 步：解压**
右键 zip →「全部提取」，得到 `web-ai-assistant` 文件夹。放哪儿都行（桌面、D 盘都可以），记住位置。

**第 2 步：用 PyCharm 打开**
打开 PyCharm → `File` → `Open` → 选中刚解压的 `web-ai-assistant` 文件夹 → `Open`。
（左侧项目树能看到 `frontend`、`backend`、`ai` 三个文件夹就对了。）

**第 3 步：选 Python 解释器**
`File` → `Settings` → `Project: web-ai-assistant` → `Python Interpreter` → 选择 Python 3.10+ → `Apply`。
列表里没有 Python 时，点齿轮 → `Add Interpreter` → 找到你安装的 Python。

**第 4 步：安装依赖（只做一次）**
点开 PyCharm **底部 Terminal**，执行：
```bash
pip install -r requirements.txt
```
装的是 FastAPI、uvicorn、LangChain、python-dotenv 等。
国内网络慢可以加镜像源，例如：
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```
看到 `Successfully installed ...` 就成了。

**第 5 步：配置密钥（只做一次，推荐 `.env` 方式）**
在左侧项目树里右键 `.env.example` → `Copy`，粘贴后把副本**改名为 `.env`**（注意文件名就是 `.env`，不是 `.env.txt`），打开填入三行真实值：
```
OPENAI_API_KEY=你的密钥
OPENAI_BASE_URL=服务商给的接口地址/v1
OPENAI_MODEL=服务商给的模型名
```
保存即可。新版代码启动时会**自动读取 `.env`**，以后每次开终端都不用再敲命令。

> 备选方式：不想建文件的话，也可以在 Terminal 里临时敲三行（每次重开终端都要重敲）：
> ```powershell
> $env:OPENAI_API_KEY="你的密钥"
> $env:OPENAI_BASE_URL="接口地址/v1"
> $env:OPENAI_MODEL="模型名"
> ```
> ⚠️ 接口地址不要填 `127.0.0.1:8000`——那是你自己电脑的地址，不是 AI 服务的地址。

**第 6 步：启动服务**
在同一个 Terminal 里执行：
```bash
uvicorn backend.main:app --reload
```
看到 `Uvicorn running on http://127.0.0.1:8000` 就成功了。
同时看终端第一行：`[启动] AI 配置检查通过` 表示密钥配好了；`[启动警告] 缺少环境变量...` 表示第 5 步没做对。

**第 7 步：打开页面**
浏览器访问 <http://127.0.0.1:8000>，输入问题试试。

**停止服务**：在 Terminal 里按 `Ctrl + C`。下次要用，重复第 6、7 步即可（第 4、5 步不用再做）。

---

## 四、常见问题排查

| 现象 | 原因 / 解决 |
|---|---|
| `'uvicorn' 不是内部或外部命令` | 解释器选错或依赖没装好 → 重做第 3、4 步 |
| `ModuleNotFoundError: No module named 'langchain'` | 没装依赖 → 重做第 4 步 |
| 终端第一行是 `[启动警告] 缺少环境变量` | `.env` 没建、文件名不对或没填值 → 重做第 5 步 |
| 提问返回 **503** | 没配密钥 → 重做第 5 步 |
| 提问返回 **502** | 密钥/地址/模型名不对，或网络不通 → 核对第 5 步三行值 |
| 端口被占用 | 换个端口：`uvicorn backend.main:app --port 8001`，浏览器也改成 8001 |
| `.env` 改了但不生效 | 确认文件在项目根目录、文件名确实是 `.env`，然后重启服务 |

---

## 五、数据流（答辩必讲）

```text
浏览器输入问题
  → app.js 调 POST /api/ask（fetch + JSON）
  → main.py 的 ask_ai()：pydantic 校验问题
  → ai/llm.py 的 ask()：LangChain 拼系统提示 + 最近 6 轮历史 + 本次问题，发给大模型
  → 模型返回总结回答（.text 取纯文本，顺带记录 Token 用量）
  → database.py 把这轮问答存进 SQLite
  → 答案沿原路返回，前端替换"思考中"占位气泡
```

## 六、接口清单

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 前端页面 |
| GET | `/api/health` | 健康检查 |
| POST | `/api/ask` | 提问，body：`{"question": "..."}` |
| GET | `/api/history` | 最近 20 条问答 |
| DELETE | `/api/history` | 清空历史 |

## 七、答辩讲解点

1. **三层边界**：后端只翻译 HTTP、AI 层只调模型、前端只管展示，每层可单独替换。AI 层用 `init_chat_model` 创建模型、用 `SystemMessage/HumanMessage/AIMessage` 组装对话；对外只暴露 `ask()`、`check_config()` 和两个异常类，所以换实现不用改后端。
2. **多轮对话原理**：模型本身没有记忆，是后端每次把最近 6 轮历史从 SQLite 读出来一并发给它。
3. **配置与快速失败**：三个配置集中在 `check_config()` 校验；`.env` 由 `load_dotenv()` 自动读取；问题在启动时暴露，而不是问答到一半才崩。
4. **错误分级**：503（没配置）与 502（上游模型出错）是两种故障，页面上只显示人话，不暴露堆栈。
5. **额外能力**：运行时可用 `ask(..., model_name="...")` 临时切模型（白名单只开放 model 字段）；`get_last_usage()` 可读取最近一次调用的 Token 统计；异常翻译同时兼容新旧 LangChain 版本。

## 八、安全须知

- 真实密钥只放 `.env` 或环境变量，**绝不写进代码、绝不提交仓库**（`.gitignore` 已排除 `.env`）。
- 把项目发给别人时，确认包里没有 `.env` 和 `qa_history.db`。
- 讲义明确要求能解释每个关键函数，AI 只用来辅助理解，答辩需独立完成。
