# FreshCart Grocers — Staff Portal (Task 1)

A local training application for an access-control review. **All staff and order records are generated sample data. Do not connect this lab to a real company system or use real personal data.**

## Technology
- Python 3
- Flask
- SQLite
- HTML and CSS
- Git and GitHub

## Setup (Windows PowerShell)

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, use Command Prompt:
```cmd
venv\Scripts\activate.bat
```
Or run the environment's Python directly:
```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in your browser. The SQLite database and sample records are created automatically the first time the app starts.

## Local demonstration accounts

| Username | Password | Role |
|---|---|---|
| admin | AdminDemo123! | admin |
| manager | ManagerDemo123! | manager |
| cashier | CashierDemo123! | cashier |

These are public demo credentials for a local coursework lab only. Never reuse them or deploy them to a public server.

## Roles and permissions map

| Page / action | Admin | Manager | Cashier |
|---|---:|---:|---:|
| Dashboard | View | View | View |
| Staff list | View | View | Denied |
| Add staff record | Allowed | Denied | Denied |
| Orders list | View | View | View |
| Update order status | Allowed | Allowed | Denied |
| Manage roles | Not implemented in Task 1 | Not implemented | Not implemented |

Task 1 implements the role checks on the server for the pages and actions listed above. Hiding a navigation link is not treated as a security control by itself.

## Pages
- `/login` — login form
- `/dashboard` — signed-in landing page
- `/staff` — admin and manager staff view
- `/staff/add` — admin-only sample staff creation (POST)
- `/orders` — all signed-in roles can view sample orders
- `/orders/<id>/status` — admin/manager order status update (POST)
- `/logout` — ends the local session (POST)

## Database
`freshcart.db` is generated locally and excluded from Git by `.gitignore`. Passwords are stored as Werkzeug password hashes, not plain text. SQL statements use placeholders for user-provided values.

## Manual verification checklist
1. Sign in as each of the three accounts.
2. Confirm each account sees the dashboard and orders.
3. Confirm admin and manager can view `/staff`, while cashier receives HTTP 403.
4. Confirm only admin sees and can submit the Add Staff form.
5. Confirm admin and manager can update an order status; cashier cannot.
6. Log out and confirm protected pages redirect to login.
7. Record the results in your Task 1 submission note.

## GitHub submission

```bash
git init
git add .
git commit -m "Complete FreshCart Task 1 lab portal"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/freshcart-access-control-review.git
git push -u origin main
```

Create the repository on GitHub first, then replace `YOUR-USERNAME` with your GitHub username.

## Security and scope notes
This is a learning lab, not a production-ready application. Before any real deployment, configure a strong secret key using an environment variable, add CSRF protection, HTTPS, secure cookie settings, rate limiting, robust account management, logging, and production deployment settings. Task 2 should test only this local sample application.

## Task 2: Access Control and Security Testing

### 1. Test Results

Six initial role-based access control test cases were executed.

| Test ID | Test Name | Method | Expected Status | Actual Status | Data Returned | Result |
|---|---|---|---|---|---|---|
| T2-01 | Cashier to Staff | GET | 403 | 403 | No | PASS |
| T2-02 | Cashier to Orders | GET | 200 | 200 | Yes | PASS |
| T2-03 | Cashier to Update Order Status | POST | 403 | 403 | No | PASS |
| T2-04 | Manager to Staff List | GET | 200 | 200 | Yes | PASS |
| T2-05 | Manager to Update Order Status | POST | 200 | 200 | Yes | PASS |
| T2-06 | Anonymous to Orders | GET | 302 | 302 | No | PASS |

### 2. Testing Summary

- Total test cases: 6
- Passed: 6
- Failed: 0
- Pass rate: 100%

### 3. Additional Security Findings

**F-01: IDOR**
- No individual order access route or user ownership field was identified.
- IDOR vulnerability was not confirmed.
- Further testing is required.

**F-02: Privilege Escalation**
- Cashier attempted to access the admin-only staff-add function.
- Access was denied with HTTP 403.
- No privilege escalation was confirmed in this test.

**F-03 — Session Invalidation After Logout**

- Original Finding: Old session cookie remained valid after logout.
- Remediation: Session version validation was implemented. Logout now increments the user's session version.
- Retest: Old session cookie was rejected after logout (HTTP 302).
- Retest Result: PASS
- **Status: Fixed and Successfully Retested**

### 4. Secret Key Configuration

- The Flask secret key is loaded through the `SECRET_KEY` environment variable.
- No hardcoded secret key is used in `app.py`.
- A randomly generated secret key was configured permanently in the Windows user environment.
- Secret key configuration was successfully verified.
- The secret key was rotated after session cookie exposure.

**Status: Configured and Verified**

### 5. Evidence
All test evidence screenshots are saved in the `evidence/` folder, including:

- T2-01.png to T2-06.png
- F01_idor_check.png
- F02_privilege_test.png
- F03_logout_test.png
- F03_session_reuse.png
- F03_retest_PASS.png

### 6. Conclusion

Additional security improvements were implemented:

- Secret key configuration through an environment variable.
- Session cookie protection using HttpOnly and SameSite=Lax.
- Secret key rotation after cookie exposure.
- Flask debug mode disabled.
- `.gitignore` added to exclude environment files, Python cache, virtual environments, and local database files.

The application was tested successfully after these changes.

## Secret Key Security

- Flask secret key is loaded through an environment variable.
- The secret key is not hardcoded in app.py.
- SESSION_COOKIE_HTTPONLY is enabled.
- SESSION_COOKIE_SAMESITE is set to Lax.
- Secret key configuration was tested successfully.

### Session Cookie Verification

- Session cookie successfully generated.
- HttpOnly attribute verified.
- SameSite=Lax attribute verified.
- Secret key rotated after cookie exposure.
- Login tested successfully after key rotation.

Evidence: evidence/session_cookie_security.png

### Evidence
Screenshot: `evidence/secret_key_configured.png`

## Flask Debug Mode Security

- Flask debug mode has been disabled.
- Application is configured with `debug=False`.
- This reduces the risk of exposing sensitive debugging information.


