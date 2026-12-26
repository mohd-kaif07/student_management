// Copyright (c) 2026, Kaif and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Enrollment", {
// 	refresh(frm) {

// 	},
// });

frappe.ui.form.on("Enrollment", {
    course(frm) {
        if (!frm.doc.course) {
            frm.set_value("teacher", "");
            return;
        }

        frappe.db.get_value(
            "Course",
            frm.doc.course,
            "teacher"
        ).then(r => {
            frm.set_value("teacher", r.message.teacher || "");
        });
    }
});
