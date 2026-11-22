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
1. Clone the repository and navigate to the project root folder:
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/helpdesk-lite.git
   cd helpdesk-lite