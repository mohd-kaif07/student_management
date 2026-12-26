# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today, flt


class Feepayment(Document):

    def validate(self):
        self.set_payment_date()
        self.validate_enrollment()
        self.validate_paid_enrollment_edit()
        self.fetch_enrollment_details()
        self.validate_payment_date()
        self.validate_paid_amount()
        self.validate_payment_mode()
        self.validate_transaction_id()
        self.validate_enrollment_change()

    # 1. Set current date automatically
    def set_payment_date(self):
        if not self.payment_date:
            self.payment_date = today()

    # 2. Check Enrollment
    def validate_enrollment(self):
        if not self.enrollment:
            frappe.throw("Please select an Enrollment!")

        enrollment_details = frappe.db.get_value(
            "Enrollment",
            self.enrollment,
            ["student", "final_fees", "enrollment_status"],
            as_dict=True
        )

        if not enrollment_details:
            frappe.throw("Selected Enrollment does not exist!")

        if enrollment_details.enrollment_status != "Active":
            frappe.throw(
                "Payments are allowed only for Active Enrollments!"
            )

    # 3. Lock payment records after full payment
    def validate_paid_enrollment_edit(self):
        if self.is_new():
            return

        total_fees = flt(
            frappe.db.get_value(
                "Enrollment",
                self.enrollment,
                "final_fees"
            )
        )

        existing_payments = frappe.get_all(
            "Fee payment",
            filters={"enrollment": self.enrollment},
            pluck="paid_amount"
        )

        total_paid = sum(flt(amount) for amount in existing_payments)

        if total_fees > 0 and total_paid >= total_fees:
            frappe.throw(
                "This Enrollment is fully Paid. Payment records cannot be edited!"
            )

    # 4. Fetch Student and Total Fees
    def fetch_enrollment_details(self):
        enrollment_details = frappe.db.get_value(
            "Enrollment",
            self.enrollment,
            ["student", "final_fees"],
            as_dict=True
        )

        if not enrollment_details:
            frappe.throw("Enrollment details could not be found!")

        self.student = enrollment_details.student
        self.total_fees = flt(enrollment_details.final_fees)

    # 5. Validate Payment Date
    def validate_payment_date(self):
        if getdate(self.payment_date) > getdate(today()):
            frappe.throw("Payment Date cannot be in the future!")

    # 6. Validate Paid Amount and Calculate Totals
    def validate_paid_amount(self):
        if self.paid_amount is None or flt(self.paid_amount) <= 0:
            frappe.throw("Paid Amount must be greater than zero!")

        if self.total_fees <= 0:
            frappe.throw(
                "Enrollment Final Fees is zero. Please check the Enrollment!"
            )

        previous_payments = frappe.get_all(
            "Fee payment",
            filters={
                "enrollment": self.enrollment,
                "name": ["!=", self.name or ""]
            },
            pluck="paid_amount"
        )

        total_previous = sum(
            flt(amount) for amount in previous_payments
        )

        remaining_before_payment = self.total_fees - total_previous

        if flt(self.paid_amount) > remaining_before_payment:
            frappe.throw(
                f"Payment exceeds remaining amount. "
                f"Remaining amount is {max(0, remaining_before_payment)}"
            )

        self.total_paid = total_previous + flt(self.paid_amount)

        self.remaining_amount = max(
            0,
            self.total_fees - self.total_paid
        )

        if self.remaining_amount == 0:
            self.payment_status = "Paid"
        else:
            self.payment_status = "Partial"

    # 7. Validate Payment Mode
    def validate_payment_mode(self):
        allowed_modes = ["Cash", "UPI", "Bank Transfer", "Card"]

        if self.payment_mode not in allowed_modes:
            frappe.throw("Please select a valid Payment Mode!")

    # 8. Validate Transaction ID
    def validate_transaction_id(self):
        if self.payment_mode in ["UPI", "Bank Transfer"]:
            if not self.transaction_id or not self.transaction_id.strip():
                frappe.throw(
                    "Transaction ID is required for UPI and Bank Transfer!"
                )

        if self.transaction_id:
            self.transaction_id = self.transaction_id.strip()

    # 9. Enrollment cannot be changed after payment creation
    def validate_enrollment_change(self):
        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if previous_doc and previous_doc.enrollment != self.enrollment:
            frappe.throw(
                "Enrollment cannot be changed after creating a Payment!"
            )

    # 10. Recalculate payment records after saving
    def on_update(self):
        self.recalculate_payment_records()

    def recalculate_payment_records(self):

        payments = frappe.get_all(
            "Fee payment",
            filters={"enrollment": self.enrollment},
            fields=["name", "paid_amount", "payment_date", "creation"],
            order_by="payment_date asc, creation asc, name asc"
        )

        total_paid = 0
        total_fees = flt(self.total_fees)

        for payment in payments:
            total_paid += flt(payment.paid_amount)

            remaining_amount = max(
                0,
                total_fees - total_paid
            )

            if total_paid <= 0:
                payment_status = "Pending"
            elif remaining_amount == 0:
                payment_status = "Paid"
            else:
                payment_status = "Partial"

            frappe.db.set_value(
                "Fee payment",
                payment.name,
                {
                    "total_fees": total_fees,
                    "total_paid": total_paid,
                    "remaining_amount": remaining_amount,
                    "payment_status": payment_status
                },
                update_modified=False
            )

        # Update Enrollment total paid and remaining amount
        enrollment_remaining = max(
            0,
            total_fees - total_paid
        )

        enrollment_updates = {
            "total_paid": total_paid,
            "remaining_amount": enrollment_remaining
        }

        # Complete Enrollment after full payment
        if total_fees > 0 and total_paid >= total_fees:
            enrollment_updates["enrollment_status"] = "Completed"

        frappe.db.set_value(
            "Enrollment",
            self.enrollment,
            enrollment_updates
        )

        # Check Student's overall Enrollment status
        self.update_student_status()

    # 11. Update Student status only when all Enrollments are completed
    def update_student_status(self):

        student = frappe.db.get_value(
            "Enrollment",
            self.enrollment,
            "student"
        )

        if not student:
            return

        total_enrollments = frappe.db.count(
            "Enrollment",
            {"student": student}
        )

        completed_enrollments = frappe.db.count(
            "Enrollment",
            {
                "student": student,
                "enrollment_status": "Completed"
            }
        )

        # Student is completed only when every Enrollment is completed
        if total_enrollments > 0 and total_enrollments == completed_enrollments:
            frappe.db.set_value(
                "Student",
                student,
                "student_status",
                "Completed"
            )

    # 12. Payment records cannot be deleted
    def on_trash(self):
        frappe.throw("Fee Payment records cannot be deleted!")


