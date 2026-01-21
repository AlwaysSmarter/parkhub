# models/wizard/qatarcare_reject_wizard.py
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class QCMClientRejectWizard(models.TransientModel):
    _name = 'qcm.qatarcare.reject.wizard'
    _description = 'QatarCare Rejection Reason Wizard'

    rejection_reason = fields.Text(string="Rejection Reason", required=True)
    prescription_id = fields.Many2one('qcm.prescription', string="Prescription", required=True)

    def confirm_rejection(self):
        self.ensure_one()
        self.prescription_id.write({
            'state': 'qatarcare_rejected',
            'qatarcare_rejection_reason': self.rejection_reason,
        })

        physician = self.prescription_id.physician_id
        if physician and physician.email:
            self.prescription_id._send_email_to_partner(
                physician.partner_id,
                subject="Prescription Rejected by QatarCare",
                body=f"QatarCare has rejected prescription {self.prescription_id.name} with reason:<br/>{self.rejection_reason}."
            )
        return {'type': 'ir.actions.act_window_close'}
