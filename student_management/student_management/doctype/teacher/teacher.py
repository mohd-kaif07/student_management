# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import re

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today


class Teacher(Document):

    def validate(self):
        self.validate_teacher_name()
        self.validate_phone_number()
        self.check_duplicate_phone_number()
        self.validate_email()
        self.validate_subject()
        self.validate_joining_date()
        self.validate_teacher_status()
        self.validate_notes()

    # 1. Teacher Name Formatting
    def validate_teacher_name(self):
        if self.teacher_name:
            self.teacher_name = self.teacher_name.strip().title()

    # 2. Phone Number Validation
    def validate_phone_number(self):
        if not self.phone_number:
            return

        self.phone_number = str(self.phone_number).strip()

        if not re.fullmatch(r"[0-9]{10}", self.phone_number):
            frappe.throw("Phone Number must contain exactly 10 digits!")

    # 3. Duplicate Phone Number Validation
    def check_duplicate_phone_number(self):
        if not self.phone_number:
            return

        existing_phone = frappe.db.sql("""
            SELECT name
            FROM `tabTeacher`
            WHERE phone_number = %s
            AND name != %s
            LIMIT 1
        """, (self.phone_number, self.name or ""))

        if existing_phone:
            frappe.throw("This Teacher phone number is already registered!")

    # 4. Email Validation
    def validate_email(self):
        if not self.email:
            return

        self.email = self.email.strip().lower()

        if not re.fullmatch(
            r"[a-z0-9._%+-]+@gmail\.com",
            self.email
        ):
            frappe.throw("Please enter a valid Email Address!")

    # 5. Subject Formatting
    def validate_subject(self):
        if self.subject:
            self.subject = self.subject.strip().title()

    # 6. Joining Date Validation
    def validate_joining_date(self):
        if not self.joining_date:
            frappe.throw("Joining Date is required!")

        if getdate(self.joining_date) > getdate(today()):
            frappe.throw("Joining Date cannot be in the future!")

    # 7. Teacher Status Validation
    def validate_teacher_status(self):
        if self.teacher_status != "Active":
            frappe.throw("Only Active Teachers can be saved!")

    # 8. Notes Formatting
    def validate_notes(self):
        if self.notes:
            self.notes = self.notes.strip()
