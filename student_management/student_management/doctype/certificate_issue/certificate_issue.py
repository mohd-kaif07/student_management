# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from html import unescape
from frappe.model.document import Document
from frappe.utils import getdate, today, get_url


class CertificateIssue(Document):

    # 1. Generate Certificate Number
    def before_insert(self):
        if not self.certificate_number:
            self.certificate_number = self.name

    # 2. Main Validation
    def validate(self):
        self.generate_verification_details()
        self.validate_student()
        self.validate_course()
        self.validate_certificate_template()
        self.validate_certificate_number()
        self.validate_issue_date()
        self.validate_certificate_status()
        self.validate_status_transition()
        self.validate_duplicate_certificate()
        self.validate_locked_fields()
        self.validate_pdf_edit()

    # 3. Generate Verification Code and URL
    def generate_verification_details(self):
        if not self.verification_code:
            while True:
                code = frappe.generate_hash(length=32)

                if not frappe.db.exists(
                    "Certificate Issue",
                    {"verification_code": code}
                ):
                    self.verification_code = code
                    break

        if not self.verification_url:
            self.verification_url = get_url(
                f"/verify-certificate?code={self.verification_code}"
            )

        # Protect verification details after first save
        if not self.is_new():
            previous_doc = self.get_doc_before_save()

            if previous_doc:
                if (
                    previous_doc.verification_code
                    and previous_doc.verification_code != self.verification_code
                ):
                    frappe.throw("Verification Code cannot be changed!")

                if (
                    previous_doc.verification_url
                    and previous_doc.verification_url != self.verification_url
                ):
                    frappe.throw("Verification URL cannot be changed!")

    # 4. Student Validation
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
                "Only Active Students can receive Certificates!"
            )

    # 5. Course and Enrollment Validation
    def validate_course(self):
        if not self.course:
            frappe.throw("Please select a Course!")

        course_status = frappe.db.get_value(
            "Course",
            self.course,
            "course_status"
        )

        if course_status is None:
            frappe.throw("Invalid Course selected!")

        if course_status != "Active":
            frappe.throw(
                "Only Active Courses can be selected!"
            )

        enrollment = frappe.db.exists(
            "Enrollment",
            {
                "student": self.student,
                "course": self.course,
                "enrollment_status": "Active"
            }
        )

        if not enrollment:
            frappe.throw(
                "This Student does not have an Active Enrollment "
                "in the selected Course!"
            )

    # 6. Certificate Template Validation
    def validate_certificate_template(self):
        if not self.certificate_template:
            frappe.throw(
                "Please select a Certificate Template!"
            )

        template = frappe.db.get_value(
            "Certificate Template",
            self.certificate_template,
            ["template_name", "is_active"],
            as_dict=True
        )

        if not template:
            frappe.throw("Invalid Certificate Template!")

        if not template.is_active:
            frappe.throw(
                "Inactive Certificate Templates cannot be used!"
            )

    # 7. Certificate Number Validation
    def validate_certificate_number(self):
        if not self.name:
            frappe.throw(
                "Certificate ID could not be generated!"
            )

        if not self.certificate_number:
            self.certificate_number = self.name

        if self.certificate_number != self.name:
            frappe.throw(
                "Certificate Number must match the generated ID!"
            )

    # 8. Issue Date Validation
    def validate_issue_date(self):
        if not self.issue_date:
            frappe.throw("Please select Issue Date!")

        if getdate(self.issue_date) > getdate(today()):
            frappe.throw(
                "Issue Date cannot be in the future!"
            )

    # 9. Certificate Status Validation
    def validate_certificate_status(self):
        allowed_statuses = [
            "Draft",
            "Issued",
            "Revoked"
        ]

        if not self.certificate_status:
            self.certificate_status = "Draft"

        if self.certificate_status not in allowed_statuses:
            frappe.throw("Invalid Certificate Status!")

        if self.certificate_status == "Issued":
            if not self.certificate_pdf:
                frappe.throw(
                    "Please attach the Certificate PDF before issuing!"
                )

    # 10. Status Transition Validation
    def validate_status_transition(self):
        if self.is_new():
            if self.certificate_status != "Draft":
                frappe.throw(
                    "New Certificates must start with Draft Status!"
                )
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        allowed_transitions = {
            "Draft": ["Issued"],
            "Issued": ["Revoked"],
            "Revoked": []
        }

        old_status = previous_doc.certificate_status
        new_status = self.certificate_status

        if old_status == new_status:
            return

        if new_status not in allowed_transitions.get(old_status, []):
            frappe.throw(
                f"Invalid Certificate Status Change: "
                f"{old_status} to {new_status}!"
            )

    # 11. Duplicate Certificate Validation
    def validate_duplicate_certificate(self):
        existing = frappe.db.exists(
            "Certificate Issue",
            {
                "student": self.student,
                "course": self.course,
                "certificate_template": self.certificate_template,
                "name": ["!=", self.name]
            }
        )

        if existing:
            frappe.throw(
                "This Student already has a Certificate "
                "for this Course and Template!"
            )

    # 12. Locked Fields Validation
    def validate_locked_fields(self):
        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        locked_fields = [
            "student",
            "course",
            "certificate_template",
            "certificate_number",
            "issue_date"
        ]

        for fieldname in locked_fields:
            old_value = previous_doc.get(fieldname)
            new_value = self.get(fieldname)

            if fieldname == "issue_date":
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

    # 13. PDF Protection
    def validate_pdf_edit(self):
        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        if previous_doc.certificate_status in [
            "Issued",
            "Revoked"
        ]:
            if previous_doc.certificate_pdf != self.certificate_pdf:
                frappe.throw(
                    "Certificate PDF cannot be changed or removed "
                    "after Issuing or Revoking!"
                )

    # 14. Get Dynamic Certificate Data
    def get_certificate_context(self):
        student_name = frappe.db.get_value(
            "Student",
            self.student,
            "student_name"
        )

        course_name = frappe.db.get_value(
            "Course",
            self.course,
            "course_name"
        )

        return {
            "student_name": student_name,
            "course_name": course_name,
            "certificate_number": self.certificate_number,
            "issue_date": getdate(
                self.issue_date
            ).strftime("%d-%m-%Y")
        }

    # 15. Generate Certificate HTML
    @frappe.whitelist()
    def get_certificate_html(self):
        if not self.student:
            frappe.throw("Please select a Student!")

        if not self.course:
            frappe.throw("Please select a Course!")

        if not self.certificate_template:
            frappe.throw("Please select a Certificate Template!")

        template_content = frappe.db.get_value(
            "Certificate Template",
            self.certificate_template,
            "template_content"
        )

        if not template_content:
            frappe.throw(
                "Certificate Template Content is empty!"
            )

        context = self.get_certificate_context()

        rendered_html = frappe.render_template(
            template_content,
            context
        )

        return unescape(rendered_html)

    # 16. Generate Certificate PDF
    @frappe.whitelist()
    def generate_certificate_pdf(self):
        if self.is_new():
            frappe.throw(
                "Please save the Certificate Issue before generating PDF!"
            )

        if self.certificate_status != "Draft":
            frappe.throw(
                "PDF can only be generated for Draft Certificates!"
            )

        if self.certificate_pdf:
            frappe.throw(
                "Certificate PDF is already attached!"
            )

        html = self.get_certificate_html()

        if not html:
            frappe.throw("Certificate HTML could not be generated!")

        from frappe.utils.pdf import get_pdf

        pdf_content = get_pdf(html)

        if not pdf_content:
            frappe.throw("PDF generation failed!")

        from frappe.utils.file_manager import save_file

        file_name = f"{self.name}.pdf"

        file_doc = save_file(
            file_name,
            pdf_content,
            "Certificate Issue",
            self.name,
            is_private=1
        )

        self.certificate_pdf = file_doc.file_url
        self.save()

        return {
            "message": "Certificate PDF generated successfully!",
            "file_url": file_doc.file_url
        }


# 17. Course Dropdown Query
@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_student_active_courses(
    doctype,
    txt,
    searchfield,
    start,
    page_len,
    filters
):
    student = (filters or {}).get("student")

    if not student:
        return []

    return frappe.db.sql(
        """
        SELECT DISTINCT
            c.name,
            c.course_name
        FROM `tabEnrollment` e
        INNER JOIN `tabCourse` c
            ON c.name = e.course
        WHERE
            e.student = %s
            AND e.enrollment_status = 'Active'
            AND c.course_status = 'Active'
            AND (
                c.name LIKE %s
                OR c.course_name LIKE %s
            )
        ORDER BY c.course_name
        LIMIT %s, %s
        """,
        (
            student,
            f"%{txt}%",
            f"%{txt}%",
            start,
            page_len
        )
    )
