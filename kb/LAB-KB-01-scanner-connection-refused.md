# LAB-KB-01: CT scanner cannot reach the PACS: connection refused

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** Images do not leave the scanner. Every send fails at once.

## Error
```
[WinError 10061] No connection could be made because the target machine actively refused it
```

## Cause
The scanner was set to port 11112. The PACS listens on 4242.

## Checks
1. Is the PACS running? `lab status`
2. Which port does it really use? `netstat -ano | findstr 4242`
3. Which port does the scanner use? Open `config/scanner.json`
4. Is there anything in the PACS log? Here there is **nothing**. That is a clue: the call never reached the PACS.

## Fix
Set `pacs_port` to 4242 in `config/scanner.json`.

## Watch out
“Refused” means the computer answered but nothing listens on that port. A **timeout** would point more to a firewall or a wrong address.

## Prevent it
Keep a list with the address, port and AE title of every scanner. Test with C-ECHO after every change.

## Same idea in VMware
A host that cannot reach vCenter because the port is wrong. You check the network before the application.

## Proof
Healthy, broken and fixed runs: [case-01.txt](../evidence/case-01.txt). Run it again: `lab demo 1`
