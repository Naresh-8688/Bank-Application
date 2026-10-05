from random import randint
import secrets
import time
from FLM_Banking.com.service.validations import *
from FLM_Banking.com.service.mail_operations import *
from FLM_Banking.com.service.user_security import *

class CreateAccount:
    def accountCreation(self):

        # collecting user details
        self.fname = input("Please Enter your First Name: ")
        self.lname = input("Please Enter your Last Name: ")
        self.name = self.fname + self.lname
        self.gender = genderValidation()
        self.dob = dateValidation()
        self.mobileNo = mobileNumValidation()
        self.aadhar = input("Please Enter your 12 digit AAdhar Number: ")
        self.email = emailValidation()
        self.salt,self.password = passwordValidation()
        self.initialDeposit = int(input("Enter Initial deposit (>1000): "))
        #self.balance = self.initialDeposit()

        print("[+] Creating your account...")
        while 1:
            # generating a new random account number
            self.accountNumber = randint(100000, 999999)
            print("[+] Account Created, Your Account Number is: " + str(self.accountNumber))
            print()

            # checking whether generated account number is unique or not, if not regenerate account number
            if uniqueAccNum(self.accountNumber):
                break

        # inserting user details into database, table flm_users
        insert_data('flm_users', first_name=self.fname, last_name=self.lname, email=self.email, dob=self.dob,
                    salt=self.salt, password=self.password)


        # fetching userId of the new user created
        self.userId = fetch_data('flm_users', email=self.email)

        # inserting account info into database, table flm_accounts for new user created
        insert_data('flm_accounts', user_id=self.userId[0][0], account_number=self.accountNumber, balance=self.initialDeposit, is_active=True)

        return True



def login(user_mail):
    while True:
        if user_mail in fetch_column_data('flm_users', 'email'):
            db_data = fetch_data('flm_users', email=user_mail)
            failedLoginAttempts = db_data[0][7]
            db_salt = db_data[0][5]
            db_password = db_data[0][6]

            if failedLoginAttempts >= MAX_LOGIN_ATTEMPTS:
                print("[-] Maximum Login Attempts Reached.. Account Locked...")
                print()
                return False

            user_password = input("Password: ")
            print()
            is_valid, needs_rehash = verify_password(
                db_salt, user_password, db_password
            )

            if is_valid:
                if needs_rehash:
                    new_salt = secrets.token_hex(16)
                    new_hash = hash_password_with_salt(new_salt, user_password)
                    update_data(
                        'flm_users',
                        values={'salt': new_salt, 'password': new_hash},
                        conditions={'email': user_mail},
                    )

                update_data(
                    'flm_users',
                    values={'failedcountattempts': 0},
                    conditions={'email': user_mail},
                )
                last_login_date = db_data[0][8]
                print("[+] last login date and time: " + str(last_login_date))
                print()
                update_last_login_by_email(user_mail)
                print("[+] Login Successful.. Please select operation to perform from below menu...")
                print()
                return True

            failedLoginAttempts += 1
            update_data(
                'flm_users',
                values={'failedcountattempts': failedLoginAttempts},
                conditions={'email': user_mail},
            )
            return False

        else:
            print("[-] Invalid Mail id, Please try again..")
            return False



def forgotPassword():

    # taking user_mail id as input
    user_mail = input("Enter Mail Id: ")
    try:

        # fetching user data row from flm_users table based on user_mail
        db_data = fetch_data('flm_users', email=user_mail)

        # extracting user dob from user data row fetched
        db_dob = db_data[0][4]

        # taking dob from user for further validation
        user_dob = dateValidation()

        # checking database_dob with user_dob entered
        if user_dob == str(db_dob):

            # verifying again with OTP to change password
            if mailOtpVerification(user_mail):

                # allowing user again to create new password
                updated_salt,updated_password = passwordValidation()

                # updating new password, salt into user database in flm_users table based on user_mail
                update_data(
                    'flm_users',
                    values={
                        'password': updated_password,
                        'salt': updated_salt,
                        'failedcountattempts': 0,
                    },
                    conditions={'email': user_mail},
                )

                return True
            else:
                print("[-] OTP Verification failed, Please try again...")
                return False
        else:
            print("[-] DOB Verification failed, Please try again...")
            return False

    except:
        return False
