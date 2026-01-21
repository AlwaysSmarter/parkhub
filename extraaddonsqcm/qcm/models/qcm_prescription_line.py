from odoo import models, fields, api


class QCMPrescriptionLine(models.Model):
    _name = 'qcm.prescription.line'
    _description = 'Prescribed Medication Line'

    prescription_id = fields.Many2one('qcm.prescription',string="Prescription", required=True, ondelete='cascade')

    medication_id = fields.Many2one('qcm.medication', required=True)
    dosage = fields.Char(string="Dosage")
    frequency = fields.Char(string="Frequency")
    duration = fields.Char(string="Duration")

    medication_display_name = fields.Char(
        string="Medication",
        compute="_compute_medication_display_name",
        store=False
    )
    # Related fields from medication
    medication_concentration = fields.Char(related='medication_id.concentration', readonly=True)
    medication_notes = fields.Text(related='medication_id.notes', readonly=True)
    medication_image = fields.Image(related='medication_id.image', readonly=True)
    route_name = fields.Char(related='medication_id.route_id.name', readonly=True)
    dosage_form = fields.Char(related='medication_id.dosage_form', readonly=True)

    @api.onchange('medication_id')
    def _onchange_medication_id(self):
        if self.medication_id:
            self.dosage = self.medication_id.dosage_form  # or a custom dosage field if available

    @api.depends('medication_id.name', 'medication_id.concentration')
    def _compute_medication_display_name(self):
        for rec in self:
            name = rec.medication_id.name or ''
            conc = rec.medication_id.concentration or ''
            rec.medication_display_name = f"{name} ({conc})" if conc else name

    @api.model_create_multi
    def create(self, vals_list):
        return super().create(vals_list)

    def unlink(self):
        # Any cleanup if needed
        return super().unlink()