#应用的配置
#是给类型注解做向量兼容
from __future__ import annotations
import os
import re
#导入临时文件模块，
import tempfile
from pathlib import Path
from urllib.parse import unquote,urlsplit
from dotenv import load_dotenv


#1.定义项目根木
ROOT_DIR = Path(__file__).resolve().parent.parent

#2加载env文件
load_dotenv(ROOT_DIR / ".env",override=False)

#定义数据根目录 优先读取环境中的内容 如果说 环境变量 没有写 默认给个位置
DATA_DIR = Path(os.getenv("APP_DATA_DIR") or (ROOT_DIR / "data")).expanduser()
#定义静态文件目录 固定在项目根目录下的文件夹
FRONTEND_DIR = ROOT_DIR / "frontend"
#定义知识库存放的目录
KNOWLEDGE_DIR = ROOT_DIR / "data" / "knowledge"

#定义一个无返回值的函数 作用：程序启动的时候，自动检查必须用到的目录 如果不存在就创建
def ensure_dirs()->None:
    for path in(DATA_DIR,KNOWLEDGE_DIR):
        path.mkdir(parents=True,exist_ok=True)

#封装一个读取环境变量工具函数_env 下划线：代表私有 外部不建议直接调用
def _env(name:str,default:str="")->str:
    value = os.getenv(name)
    #如果说拿到是None，代表这个环境变量 没配置，樊麾默认值，否则转成字符串 并且取出多余的空格
    return default if value is None else str(value).strip()
#读取环境变量 并且转成整数的工具函数
def _env_int(name:str,default:int)->int:
    try:
        return int(_env(name, str(default)))
    except(TypeError,ValueError):
        return  default

#读取环境变量 转换成浮点数
def _env_float(name:str,default:float)->float:
    try:
        return float(_env(name, str(default)))
    except(TypeError,ValueError):
        return default
#读取布尔类型配置的工具函数
def _env_bool(name:str,default:bool)->bool:
    value = _env(name, "").lower()
    if not value:
        return  default
    return value in{"1","true","yes","on","y"}

#定义私有函数 解析mysql连接串 支持：mysql：// 和 jdbc:msyql://
def _parse_mysql_url(raw:str)->dict[str,object]:
    #1拿到原始字符串 去掉首位空格
    text = (raw or "").strip()
    if not text:
        return {}
    #判断开头是不是jdbc: 如果是 把jdbc:切掉 统一变成mysql://格式处理
    if text.lower().startswith("jdbc:"):
        text = text[5:]
    if "://" not in text:
        text="mysql://"+text

    #开始解析：
    try:
        parsed = urlsplit(text)
        host = parsed.hostname or ""
        port = parsed.port or 0
    except ValueError:
        return {}
    #parsed.path 是/后面的内容  比如说：/项目名
    database = (parsed.path or "").lstrip("/").split("/", 1)[0]
    user = unquote(parsed.username) if parsed.username else ""
    password = unquote(parsed.password) if parsed.password else ""
    return {
        "host":host,
        "port":port,
        "database":database,
        "user":user,
        "password":password
    }


#读取环境变量 mysql_URL 拿到原始连接串
_MYSQL_URL_RAW=_env("MYSQL_URL")
_MYSQL_URL = _parse_mysql_url(_MYSQL_URL_RAW)
MYSQL_HOST = _env("MYSQL_HOST") or str(_MYSQL_URL.get("host") or "127.0.0.1")
MYSQL_PORT = _env_int("MYSQL_PORT", int(_MYSQL_URL.get("port") or "3306"))
MYSQL_USER = _env("MYSQL_USER") or str(_MYSQL_URL.get("user") or "root")

MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
if MYSQL_PASSWORD is None:
    MYSQL_PASSWORD = str(_MYSQL_URL.get("password") or "")
MYSQL_DATABASE = _env("MYSQL_DATABASE") or str(_MYSQL_URL.get("database") or "query_project")
MYSQL_CHARSET = _env("MYSQL_CHARSET", "utf8mb4")
MYSQL_CONNECT_TIMEOUT = _env_int("MYSQL_CONNECT_TIMEOUT", 5)
MYSQL_READ_TIMEOUT = _env_int("MYSQL_READ_TIMEOUT", 20)
MYSQL_SEED_DEMO = _env_bool("MYSQL_SEED_DEMO", True)
MYSQL_ALLOW_FORCE = _env_bool("MYSQL_ALLOW_FORCE", False)
MYSQL_AUTO_INIT = _env_bool("MYSQL_AUTO_INIT", True)



