# A7 protected source check — operator setup

This is a read-only verification gate, not an automatic publisher. The authoritative register is the existing native A7 Google Sheet, not a new GitHub database.

## One-time authorized configuration

1. In the Google Cloud project, establish or verify a dedicated A7 reader identity and a Workload Identity Federation trust condition limited to the exact A7 repository, trusted main ref and approved environment. Do not reuse a cross-repository reader for the private workbook without verifying its access boundary. Grant only the required impersonation permission. No downloadable service-account key is required.
2. Enable the Google Sheets and Drive APIs. Grant the dedicated reader read-only permission on the existing synchronization workbook, not its parent folder or the entire Drive. Do not change public sharing.
3. In A7 repository Settings → Environments, create `a7-private-source-reader`, restrict deployment branches to main and configure the appropriate reviewer gate. Store the workbook locator as environment secret `A7_REGISTER_ID`, the approved provider resource name as `A7_WIF_PROVIDER`, and approved service-account email as `A7_READER_SERVICE_ACCOUNT`. Never commit these values, print tokens, or upload raw API responses.
4. Dispatch **A7 Authorized Drive Source Revision Check** from main. A missing setting fails closed before source access. The normal PR CI only runs synthetic fixtures, never the authenticated reader.

## What this checks

The script reads the Drive file version before and after a bounded Sheets batch read, verifies schema, checks duplicate keys, compares only already-reviewed public prompt and synchronization fields and checks the public governance HTML. Only boolean results and a hash of the already-public reviewed projection are logged; raw rows and private locators remain private. It rejects a mismatch between the register's declared version and reviewed public snapshot. A failed check is not a deployment failure and does not overwrite the website.

The private register has advanced beyond the dated public V000001 projection. A mismatch is expected until the appropriate new projection is explicitly reviewed and published. A matching result would attest only the compared fields, not extraction closure or specialist-source revision parity.

## Remaining deployment steps

Use an authorized operator to review changes privately and generate an explicitly approved new public snapshot. Validate the exact build and served output, retain old evidence and update the native register; only then consider making the source check an approved publication gate. Do not expose arbitrary editable text automatically. Issue #125 tracks the work.
