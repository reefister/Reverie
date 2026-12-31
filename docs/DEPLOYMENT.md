# Reverie on AWS
Living build notes  /  30 December 2026  /  Continuation of page 19

## 12. Checking the key before opening the journal
**LAPTOP  /  Implemented and tested locally**
The old screen treated typing a key as proof that it was valid. The server only checked it when the next request arrived. After a search, the app could skip that request and show the previous results. A person at the same computer could see those results by typing any key after Lock.
### What happens now
```
Browser   GET /api/session  +  X-API-Key
FastAPI   Compare the key with the configured value
          200  Open a fresh journal view
          401  Discard the key and stay locked
```
The session check returns only a yes or no. It reads no journal entries. A failed connection keeps the screen locked. A saved key is checked again on refresh. The endpoint creates no server session, so every subsequent request still needs the key.
### Why the Lock button now works
React keeps data while a component stays mounted. We put all private state in a separate Journal component. Lock removes it, clears the stored key and cancels pending browser requests. A late reply cannot restore the old view. Cancellation cannot recall text already received by an AI provider.
### What changed on the API
An empty configured key stops startup. Cache-Control: no-store tells caches to discard responses. The default documentation and schema routes are disabled. The public ping only proves the API process answers. It cannot prove authentication or database health.
**AWS impact  /  Backend first**
The new browser calls /api/session before it asks for entries. An older backend will return 404 and the screen will stay locked. Deploy and verify the API before publishing the matching frontend.

## 13. Repeating the local checks
**LAPTOP  /  PowerShell in the repository root**
These checks use the existing dependencies. Run the commands in order. Stop at the first failure so an older build cannot give you a misleading pass.
```
python -m compileall -q app
Push-Location frontend
npm.cmd --offline run build
Pop-Location
```
compileall checks Python syntax without starting the server. The location commands move into the frontend and back. Vite turns the React source into static files under frontend/dist. Offline mode avoids fetching packages. The build passed after removing a misplaced remote font import. Georgia is the fallback when Lora is unavailable locally.
```
python -B tests/browser_smoke.py
Get-Content tests/api_smoke.py -Raw | venv/Scripts/python.exe -B -
```
The first test opens a temporary Chrome profile against a loopback server. It serves the production build and supplies invented entries and answers. The second feeds the test script to the project Python interpreter. It disables dotenv loading, replaces AI clients and makes any database connection fail the test.
### Results on 30 December
- Browser passed browsing, keyword and semantic search, Lock during search, wrong-key rejection, Insights and automatic Lock after a 401.
- API passed public ping, missing and wrong keys on all eight protected routes, valid session check, cache headers and disabled /docs.
- TestClient warned about its HTTP client dependency. No dependency was installed. Review compatibility when pinning server versions.
### What these checks leave open
The two tests exercise each side separately. They do not verify the Vite proxy, a real database, model output or AWS. The local Git exclusions now cover .dump and .pem files. The deployment log can be tracked while the private PDF stays ignored.

