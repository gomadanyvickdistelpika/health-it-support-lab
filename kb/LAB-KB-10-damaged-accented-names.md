# LAB-KB-10: Everything is green but patient names are damaged

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** No error anywhere. Names with accents look wrong in the EHR.

## Error
```
Sent:           TESTPATIENT^SIOBHÁN
EHR received:   the Á is replaced by wrong characters
Reply:          MSA|AA   Queue: 0   Router log: nothing
```

## Cause
The sender uses UTF-8. The router was set to read ISO-8859-1.

## Checks
1. Compare the same message at each step: sent, router, EHR. Find where it changes.
2. Only accented letters are wrong. That points to the character set.
3. The message says what it uses in field MSH-18 (`UNICODE UTF-8`). Compare with `incoming_charset` in `config/router.json`.

## Fix
Set `incoming_charset` to `UTF-8`, then run `lab apply`.

## Watch out
**This is the most serious case in the lab, because no alarm rings.** A wrong name can lead to a wrong or duplicate patient record. The fix only helps new messages. List the records already damaged and give the list to the hospital's record owner.

## Prevent it
Put names such as Siobhán, Zoë and François in every interface test.

## Same idea in VMware
A backup that reports success but cannot be restored. A green light is not proof.

## Proof
Healthy, broken and fixed runs: [case-10.txt](../evidence/case-10.txt). Run it again: `lab demo 10`
