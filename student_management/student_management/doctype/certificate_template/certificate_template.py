# Copyright (c) 2026, Kaif and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document


class CertificateTemplate(Document):

    def validate(self):
        self.validate_template_name()
        self.validate_certificate_type()
        self.validate_template_content()
        self.validate_active_status()
        self.validate_locked_fields()
        self.validate_duplicate_template()

    def validate_template_name(self):
        if not self.template_name:
            frappe.throw("Template Name is required!")

        self.template_name = self.template_name.strip()

    def validate_certificate_type(self):
        allowed_types = [
            "Academic",
            "Course Completion",
            "Participation",
            "Achievement"
        ]

        if not self.certificate_type:
            frappe.throw("Please select Certificate Type!")

        if self.certificate_type not in allowed_types:
            frappe.throw("Invalid Certificate Type!")

    def validate_template_content(self):
        if not self.template_content:
            frappe.throw("Template Content is required!")

    def validate_active_status(self):
        if not self.is_active:
            frappe.throw(
                "Only Active Certificate Templates can be saved!"
            )

    def validate_locked_fields(self):
        if self.is_new():
            return

        previous_doc = self.get_doc_before_save()

        if not previous_doc:
            return

        locked_fields = [
            "template_name",
            "certificate_type"
        ]

        for fieldname in locked_fields:
            if previous_doc.get(fieldname) != self.get(fieldname):
                frappe.throw(
                    f"{fieldname.replace('_', ' ').title()} "
                    "cannot be changed after saving!"
                )

    def validate_duplicate_template(self):
        existing = frappe.db.exists(
            "Certificate Template",
            {
                "template_name": self.template_name,
                "certificate_type": self.certificate_type,
                "name": ["!=", self.name]
            }
        )

        if existing:
            frappe.throw(
                "This Template Name already exists "
                "for this Certificate Type!"
            )
