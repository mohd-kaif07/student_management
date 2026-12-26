# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import re

import frappe
from frappe.model.document import Document


class Course(Document):

    def validate(self):
        self.validate_course_name()
        self.validate_course_code()
        self.check_duplicate_course_code()
        self.validate_duration()
        self.validate_course_fees()
        self.validate_course_status()
        self.validate_teacher()
        self.validate_description()

    # 1. Course Name Formatting
    def validate_course_name(self):
        if self.course_name:
            self.course_name = self.course_name.strip().title()

    # 2. Course Code Formatting
    def validate_course_code(self):
        if self.course_code:
            self.course_code = self.course_code.strip().upper()

            if not re.fullmatch(r"[A-Z0-9_-]+", self.course_code):
                frappe.throw(
                    "Course Code can contain only letters, numbers, hyphens and underscores!"
                )

    # 3. Duplicate Course Code Validation
    def check_duplicate_course_code(self):
        if not self.course_code:
            return

        existing_course = frappe.db.sql("""
            SELECT name
            FROM `tabCourse`
            WHERE UPPER(TRIM(course_code)) = %s
            AND name != %s
            LIMIT 1
        """, (self.course_code, self.name or ""))

        if existing_course:
            frappe.throw("This Course Code is already registered!")

    # 4. Course Duration Validation
    def validate_duration(self):
        if self.duration_months is not None:
            if self.duration_months < 1 or self.duration_months > 60:
                frappe.throw(
                    "Course Duration must be between 1 and 60 months!"
                )

    # 5. Course Fees Validation
    def validate_course_fees(self):
        if self.course_fees is not None:
            if self.course_fees <= 0:
                frappe.throw("Course Fees must be greater than zero!")

    # 6. Course Status Validation
    def validate_course_status(self):
        if self.course_status != "Active":
            frappe.throw("Only Active Courses can be saved!")

    # 7. Teacher Validation
    def validate_teacher(self):
        if not self.teacher:
            return

        teacher_status = frappe.db.get_value(
            "Teacher",
            self.teacher,
            "teacher_status"
        )

        if teacher_status is None:
            frappe.throw("Selected Teacher does not exist!")

        if teacher_status != "Active":
            frappe.throw(
                "Inactive Teacher cannot be assigned to a Course!"
            )

    # 8. Description Formatting
    def validate_description(self):
        if self.description:
            self.description = self.description.strip()
