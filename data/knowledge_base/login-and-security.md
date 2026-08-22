# Login and Security

## Resetting your password
Go to the sign-in page and click "Forgot password". Enter your account email and we
send a reset link that is valid for 60 minutes. If the email does not arrive within a
few minutes, check spam and confirm you are using the address you signed up with.
Support agents can trigger a reset email on your behalf but can never see or set your
password.

## Account lockout
After five failed sign-in attempts the account is locked for 30 minutes to prevent
brute-force attacks. The lock clears automatically; there is nothing to do but wait or
reset the password, which also clears the lock immediately.

## Two-factor authentication (2FA)
Enable 2FA under Settings → Security. We support authenticator apps (TOTP) and, on the
Business plan, hardware security keys. Save your backup codes when you enable 2FA — if
you lose your device and your backup codes, an admin on your workspace must verify your
identity before support can reset 2FA.

## Single sign-on (SSO)
Business-plan workspaces can enforce SAML SSO. Once SSO is enforced, password login is
disabled for members and access is controlled entirely by your identity provider.

## Suspicious activity
If you see a sign-in you do not recognize, reset your password immediately and review
active sessions under Settings → Security → Sessions, where you can revoke any session.
