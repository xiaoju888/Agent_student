from typing import TypedDict, Annotated, Optional,Literal

from langgraph import graph
from langgraph.types import interrupt, Command
from  langgraph.graph import *
from langgraph.checkpoint.memory import MemorySaver
import operator

class ApprovalStatus(TypedDict):
    action_details:str
    status:Optional[Literal['pending','approved','rejected']]
def approval_node(state:ApprovalStatus)->Command[Literal['proceed','cancel']]:
    decision=interrupt({
        'question':"允许此操作吗",
        'detail':state['action_details']
    })
    next_node='proceed'if decision else 'cencel'
    return Command(goto=next_node)

