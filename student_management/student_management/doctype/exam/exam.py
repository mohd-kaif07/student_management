# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt



import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today


class Exam(Document):

    def validate(self):
        self.validate_exam_name()
        self.validate_exam_code()
        self.check_duplicate_exam_code()
        self.validate_exam_dates()
        self.validate_exam_status()
        self.prevent_status_and_type_edit()

    # 1. Exam Name Formatting
    def validate_exam_name(self):
        if self.exam_name:
            self.exam_name = self.exam_name.strip().title()

    # 2. Exam Code Formatting
    def validate_exam_code(self):
        if self.exam_code:
            self.exam_code = self.exam_code.strip().upper()

    # 3. Duplicate Exam Code
    def check_duplicate_exam_code(self):
        if not self.exam_code:
            return

        existing_exam = frappe.db.exists(
            "Exam",
            {
                "exam_code": self.exam_code,
                "name": ["!=", self.name]
            }
        )

        if existing_exam:
            frappe.throw(
                "This Exam Code is already registered!"
            )

    # 4. Start Date and End Date Validation
    def validate_exam_dates(self):

        if not self.start_date or not self.end_date:
            return

        if getdate(self.start_date) != getdate(today()):
            frappe.throw(
                "Start Date must be today's date only!"
            )

        if getdate(self.end_date) != getdate(today()):
            frappe.throw(
                "End Date must be today's date only!"
            )

        if getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(
                "End Date cannot be before Start Date!"
            )

    # 5. Exam Status Validation
    def validate_exam_status(self):

        allowed_status = [
            "Draft",
            "Scheduled",
            "Ongoing",
            "Completed",
            "Cancelled"
        ]

        if self.exam_status not in allowed_status:
            frappe.throw(
                "Invalid Exam Status selected!"
            )

    # 6. Prevent Exam Status and Exam Type Editing
    def prevent_status_and_type_edit(self):

        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        if self.exam_status != previous_doc.exam_status:
            frappe.throw(
                "Exam Status cannot be changed after saving!"
            )

        if self.exame_type != previous_doc.exame_type:
            frappe.throw(
                "Exam Type cannot be changed after saving!"
            )
