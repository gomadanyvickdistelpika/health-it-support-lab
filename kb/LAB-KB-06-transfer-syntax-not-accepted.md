# LAB-KB-06: The ping works but images fail: no accepted presentation context

*Home lab article, fake data only. This is not a vendor KB.*

**What the user sees:** C-ECHO (the DICOM ping) succeeds. Sending an image fails.

## Error
```
No presentation context for 'CT Image Storage' has been accepted by the peer with 'RLE Lossless' transfer syntax
```

## Cause
The scanner sends images compressed as RLE Lossless. The PACS is not set to accept that format.

## Checks
1. C-ECHO works, so network, certificate and names are all fine
2. The error names the image type and the compression
3. Look at `AcceptedTransferSyntaxes` in `config/orthanc.json`. RLE Lossless is `1.2.840.10008.1.2.5`.

## Fix
Add `1.2.840.10008.1.2.5` to `AcceptedTransferSyntaxes`, then run `lab apply`. The other choice is to make the scanner send uncompressed images.

## Watch out
**A good ping does not prove images will work.** Always test with a real test image. Before accepting a new format, check that the viewers can open it too.

## Prevent it
Compare the DICOM conformance statements of both products before connecting them.

## Same idea in VMware
A VM that will not start on a host because its hardware version is not supported there. Both sides are up, but they share no common format.

## Proof
Healthy, broken and fixed runs: [case-06.txt](../evidence/case-06.txt). Run it again: `lab demo 6`
