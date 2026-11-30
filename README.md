# Helpdesk Lite — Secure Enterprise IT Ticketing Portal

## 1. Project Title and Overview
Helpdesk Lite is a multi-tiered enterprise web application built with Python and Flask that enables employees to submit and track IT support tickets while allowing IT Administrators to triage, update statuses, and remove resolved records. The primary security focus is enforcing defense-in-depth and strict Separation of Duties across authentication, role-based access control (RBAC), input validation, and database persistence to mitigate OWASP Top 10 risks.

## 2. Features and Security Objectives
* **Multi-Role Authentication & Credential Hardening:** Dedicated `/login` and `/register` routes enforcing regex password complexity (8–128 characters with at least one letter, one digit, and one special character), salted PBKDF2-SHA256 hashing, and 5-attempt IP login rate-limiting.
* **Separation of Duties CRUD Lifecycle:** Employees can create tickets, view/search their own tickets, and edit their issue descriptions (`EditDescriptionForm`). IT Admins have global read/search access, update only ticket statuses (`UpdateStatusForm`) with read-only employee descriptions, and delete closed tickets.
* **SQL Injection & XSS Prevention:** Combines SQLAlchemy ORM parameterized queries with Jinja2 contextual HTML auto-escaping.
* **CSRF, Headers & Session Hardening:** Protects all POST requests with cryptographic CSRF tokens, sets `X-Frame-Options: DENY` and `X-Content-Type-Options: nosniff` headers, and enforces `HttpOnly`, `SameSite=Lax` session cookies with a 30-minute timeout.
* **IDOR & Privilege Enforcement:** Verifies record ownership (`ticket.user_id == current_user.id`) and admin roles (`@admin_required`) on the server before returning or modifying any ticket resource.
* **Security Audit Logging & Error Suppression:** Records authentication events, lockouts, access violations, and deletions in `security_audit.log` while rendering custom 403, 404, and 500 error pages (`debug=False`).

## 3. Project Structure
* `app.py`: Main controller, HTTP routes, RBAC decorators, rate-limiting logic, security headers, error handlers, and audit logging.
* `models.py`: Database storage layer defining the `User` and `Ticket` relational schemas via SQLAlchemy ORM.
* `forms.py`: Server-side input validation schemas, lookahead regex validators, and role-separated update forms (`EditDescriptionForm` and `UpdateStatusForm`).
* `templates/`: Presentation view layer containing Jinja2 HTML templates (`base.html`, `login.html`, `register.html`, `dashboard.html`, `edit_ticket.html`, and `error.html`).
* `requirements.txt`: Pinned Python dependencies required to run and test the application.

## 4. Setup and Installation Instructions

### Prerequisites
* Python 3.11 or higher
* `pip` and `git`

### Step-by-Step Local Installation

1. **Clone the repository and navigate to the project root folder:**
   ```bash
   git clone [https://github.com/Activesamu3l/helpdesk-lite.git](https://github.com/Activesamu3l/helpdesk-lite.git)
   cd helpdesk-lite
   ```

2. **Create and activate a virtual environment:**
   * **macOS / Linux:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   * **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure application settings:**
   Set a secure random `SECRET_KEY` environment variable used by Flask to sign session cookies and CSRF tokens (if omitted, the application falls back to a local development key defined in `app.py`):
   * **macOS / Linux:**
     ```bash
     export SECRET_KEY="replace-with-a-strong-random-key"
     ```
   * **Windows (PowerShell):**
     ```powershell
     $env:SECRET_KEY="replace-with-a-strong-random-key"
     ```

5. **Launch the application locally:**
   ```bash
   python app.py
   ```
   On first launch, the application automatically initialises the local SQLite database and seeds the demonstration accounts (`admin`, `alice`, and `bob`).

6. **Access the portal:**
   Open a browser and navigate to `http://127.0.0.1:5000`.

---

## 5. Usage Guidelines

### Pre-Seeded Demo Accounts
Upon first launch, the application automatically initializes the SQLite database with three accounts for testing role-based workflows:
* **IT Administrator:** `admin` / `AdminPass123!`
* **Standard Employees:** `alice` / `Employee123!` and `bob` / `Employee123!`

### Navigating the Application
1. **Registration (`/register`):** New employees can create an account using an alphanumeric username (`3–50` characters) and a password (`8–128` characters) containing at least one letter, one number, and one special character. Self-registered accounts are strictly assigned the `employee` role.
2. **Authentication (`/login`):** Sign in with an existing account. Five consecutive failed login attempts from the same IP address trigger a 5-minute lockout (`HTTP 429`).
3. **Employee Dashboard (`/`):** Employees can submit new support tickets via the left-hand form, search their own tickets by title in ascending ID order, and click **View/Edit** to update their issue description while ticket status remains read-only.
4. **IT Admin Dashboard (`/`):** Admins view a full-width queue of all enterprise tickets (ticket creation is disabled for Admins to enforce Separation of Duties). Admins can search all records, click **Manage Status** to update triage progress (`Open`, `In Progress`, `Resolved`) while viewing the employee's description as read-only, or click **Delete** to permanently remove a ticket.

