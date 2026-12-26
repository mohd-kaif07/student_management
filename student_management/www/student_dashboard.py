
import frappe


def get_context(context):

    # Prevent caching of personal student data
    context.no_cache = 1

    # 1. Check Login
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login"
        raise frappe.Redirect

    # 2. Find Logged-in Student
    student = frappe.db.get_value(
        "Student",
        {"user_account": frappe.session.user},
        [
            "name",
            "student_name",
            "email",
            "phone_number",
            "city",
            "admission_date"
        ],
        as_dict=True
    )

    if not student:
        frappe.throw("Student account not found!")
    # Student Profile Details
    context.student_email = student.email
    context.student_phone = student.phone_number
    context.student_city = student.city
    context.admission_date = student.admission_date

    # 3. Fetch Student Enrollments
    enrollments = frappe.get_all(
        "Enrollment",
        filters={"student": student.name},
        fields=[
            "course",
            "enrollment_date",
            "enrollment_status",
            "final_fees",
            "total_paid"
        ]
    )

    # 4. Calculate My Active Courses
    active_courses = sum(
        1 for enrollment in enrollments
        if enrollment.enrollment_status == "Active"
    )

    # 5. Calculate Total Fees
    total_fees = sum(
        enrollment.final_fees or 0
        for enrollment in enrollments
    )

    # 6. Calculate Paid Fees
    paid_fees = sum(
        enrollment.total_paid or 0
        for enrollment in enrollments
    )

    # 7. Send Data to HTML
    context.student_name = student.student_name
    context.student_id = student.name
    context.my_courses = active_courses
    context.total_fees = total_fees
    context.paid_fees = paid_fees
    remaining_fees = max(total_fees - paid_fees, 0)
    context.remaining_fees = remaining_fees
    # Prepare Course Details for Dashboard
    my_course_list = []

    for enrollment in enrollments:

        course_name = frappe.db.get_value(
            "Course",
            enrollment.course,
            "course_name"
        )

        my_course_list.append({
            "course_name": course_name,
            "enrollment_date": enrollment.enrollment_date,
            "status": enrollment.enrollment_status
        })

    context.my_course_list = my_course_list

    # Fetch Fee Payments of Logged-in Student
    my_fee_payments = frappe.get_all(
        "Fee payment",
        filters={"student": student.name},
        fields=[
            "name",
            "enrollment",
            "payment_date",
            "paid_amount",
            "payment_mode",
            "payment_status"
        ],
        order_by="payment_date desc"
    )

    context.my_fee_payments = my_fee_payments
