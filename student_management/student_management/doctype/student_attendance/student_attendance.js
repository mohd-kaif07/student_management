// Copyright (c) 2026, Kaif and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Student attendance", {
// 	refresh(frm) {

// 	},
// });
frappe.ui.form.on("Student attendance", {

    enrollment(frm) {

        if (!frm.doc.enrollment) {
            frm.set_value("student", "");
            return;
        }

        frappe.db.get_value(
            "Enrollment",
            frm.doc.enrollment,
            "student"
        ).then(r => {
            frm.set_value(
                "student",
                r.message.student || ""
            );
        });

    }

});
frappe.ui.form.on("Student attendance", {

    refresh(frm) {

        if (!frm.is_new()) {
            frm.disable_form();
        }

    }

});