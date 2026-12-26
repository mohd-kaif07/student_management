// Copyright (c) 2026, Kaif and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Fee payment", {
// 	refresh(frm) {

// 	},
// });
// Copyright (c) 2026, Kaif and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fee payment", {

    enrollment: function(frm) {

        if (!frm.doc.enrollment) {
            frm.set_value("student", "");
            frm.set_value("total_fees", 0);
            frm.set_value("total_paid", 0);
            frm.set_value("remaining_amount", 0);
            return;
        }

        frappe.call({
            method: "student_management.student_management.doctype.fee_payment.fee_payment.get_enrollment_fee_summary",

            args: {
                enrollment: frm.doc.enrollment
            },

            callback: function(r) {

                if (r.message) {

                    let data = r.message;

                    frm.__remaining_before_payment =
                        flt(data.remaining_amount);

                    frm.__total_paid_before_payment =
                        flt(data.total_paid);

                    frm.set_value("student", data.student);
                    frm.set_value("total_fees", data.total_fees);
                    frm.set_value("total_paid", data.total_paid);
                    frm.set_value("remaining_amount", data.remaining_amount);
                }
            }
        });
    },

    paid_amount: function(frm) {

        let old_paid = flt(frm.__total_paid_before_payment);
        let old_remaining = flt(frm.__remaining_before_payment);
        let current_payment = flt(frm.doc.paid_amount);

        frm.set_value("total_paid", old_paid + current_payment);

        frm.set_value(
            "remaining_amount",
            Math.max(0, old_remaining - current_payment)
        );
    }

});