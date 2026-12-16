# Development security and accountability

Use fictional data in a private environment. The initial local demo has a random 256-bit bearer secret in backend/demo.key with owner-only permissions. Its digest identifies one engagement. Anyone with the secret acts as the shared demo reviewer. The demo permits imports, decisions and exports without independent sign-off.

## Individual mode

From the repository root, run the following for the first seeded engagement after startup, substituting its actual ID if needed. The CLI prompts for a password of at least 14 characters.

```bash
source env.sh
cd backend
python identity.py 1 teamlead admin
```

Provisioning the first member disables shared-key access to that engagement. Select Individual sign-in. The admin can provision accounts through Activity. Usernames are unique in the engagement. Membership in the parent organization is implicit through this assignment. Separate engagements require separate assignments and credentials.

|Role|Permissions within the assigned engagement|
|---|---|
|reader|Read journals, scores, review statuses and synthetic results. Notes and evidence details withheld.|
|auditor|Read review details and investigate assigned or self-selected entries.|
|analyst|Auditor rights plus import and detection.|
|reviewer|Read details, decide assigned reviews, read activity and export reports.|
|manager|Import, run, assign, investigate, review independently, read activity and export.|
|admin|Manager rights plus member creation.|

Individual investigations require distinct eligible investigator and reviewer usernames. Notes document selection, requests and decisions. Only the assigned investigator may complete with a conclusion and evidence reference. The assigned reviewer can close or return completed work and reopen closed work. Each event appends to the score history. PostgreSQL locks the score during updates. Attachments are not accepted. Members with investigation rights can read evidence references across their engagement.

Passwords use Argon2id. Random session tokens expire after one hour and only digests are persisted. Refresh clears the browser token. There is no server-side sign-out revocation, enterprise user lifecycle, MFA or rate limiting. Protect credentials and use TLS. Application activity records successful individual login, provisioning, API import, validation, reconciliation, runs, review transitions and exports. The run ID joins to the saved policy. Failed attempts, seed activity and every read are outside coverage. No ordinary edit or delete route exists. Database operators can alter records.

The 32 MiB streamed upload limit and archive checks reduce file processing risk. XLSX formulas, errors and binary members are rejected. Workbook exports force imported strings to text. Further isolation, malware screening, retention controls and production authorization review remain necessary.
