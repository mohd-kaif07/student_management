# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt



# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import re
import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today
from frappe.model.naming import make_autoname


class Student(Document):

    def validate(self):
        self.set_roll_number()
        self.validate_student_name()
        self.validate_student_city()
        self.check_duplicate_student_name()
        self.validate_age()
        self.validate_phone_number()
        self.check_duplicate_phone_number()
        self.validate_email()
        self.check_duplicate_email()
        self.set_admission_date()
        self.validate_admission_date()
        self.validate_student_status()
        self.validate_user_account()

    # 1. Automatic Roll Number Generation
    def set_roll_number(self):
        if not self.roll_number:
            self.roll_number = make_autoname("STU-ROLL-.####")

    # 2. Student Name Formatting
    def validate_student_name(self):
        if self.student_name:
            self.student_name = self.student_name.strip().title()

    # 3. City Formatting
    def validate_student_city(self):
        if self.city:
            self.city = self.city.strip().title()

    # 4. Duplicate Student Name Validation
    def check_duplicate_student_name(self):
        if not self.student_name:
            return

        existing_student = frappe.db.sql("""
            SELECT name
            FROM `tabStudent`
            WHERE LOWER(TRIM(student_name)) = LOWER(TRIM(%s))
            AND name != %s
            LIMIT 1
        """, (self.student_name, self.name or ""))

        if existing_student:
            frappe.throw(
                "This Student Name is already registered!"
            )

    # 5. Age Validation
    def validate_age(self):
        if self.age is not None:
            if self.age < 5 or self.age > 100:
                frappe.throw(
                    "Student Age must be between 5 and 100!"
                )

    # 6. Phone Number Validation
    def validate_phone_number(self):
        if not self.phone_number:
            return

        self.phone_number = str(self.phone_number).strip()

        if not re.fullmatch(r"[0-9]{10}", self.phone_number):
            frappe.throw(
                "Phone Number must contain exactly 10 digits!"
            )

    # 7. Duplicate Phone Number Validation
    def check_duplicate_phone_number(self):
        if not self.phone_number:
            return

        existing_phone = frappe.db.sql("""
            SELECT name
            FROM `tabStudent`
            WHERE phone_number = %s
            AND name != %s
            LIMIT 1
        """, (self.phone_number, self.name or ""))

        if existing_phone:
            frappe.throw(
                "This phone number is already registered!"
            )

    # 8. Gmail Validation
    def validate_email(self):
        if not self.email:
            return

        self.email = self.email.strip().lower()

        if not re.fullmatch(
            r"[a-z0-9._%+-]+@gmail\.com",
            self.email
        ):
            frappe.throw(
                "Only @gmail.com email addresses are allowed!"
            )

    # 9. Duplicate Email Validation
    def check_duplicate_email(self):
        if not self.email:
            return

        existing_email = frappe.db.sql("""
            SELECT name
            FROM `tabStudent`
            WHERE LOWER(TRIM(email)) = LOWER(TRIM(%s))
            AND name != %s
            LIMIT 1
        """, (self.email, self.name or ""))

        if existing_email:
            frappe.throw(
                "This Email is already registered!"
            )

    # 10. Automatic Admission Date
    def set_admission_date(self):
        if not self.admission_date:
            self.admission_date = today()

    # 11. Admission Date Must Be Today
    def validate_admission_date(self):
        if getdate(self.admission_date) != getdate(today()):
            frappe.throw(
                "Admission Date must be today's date only!"
            )

    # 12. Student Status Validation
    def validate_student_status(self):

        if self.is_new():
            if self.student_status != "Active":
                frappe.throw(
                    "New Student Status must be Active!"
                )
            return

        previous_doc = self.get_doc_before_save()

        if previous_doc:
            if self.student_status != previous_doc.student_status:
                frappe.throw(
                    "Student Status cannot be changed manually. "
                    "It will update automatically after full fee payment!"
                )

    # 13. Protect Student User Account
    def validate_user_account(self):

        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if previous_doc:
            if self.user_account != previous_doc.user_account:
                frappe.throw(
                    "Student User Account cannot be changed!"
                )

    # 14. Create Student User Account Automatically
    def after_insert(self):
        self.create_student_user()

    def create_student_user(self):

        if self.user_account:
            return

        if not self.email:
            frappe.throw(
                "Student Email is required to create a login account!"
            )

        existing_user = frappe.db.exists("User", self.email)

        if existing_user:
            frappe.throw(
                "A User account already exists with this email. "
                "Please use a different email address."
            )

        user = frappe.new_doc("User")
        user.email = self.email
        user.first_name = self.student_name
        user.enabled = 1
        user.user_type = "Website User"
        user.send_welcome_email = 1

        user.insert(ignore_permissions=True)

        self.db_set(
            "user_account",
            user.name,
            update_modified=False
        )
