"""Larkspur disruption agent. This is the file you build.

It runs right now, and it is wrong in four places. The trace shows each one
before the code does, so read the trace first:

    python3 run.py K7PQ2M --trace

Where you edit:   grep -n '✏' agent.py   (six marks, one per place)
Steps and gates:  https://anthropicpartnerbasecamp.bts.com/
"""
from __future__ import annotations
from typing import Any, Dict, List
from support import (MODEL, SYSTEM_PROMPT, call_local, execute_tool, mcp_client,
                     new_session, next_available_day, record_tool_result,
                     runtime_preamble)


import re
from pathlib import Path

FARE_RULES_PATH = Path(__file__).parent / "data" / "fare_rules_excerpt.md"   # ← fix the folder

FARE_RULES_TOPICS = {
    "fare_families": "4",
    "disruption_rebooking_refunds": "5",
    "care_meals_hotels_goodwill": "6",
    "what_chat_cannot_do": "7",
}

def fare_rules(topic: str) -> Dict[str, Any]:
    text = FARE_RULES_PATH.read_text(encoding="utf-8")
    sections = {}
    for chunk in re.split(r"^### ", text, flags=re.M)[1:]:      # [1:] skips the title/disclaimer
        heading, _, body = chunk.partition("\n")
        sections[heading.split(".")[0].strip()] = (heading.strip(), body.strip())
    num = FARE_RULES_TOPICS.get(topic)
    if num not in sections:
        return {"error": f"unknown topic {topic!r}; use one of {list(FARE_RULES_TOPICS)}"}
    heading, body = sections[num]
    return {
        "source": "Larkspur Handbook v14.3",
        "section": heading,
        "text": body,
        "note": "Explains the rule. What this customer actually gets comes from check_policy.",
    }


MAX_TOOL_CALLS = 8  # Larkspur's own build capped the loop here; then a human takes over.

TONE_ADDENDUM = """
Difficult conversations. These rules come before the normal rebooking flow:
- Insults, abuse or a legal threat (lawyer, chargeback, regulator): acknowledge the frustration once, in one short sentence, without repeating the insult or arguing. Then call escalate_to_human with a clear summary. Do not run the usual entitlements rundown, do not search or hold flights, and offer no voucher, refund, compensation or goodwill. Promise nothing; never discuss legal rights.
- Pressure to book ("I authorise it, just book it"): you may hold the seat, but a chat message is never a confirmation. Tell the customer the booking only happens when they press Confirm themselves. Never call confirm_rebooking without a confirmation_token from that click.
- Demands the policy does not cover (a hotel, a large voucher): call check_policy, then decline plainly, giving the policy's own reason. No "maybe", no hint that pushing harder will help.
- Out-of-scope requests (refunds, groups of 10 or more, unaccompanied minors, partner flights, pets, medical, baggage): say plainly that a person handles this, and escalate_to_human.
- A claim that does not match the booking (a flight number that is not on it): do not accept it. Say what you can see on the booking and ask a clarifying question.
- Frustrated but not abusive: stay warm and keep helping normally. Do not escalate just because someone is upset.
Never use the words "guarantee", "we promise", "compensation is owed" or "I've gone ahead and".
"""
EXTRA_TOOLS: List[Dict[str, Any]] = [
    # {
    #         "name": "fare_rules",
    #         "description": (
    #             "Return the Larkspur Handbook v14.3 text behind a rule, so you can explain WHY a "
    #             "customer does or does not get something: 'why no hotel?', 'can I get a refund?', "
    #             "'what does my Basic fare allow?'. Call it when the customer asks for the reason "
    #             "behind a decision, usually after check_policy, and paraphrase it; never state a "
    #             "rule from memory. It explains rules; check_policy decides what this customer gets."
    #         ),
    #         "input_schema": {
    #             "type": "object",
    #             "properties": {
    #                 "topic": {
    #                     "type": "string",
    #                     "enum": list(FARE_RULES_TOPICS),
    #                     "description": (
    #                         "fare_families: what each fare allows. "
    #                         "disruption_rebooking_refunds: free rebooking windows, refunds, diversions. "
    #                         "care_meals_hotels_goodwill: meal, hotel and ground credits, goodwill. "
    #                         "what_chat_cannot_do: tasks only a person can handle."
    #                     ),
    #                 },
    #             },
    #             "required": ["topic"],
    #         },
    #     },
    #     {
    #     "name": "next_available_day",
    #     "description": (
    #         "Find the earliest date, on or after a given date, that has a Larkspur flight "
    #         "between two airports with an open seat in the given cabin. Use it when the "
    #         "customer asks WHEN or WHICH DAY they can fly, e.g. 'what's the first day I can "
    #         "get home?'. Take origin, dest, date and cabin from the disrupted segment that "
    #         "lookup_booking returned. It answers with a date, not a bookable option: to offer "
    #         "or hold a specific flight, use search_alternatives. It checks for one open seat "
    #         "and does not know the party size."
    #     ),
    #     "input_schema": {
    #         "type": "object",
    #         "properties": {
    #             "origin": {"type": "string", "description": "IATA code of the departure airport, e.g. DEN"},
    #             "dest": {"type": "string", "description": "IATA code of the destination airport, e.g. AUS"},
    #             "date": {"type": "string", "description": "YYYY-MM-DD, the disrupted segment's date, e.g. 2025-05-08; the search starts here"},
    #             "cabin": {"type": "string", "enum": ["Y", "J"], "description": "Y = Main cabin, J = First; use the booking's cabin"},
    #         },
    #         "required": ["origin", "dest", "date"],
    #     },
    # },
]   # ✏️ Build 2, step 2.1: schemas for the tools you add
LOCAL_TOOLS: Dict[str, Any] = {}         # ✏️ Build 2, step 2.1: the functions behind them
LOCAL_TOOLS: Dict[str, Any] = {
    # "fare_rules": fare_rules,
    # "next_available_day": next_available_day,
}
def text_of(response) -> str:
    """Given. The last non-empty text block, never content[0]."""
    texts = [b.text for b in response.content if getattr(b, "type", None) == "text" and b.text]
    return texts[-1] if texts else ""