#定义函数 对外展示数据库连接信息
def mysql_dsn_safe()->str:
    return f"{MYSQL_USER}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"

#定义函数 校验数据库的名字
def _validate_database_name(name:str)->str:
    if not re.fullmatch(r"[A-Za-z0-9_]+",name or ""):
        raise ValueError("MYSQL_DATABASE 只能包含字母、数字和下划线")
    return name

_validate_database_name(MYSQL_DATABASE)


#应用全局的业务配置
APP_MAX_ROWS = _env_int("APP_MAX_ROWS", 200)
MAX_ROWS = APP_MAX_ROWS
TOP_K = _env_int("APP_TOP_K", 4)

QUERY_TIMEOUT_SECONDS = _env_float("APP_QUERY_TIMEOUT", 5.0)
APP_HOST = _env("APP_HOST", "127.0.0.1")
APP_PORT = _env_int("APP_PORT", 8010)
APP_TITLE="智能问数  ·  企业数据智能助手"
APP_VERSION="5.0.0"

ROLE_CAPS={"viewer":50,"analyst":100,"admin":200}
DEFAULT_ROLE=_env("APP——DEFAULT——ROLE","viewer")
REQUIRE_AUTO=_env_bool("APP_REQUIRE_AUTH",False)
DEMO_API_KEYS={
    _env("APP_VIEWER_KEY","demo-viewer-key"):"viewer",
    _env("APP_ADMIN_KEY","demo-admin-key"):"admin",
    _env("APP_ANALYST_KEY","demo-analyst-key"):"analyst"
}

DEMO_API_KEYS.pop("",None)


#milvus 向量库的配置
EMBEDDING_DIM = _env_int("EMBEDDING_DIM", 256)
HASH_DIM=EMBEDDING_DIM
COLLECTION_NAME = _env("MILVUS_COLLECTION", "knowledge_chunks")


#定义工具函数  把配置的路径转换成绝对路径 如果用户写相对路径 自动拼接 项目根目录 写绝对路径的时候使用
def _resolve_local_path(value:str)->str:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = ROOT_DIR / path
    return  str(path)
def milvus_url()->str:
    raw = _env("MILVUS_URL")
    if raw:
        return  _resolve_local_path(raw)
    return str(DATA_DIR / "milvus_knowledge.db")

#兜底路径函数
def milvus_fallback_uri()->str:
    raw = _env("MILVUS_FALLBACK_URI")
    if raw:
        return _resolve_local_path(raw)
    base = os.getenv("LOCALAPPDATA") or tempfile.gettempdir()
    return str(Path(base)/"query_project" / "milvus_knowledge.db")


#deepseek 大模型的基础配置
LLM_API_KEY = _env("LLM_APP_KEY") or _env("DEEPSEEK_API_KEY")
LLM_BASE_URL = (_env("LLM_BASE_URL") or _env("DEEPSEEK_BASE_URL") or "https://api.deepseek.com").rstrip("/")
LLM_MODEL = _env("LLM_MODEL") or _env("DEEPSEEK_MODEL") or "deepseek-flash"
LLM_FALLBACK_MODEL = _env("LLM_FALLBACK_MODEL", "deepseek-chat")
LLM_TIMEOUT_SECONDS = _env_float("LLM_TIMEOUT", 40.0)
_LLM_ENABLED = _env("LLM_ENABLED", "auto").lower()
if _LLM_ENABLED in{"false","0","no","off","disabled"}:
    LLM_ACTIVE = False
elif _LLM_ENABLED in {"true","1","yes","on","enabled"}:
    LLM_ACTIVE = bool(LLM_API_KEY)
else:
    LLM_ACTIVE = bool(LLM_API_KEY)


#联网搜索的配置：
WEB_SEARCH_ENABLED = _env_bool("WEB_SEARCCH_ENABLED", True)
WEB_SEARCH_PROVIDER = _env("WEB_SEARCH_PROVIDER", "auto").lower()
WEB_SEARCH_TIMEOUT = _env_float("WEB_SEARCH_TIMEOUT", 8.0)
WEB_SEARCH_MAX_RESULTS = _env_int("WEB_SEARCH_MAX_RESULTS", 5)
WEB_SEARCH_ENDPOINT = _env("WEB_SEARCH_ENDPOINT")
WEB_SEARCH_API_KEY = _env("WEB_SEARCH_API_KEY")
WEB_SEARCH_DEFAULT_CITY = _env("WEB_SEARCH_DEFAULT_CITY")
#TAVILY
TAVILY_API_KEY = _env("TAVILY_APY_KEY")
