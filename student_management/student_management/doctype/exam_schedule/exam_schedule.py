# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document
from frappe.utils import getdate, get_time
from datetime import datetime, timedelta, date


class ExamSchedule(Document):

    def validate(self):
        self.validate_subject()
        self.validate_exam()
        self.validate_exam_date()
        self.set_automatic_end_time()
        self.validate_marks()
        self.validate_duplicate_subject()
        self.prevent_locked_fields_edit()

    # 1. Subject Formatting
    def validate_subject(self):
        if self.subject:
            self.subject = self.subject.strip().title()

    # 2. Exam Validation
    def validate_exam(self):
        if not self.exam:
            frappe.throw("Please select an Exam!")

        if not frappe.db.exists("Exam", self.exam):
            frappe.throw("Invalid Exam selected!")

    # 3. Exam Date Validation
    def validate_exam_date(self):
        exam = frappe.db.get_value(
            "Exam",
            self.exam,
            ["start_date", "end_date"],
            as_dict=True
        )

        if not exam:
            frappe.throw("Exam record not found!")

        if (
            getdate(self.exam_date) < getdate(exam.start_date)
            or getdate(self.exam_date) > getdate(exam.end_date)
        ):
            frappe.throw(
                "Exam Date must be within the Exam Start and End Dates!"
            )

    # 4. Automatically Set End Time After 3 Hours
    def set_automatic_end_time(self):

        # Calculate End Time only for new records
        if not self.is_new():
            return

        if not self.start_time:
            frappe.throw("Please select Start Time!")

        start_time = get_time(self.start_time)

        start_datetime = datetime.combine(
            date.today(),
            start_time
        )

        end_datetime = start_datetime + timedelta(hours=3)

        self.end_time = end_datetime.time()

    # 5. Marks Validation
    def validate_marks(self):

        if self.maximum_marks is None or self.passing_marks is None:
            return

        if self.maximum_marks <= 0:
            frappe.throw(
                "Maximum Marks must be greater than 0!"
            )

        if self.passing_marks < 0:
            frappe.throw(
                "Passing Marks cannot be negative!"
            )

        if self.passing_marks > self.maximum_marks:
            frappe.throw(
                "Passing Marks cannot exceed Maximum Marks!"
            )

    # 6. Duplicate Subject in Same Exam
    def validate_duplicate_subject(self):

        if not self.exam or not self.subject:
            return

        existing = frappe.db.exists(
            "Exam Schedule",
            {
                "exam": self.exam,
                "subject": self.subject,
                "name": ["!=", self.name]
            }
        )

        if existing:
            frappe.throw(
                "This Subject is already scheduled for this Exam!"
            )

    # 7. Prevent Editing Locked Fields After First Save
    def prevent_locked_fields_edit(self):

        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        locked_fields = {
            "subject": "Subject",
            "room_number": "Room Number",
            "passing_marks": "Passing Marks",
            "maximum_marks": "Maximum Marks"
        }

        for fieldname, label in locked_fields.items():

            if self.get(fieldname) != previous_doc.get(fieldname):
                frappe.throw(
                    f"{label} cannot be changed after saving!"
                )

        # Compare Start Time safely
        old_start = (
            get_time(previous_doc.start_time).strftime("%H:%M:%S")
            if previous_doc.start_time else None
        )

        new_start = (
            get_time(self.start_time).strftime("%H:%M:%S")
            if self.start_time else None
        )

        if old_start != new_start:
            frappe.throw(
                "Start Time cannot be changed after saving!"
            )

        # Compare End Time safely
        old_end = (
            get_time(previous_doc.end_time).strftime("%H:%M:%S")
            if previous_doc.end_time else None
        )

        new_end = (
            get_time(self.end_time).strftime("%H:%M:%S")
            if self.end_time else None
        )

        if old_end != new_end:
            frappe.throw(
                "End Time cannot be changed after saving!"
            )