# 13. Get Enrollment Fee Summary for JavaScript
@frappe.whitelist()
def get_enrollment_fee_summary(enrollment):

    # Login check
    if frappe.session.user == "Guest":
        frappe.throw("Please login first!")

    if not enrollment:
        frappe.throw("Please select an Enrollment!")

    # Fetch Enrollment details
    details = frappe.db.get_value(
        "Enrollment",
        enrollment,
        ["student", "final_fees", "enrollment_status"],
        as_dict=True
    )

    if not details:
        frappe.throw("Enrollment not found!")

    # Check user access
    user_roles = frappe.get_roles(frappe.session.user)

    is_admin = (
        frappe.session.user == "Administrator"
        or "System Manager" in user_roles
    )

    # Non-admin users can access only their own Enrollment
    if not is_admin:

        student_user = frappe.db.get_value(
            "Student",
            details.student,
            "user_account"
        )

        if student_user != frappe.session.user:
            frappe.throw(
                "You are not allowed to access this Enrollment!"
            )

    # Check Enrollment Status
    if details.enrollment_status != "Active":
        frappe.throw(
            "Payments are allowed only for Active Enrollments!"
        )

    # Fetch Payment History
    payments = frappe.get_all(
        "Fee payment",
        filters={"enrollment": enrollment},
        pluck="paid_amount"
    )

    total_paid = sum(
        flt(amount) for amount in payments
    )

    total_fees = flt(details.final_fees)

    remaining_amount = max(
        0,
        total_fees - total_paid
    )

    return {
        "student": details.student,
        "total_fees": total_fees,
        "total_paid": total_paid,
        "remaining_amount": remaining_amount
    }
