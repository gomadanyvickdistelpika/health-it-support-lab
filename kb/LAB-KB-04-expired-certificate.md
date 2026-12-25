# LAB-KB-04: Images stopped suddenly: PACS certificate has expired

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** It worked yesterday. Nobody changed anything. Now every image fails.

## Error
```
Scanner:  CERTIFICATE_VERIFY_FAILED: certificate has expired
PACS:     TLS error: ssl/tls alert certificate expired
```

## Cause
The security certificate of the PACS passed its end date.

## Checks
1. The port is open but the TLS step fails, so it is not a network fault
2. Read the dates: `openssl x509 -in certs/pacs.crt -noout -subject -issuer -dates`
3. Check the clock on both systems. A wrong clock gives the same error.

## Fix
Issue a new certificate from the **same** CA, then restart the PACS. The scanner needs no change because it already trusts that CA.

## Watch out
Do not turn certificate checks off to get going again. Patient images would travel to a system nobody has verified.

## Prevent it
Record every expiry date and set alerts, for example at 60, 30 and 7 days.

## Same idea in VMware
An expired vCenter certificate. Same tools, same reasoning.

## Proof
Healthy, broken and fixed runs: [case-04.txt](../evidence/case-04.txt). Run it again: `lab demo 4`
