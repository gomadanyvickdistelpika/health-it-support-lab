# LAB-KB-03: PACS rejects a scanner: Calling AE title not recognised

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** A new or renamed scanner cannot send. Other scanners still work.

## Error
```
Scanner:  Association Rejected / Rejected Permanent / Reason: Calling AE title not recognised
PACS:     Modality "CT_SCANNER1" is not listed in the "DicomModalities" configuration option
```

## Cause
The scanner is not in the list of systems the PACS allows.

## Checks
1. Read the word **Calling** in the error. It means the sender.
2. Look for the scanner name in `DicomModalities` in `config/orthanc.json`
3. Compare the spelling with `my_ae_title` in `config/scanner.json`

## Fix
Add the scanner (AE title, address, port) to `DicomModalities`, then run `lab apply`.

## Watch out
Do not “fix” this by letting every system in. The list is a security control. Confirm the scanner is genuine first.

## Prevent it
Add “register on the PACS” to the checklist for each new scanner.

## Same idea in VMware
A host that is not on the storage array's list of allowed initiators.

## Proof
Healthy, broken and fixed runs: [case-03.txt](../evidence/case-03.txt). Run it again: `lab demo 3`
