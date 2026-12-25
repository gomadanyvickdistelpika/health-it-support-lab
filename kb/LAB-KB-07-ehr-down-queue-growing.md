# LAB-KB-07: Admissions are missing in the EHR: router queue is growing

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** Wards do not see new patients. The admissions system shows **no error**.

## Error
```
Admissions got:   MSA|AA  (accepted)
Router message:   Send to EHR: status=QUEUED, Connection refused
Router log file:  nothing
```

## Cause
The EHR was stopped. The router accepted the messages and kept them in its queue.

## Checks
1. Look at the router queue: `lab logs`
2. Open the newest message. The error is stored **on the message**, not in the log file.
3. Is the EHR listening? `lab status`

## Fix
Start the EHR again. The router retries every 3 seconds here and empties the queue by itself. In the test, the waiting admission arrived without being sent again.

## Watch out
**AA only means the router has it, not that the EHR has it.** Do not delete the queue and do not ask staff to send everything again. That can lose or duplicate admissions.

## Prevent it
Alert on queue size and on the age of the oldest message.

## Same idea in VMware
Replication to a site that is down. The backlog grows, then catches up.

## Proof
Healthy, broken and fixed runs: [case-07.txt](../evidence/case-07.txt). Run it again: `lab demo 7`