## 14. The AWS release sequence
**PLANNED  /  No AWS changes made**
The earlier notes describe a running API on EC2 and an associated Elastic IP. Treat those as historical observations until rechecked. The frontend is ready for further integration testing locally.
### 1. Confirm access and recovery
The owner confirms root MFA. Verify the intended region, restricted SSH source and loopback database binding. Establish an encrypted backup and restore it in isolation before changing the live service. A running container does not prove the backup is usable.
### 2. Choose the encrypted path
```
Browser -- HTTPS --> CloudFront -- private access --> S3
                         |
                         +-- HTTPS --> origin proxy --> local API
```
This is a proposed revision to page 19. CloudFront terminates the browser connection and opens another to the origin. Plain HTTP there would expose the key and journal on that leg. Choose a certificate-backed origin or private access before opening ingress. Keep the API and database on loopback behind the proxy. No domain purchase or plan change has been approved.
### 3. Verify the backend before uploading the UI
**SERVER  /  Future checks after an approved release**
```
curl -i http://127.0.0.1:8000/api/ping
curl -i http://127.0.0.1:8000/api/session
```
Expect 200 and 401 respectively. A 404 on session suggests an older release or wrong path. A connection failure calls for checking service health. Leave the firewall unchanged. Verify a valid key privately without putting it into a command or log.
### 4. Publish and verify
Use private S3 with origin access control. Route /api/* to the encrypted API origin, preserve the path and key header, and disable API caching. Address sensitive search terms in URLs and logs before release. Repeat the Lock and wrong-key tests with synthetic data. If they fail, revert to the last compatible release and keep access restricted.
**For each future AWS change**
Record where it ran, the setting or command, why it matters, observed result, verification and rollback. Keep planned work separate and omit identifiers, keys and personal text.

## 15. Restoring SSH access
**LAPTOP + AWS CONSOLE  /  Verified 30 December 2026**
The Sydney instance reverie-server was running with 3/3 checks passed. SSH still timed out. The instance had kept its Elastic IP, but our internet connection had a different public IPv4 address. The firewall was still checking for the old one.
### 1. Find the address AWS sees
```
curl.exe -4 -fsS https://checkip.amazonaws.com
```
Run this in PowerShell on the laptop. The -4 option selects IPv4. The other flags hide the progress meter and report errors. Compare the answer with the source in the instance's Security tab. Use a fresh result on every occasion.
### 2. Replace the existing source
In EC2 in Sydney, select reverie-server, then Security and the attached security group. Choose Edit inbound rules. On the existing SSH row choose My IP. Check the address against the laptop result before choosing Save rules.
```
Inbound rule     Before                 After
SSH / TCP 22     <previous-ip>/32      <current-ip>/32
```
A /32 fixes all 32 bits, allowing one IPv4 address. My IP records a snapshot. If the router receives another address, the rule stays the same. AWS confirmed the update and showed one inbound rule with the same rule ID. The old source was removed.
### 3. Verify SSH from the laptop
```
ssh -o StrictHostKeyChecking=yes -i "$HOME\.ssh\<key-name>.pem" ubuntu@<server-ip>
```
The saved host key verifies the server. The private key proves who is connecting. SSH succeeded after the rule change. A timeout happens before key verification. A shell syntax error after login came from PowerShell stripping quotes. We simplified the checks and ran them again.
**Recovery**
If the wrong address is saved, use the console to correct that same row. Restore the previous /32 only if it is still yours. Keep one trusted source and never open SSH to the entire internet.

## 16. Checking the running server
**SERVER  /  Read-only checks at 17:43 UTC, 30 December 2026**
A successful SSH login proves we can reach the operating system. The checks below answer separate questions about the services, database and HTTP routes.
### Are the processes running?
```
systemctl is-active reverie-api docker
systemctl is-enabled reverie-api
docker ps --format '{{.Names}}:{{.Status}}'
docker exec cjis-db-1 pg_isready -U postgres -d cjis
```
Both services reported active. The API was enabled for startup. Docker reported cjis-db-1 up for seven weeks. PostgreSQL accepted connections. pg_isready checks readiness without selecting journal rows. These checks do not establish backup integrity or data completeness.
### Which interfaces accept connections?
```
ss -ltn | grep -e :5432 -e :8000
```
ss lists listening TCP sockets using numeric ports. Read the local address column. The database listened on 127.0.0.1:5432 and Uvicorn on 127.0.0.1:8000. Both are reachable from the server itself. Opening SSH did not expose either application port.
### Does the API respond and enforce authentication?
```
git -C ~/cjis rev-parse --short HEAD
base=http://127.0.0.1:8000/api
curl -i "$base/ping"
for path in session 'entries?limit=1'; do
  curl -sS -o /dev/null -w '%{http_code}\\n' "$base/$path"
done
```
- Ping returned 200 and status ok. The HTTP process answered.
- Entries returned 401 without a key. The loop discards response bodies and prints only HTTP status codes.
- Session returned 404. The checkout was at 1229e75. The new session route exists locally and has yet to reach EC2.
**Release checkpoint**
Deploy the matching backend first. Expect 401 without a key and 200 with a valid key on /api/session before publishing the new frontend. No deployment, restart or authenticated journal request occurred.

## 17. From the laptop to GitHub
**LAPTOP  /  Release 3576b3b  /  30 December 2026**
Three different tools handled this release. Codex Computer Use used an MCP tool to operate Chrome. Git transferred source code. SSH ran commands on the Ubuntu server. Each used its own existing authentication.
### How the SSH rule was changed
For the recovery on page 23, Computer Use read the controls in the signed-in AWS Console, opened the attached security group, selected My IP on the existing SSH row and clicked Save rules. The console submitted the change under the signed-in AWS identity. We checked the success message and the single saved /32. This required no AWS CLI credentials on the laptop.
### What we checked before publishing
The laptop and server were both on main at 1229e75. EC2 had no pending changes. Python compilation, the offline production build and both synthetic tests on page 21 passed again. The test client emitted a dependency deprecation warning.
```
git status --short
git check-ignore .env Reverie.json example.sql example.dump example.pem
git diff --cached --stat
git diff --cached --check
```
Status shows pending changes. check-ignore confirms the exclusions. We staged eight files by name with git add, including the authentication code, UI, Vite proxy, CSS, ignore rules and two tests. The last two commands inspect what will go into the commit. We removed trailing blank lines from the tests and repeated the whitespace check.
### Commit locally, then publish
```
git commit -m "Validate the API key before showing journal data and clear private state on lock"
git push origin main
git ls-remote origin refs/heads/main
```
The commit recorded a snapshot on the laptop. The push updated GitHub. The final command independently confirmed the remote revision. GitHub reported a move to reefister/Reverie. The old cjis URL redirected successfully. Existing remote settings were left alone.
**Privacy**
Keep PDFs with real addresses local. The public deployment guide uses placeholders. A separate documentation commit records the results after the code release.

## 18. Deploying the backend and proving it works
**SERVER  /  Verified 30 December 2026 at 17:47 UTC**
The 404 on page 24 was the baseline. The new route was still missing from the running Python process. We checked the branch, clean working tree and restart permission before changing it.
```
cd ~/cjis
git fetch origin main
git rev-parse FETCH_HEAD
git merge --ff-only FETCH_HEAD
sudo -n systemctl restart reverie-api
systemctl is-active reverie-api docker
```
Fetch downloads the commit without changing the working files. We compared the full fetched ID with GitHub and stopped the script on any mismatch. The fast-forward advanced main from 1229e75 to 3576b3b without a merge commit. Restarting the API loads the new Python code. Both services reported active. Docker and PostgreSQL stayed running.
### Why ping alone is insufficient
Ping returned 200. That proves the process responds. To test authentication we sent three GET requests to /api/session on 127.0.0.1:8000 using Python on EC2. The existing key stayed in the server process memory during the check. We printed only status and cache information.
```
X-API-Key header       HTTP    Cache-Control    Meaning
Absent                 401     no-store         Rejected
Random wrong value     401     no-store         Rejected
Configured key         200     no-store         Authenticated
```
The final JSON matched {"authenticated": true}. This checks the key without requesting entries. The endpoint creates no persistent server session. Each protected request must still supply the header.
### Recovery and scope
If verification fails, hold the frontend release. Check service state and the deployed revision. For a code regression, review and revert the offending commit on the laptop, rerun tests, push and repeat the verified deployment. No rollback was required.
**Release boundary**
The browser build was tested locally. Publishing to S3 and configuring encrypted origin access remain separate work. The documentation-only follow-up needs no API restart.

## 2026-12-31 release follow-up

The backend and frontend POST migration were deployed and verified through CloudFront. CloudFront accepts its full HTTP method group for /api/*; Caddy limits the forwarded methods to GET, HEAD, OPTIONS and POST. API caching remains disabled. The static release uploaded hashed assets before index.html, then invalidated only / and /index.html.

Database migration is executed from the project root with python -m database.migrate. A pre-migration encrypted backup succeeded. The migration ran twice on EC2 without reducing aggregate feature counts. The disposable integration test verified two ingestion runs with synthetic entries and mocked providers. Backfill remains deferred.
