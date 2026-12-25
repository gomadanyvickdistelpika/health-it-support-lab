# Health IT support lab

A small hospital on one Windows PC. All patients are fake. It breaks in 10 realistic ways, and each fault has a KB article with the real error text and proof of the fix.

Built by Dany Vick Distel Pika, with the help of Claude Code (AI), to practise health IT support after years of VMware and enterprise IT support.

```
CT scanner  --image-->  PACS (image archive)
Admissions  --message-->  Router  --message-->  EHR (patient records)
```

| Part | What it is here |
|---|---|
| PACS | Orthanc 1.13.1, a real free image server |
| Router | Open Integration Engine 4.7.0, a real free message router |
| CT scanner | Python script that sends a real DICOM image over TLS (pynetdicom) |
| Admissions and EHR | Simple Python stand-ins, not real products |

## Set up once
You need 64-bit Windows, Python 3.10 or newer, and Git for Windows with OpenSSL 3.4 or newer.

```powershell
.\lab setup
```

This downloads about 320 MB from the official sites into this folder and checks each file. It installs nothing in Windows.

## Start
Open PowerShell in this folder.

| Command | What it does |
|---|---|
| `.\lab start` | Starts everything (about 30 seconds) |
| `.\lab test` | Sends one image and one admission, and checks each step |
| `.\lab break 4` | Breaks the lab with case 4 |
| `.\lab logs` | Shows the PACS log, router log and newest message |
| `.\lab fix` | Fixes the current fault |
| `.\lab reset` | Puts everything back to healthy |
| `.\lab stop` | Stops everything |

## Practise like a real ticket
1. `.\lab break random` hides a fault.
2. `.\lab test`, then `.\lab logs`. Write down the first step that fails.
3. Say the cause out loud **before** you open the KB.
4. Fix it by hand in `config`, then `.\lab apply`. Or use `.\lab fix`.
5. `.\lab test` must say PASS. Then `.\lab reset`.

## The 10 cases
| # | Problem | Type | Article |
|---|---|---|---|
| 1 | CT scanner cannot reach the PACS | Images | [LAB-KB-01](kb/LAB-KB-01-scanner-connection-refused.md) |
| 2 | PACS rejects the scanner: Called AE title not recognised | Images | [LAB-KB-02](kb/LAB-KB-02-wrong-called-ae-title.md) |
| 3 | PACS rejects a scanner: Calling AE title not recognised | Images | [LAB-KB-03](kb/LAB-KB-03-unknown-calling-ae-title.md) |
| 4 | Images stopped suddenly | Images | [LAB-KB-04](kb/LAB-KB-04-expired-certificate.md) |
| 5 | Images fail after a certificate renewal | Images | [LAB-KB-05](kb/LAB-KB-05-untrusted-ca.md) |
| 6 | The ping works but images fail | Images | [LAB-KB-06](kb/LAB-KB-06-transfer-syntax-not-accepted.md) |
| 7 | Admissions are missing in the EHR | Messages | [LAB-KB-07](kb/LAB-KB-07-ehr-down-queue-growing.md) |
| 8 | Messages from one ward fail | Messages | [LAB-KB-08](kb/LAB-KB-08-missing-ward-mapping.md) |
| 9 | New sender gets no reply | Messages | [LAB-KB-09](kb/LAB-KB-09-missing-mllp-framing.md) |
| 10 | Everything is green but patient names are damaged | Messages | [LAB-KB-10](kb/LAB-KB-10-damaged-accented-names.md) |

## How to think: go one layer at a time
**Images:** port → certificate → names (AE titles) → ping (C-ECHO) → image (C-STORE) → is it in the archive?

**Messages:** did it connect → what was the reply (AA, AE or none) → is it in the queue → did it arrive → **is the content right?**

The first step that fails tells you where to look.

## Words to know
| Word | Meaning |
|---|---|
| DICOM | The standard for medical images and for sending them |
| PACS | The archive that stores the images |
| AE title | The name of an imaging system |
| C-ECHO / C-STORE | DICOM ping / send an image |
| HL7 v2 | Text messages between hospital systems |
| ADT^A01 | “This patient was admitted” |
| MLLP | The start and end markers around an HL7 message |
| ACK: AA / AE / AR | Accepted / error / rejected |
| EHR | The electronic patient record |

## Good to know
- Lines saying `unexpected eof while reading` in the PACS log come from the lab's own port check. They are harmless.
- The PACS image port (4242) cannot be limited to this PC in Orthanc. It only accepts systems with a lab certificate. If Windows asks to allow Orthanc on the network, choose **Cancel**.
- Orthanc publishes no checksum for its `.exe`. The setup compares it with the file this lab was tested with.
- `tools`, `downloads`, `run`, `certs` and the password file are kept out of Git by `.gitignore`.

## Limits
This lab teaches the way of thinking. It has one scanner, one router and one test patient. It is not experience with a live hospital, a real scanner or a commercial PACS.

## Licence
MIT, for the scripts and articles in this repository. Orthanc, Open Integration Engine, Java and the Python packages have their own licences and are not included here.
