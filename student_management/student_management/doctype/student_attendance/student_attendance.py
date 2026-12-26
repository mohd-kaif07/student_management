# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today


class Studentattendance(Document):

    def validate(self):

        # Prevent editing saved Attendance
        if not self.is_new():
            frappe.throw(
                "Saved Attendance cannot be edited!"
            )

        self.validate_enrollment()
        self.validate_student()
        self.validate_attendance_date()
        self.validate_duplicate_attendance()

    def validate_enrollment(self):

        enrollment = frappe.db.get_value(
            "Enrollment",
            self.enrollment,
            ["student", "enrollment_status"],
            as_dict=True
        )

        if not enrollment:
            frappe.throw("Invalid Enrollment selected!")

        if enrollment.enrollment_status != "Active":
            frappe.throw("Only Active Enrollment can be selected!")

    def validate_student(self):

        enrollment_student = frappe.db.get_value(
            "Enrollment",
            self.enrollment,
            "student"
        )

        if self.student != enrollment_student:
            frappe.throw(
                "Selected Student does not match Enrollment Student!"
            )

    def validate_attendance_date(self):

        if getdate(self.attendance_date) != getdate(today()):
            frappe.throw(
                "Only today's Attendance Date is allowed!"
            )

    def validate_duplicate_attendance(self):

        existing_records = frappe.get_all(
            "Student attendance",
            filters={
                "enrollment": self.enrollment,
                "attendance_date": self.attendance_date,
                "name": ["!=", self.name]
            },
            fields=["name"],
            limit=1,
            ignore_permissions=True
        )

        if existing_records:
            frappe.throw(
                "Attendance already exists for this Enrollment on this Date!"
            )