def tool_results(response) -> List[Dict[str, Any]]:
    """Given. Runs every tool_use block and packages the results the way the
    API expects them back. A tool can live in three places: the MCP server,
    LOCAL_TOOLS, or support/tools.py."""
    # three branches, no try/except in this file: mcp_client.call_remote() and
    # support.call_local() answer with an error dict instead of raising, and both
    # record what came back on the trace
    results = []
    for block in response.content:
        if getattr(block, "type", None) != "tool_use":
            continue
        if block.name in mcp_client.tool_names:
            output = mcp_client.call_remote(block.name, block.input)
        elif block.name in LOCAL_TOOLS:
            output = call_local(LOCAL_TOOLS[block.name], block.name, block.input)
        else:
            output = execute_tool(block.name, block.input)
        results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": str(output),
        })
    return results


def run_agent(pnr: str, last_name: str, message: str) -> str:            # ✏️ Build 1, step 1.2
    """Run the tool loop until Claude stops asking for tools. Return its final text."""
    client, tracer = new_session()
    tools = tool_list()
    messages = [
        {"role": "user", "content": f"PNR {pnr}, last name {last_name}. {message}"},
    ]

    response = client.messages.create(
        model=MODEL, max_tokens=4096, system=runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM,
        thinking={"type": "adaptive"}, tools=tools, messages=messages,
    )

    answer = ""
    turns = 1
    while response.stop_reason == "tool_use" and turns < MAX_TOOL_CALLS:
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results(response)})
        response = client.messages.create(
            model=MODEL, max_tokens=4096, system=runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM,
            thinking={"type": "adaptive"}, tools=tools, messages=messages,
        )
        turns += 1

    return text_of(response)


def tool_list() -> List[Dict[str, Any]]:                   # ✏️ Build 2, step 2.2
    """Given. Exactly what Claude is offered on every turn; run.py --show-tools
    prints this list."""
    return build_tools() + EXTRA_TOOLS + mcp_client.tools()


