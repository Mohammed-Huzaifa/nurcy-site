# nurcy.com website

Static marketing site for Nurcy. Separate from the pilot web app (`../healhome-web`).

- Edit text/links in `build.py` (CONFIG at the top: store links, emails, grievance officer).
- Styles: `src/assets/site.css` · Scripts: `src/assets/site.js` · Form mailer: `src/send.php`.
- Build: `python3 build.py` → `dist/`.
- Legal pages come from `legal/*.md`. When the app's legal texts change: `python3 build.py --sync-legal`.

## Hosting
- **Vercel (current):** import the repo; `vercel.json` sets the build. Forms use `api/send.js` (Resend).
  Env vars: `RESEND_API_KEY` (required), `FORM_TO` (comma list), `FORM_FROM` (after verifying nurcy.com in Resend).
- **Hostinger:** set `"host": "hostinger"` in CONFIG, build, upload `dist/` (incl. `.htaccess`) to `public_html`. Forms use `send.php`.

When the apps are live: set `play_live` / `appstore_live` to True (and `appstore_url`), rebuild, upload.
Forms email `form_to` and `form_copy_to`; `form_from` must be a mailbox on nurcy.com in Hostinger.
