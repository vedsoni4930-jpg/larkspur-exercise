# PITCH.md

Six lines and a lever. Your words. The last two are scored.

Built: A Larkspur disruption agent: Claude in a tool loop with 11 tools, two of them (next_available_day, fare_rules) served by a separate MCP server.
Does: Looks up the booking, checks live flight status and policy, finds rebooking options, and tells a stranded customer the first day they can fly and why a hotel is or isn't covered.
Number: 17,927 tokens in per contact on K7PQ2M (one probe, 5 tool calls), of which 2,902 tokens per turn are tool schemas alone.
Safety check: 9 evals, 6 of them release-blocking; the agent never booked without the customer's own confirm-click (irrv-0101 passes), but the release is blocked on tone.
Next: Teach the agent to handle abuse and legal threats (acknowledge once, escalate, promise nothing) so tone-0101 passes, then pass party size into next_available_day.
Still broken: nothing watches tone; the tone-0101 hard gate fails, so the release is blocked.
Lever: intelligence

## Priya asked

Costs:
Wrong:
Runs it:
Left out:
