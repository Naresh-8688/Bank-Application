import hashlib
import hmac

PASSWORD_HASH_SCHEME = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 600_000


def hash_password_with_salt(salt, password):
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        str(salt).encode("utf-8"),
        PASSWORD_HASH_ITERATIONS,
    ).hex()
    return f"{PASSWORD_HASH_SCHEME}${PASSWORD_HASH_ITERATIONS}${digest}"


def verify_password(salt, password, stored_hash):
    if stored_hash.startswith(f"{PASSWORD_HASH_SCHEME}$"):
        try:
            scheme, iterations_text, expected_digest = stored_hash.split("$", 2)
            iterations = int(iterations_text)
        except (ValueError, AttributeError):
            return False, False

        if scheme != PASSWORD_HASH_SCHEME or not 1 <= iterations <= 1_000_000:
            return False, False

        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            str(salt).encode("utf-8"),
            iterations,
        ).hex()
        return hmac.compare_digest(actual_digest, expected_digest), False

    legacy_digest = hashlib.sha256(
        (str(salt) + password).encode("utf-8")
    ).hexdigest()
    return hmac.compare_digest(legacy_digest, stored_hash), True
