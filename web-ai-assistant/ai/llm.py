"""AI 部分：用 LangChain 封装对 OpenAI 兼容大模型接口的调用。

职责边界：只负责「把问题发给模型、拿到总结回答」。
- 不管 HTTP 接口（那是 backend 的事）
- 不管页面展示（那是 frontend 的事）

配置全部来自环境变量或项目根目录的 .env 文件，绝不写死在代码里：
  OPENAI_API_KEY   密钥
  OPENAI_BASE_URL  兼容接口地址，如 https://api.openai.com/v1
  OPENAI_MODEL     模型名，如 gpt-4o-mini

为什么用 LangChain：它统一了消息格式（System / Human / AI）和调用接口，
换服务商或换模型时业务代码不动；本模块不直接导入 OpenAI 官方 SDK。

本文件是 dmx.py 与 dmx v2.py 的混合版：
- 沿用 dmx.py 的 init_chat_model / .env / 运行时切模型 / Token 统计 / .text 返回
- 吸收 v2.py 的注释说明与类型化异常思路，但对旧版 LangChain 做了兼容降级
"""
import os

try:
    from dotenv import load_dotenv
except ImportError:  # 没有 python-dotenv 时，仍然支持纯环境变量配置
    def load_dotenv() -> bool:
        return False

from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

# 类型化异常是 langchain-core 1.7.5 之后才有的；旧版本降级为字符串匹配
_MISSING_ERROR = type("_MissingModelError", (Exception,), {})
try:
    from langchain_core.exceptions import ModelError
    try:
        from langchain_core.exceptions import ModelConnectionError, ModelTimeoutError
    except ImportError:  # 极端情况下只有基类没有子类
        ModelConnectionError = ModelTimeoutError = _MISSING_ERROR
except ImportError:
    ModelError = None
    ModelConnectionError = ModelTimeoutError = _MISSING_ERROR

# 读取项目里的 .env 文件，把其中的键值对注入到当前进程的环境变量
load_dotenv()

# 系统提示词：决定 AI 的回答风格——总结式、分点、简短
SYSTEM_PROMPT = (
    "你是一个学习助手。用户会提出各种问题，请用自己的知识给出准确、"
    "有条理的总结性回答：先一句话结论，再分点说明，控制在 300 字以内。"
)

# 每次请求最多携带的历史轮数：带历史让 AI 能理解上下文（多轮对话），
# 但不能无限带，否则请求体越来越大、费用越来越高
MAX_HISTORY = 6


class LLMConfigError(Exception):
    """环境变量缺失或配置错误（启动时就能发现的问题）。"""


class LLMError(Exception):
    """调用模型失败（网络不通、限流、服务错误等）。

    对上层只暴露一句人话，不暴露堆栈和内部细节。
    """


def check_config() -> tuple[str, str, str]:
    """集中校验三个环境变量，缺一个就立刻报错（快速失败）。"""
    names = ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL")
    missing = [name for name in names if name not in os.environ]
    if missing:
        raise LLMConfigError(
            "缺少环境变量：" + "、".join(missing) + "，请参照 .env.example 配置"
        )
    return (os.environ["OPENAI_API_KEY"],
            os.environ["OPENAI_BASE_URL"],
            os.environ["OPENAI_MODEL"])


# 模型对象做成模块级缓存：创建一次反复用，不用每次提问都新建
_model = None

# 最近一次调用返回的标准化 Token 统计（上游可选读取，不影响 ask 的返回值）
LAST_USAGE: dict | None = None


def _get_model():
    """按 OpenAI 兼容协议创建模型；协议格式与服务器地址解耦。"""
    global _model
    if _model is None:
        api_key, base_url, model_name = check_config()
        _model = init_chat_model(
            model_name,
            model_provider="openai",  # 用 OpenAI 的格式打包请求、解析响应
            base_url=base_url,        # 请求真正发往的兼容接口地址
            api_key=api_key,
            timeout=30,               # 30 秒没响应就放弃，不让页面一直转圈
            configurable_fields=["model"],  # 只允许运行时覆盖 model，其他参数锁死
        )
    return _model


def build_messages(question: str, history: list[dict]) -> list:
    """组装发给模型的消息列表（LangChain 消息对象）。

    结构：系统提示 + 最近几轮问答历史 + 本次问题。
    模型本身没有记忆，"多轮对话"是靠我们把历史每次重新发给它实现的。
    """
    messages = [SystemMessage(content=SYSTEM_PROMPT)]
    for item in history[-MAX_HISTORY:]:
        messages.append(HumanMessage(content=item["question"]))
        messages.append(AIMessage(content=item["answer"]))
    messages.append(HumanMessage(content=question))
    return messages


def _translate_error(exc: Exception) -> LLMError:
    """把底层异常收敛成人话错误；新版本按类型，旧版本按类名字符串。"""
    name = type(exc).__name__.lower()

    # 新版本：优先用类型化异常，连接/超时与服务端错误分开处理
    if ModelConnectionError and isinstance(exc, (ModelConnectionError, ModelTimeoutError)):
        return LLMError("模型服务连接失败，请检查网络和 OPENAI_BASE_URL 配置")
    if ModelError and isinstance(exc, ModelError):
        status = getattr(exc, "status_code", None) or getattr(
            getattr(exc, "__cause__", None), "status_code", None
        )
        detail = f"（HTTP {status}）" if status else ""
        return LLMError(f"模型服务返回错误{detail}，请检查密钥和模型名")

    # 旧版本 / 未识别异常：按类名关键词兜底，保证上层只会收到 LLMError
    if any(key in name for key in ("timeout", "connection", "connect", "network")):
        return LLMError("模型服务连接失败，请检查网络和 OPENAI_BASE_URL 配置")
    if any(key in name for key in (
        "status", "http", "authentication", "permission", "api",
        "rate", "limit", "notfound", "not_found",
    )):
        return LLMError(
            f"模型服务返回错误（{type(exc).__name__}），请检查密钥和模型名"
        )
    return LLMError(f"模型服务调用失败（{type(exc).__name__}），请检查配置和服务状态")


def get_last_usage() -> dict | None:
    """读取最近一次调用的 Token 统计；模型未返回标准化统计时为 None。"""
    return dict(LAST_USAGE) if LAST_USAGE else None


def ask(question: str, history: list[dict] | None = None,
        model_name: str | None = None) -> str:
    """主入口：给一个问题，返回模型的总结回答。

    失败时抛出 LLMConfigError（没配置）或 LLMError（调用失败），
    由后端决定返回什么 HTTP 状态码——本层不关心 HTTP。
    """
    check_config()
    model = _get_model()
    config = None
    if model_name:
        # 白名单式覆盖：只开放 model 字段，不改动缓存模型本身
        config = {"configurable": {"model": model_name}}

    messages = build_messages(question, history or [])
    try:
        response = model.invoke(messages, config=config) if config else model.invoke(messages)
    except Exception as exc:
        raise _translate_error(exc) from exc

    global LAST_USAGE
    LAST_USAGE = response.usage_metadata

    # AIMessage 的 .text 保证返回干净的字符串，避免内容块结构影响上层
    return response.text
