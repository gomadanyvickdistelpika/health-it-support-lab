# LAB-KB-09: New sender gets no reply: Start of message byte not detected

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** A new system connects, sends its message and waits. No answer comes.

## Error
```
Sender:      no answer in 8 seconds
Router log:  Start of message byte (<VT>) not detected. First byte received: M
```

## Cause
HL7 messages need a start marker and an end marker around them. This is called MLLP. The sender sent plain text without the markers.

## Checks
1. The connection opens, so the port is fine
2. The router log says the first byte was `M`, the start of `MSH`. The marker (hex 0B) should come before it.
3. The message is **not** in the router's message list, because it was never accepted

## Fix
Turn on MLLP in the sender (`mllp_framing: true` in `config/admissions.json`). Start = `0B`, end = `1C 0D`.

## Watch out
There is nothing to reprocess in the router. The sender must send the message again.

## Prevent it
Agree on port, framing, character set and a test message before connecting a new system.

## Same idea in VMware
Speaking plain HTTP to an HTTPS port. The port is open but the language is wrong.

## Proof
Healthy, broken and fixed runs: [case-09.txt](../evidence/case-09.txt). Run it again: `lab demo 9`
