## Live Deployment
- **Deployment Link:** https://loreweaver-kbid.onrender.com

## Test Accounts
| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin** | `system_admin` | `sfairabatch555a` |
| **Creator** | `Seraph` | `AnTu7GUQfe3sL_Q ` |

## Deployment Steps Followed (Render + Supabase)
1. Provisioned a hosted PostgreSQL database on **Supabase** and obtained the Transaction Pooler credentials (`DB_HOST`, `DB_PORT=6543`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`).
2. Installed `gunicorn` (production WSGI server) and `whitenoise` (static file serving) and updated `requirements.txt`.
3. Configured `loreweaver_core/settings.py` to load `SECRET_KEY`, `DEBUG`, and database credentials from environment variables, and dynamically populate `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` using `RENDER_EXTERNAL_HOSTNAME`.
4. Enabled `WhiteNoiseMiddleware` and configured `STATIC_ROOT` with `CompressedStaticFilesStorage`.
5. Connected the public GitHub repository (`main` branch) to a **Render Web Service** with:
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate`
   - **Start Command:** `gunicorn loreweaver_core.wsgi:application`
6. Added all required environment variables (`SECRET_KEY`, `DEBUG=False`, and Supabase DB credentials) directly in the Render dashboard.
7. Verified HTTPS access, static assets, custom 404/500 pages, role-based dashboards, and all LoreWeaver features in an incognito browser window.