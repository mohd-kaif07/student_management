
import frappe


def get_context(context):
    context.no_cache = 1

    verification_code = frappe.form_dict.get("code")

    context.verified = False
    context.certificate = None
    context.verification_message = "Invalid verification link."

    if not verification_code:
        context.verification_message = "Verification code is missing."
        return

    certificate = frappe.db.get_value(
        "Certificate Issue",
        {"verification_code": verification_code},
        [
            "name",
            "certificate_number",
            "student",
            "course",
            "issue_date",
            "certificate_status"
        ],
        as_dict=True
    )

    if not certificate:
        context.verification_message = (
            "Certificate not found. This verification code is invalid."
        )
        return

    if certificate.certificate_status != "Issued":
        context.verification_message = (
            "This certificate is not valid. Its status is not Issued."
        )
        return

    context.verified = True
    context.certificate = certificate
    context.verification_message = "Certificate successfully verified."
