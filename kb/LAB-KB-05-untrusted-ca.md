# LAB-KB-05: Images fail after a certificate renewal: unable to get local issuer certificate

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** The PACS team renewed the certificate. It is valid, but the scanner now refuses it.

## Error
```
Scanner:  CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate
PACS:     only general TLS errors, the reason is not named
```

## Cause
The new certificate comes from a new CA. The scanner only trusts the old CA.

## Checks
1. See who signed it: `openssl x509 -in certs/pacs.crt -noout -issuer -dates`
2. See what the scanner trusts: `openssl x509 -in certs/scanner-trusted.pem -noout -subject` (this shows only the first certificate in the file)
3. Look at the **scanner** side. The PACS log does not give the reason.

## Fix
Add the new CA to the scanner's trust file. Keep the old CA until every system has moved.

## Watch out
Dates OK + trust error = look at the issuer. Always read the logs on **both** sides.

## Prevent it
Send the new CA to every connected system **before** the new certificate goes live.

## Same idea in VMware
Replacing the vCenter certificate, then finding that connected products no longer trust it.

## Proof
Healthy, broken and fixed runs: [case-05.txt](../evidence/case-05.txt). Run it again: `lab demo 5`
