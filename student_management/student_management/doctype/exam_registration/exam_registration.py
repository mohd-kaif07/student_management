# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today


class ExamRegistration(Document):

    def validate(self):
        self.validate_student()
        self.validate_exam()
        self.validate_registration_date()
        self.validate_registration_status()
        self.validate_duplicate_registration()
        self.prevent_locked_fields_edit()

    # 1. Student Validation
    def validate_student(self):

        if not self.student:
            frappe.throw("Please select a Student!")

        student = frappe.db.get_value(
            "Student",
            self.student,
            ["student_name", "student_status"],
            as_dict=True
        )

        if not student:
            frappe.throw("Invalid Student selected!")

        if student.student_status != "Active":
            frappe.throw(
                "Only Active Students can register for an Exam!"
            )

    # 2. Exam Validation
    def validate_exam(self):

        if not self.exam:
            frappe.throw("Please select an Exam!")

        exam = frappe.db.get_value(
            "Exam",
            self.exam,
            ["exam_status", "start_date", "end_date"],
            as_dict=True
        )

        if not exam:
            frappe.throw("Invalid Exam selected!")

        if exam.exam_status in ["Cancelled", "Completed"]:
            frappe.throw(
                "Registration is not allowed for Cancelled or Completed Exams!"
            )

    # 3. Registration Date Validation
    def validate_registration_date(self):

        if not self.registration_date:
            frappe.throw("Please select Registration Date!")

        if getdate(self.registration_date) > getdate(today()):
            frappe.throw(
                "Registration Date cannot be in the future!"
            )

    # 4. Registration Status Validation
    def validate_registration_status(self):

        allowed_status = [
            "Registered",
            "Approved",
            "Rejected",
            "Cancelled"
        ]

        if self.registration_status not in allowed_status:
            frappe.throw(
                "Invalid Registration Status selected!"
            )

    # 5. Duplicate Registration Validation
    def validate_duplicate_registration(self):

        if not self.student or not self.exam:
            return

        existing = frappe.db.exists(
            "Exam Registration",
            {
                "student": self.student,
                "exam": self.exam,
                "name": ["!=", self.name],
                "registration_status": ["!=", "Cancelled"]
            }
        )

        if existing:
            frappe.throw(
                "This Student is already registered for this Exam!"
            )

    # 6. Prevent Editing Locked Fields After First Save
    def prevent_locked_fields_edit(self):

        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        # Registration Date Comparison
        old_date = (
            getdate(previous_doc.registration_date)
            if previous_doc.registration_date else None
        )

        new_date = (
            getdate(self.registration_date)
            if self.registration_date else None
        )

        if old_date != new_date:
            frappe.throw(
                "Registration Date cannot be changed after saving!"
            )

        # Other Locked Fields
        locked_fields = {
            "registration_status": "Registration Status",
            "student": "Student",
            "exam": "Exam"
        }

        for fieldname, label in locked_fields.items():

            if self.get(fieldname) != previous_doc.get(fieldname):
                frappe.throw(
                    f"{label} cannot be changed after saving!"
                )
