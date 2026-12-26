# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today


class StudentResult(Document):

    def validate(self):
        self.validate_student()
        self.validate_exam()
        self.validate_exam_registration()
        self.validate_result_date()
        self.validate_subject_marks()
        self.calculate_result()
        self.validate_result_status()
        self.validate_status_transition()
        self.check_duplicate_result()
        self.prevent_academic_data_edit()

    # ---------------------------------
    # Student Validation
    # ---------------------------------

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
            frappe.throw("Only Active Students can receive Results!")

    # ---------------------------------
    # Exam Validation
    # ---------------------------------

    def validate_exam(self):
        if not self.exam:
            frappe.throw("Please select an Exam!")

        exam = frappe.db.get_value(
            "Exam",
            self.exam,
            ["exam_status"],
            as_dict=True
        )

        if not exam:
            frappe.throw("Invalid Exam selected!")

        if exam.exam_status == "Cancelled":
            frappe.throw(
                "Result cannot be created for a Cancelled Exam!"
            )

    # ---------------------------------
    # Exam Registration Validation
    # ---------------------------------

    def validate_exam_registration(self):
        if not self.exam_registration:
            frappe.throw("Please select Exam Registration!")

        registration = frappe.db.get_value(
            "Exam Registration",
            self.exam_registration,
            ["student", "exam", "registration_status"],
            as_dict=True
        )

        if not registration:
            frappe.throw("Invalid Exam Registration!")

        if registration.student != self.student:
            frappe.throw(
                "Exam Registration belongs to another Student!"
            )

        if registration.exam != self.exam:
            frappe.throw(
                "Exam Registration belongs to another Exam!"
            )

        actual_status = str(
            registration.registration_status or ""
        ).strip().casefold()

        if actual_status != "approved":
            frappe.throw(
                "Only Approved Exam Registrations can have Results! "
                f"Current Status: '{registration.registration_status}'"
            )

    # ---------------------------------
    # Result Date Validation
    # ---------------------------------

    def validate_result_date(self):
        if not self.result_date:
            frappe.throw("Please select Result Date!")

        if getdate(self.result_date) > getdate(today()):
            frappe.throw("Result Date cannot be in the future!")

    # ---------------------------------
    # Subject Marks Validation
    # ---------------------------------

    def validate_subject_marks(self):
        if not self.subject_marks:
            frappe.throw("Please add at least one Subject!")

        seen_subjects = set()

        for row in self.subject_marks:

            if not row.subject:
                frappe.throw("Subject is required!")

            subject_key = row.subject.strip().casefold()

            if subject_key in seen_subjects:
                frappe.throw(
                    f"Duplicate Subject found: {row.subject}!"
                )

            seen_subjects.add(subject_key)

            if row.maximum_marks is None:
                frappe.throw(
                    f"Maximum Marks is required for {row.subject}!"
                )

            if row.passing_marks is None:
                frappe.throw(
                    f"Passing Marks is required for {row.subject}!"
                )

            if row.obtained_marks is None:
                frappe.throw(
                    f"Obtained Marks is required for {row.subject}!"
                )

            if row.maximum_marks <= 0:
                frappe.throw(
                    f"Maximum Marks must be greater than 0 for {row.subject}!"
                )

            if row.passing_marks < 0:
                frappe.throw(
                    f"Passing Marks cannot be negative for {row.subject}!"
                )

            if row.passing_marks > row.maximum_marks:
                frappe.throw(
                    f"Passing Marks cannot exceed Maximum Marks for {row.subject}!"
                )

            if row.obtained_marks < 0:
                frappe.throw(
                    f"Obtained Marks cannot be negative for {row.subject}!"
                )

            if row.obtained_marks > row.maximum_marks:
                frappe.throw(
                    f"Obtained Marks cannot exceed Maximum Marks for {row.subject}!"
                )

    # ---------------------------------
    # Grade Calculation
    # ---------------------------------

    def get_grade(self, percentage):
        if percentage >= 90:
            return "A+"
        elif percentage >= 80:
            return "A"
        elif percentage >= 70:
            return "B+"
        elif percentage >= 60:
            return "B"
        elif percentage >= 50:
            return "C+"
        elif percentage >= 40:
            return "C"
        else:
            return "D"

    # ---------------------------------
    # Calculate Subject and Overall Result
    # ---------------------------------

    def calculate_result(self):
        total_marks = 0
        obtained_marks = 0
        all_subjects_passed = True

        for row in self.subject_marks:

            subject_percentage = (
                row.obtained_marks / row.maximum_marks
            ) * 100

            row.grade = self.get_grade(subject_percentage)

            if row.obtained_marks >= row.passing_marks:
                row.subject_result = "Pass"
            else:
                row.subject_result = "Fail"
                all_subjects_passed = False

            total_marks += row.maximum_marks
            obtained_marks += row.obtained_marks

        if total_marks <= 0:
            frappe.throw(
                "Total Maximum Marks must be greater than 0!"
            )

        self.total_marks = total_marks
        self.obtained_marks = obtained_marks

        percentage = (obtained_marks / total_marks) * 100

        self.percentage = round(percentage, 2)
        self.grade = self.get_grade(percentage)

        if all_subjects_passed:
            self.overall_result = "Pass"
        else:
            self.overall_result = "Fail"

    # ---------------------------------
    # Result Status Validation
    # ---------------------------------

    def validate_result_status(self):
        allowed_status = [
            "Draft",
            "Under Review",
            "Approved",
            "Published"
        ]

        if not self.result_status:
            self.result_status = "Draft"

        if self.result_status not in allowed_status:
            frappe.throw("Invalid Result Status selected!")

        if self.overall_result == "Fail" and self.result_status in [
            "Approved",
            "Published"
        ]:
            frappe.throw(
                "Failed Results cannot be Approved or Published!"
            )

    # ---------------------------------
    # Status Transition
    # ---------------------------------

    def validate_status_transition(self):
        if self.is_new():
            if self.result_status != "Draft":
                frappe.throw(
                    "New Results must start with Draft Status!"
                )
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        allowed_transitions = {
            "Draft": ["Under Review"],
            "Under Review": ["Approved"],
            "Approved": ["Published"],
            "Published": []
        }

        old_status = previous_doc.result_status
        new_status = self.result_status

        if old_status == new_status:
            return

        if new_status not in allowed_transitions.get(old_status, []):
            frappe.throw(
                f"Invalid Status Change: {old_status} to {new_status}!"
            )

    # ---------------------------------
    # Duplicate Result Check
    # ---------------------------------

    def check_duplicate_result(self):
        existing = frappe.db.exists(
            "Student Result",
            {
                "student": self.student,
                "exam": self.exam,
                "name": ["!=", self.name]
            }
        )

        if existing:
            frappe.throw(
                "Result already exists for this Student and Exam!"
            )

    # ---------------------------------
    # Prevent Academic Data Editing
    # ---------------------------------

    def prevent_academic_data_edit(self):
        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        locked_fields = [
            "student",
            "exam",
            "exam_registration",
            "result_date",
            "total_marks",
            "obtained_marks",
            "percentage",
            "grade",
            "overall_result"
        ]

        for fieldname in locked_fields:

            old_value = previous_doc.get(fieldname)
            new_value = self.get(fieldname)

            if fieldname == "result_date":
                old_value = (
                    getdate(old_value) if old_value else None
                )
                new_value = (
                    getdate(new_value) if new_value else None
                )

            if old_value != new_value:
                frappe.throw(
                    f"{fieldname.replace('_', ' ').title()} "
                    "cannot be changed after saving!"
                )

        # Child rows cannot be added, deleted or edited.
        old_rows = [
            {
                "subject": row.subject,
                "maximum_marks": row.maximum_marks,
                "passing_marks": row.passing_marks,
                "obtained_marks": row.obtained_marks,
                "grade": row.grade,
                "subject_result": row.subject_result,
                "remarks": row.remarks
            }
            for row in previous_doc.subject_marks
        ]

        new_rows = [
            {
                "subject": row.subject,
                "maximum_marks": row.maximum_marks,
                "passing_marks": row.passing_marks,
                "obtained_marks": row.obtained_marks,
                "grade": row.grade,
                "subject_result": row.subject_result,
                "remarks": row.remarks
            }
            for row in self.subject_marks
        ]

        if old_rows != new_rows:
            frappe.throw(
                "Subject Marks cannot be added, deleted or changed after saving!"
            )
