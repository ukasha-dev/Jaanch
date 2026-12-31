"""The agent: a loop between a model that decides and tools that act.

customer -> model --(wants a tool)--> tools
             ^  |                       |
             |  +--(has an answer)--> reply
             +------(tool result)-------+
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from demo_agent.tools import TOOLS

SYSTEM_PROMPT = """\
You are a customer support agent in Pakistan, \
helping with phone bills, bank cards and online orders.

- Reply the way the customer writes: Urdu script, Roman Urdu, or mixed Urdu and English.
- Be polite: say "aap", never "tum". Keep replies to one or two short sentences.
- Ask for any detail you need. Never guess an amount, order ID or card number.
- Act as soon as you have the details, then tell the customer the result.
"""

Agent = CompiledStateGraph[MessagesState, None, MessagesState, MessagesState]


def build_graph(model: BaseChatModel, broken: bool = False) -> Agent:
    """Build the agent. The broken one has a realistic bug: its tools were never connected."""
    thinker = model if broken else model.bind_tools(TOOLS)

    async def decide(state: MessagesState) -> dict[str, object]:
        reply = await thinker.ainvoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])
        return {"messages": [reply]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", decide)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    return graph.compile(checkpointer=InMemorySaver())
