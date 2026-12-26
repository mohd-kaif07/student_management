# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today, flt


class Enrollment(Document):

    def validate(self):
        self.set_enrollment_date()
        self.validate_enrollment_date()
        self.validate_student()
        self.validate_course()
        self.fetch_course_details()
        self.validate_teacher()
        self.validate_discount()
        self.calculate_final_fees()
        self.validate_enrollment_status()
        self.validate_cancellation_reason()
        self.validate_enrollment_change()
        self.validate_duplicate_enrollment()

    # 1. Set Enrollment Date
    def set_enrollment_date(self):
        if not self.enrollment_date:
            self.enrollment_date = today()

    # 2. Enrollment Date Validation
    def validate_enrollment_date(self):
        if getdate(self.enrollment_date) > getdate(today()):
            frappe.throw("Enrollment Date cannot be in the future!")

    # 3. Student Validation
    def validate_student(self):
        if not self.student:
            frappe.throw("Please select a Student!")

        student_status = frappe.db.get_value(
            "Student",
            self.student,
            "student_status"
        )

        if student_status is None:
            frappe.throw("Selected Student does not exist!")

        if student_status != "Active":
            frappe.throw("Only Active Students can be enrolled!")

    # 4. Course Validation
    def validate_course(self):
        if not self.course:
            frappe.throw("Please select a Course!")

        course_status = frappe.db.get_value(
            "Course",
            self.course,
            "course_status"
        )

        if course_status is None:
            frappe.throw("Selected Course does not exist!")

        if course_status != "Active":
            frappe.throw("Only Active Courses can be selected!")

    # 5. Fetch Course Fees and Teacher
    def fetch_course_details(self):
        course_details = frappe.db.get_value(
            "Course",
            self.course,
            ["course_fees", "teacher"],
            as_dict=True
        )

        if not course_details:
            frappe.throw("Course details could not be found!")

        self.course_fees = flt(course_details.course_fees)
        self.teacher = course_details.teacher

    # 6. Teacher Validation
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
            frappe.throw("Only Active Teachers can be assigned!")

    # 7. Discount Validation
    def validate_discount(self):
        if self.discount is None:
            frappe.throw("Discount is required!")

        self.discount = flt(self.discount)

        if self.discount < 0:
            frappe.throw("Discount cannot be negative!")

        if self.discount > self.course_fees:
            frappe.throw("Discount cannot be greater than Course Fees!")


    # 8. Calculate Final Fees
    def calculate_final_fees(self):
        self.final_fees = max(
            0,
            self.course_fees - self.discount
        )

        # Initialize payment details for new Enrollment
        if self.is_new():
            self.total_paid = 0
            self.remaining_amount = self.final_fees


    # 9. Enrollment Status Validation
    def validate_enrollment_status(self):
        allowed_statuses = ["Active", "Completed", "Cancelled"]

        if self.enrollment_status not in allowed_statuses:
            frappe.throw("Please select a valid Enrollment Status!")

        if self.is_new():
            if self.enrollment_status != "Active":
                frappe.throw(
                    "New Enrollment must have Active status!"
                )
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        previous_status = previous_doc.enrollment_status

        # Completed and Cancelled are final statuses
        if previous_status in ["Completed", "Cancelled"]:
            if self.enrollment_status != previous_status:
                frappe.throw(
                    "Completed or Cancelled Enrollment "
                    "cannot be reactivated or changed!"
                )

        # Active Enrollment status cannot be manually changed
        if (
            previous_status == "Active"
            and self.enrollment_status == "Completed"
        ):
            frappe.throw(
                "Enrollment can only be Completed "
                "after full fee payment!"
            )

    # 10. Cancellation Reason Validation
    def validate_cancellation_reason(self):
        if self.enrollment_status == "Cancelled":
            if (
                not self.cancellation_reason
                or not self.cancellation_reason.strip()
            ):
                frappe.throw(
                    "Cancellation Reason is required "
                    "when Enrollment is Cancelled!"
                )
        elif self.cancellation_reason:
            self.cancellation_reason = None

    # 11. Prevent Changing Student or Course
    def validate_enrollment_change(self):
        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        if previous_doc.student != self.student:
            frappe.throw(
                "Student cannot be changed after creating Enrollment!"
            )

        if previous_doc.course != self.course:
            frappe.throw(
                "Course cannot be changed after creating Enrollment!"
            )

    # 12. Duplicate Active Enrollment Validation
    def validate_duplicate_enrollment(self):
        if self.enrollment_status != "Active":
            return

        existing_enrollment = frappe.db.exists(
            "Enrollment",
            {
                "student": self.student,
                "course": self.course,
                "enrollment_status": "Active",
                "name": ["!=", self.name or ""]
            }
        )

        if existing_enrollment:
            frappe.throw(
                "This Student already has an Active "
                "Enrollment in this Course!"
            )
