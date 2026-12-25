# LAB-KB-02: PACS rejects the scanner: Called AE title not recognised

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** The network and certificate are fine, but no image is sent.

## Error
```
Scanner:  Association Rejected / Rejected Permanent / Reason: Called AE title not recognised
PACS:     Rejected association, because of a bad called AET in the request (OLDPACS)
```

## Cause
The scanner asked for a PACS named `OLDPACS`. The PACS is named `LABPACS`. An AE title is the name each imaging system uses.

## Checks
1. Read the word **Called** in the error. It means the name of the system being called, the PACS.
2. Compare `pacs_ae_title` in `config/scanner.json` with `DicomAet` in `config/orthanc.json`
3. The PACS log shows the exact wrong name it received

## Fix
Set `pacs_ae_title` to `LABPACS` in `config/scanner.json`.

## Watch out
**Called** = the destination name is wrong. **Calling** = the sender is not known (see LAB-KB-03).

## Prevent it
When a PACS is replaced, either keep the old AE title or update every scanner. Plan this before the change.

## Same idea in VMware
An iSCSI host pointing to the wrong target name.

## Proof
Healthy, broken and fixed runs: [case-02.txt](../evidence/case-02.txt). Run it again: `lab demo 2`
