"""智能问数的应用配置。环境变量优先，根目录的 .env 用于本地开发。"""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    value = value.strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} 必须是 true 或 false")


# 应用与目录
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("APP_PORT", "8010"))
APP_MAX_ROWS = int(os.getenv("APP_MAX_ROWS", "200"))
MAX_ROWS = APP_MAX_ROWS
TOP_K = int(os.getenv("APP_TOP_K", "4"))
QUERY_TIMEOUT_SECONDS = float(os.getenv("APP_QUERY_TIMEOUT", "5"))
DATA_DIR = ROOT_DIR / Path(os.getenv("APP_DATA_DIR", "data")).expanduser()
FRONTEND_DIR = ROOT_DIR / "frontend"
KNOWLEDGE_DIR = ROOT_DIR / "data" / "knowledge"

# MySQL：连接参数分开填写，由数据库模块建立连接。
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "query_project")
MYSQL_CHARSET = os.getenv("MYSQL_CHARSET", "utf8mb4")
MYSQL_CONNECT_TIMEOUT = int(os.getenv("MYSQL_CONNECT_TIMEOUT", "5"))
MYSQL_READ_TIMEOUT = int(os.getenv("MYSQL_READ_TIMEOUT", "20"))
MYSQL_AUTO_INIT = _env_bool("MYSQL_AUTO_INIT", False)
MYSQL_SEED_DEMO = _env_bool("MYSQL_SEED_DEMO", False)
MYSQL_ALLOW_FORCE = _env_bool("MYSQL_ALLOW_FORCE", False)

# 知识库向量检索
MILVUS_URL = os.getenv("MILVUS_URL", str(DATA_DIR / "milvus_knowledge.db"))
COLLECTION_NAME = os.getenv("MILVUS_COLLECTION", "knowledge_chunks")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "256"))

# DeepSeek：有密钥时默认启用，也可用 LLM_ENABLED=false 关闭。
LLM_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
LLM_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-flash")
LLM_FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "deepseek-chat")
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT", "40"))
LLM_ACTIVE = (
    bool(LLM_API_KEY)
    if os.getenv("LLM_ENABLED", "auto").strip().lower() == "auto"
    else _env_bool("LLM_ENABLED", False) and bool(LLM_API_KEY)
)

# 权限与联网搜索
DEFAULT_ROLE = os.getenv("APP_DEFAULT_ROLE", "viewer")
REQUIRE_AUTH = _env_bool("APP_REQUIRE_AUTH", False)
ROLE_CAPS = {"viewer": 50, "analyst": 100, "admin": 200}
DEMO_API_KEYS = {
    key: role
    for role in ROLE_CAPS
    if (key := os.getenv(f"APP_{role.upper()}_KEY"))
}

WEB_SEARCH_ENABLED = _env_bool("WEB_SEARCH_ENABLED", False)
WEB_SEARCH_PROVIDER = os.getenv("WEB_SEARCH_PROVIDER", "auto")
WEB_SEARCH_TIMEOUT = float(os.getenv("WEB_SEARCH_TIMEOUT", "8"))
WEB_SEARCH_MAX_RESULTS = int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"))
WEB_SEARCH_DEFAULT_CITY = os.getenv("WEB_SEARCH_DEFAULT_CITY", "")
WEB_SEARCH_ENDPOINT = os.getenv("WEB_SEARCH_ENDPOINT", "")
WEB_SEARCH_API_KEY = os.getenv("WEB_SEARCH_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
