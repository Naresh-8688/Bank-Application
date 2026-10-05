import hashlib
import unittest
from unittest.mock import patch

from FLM_Banking.com.service import user_security, user_service
from FLM_Banking.com.service import mail_operations


class PasswordHashTests(unittest.TestCase):
    def test_new_hash_verifies_only_correct_password(self):
        salt = "a" * 32
        stored_hash = user_security.hash_password_with_salt(salt, "correct horse")

        self.assertTrue(stored_hash.startswith("pbkdf2_sha256$600000$"))
        self.assertEqual(
            user_security.verify_password(salt, "correct horse", stored_hash),
            (True, False),
        )
        self.assertEqual(
            user_security.verify_password(salt, "wrong", stored_hash),
            (False, False),
        )

    def test_legacy_hash_verifies_and_is_marked_for_upgrade(self):
        salt = "12345"
        password = "legacy password"
        stored_hash = hashlib.sha256((salt + password).encode()).hexdigest()

        self.assertEqual(
            user_security.verify_password(salt, password, stored_hash),
            (True, True),
        )
        self.assertEqual(
            user_security.verify_password(salt, "incorrect", stored_hash),
            (False, True),
        )

    def test_malformed_pbkdf2_hash_is_rejected(self):
        self.assertEqual(
            user_security.verify_password("salt", "password", "pbkdf2_sha256$bad$hash"),
            (False, False),
        )


class LoginSecurityTests(unittest.TestCase):
    def _user_row(self, salt, password_hash, failed_attempts=0):
        return (1, "Test", "User", "user@example.com", "01/01/1990",
                salt, password_hash, failed_attempts, None)

    @patch.object(user_service, "update_last_login_by_email")
    @patch.object(user_service, "update_data")
    @patch.object(user_service, "fetch_data")
    @patch.object(user_service, "fetch_column_data", return_value=["user@example.com"])
    @patch("builtins.input", return_value="old password")
    def test_successful_legacy_login_upgrades_hash(
        self, _input, _emails, fetch_data, update_data, _update_last_login
    ):
        salt = "12345"
        old_hash = hashlib.sha256((salt + "old password").encode()).hexdigest()
        fetch_data.return_value = [self._user_row(salt, old_hash)]

        self.assertTrue(user_service.login("user@example.com"))

        migration = next(
            call for call in update_data.call_args_list
            if "password" in call.kwargs["values"]
        )
        values = migration.kwargs["values"]
        self.assertNotEqual(values["salt"], salt)
        self.assertTrue(values["password"].startswith("pbkdf2_sha256$"))

    @patch.object(user_service, "update_data")
    @patch.object(user_service, "fetch_data")
    @patch.object(user_service, "fetch_column_data", return_value=["user@example.com"])
    @patch("builtins.input")
    def test_locked_user_is_rejected_before_password_prompt(
        self, prompt, _emails, fetch_data, update_data
    ):
        fetch_data.return_value = [self._user_row("salt", "hash", failed_attempts=5)]

        self.assertFalse(user_service.login("user@example.com"))

        prompt.assert_not_called()
        update_data.assert_not_called()

    @patch.object(user_service, "update_data")
    @patch.object(user_service, "fetch_data")
    @patch.object(user_service, "fetch_column_data", return_value=["user@example.com"])
    @patch("builtins.input", return_value="incorrect")
    def test_fifth_failed_login_reaches_lockout_threshold(
        self, _prompt, _emails, fetch_data, update_data
    ):
        salt = "12345"
        old_hash = hashlib.sha256((salt + "old password").encode()).hexdigest()
        fetch_data.return_value = [
            self._user_row(salt, old_hash, failed_attempts=4)
        ]

        self.assertFalse(user_service.login("user@example.com"))

        update_data.assert_called_once_with(
            "flm_users",
            values={"failedcountattempts": 5},
            conditions={"email": "user@example.com"},
        )

    @patch.object(user_service, "passwordValidation", return_value=("new-salt", "new-hash"))
    @patch.object(user_service, "mailOtpVerification", return_value=True)
    @patch.object(user_service, "dateValidation", return_value="01/01/1990")
    @patch.object(user_service, "update_data")
    @patch.object(user_service, "fetch_data")
    @patch("builtins.input", return_value="user@example.com")
    def test_password_reset_clears_failed_login_lockout(
        self, _prompt, fetch_data, update_data, _date, _otp, _password
    ):
        fetch_data.return_value = [
            self._user_row("old-salt", "old-hash", failed_attempts=5)
        ]

        self.assertTrue(user_service.forgotPassword())

        update_data.assert_called_once_with(
            "flm_users",
            values={
                "password": "new-hash",
                "salt": "new-salt",
                "failedcountattempts": 0,
            },
            conditions={"email": "user@example.com"},
        )


