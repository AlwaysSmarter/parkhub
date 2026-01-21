from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class QCMPrescription(models.Model):
    _name = 'qcm.prescription'
    _description = 'Medical Prescription'
    _order = 'prescription_date desc'

    name = fields.Char(string="Prescription Reference", readonly=True, default="New")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('published', 'Published (Client Review Needed)'),
        ('client_review', 'Client Review in Progress'),
        ('client_approved', 'Client Approved'),
        ('client_rejected', 'Client Rejected'),
        ('qatarcare_review', 'QatarCare Under Review'),
        ('qatarcare_approved', 'QatarCare Approved'),
        ('qatarcare_rejected', 'QatarCare Rejected'),
        ('scheduled', 'Scheduled for Payment'),
        ('paid', 'Paid'),
    ], string="Status", default='draft', tracking=True)

    physician_id = fields.Many2one('qcm.physician', string="Prescribing Physician", required=True)
    patient_id = fields.Many2one('res.partner', string="Patient", domain="[('is_patient', '=', True)]", required=True)
    diagnosis = fields.Text(string="Diagnosis / Medical Condition", required=True)
    prescription_date = fields.Date(default=fields.Date.context_today, required=True)
    clinical_notes = fields.Text(string="Supporting Clinical Notes")

    clinical_attachments = fields.Many2many(
        'ir.attachment',
        'qcm_prescription_attachment_rel',
        'prescription_id', 'attachment_id',
        string='Clinical Documents'
    )

    consent_document = fields.Binary(string="Signed Consent Form")
    consent_filename = fields.Char(string="Consent Filename")

    prescription_line_ids = fields.One2many(
        'qcm.prescription.line',
        'prescription_id',
        string='Prescribed Medications'
    )

    client_rejection_reason = fields.Text(string="Client Rejection Reason")
    qatarcare_rejection_reason = fields.Text(string="QatarCare Rejection Reason")

    pharmacy_id = fields.Many2one('qcm.pharmacy', string="Pharmacy")
    liaison_officer_id = fields.Many2one('res.users', string="Liaison Officer")
    scheduled_date = fields.Datetime(string="Scheduled Payment Date")

    receipt_photo = fields.Binary(string="Receipt Photo")
    receipt_filename = fields.Char(string="Receipt Filename")
    payment_validated = fields.Boolean(string="Payment Validated", default=False)

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('qcm.prescription') or '/'
        return super().create(vals)

    @api.constrains('prescription_line_ids', 'consent_document')
    def _check_consent_requirement(self):
        for rec in self:
            if any(line.medication_id.requires_consent for line in rec.prescription_line_ids):
                if not rec.consent_document:
                    raise ValidationError(_("A consent form is required for medications that require consent."))
