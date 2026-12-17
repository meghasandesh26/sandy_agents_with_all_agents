# AgriAgent email-login update

This update changes the portal from the old Farmer ID + PIN login to Supabase email + password authentication. Phone OTP/login and recovery-code login are not used by the updated portal. The old database columns are intentionally retained so existing records are not deleted.

## Files updated
- `auth_app.py`: wide Streamlit portal with email login, registration, forgot-password and reset-password screens.
- `utils/authentication.py`: Supabase email/password authentication and recovery-link handling.
- `utils/supabase_client.py`: uses the Supabase publishable/anon key rather than a service-role secret.
- `requirements.txt`: includes project dependencies.
- `.env.example`: safe environment-variable template.
- `setup/supabase_email_auth_setup.sql`: profile-table fields and row-level security policies.

## 1. Configure the local environment
1. In the project folder, create a file named `.env` by copying `.env.example`.
2. Set `SUPABASE_URL` to the Project URL from Supabase.
3. Set `SUPABASE_ANON_KEY` to the project's publishable/anon key. Do not paste a `service_role` or secret key here.
4. Set `APP_URL=http://localhost:8501` for local testing.
5. Add your existing `GROQ_API_KEY` if you use the voice/LLM features.

## 2. Update the Python environment
Run these commands in the activated AgriAgent conda environment:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Supabase database and security
1. Back up the existing `farmer_profiles` table before changing database settings.
2. Open Supabase Dashboard → SQL Editor.
3. Review and run `setup/supabase_email_auth_setup.sql`.
4. Confirm that `farmer_profiles.id` is a UUID compatible with the Supabase Auth user's UUID. The app stores the Auth user ID in this field.
5. Confirm the table has no other mandatory columns without defaults. If it does, adjust the registration/profile insert before testing.
6. Ensure the RLS policies allow an authenticated user to read/insert/update only the row where `id = auth.uid()`.

## 4. Supabase Auth settings
1. Open Authentication → Providers → Email and enable email/password sign-in.
2. Choose whether email confirmation is required. If enabled, new users must confirm their email before logging in.
3. Open Authentication → URL Configuration.
4. Set the Site URL to the deployed app URL (for local testing, `http://localhost:8501`).
5. Add `http://localhost:8501/**` to the Redirect URLs for local testing. Add the deployed Streamlit URL as well when deployed.
6. In the email template for password recovery, retain the Supabase confirmation link variable and make sure the redirect target is accepted.
7. Set the email OTP/token expiry to `3600` seconds (60 minutes) in the available Auth email security settings. Supabase controls the expiry; the Python application cannot extend or override it.

## 5. Run the application

```bash
streamlit run auth_app.py
```

## Important migration note
The previous app stored Farmer ID/PIN credentials in `farmer_profiles`; those credentials are not Supabase Auth passwords. They cannot be converted into email/password accounts automatically. Existing farmers will need to create/activate a Supabase email account. To preserve their old profile data, an administrator must securely link the new Auth user UUID to the existing farmer row (or perform a verified migration). Do not delete old rows or PIN/recovery columns during this change.

## Password recovery callback
The app expects Supabase's PKCE recovery callback to return a `code` query parameter to `/?mode=reset`. If your Supabase project is configured for implicit-flow hash tokens instead, use the PKCE email template/flow and the allowed redirect URL above. Test a complete reset email in the deployed/local browser; do not assume the link works until the round trip is verified.

## Scope of this update
This stage implements email-based authentication and a wider portal shell. Automatic GPS location, village-name geocoding, satellite-map selection, image understanding, Supervisor Agent and Dynamic Orchestrator integration remain subsequent stages.
