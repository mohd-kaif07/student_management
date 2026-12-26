// Copyright (c) 2026, Kaif and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Certificate Issue", {
// 	refresh(frm) {

// 	},
// });

frappe.ui.form.on("Certificate Issue", {

    setup(frm) {
        frm.set_query("course", function () {
            return {
                query: "student_management.student_management.doctype.certificate_issue.certificate_issue.get_student_active_courses",
                filters: {
                    student: frm.doc.student
                }
            };
        });
    },

    refresh(frm) {

        // Certificate Number - Read Only
        frm.set_df_property(
            "certificate_number",
            "read_only",
            1
        );

        // Verification Fields - Visible and Read Only
        const verification_fields = [
            "verification_code",
            "verification_url",
            "qr_code"
        ];

        verification_fields.forEach(fieldname => {
            frm.set_df_property(fieldname, "hidden", 0);
            frm.set_df_property(fieldname, "read_only", 1);
        });

        // Certificate PDF Protection
        const pdf_locked = [
            "Issued",
            "Revoked"
        ].includes(frm.doc.certificate_status);

        frm.set_df_property(
            "certificate_pdf",
            "read_only",
            pdf_locked ? 1 : 0
        );

        if (!frm.is_new()) {

            // Preview Certificate
            frm.add_custom_button(
                "Preview Certificate",
                function () {
                    frappe.call({
                        method: "get_certificate_html",
                        doc: frm.doc,
                        freeze: true,
                        freeze_message: "Generating Preview...",

                        callback(r) {
                            if (r.message) {
                                const preview = window.open("", "_blank");

                                if (!preview) {
                                    frappe.msgprint(
                                        "Please allow pop-ups to view the preview."
                                    );
                                    return;
                                }

                                preview.document.open();
                                preview.document.write(`
                                    <!DOCTYPE html>
                                    <html>
                                    <head>
                                        <title>Certificate Preview</title>
                                        <meta charset="UTF-8">
                                    </head>
                                    <body>
                                        ${r.message}
                                    </body>
                                    </html>
                                `);
                                preview.document.close();
                            }
                        }
                    });
                },
                "Certificate"
            );

            // Generate PDF
            if (
                frm.doc.certificate_status === "Draft" &&
                !frm.doc.certificate_pdf
            ) {
                frm.add_custom_button(
                    "Generate PDF",
                    function () {
                        frappe.confirm(
                            "Generate Certificate PDF?",
                            function () {
                                frappe.call({
                                    method: "generate_certificate_pdf",
                                    doc: frm.doc,
                                    freeze: true,
                                    freeze_message: "Generating Certificate PDF...",

                                    callback(r) {
                                        if (r.message) {
                                            frappe.show_alert({
                                                message: r.message.message,
                                                indicator: "green"
                                            });

                                            frm.reload_doc();
                                        }
                                    }
                                });
                            }
                        );
                    },
                    "Certificate"
                );
            }
        }
    },

    student(frm) {
        frm.set_value("course", "");
    }

});
