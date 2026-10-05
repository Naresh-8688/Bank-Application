import smtplib
import ssl
from random import randint
from FLM_Banking.com.service.constants import *

# function that generates random number
def otp_gen():
    otp = randint(100000, 999999)
    return otp


# function that sends mail and verifies OTP
def mailOtpVerification(email):
    if not SENDERMAIL or not MAILPASS:
        print("Email OTP is not configured. Set SENDERMAIL and MAILPASS in .env.")
        return False

    otp = otp_gen()
    message = (
        "Welcome to FLM Bank, Trust Above all.\n"
        + "Your OTP number is: "
        + str(otp)
    )
    context = ssl.create_default_context()
    last_connection_error = None
    sent = False

    for port in (465, 587):
        server = None
        try:
            if port == 465:
                server = smtplib.SMTP_SSL(
                    "smtp.gmail.com",
                    port,
                    timeout=20,
                    context=context,
                )
            else:
                server = smtplib.SMTP("smtp.gmail.com", port, timeout=20)
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()

            server.login(SENDERMAIL, MAILPASS)
        except smtplib.SMTPAuthenticationError:
            print(
                "Gmail rejected the OTP credentials. Set SENDERMAIL to the "
                "sending Gmail account and MAILPASS to an App Password "
                "generated for that same account."
            )
            if server is not None:
                server.close()
            return False
        except (smtplib.SMTPServerDisconnected, OSError) as error:
            last_connection_error = error
            if server is not None:
                server.close()
            continue
        except smtplib.SMTPException as error:
            print(f"Gmail SMTP setup failed on port {port}: {error}")
            if server is not None:
                server.close()
            return False

        try:
            server.sendmail(SENDERMAIL, email, message)
        except (smtplib.SMTPException, OSError) as error:
            print(f"Connected to Gmail, but sending the OTP failed: {error}")
            server.close()
            return False
        else:
            server.close()
            sent = True
            break

    if not sent:
        if last_connection_error is not None:
            print(
                "Could not establish a Gmail SMTP connection on ports 465 or "
                "587. Check the network/firewall and try again."
            )
        return False

    print("OTP sent to: " + email)
    print()
    try:
        user_otp = int(input("Please enter OTP to continue: "))
    except ValueError:
        print("Invalid OTP. Enter the six-digit code from your email.")
        return False

    return user_otp == otp



# email = input("Enter email:")
#mailOtpVerification('gourusaikumar789@gmail.com')