class OtpEmailTests(unittest.TestCase):
    @patch.object(mail_operations.smtplib, "SMTP_SSL")
    @patch.object(mail_operations, "otp_gen", return_value=123456)
    @patch.object(mail_operations, "MAILPASS", "configured-app-password")
    @patch.object(mail_operations, "SENDERMAIL", "bank@example.com")
    @patch("builtins.input")
    def test_gmail_auth_failure_is_reported_without_crashing(
        self, prompt, _otp, smtp_ssl
    ):
        smtp_ssl.side_effect = mail_operations.smtplib.SMTPAuthenticationError(
            535, b"Bad credentials"
        )

        self.assertFalse(mail_operations.mailOtpVerification("user@example.com"))

        prompt.assert_not_called()

    @patch.object(mail_operations.smtplib, "SMTP")
    @patch.object(mail_operations.smtplib, "SMTP_SSL")
    @patch.object(mail_operations, "otp_gen", return_value=123456)
    @patch.object(mail_operations, "MAILPASS", "configured-app-password")
    @patch.object(mail_operations, "SENDERMAIL", "bank@example.com")
    @patch("builtins.input", return_value="123456")
    def test_smtp_disconnect_on_ssl_port_falls_back_to_starttls(
        self, _prompt, _otp, smtp_ssl, smtp
    ):
        smtp_ssl.side_effect = mail_operations.smtplib.SMTPServerDisconnected(
            "connection closed"
        )

        self.assertTrue(mail_operations.mailOtpVerification("user@example.com"))

        smtp.assert_called_once_with("smtp.gmail.com", 587, timeout=20)
        smtp.return_value.starttls.assert_called_once()
        smtp.return_value.login.assert_called_once_with(
            "bank@example.com", "configured-app-password"
        )
        smtp.return_value.sendmail.assert_called_once()

    @patch.object(mail_operations.smtplib, "SMTP")
    @patch.object(mail_operations.smtplib, "SMTP_SSL")
    @patch.object(mail_operations, "otp_gen", return_value=123456)
    @patch.object(mail_operations, "MAILPASS", "configured-app-password")
    @patch.object(mail_operations, "SENDERMAIL", "bank@example.com")
    @patch("builtins.input")
    def test_failure_on_both_smtp_ports_returns_false(
        self, prompt, _otp, smtp_ssl, smtp
    ):
        smtp_ssl.side_effect = mail_operations.smtplib.SMTPServerDisconnected(
            "connection closed"
        )
        smtp.return_value.starttls.side_effect = (
            mail_operations.smtplib.SMTPServerDisconnected("connection closed")
        )

        self.assertFalse(mail_operations.mailOtpVerification("user@example.com"))

        prompt.assert_not_called()
        smtp.return_value.sendmail.assert_not_called()

    @patch.object(user_service, "passwordValidation", return_value=("salt", "hash"))
    @patch.object(user_service, "emailValidation", return_value="user@example.com")
    @patch.object(user_service, "mobileNumValidation", return_value="1234567890")
    @patch.object(user_service, "dateValidation", return_value="01/01/1990")
    @patch.object(user_service, "genderValidation", return_value="m")
    @patch.object(user_service, "uniqueAccNum", return_value=True)
    @patch.object(user_service, "fetch_data", return_value=[(1,)])
    @patch.object(user_service, "insert_data")
    @patch(
        "builtins.input",
        side_effect=["Naresh", "Juttiga", "112233665544", "10000"],
    )
    @patch.object(user_service, "mailOtpVerification")
    def test_registration_completes_without_email_otp(
        self, mail_otp, _prompt, insert_data, _fetch_data, _unique_account,
        _gender, _dob, _mobile, _email, _password
    ):
        result = user_service.CreateAccount().accountCreation()

        self.assertTrue(result)
        mail_otp.assert_not_called()
        self.assertEqual(insert_data.call_count, 2)


if __name__ == "__main__":
    unittest.main()
