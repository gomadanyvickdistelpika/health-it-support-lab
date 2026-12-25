# LAB-KB-08: Messages from one ward fail: AE reply, no mapping

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** All wards work except a newly opened one.

## Error
```
Admissions got:   MSA|AE|...|An Error Occurred Processing Message.
Router message:   status=ERROR, DETAILS: No EHR mapping for ward code 'ICU2'
```

## Cause
A new ward, `ICU2`, was opened. Nobody added it to the router's translation table.

## Checks
1. Is it all messages or only some? Only one ward fails, so the connection is fine.
2. The reply is too general. Open the failed message in the router to see the real reason.
3. Look at `ward_map` in `config/router.json`

## Fix
Add `"ICU2": "INTENSIVE-CARE-2"` to `ward_map`, run `lab apply`, then **reprocess the failed messages**. `lab fix 8` does all three.

## Watch out
Fixing the table does not bring back messages that already failed. The hospital must confirm the correct ward name. Never guess it.

## Prevent it
Tell the integration team before a ward opens or is renamed.

## Same idea in VMware
A missing inventory mapping in Site Recovery Manager.

## Proof
Healthy, broken and fixed runs: [case-08.txt](../evidence/case-08.txt). Run it again: `lab demo 8`
