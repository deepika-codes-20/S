# SheDefender Authentication Deployment Note

SheDefender authentication now uses simple email + password authentication.

## Authentication

Registration:
- Name
- Email
- Phone
- Password
- No OTP
- No email verification
- No authentication email is sent

Login:
- Email
- Password
- Existing JWT/session flow remains in use.

## Roles

- USER
- COMMUNITY_RESPONDER
- ADMIN

Role-based authorization remains enforced by the backend.

## Responder accounts

Administrators create responder accounts with a password and then approve the responder. The responder signs in with the provided email and password.

## Administrator bootstrap

The first Admin is created with `backend/bootstrap_admin.py`. The script no longer sends an email verification code.

## Email services

Authentication does not require:
- Gmail SMTP
- Resend
- Brevo
- Any email API

The existing email service is retained only for separate SOS/emergency notification functionality.
