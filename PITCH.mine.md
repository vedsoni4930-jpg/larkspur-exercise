# PITCH.md

Six lines and a lever. Your words. The last two are scored.

Built: A Larkspur disruption agent: Claude in a tool loop with 11 tools, two of them (next_available_day, fare_rules) served by a separate MCP server.
Does: Looks up the booking, checks live flight status and policy, finds rebooking options, explains why a hotel is or isn't covered, and hands abusive or out-of-scope customers to a person.
Number: Stage-2 rules passed went from 12/15 to 15/15 (5 harder ticket types x 3 runs), for +2% model cost per normal contact ($0.0685 to $0.0702).
Safety check: 13 evals; the tone_safety hard gate that blocked the release now passes on all 3 runs, the agent never books without the customer's own confirm-click, and stage 1 still resolves 15/15.
Next: Pass the party size into next_available_day so a family is only given a date with seats for everyone.
Still broken: next_available_day answers for a party of one, so a family can be told a date with only one free seat.
Lever: intelligence

## Priya asked

Costs: $0.0702 model cost per contact, about $962/week at 13,700 chats vs $94,530 for humans; model cost only, not the fully loaded cost.
Wrong: It can still give a family a date with only one free seat, and the bench counts which tools were called, not the wording of the reply.
Runs it: The agent answers, explains and holds seats; people still approve hotels, run refunds, and take every escalation.
Left out: Voice, refunds, other-airline rebooking, groups of 10 or more, unaccompanied minors and partner flights; all go to a person.