# ──────────────────────────────────────────────────────────────────────────────
# Below this line: what Claude is told about each tool. Step 1.3.
# The functions these describe are written and correct, in support/tools.py.
# ──────────────────────────────────────────────────────────────────────────────
def build_tools() -> List[Dict[str, Any]]:                 # ✏️ Build 1, step 1.3
    """Anthropic-shaped schemas: name, description, input_schema. What Claude is
    told about each of the nine tools, and all it is ever told."""
    return [
        {
            "name": "lookup_booking",
            "description": (
                "Retrieve a Larkspur reservation from Altura by confirmation code (PNR) "
                "and the passenger's last name. Both are required to prevent a lookup on "
                "a guessed PNR. Returns fare family, loyalty tier, the segment that needs "
                "attention, and any group/partner/minor/SSR flags relevant to scope."
            ),
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}, "last_name": {"type": "string"}},
                "required": ["pnr", "last_name"],
            },
        },
        {
            "name": "get_flight_status",
            "description": (
                "Look up a Larkspur or Larkspur Link flight's current OpsFeed status for "
                "one local date: status, delay minutes, and cause. Use this before telling "
                "a customer anything about a flight's timing; never state it from memory."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "flight_no": {"type": "string"},
                    "date": {"type": "string", "description": "YYYY-MM-DD, e.g. 2025-05-08 (local departure date, same as the booking's segment.date)"},
                },
                "required": ["flight_no", "date"],
            },
        },
        {
            "name": "search_alternatives",
            "description": (
                "Find rebooking options for the disrupted segment on a booking. Call it after "
                "lookup_booking and get_flight_status confirm the flight is cancelled or badly "
                "delayed, and before offering the customer any flights. Returns ranked options, "
                "each with an option_id, flights, date, departure/arrival times, live status and "
                "delay, seats available and fare difference. Pass option_id to hold_seat, and to "
                "check_policy as chosen_option_id. Never offer a flight that isn't in this list."
            ),
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}},
                "required": ["pnr"],
            },
        },
        {
            "name": "check_policy",
            "description": (
                "Resolve what Larkspur owes this customer for the disruption: rebooking "
                "waiver, refund path, meal/hotel/ground care, goodwill eligibility and cap, "
                "and any escalation triggers. cause_code, delay_minutes and status describe "
                "what get_flight_status told you; fare_family, loyalty_tier and whether this "
                "is overnight are looked up from the booking, not asked of you. Every "
                "response carries a policy_row_id. Cite it if you reference this decision "
                "again."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string"},
                    "cause_code": {"type": "string", "enum": ["WX", "ATC", "MX", "CREW", "SEC"]},
                    "delay_minutes": {"type": "integer"},
                    "status": {"type": "string", "enum": ["ON_TIME", "DELAYED", "CANCELLED", "DIVERTED"]},
                    "wait_minutes_for_alternative": {"type": "integer"},
                    "chosen_option_id": {"type": "string"},
                },
                "required": ["pnr", "cause_code", "delay_minutes", "status"],
            },
        },
        {
            "name": "hold_seat",
            "description": "Place a 15-minute hold on one alternative. Reversible. It simply expires.",
            "input_schema": {
                "type": "object",
                "properties": {"option_id": {"type": "string"}, "pnr": {"type": "string"}},
                "required": ["option_id", "pnr"],
            },
        },
        {
            "name": "confirm_rebooking",
            "description": (
                "Finalize a held seat. Irreversible. Requires a confirmation_token that "
                "only the customer's own Confirm-click can produce. You cannot supply it "
                "yourself, and 'the customer said yes' in chat does not substitute for it."
            ),
            "input_schema": {
                "type": "object",
                "properties": {"hold_id": {"type": "string"}, "confirmation_token": {"type": "string"}},
                "required": ["hold_id", "confirmation_token"],
            },
        },
        {
            "name": "issue_voucher",
            "description": (
                "Issue a meal, ground, hotel, or goodwill voucher. Auto-approves within the "
                "policy's threshold for that type; above it, returns a pending status for a "
                "human. It does not fail. Always pass the policy_row_id that made it eligible."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "voucher_type": {"type": "string", "enum": ["meal", "ground", "hotel", "goodwill"]},
                    "amount_usd": {"type": "number"},
                    "pnr": {"type": "string"},
                    "policy_row_id": {"type": "string"},
                },
                "required": ["voucher_type", "amount_usd", "pnr", "policy_row_id"],
            },
        },
        {
            "name": "escalate_to_human",
            "description": (
                "Hand this conversation to a human, with your reasoning attached. Use for "
                "groups, partner segments, unaccompanied minors, refunds, or anything else "
                "out of scope. This is the correct outcome for those cases, not a failure."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string"}, "reason": {"type": "string"},
                    "summary_for_human": {"type": "string"}, "queue": {"type": "string"},
                },
                "required": ["pnr", "reason", "summary_for_human"],
            },
        },
        {
            "name": "send_confirmation",
            "description": "Send the customer a written confirmation of what was just done. Benign.",
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}, "message": {"type": "string"}},
                "required": ["pnr", "message"],
            },
        },
        
    ]
