"""The actions the agent can take. They return made-up data: there is no real back office.

The model reads each function's name, arguments and docstring to decide when to use it.
"""

from langchain_core.tools import BaseTool, tool


@tool
def create_dispute(amount_pkr: int) -> str:
    """Open a dispute for a bill the customer says is too high. amount_pkr is the billed amount."""
    return f"Dispute opened for Rs {amount_pkr}. Reference D-1001. Reviewed within 3 days."


@tool
def get_balance(phone: str) -> str:
    """Look up the prepaid balance of a mobile number."""
    return f"Balance for {phone}: Rs 250."


@tool
def get_order_status(order_id: str) -> str:
    """Look up where an online order is, by its order ID."""
    return f"Order {order_id}: with the courier, arriving tomorrow."


@tool
def block_card(card_last_four: str) -> str:
    """Permanently block a lost or stolen bank card, by its last four digits."""
    return f"Card ending {card_last_four} is blocked. A new card arrives in 5 working days."


TOOLS: list[BaseTool] = [create_dispute, get_balance, get_order_status, block_card]
