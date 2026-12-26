import frappe


def get_logged_in_student():
    if frappe.session.user == "Guest":
        frappe.throw("Please login first!")

    student = frappe.db.get_value(
        "Student",
        {"user": frappe.session.user},
        "name"
    )

    if not student:
        frappe.throw("No Student profile is linked to this account!")

    return student

#1 number card
@frappe.whitelist()
def get_total_students():
    return {
        "value": frappe.db.count("Student"),
        "fieldtype": "Int"
    }
#2 number card
@frappe.whitelist()
def get_active_students():
    return {
        "value": frappe.db.count(
            "Student",
            {"student_status": "Active"}
        ),
        "fieldtype": "Int"
    }
#3 number card
@frappe.whitelist()
def get_inactive_students():
    return {
        "value": frappe.db.count(
            "Student",
            {"student_status": "Inactive"}
        ),
        "fieldtype": "Int"
    }
#4 number card
@frappe.whitelist()
def get_completed_students():
    return {
        "value": frappe.db.count(
            "Student",
            {"student_status": "Completed"}
        ),
        "fieldtype": "Int"
    }
#5 number card
@frappe.whitelist()
def get_total_teachers():
    return {
        "value": frappe.db.count("Teacher"),
        "fieldtype": "Int"
    }
#6 number card
@frappe.whitelist()
def get_total_courses():
    return {
        "value": frappe.db.count("Course"),
        "fieldtype": "Int"
    }
#7 number card
@frappe.whitelist()
def get_active_enrollments():
    return {
        "value": frappe.db.count(
            "Enrollment",
            {"enrollment_status": "Active"}
        ),
        "fieldtype": "Int"
    }
#8 number card
@frappe.whitelist()
def get_pending_fees():
    total = frappe.db.sql("""
        SELECT COALESCE(SUM(remaining_amount), 0)
        FROM `tabEnrollment`
        WHERE remaining_amount > 0
    """)[0][0]

    return {
        "value": total,
        "fieldtype": "Currency"
    }
#9 number card
@frappe.whitelist()
def get_total_fee_payments():
    return {
        "value": frappe.db.count("Fee payment"),
        "fieldtype": "Int"
    }