# nurcy.com website

Static marketing site for Nurcy. Separate from the pilot web app (`../healhome-web`).

- Edit text/links in `build.py` (CONFIG at the top: store links, emails, grievance officer).
- Styles: `src/assets/site.css` · Scripts: `src/assets/site.js` · Form mailer: `src/send.php`.
- Build: `python3 build.py` → upload everything inside `dist/` (including `.htaccess`) to Hostinger `public_html`.
- Legal pages are generated from the app's legal texts migration, so rebuild after those change.

When the apps are live: set `play_live` / `appstore_live` to True (and `appstore_url`), rebuild, upload.
Forms email `form_to` and `form_copy_to`; `form_from` must be a mailbox on nurcy.com in Hostinger.
