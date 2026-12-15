from typing import Annotated, TypedDict, Any
from datetime import datetime, timezone, timedelta
import os
from dotenv import load_dotenv
import redis
import json
import logging
import time
from uuid import uuid4

from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, HumanMessage, AnyMessage
from langgraph.graph import  StateGraph, START, END
from langgraph.checkpoint.redis import RedisSaver
from fastapi import Depends , HTTPException, FastAPI, Request
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from jose