---

## 6. Security Improvements

Helpdesk Lite incorporates defense-in-depth controls across the presentation, controller, and storage layers to mitigate OWASP Top 10 vulnerabilities:

* **Credential Hardening & Brute-Force Defense:** Enforces lookahead regex password complexity during registration, stores passwords exclusively as salted `PBKDF2-SHA256` hashes (`salt_length=16`) via Werkzeug, and throttles authentication endpoints with a 5-attempt IP lockout.
* **RBAC, IDOR & Separation of Duties:** Prevents horizontal privilege escalation (IDOR) via server-side ownership validation (`ticket.user_id != current_user.id`) and blocks vertical privilege escalation using a custom `@admin_required` decorator. Splitting updates into `EditDescriptionForm` (Employee) and `UpdateStatusForm` (Admin) eliminates mass assignment and preserves non-repudiation.
* **SQL Injection & XSS Mitigation:** Replaces raw SQL queries with SQLAlchemy ORM parameterized queries (including `.ilike()` search filters) and relies on Jinja2 contextual HTML auto-escaping to render malicious script payloads as inert text.
* **Session, CSRF & Header Hardening:** Enforces cryptographic Flask-WTF CSRF tokens on all state-changing `POST` requests, sets `HttpOnly` and `SameSite=Lax` flags with a 30-minute session timeout, and injects `X-Frame-Options: DENY` and `X-Content-Type-Options: nosniff` HTTP response headers.
* **Error Suppression & Security Auditing:** Runs with `debug=False` and custom `403`, `404`, and `500` error pages to prevent stack trace disclosure, while writing authentication failures, lockouts, RBAC/IDOR violations, status updates, and deletions to `security_audit.log`.

---

## 7. Testing Process

Security verification combined automated **Static Application Security Testing (SAST)** with manual **Dynamic Application Security Testing (DAST)** and functional CRUD validation:

* **Functional Testing:** Verified end-to-end registration, login, scoped ticket creation/reading/updating for Employees, and global search/status triage/deletion for IT Admins.
* **Static Application Security Testing (SAST — PyCQA Bandit):** Executed `bandit -r . -x ./venv` across `app.py`, `models.py`, and `forms.py` (263 lines scanned, 0 `#nosec` exclusions, 0 skipped files).
  * *Summary of Findings:* Reported **0 High**, **0 Medium**, and **0 Low** severity issues (`No issues identified`). Because pattern-based static analysis did not flag the local demo seed credentials passed to `set_password()` or the fallback development `SECRET_KEY` in `os.environ.get()`, SAST was paired with manual configuration review and Burp Suite DAST.
* **Dynamic Application Security Testing (DAST — Burp Suite Community Edition):** Used Burp Proxy, Repeater, and Intruder against `http://127.0.0.1:5000` to validate three core security areas:
  1. *Access Control & Separation of Duties:* Replaying `GET /ticket/2` and `POST /ticket/2/delete` with `alice`'s cookie returned `403 Forbidden` and logged `IDOR_BLOCKED`/`RBAC_VIOLATION`. Appending `&status=Resolved` as an employee or `&description=Tampered` as an admin was ignored by the role-split forms.
  2. *Injection & Input Validation:* Submitting `' OR 1=1 --` in login/search fields yielded zero unauthorized records; `<script>alert(1)</script>` in ticket descriptions rendered safely as HTML entities (`&lt;script&gt;`); weak passwords without special characters were rejected on `/register`.
  3. *CSRF & Rate Limiting:* Tampering with `csrf_token` in Burp Repeater returned `400 Bad Request`; sending six consecutive invalid logins triggered `429 Too Many Requests` and logged `LOCKOUT_BLOCKED`.

---

## 8. Contributions and References

### Individual Contributions
* Designed the three-tier architecture, relational database schema, Data Flow Diagram (DFD), and STRIDE threat model.
* Implemented all Flask route controllers, SQLAlchemy models, role-separated Flask-WTF validation schemas, IP rate-limiting, security response headers, custom error handlers, and audit logging.
* Conducted functional testing, Bandit SAST scans, and Burp Suite DAST verification.

### Frameworks, Libraries, and References
* **Flask & Werkzeug Security** (Pallets Projects) — Web micro-framework, routing, Jinja2 auto-escaping, and PBKDF2-SHA256 password hashing.
* **Flask-SQLAlchemy & SQLite** — Relational storage layer and parameterized ORM querying.
* **Flask-Login** — Server-side user session management and route protection.
* **Flask-WTF & WTForms** — Server-side input validation and cryptographic CSRF protection.
* **Bootstrap 5** — Responsive front-end UI styling.
* **PyCQA Bandit & PortSwigger Burp Suite Community Edition** — Static (SAST) and dynamic (DAST) security testing tools.
* **Security Standards Referenced:** OWASP Top 10:2025, NIST SP 800-63B-4 (Digital Identity Guidelines), and Microsoft Security Development Lifecycle (SDL / STRIDE).