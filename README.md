# FLM Banking Application

A terminal-based banking application that stores users, accounts, and transactions in MySQL.

## Windows setup

From the repository root in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with the connection settings for your local MySQL server. Keep `.env` private; it is ignored by Git. New-user registration does not require email OTP. Password reset still uses email OTP; configure `SENDERMAIL` with the Gmail address used to send the code and `MAILPASS` with a Google App Password for that account (not the normal Gmail password). Google requires 2-Step Verification to create an App Password; generate one in the Google Account Security settings.

The configured database defaults to `flm_bms` on `localhost:3306` using the `root` MySQL user. The database must exist, and its tables must match `FLM_Banking/com/repo/table_creation`. That script describes the expected schema; only execute its table creation statements when setting up a fresh database. Do not drop or recreate tables containing data.

## Run

From the repository root, with the virtual environment active:

```powershell
python -m FLM_Banking.com.app
```

## Tests

```powershell
python -m pytest
```

The security unit tests do not connect to MySQL. Database-backed workflows require a correctly configured local `flm_bms` database and are not run as part of those unit tests.

## Password storage and recovery

New passwords use PBKDF2-HMAC-SHA256 with a cryptographically random salt. Existing SHA-256 password records remain verifiable and are upgraded after a successful login, so this change does not require clearing or rewriting user records in advance. Five consecutive failed logins lock the account; a successful password reset through the existing date-of-birth and email OTP checks clears that counter.
