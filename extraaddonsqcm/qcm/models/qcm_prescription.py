from datetime import timedelta

from odoo import models, fields, api, _
from odoo.exceptions import UserError, AccessError
from odoo.exceptions import ValidationError
from odoo.fields import Datetime


class QCMPrescription(models.Model):
    _name = 'qcm.prescription'
    _description = 'Medical Prescription'
    _order = 'prescription_date desc'

    name = fields.Char(string="Prescription Reference", readonly=True, default="New")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('issued', 'Issued'),
        ('client_review', 'Client Under Review'),
        ('client_approved', 'Client Approved'),
        ('client_rejected', 'Client Rejected'),
        ('qatarcare_review', 'QatarCare Under Review'),
        ('qatarcare_approved', 'QatarCare Approved'),
        ('qatarcare_rejected', 'QatarCare Rejected'),
        ('scheduled', 'Scheduled for Payment'),
        ('paid', 'Paid'),
        ('settled', 'Settled'),
    ], string="Status", default='draft', tracking=True)

    physician_id = fields.Many2one('qcm.physician', string="Prescribing Physician", required=True)
    patient_id = fields.Many2one('qcm.patient', string="Patient", required=True)
    diagnosis = fields.Text(string="Diagnosis / Medical Condition", required=True)
    prescription_date = fields.Date(default=fields.Date.context_today, required=True)
    clinical_notes = fields.Text(string="Supporting Clinical Notes")

    clinical_attachments = fields.Many2many(
        'ir.attachment',
        'qcm_prescription_attachment_rel',
        'prescription_id', 'attachment_id',
        string='Clinical Documents'
    )

    payment_slip = fields.Binary(string="Payment Slip")
    payment_slip_filename = fields.Char(string="Payment Slip Filename")
    consent_document = fields.Binary(string="Signed Consent Form")
    consent_filename = fields.Char(string="Consent Filename")

    prescription_line_ids = fields.One2many(
        'qcm.prescription.line',
        'prescription_id',
        string='Prescribed Medications', copy=True
    )

    client_rejection_reason = fields.Text(string="Client Rejection Reason")
    qatarcare_rejection_reason = fields.Text(string="QatarCare Rejection Reason")

    pharmacy_id = fields.Many2one('qcm.pharmacy', string="Pharmacy")
    liaison_officer_id = fields.Many2one('res.users', string="Liaison Officer")
    scheduled_date = fields.Datetime(string="Scheduled Payment Date")

    receipt_photo = fields.Binary(string="Receipt Photo")
    receipt_filename = fields.Char(string="Receipt Filename")
    payment_validated = fields.Boolean(string="Payment Validated", default=False)

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        readonly=True,
    )

    show_btn_issue = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_start_client_review = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_client_approve = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_client_reject = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_start_qatarcare_review = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_qatarcare_approve = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_qatarcare_reject = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_schedule = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_pay = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_settle = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_scheduling = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_payment = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_btn_print = fields.Boolean(compute="_compute_button_visibility", store=False)
    show_unsaved_prescription = fields.Boolean(compute="_compute_button_visibility", store=False)

    @api.depends('state')
    def _compute_button_visibility(self):
        is_physician = self.env.user.has_group('qcm.group_qcm_physician')
        is_client_supervisor = self.env.user.has_group('qcm.group_qcm_client_supervisor')
        is_admin = self.env.user.has_group('qcm.group_qcm_qatarcare_admin')
        is_liason_officer = self.env.user.has_group('qcm.group_qcm_liaison_officer')

        for rec in self:
            rec.show_btn_issue = (rec.state == 'draft' or rec.state == 'client_rejected') and (is_physician or is_admin)
            rec.show_btn_start_client_review = (rec.state == 'issued' or rec.state == 'qatarcare_rejected') and (is_client_supervisor or is_admin)
            rec.show_btn_client_approve = rec.state == 'client_review' and (is_client_supervisor or is_admin)
            rec.show_btn_client_reject = rec.state == 'client_review' and (is_client_supervisor or is_admin)
            rec.show_btn_start_qatarcare_review = rec.state == 'client_approved' and is_admin
            rec.show_btn_qatarcare_approve = rec.state == 'qatarcare_review' and is_admin
            rec.show_btn_qatarcare_reject = rec.state == 'qatarcare_review' and is_admin
            rec.show_btn_schedule = rec.state == 'qatarcare_approved' and is_admin
            rec.show_btn_pay = rec.state == 'scheduled' and (is_admin or is_liason_officer)
            rec.show_btn_settle = rec.state == 'paid' and is_admin
            rec.show_btn_scheduling =  rec.show_btn_schedule or  rec.show_btn_pay or rec.show_btn_settle
            rec.show_btn_payment =  rec.show_btn_pay or rec.show_btn_settle
            rec.show_btn_print = rec.state != 'draft'
            rec.show_unsaved_prescription = not rec.id or rec.id <= 0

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

    @api.onchange('prescription_line_ids')
    def _onchange_prescription_lines(self):
        # Force reload logic if needed
        pass  # not usually effective in recent Odoo unless used in wizard-style

    def _generate_token_url(self, user, role_type, action_type):
        token = self.env['qcm.prescription.token'].create({
            'prescription_id': self.id,
            'user_id': user.id,
            'role_type': role_type,
            'action_type': action_type,
            'expire_at': Datetime.now() + timedelta(days=2),
        })
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/qcm/prescription/action/{token.token}"

    def action_issue(self):
        self.ensure_one()

        group = self.env.ref('qcm.group_qcm_client_supervisor')

        users = self.env['res.users'].search([
            ('groups_id', 'in', group.id),
            ('partner_id.email', '!=', False)
        ])

        links = []

        for user in users:
            partner_user = user.partner_id

            review_link = self._generate_token_url(user, 'client', 'review')
            approve_link = self._generate_token_url(user, 'client','approve')
            reject_link = self._generate_token_url(user, 'client','reject')

            body = f"""
            <p>Dear {partner_user.name},</p>
            <p>Here is the prescription: <strong>{self.name}</strong></p>
    
            <p>
                <a href="{review_link}" style="padding: 10px 15px; background-color: #007bff; color: white; text-decoration: none;">Start Review</a>
            </p>
            <p>
                <a href="{approve_link}" style="padding: 10px 15px; background-color: #28a745; color: white; text-decoration: none;">Accept</a>
            </p>
            <p>
                <a href="{reject_link}" style="padding: 10px 15px; background-color: #dc3545; color: white; text-decoration: none;">Reject</a>
            </p>
            """

            self._send_email_to_partner(
                partner_user,
                subject="Qatar Care - A new prescription has been issued",
                body=body
            )

        self.state = 'issued'
        # self.write({'state': 'issued'})

    def action_start_client_review(self):
        self.ensure_one()
        if not self.env.user.has_group('qcm.group_qcm_client_supervisor'):
            raise AccessError("Only Client Supervisors are allowed to start the client review.")
        self.state = 'client_review'

    def action_client_approve(self):
        self.ensure_one()
        self.state = 'client_approved'
        # self.write({'state': 'client_approved'})

    def action_client_reject(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Client Rejection',
            'res_model': 'qcm.client.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_prescription_id': self.id,
            }
        }

    def action_start_qatarcare_review(self):
        self.write({'state': 'qatarcare_review'})

    def action_qatarcare_approve(self):
        self.write({'state': 'qatarcare_approved'})

    def action_qatarcare_reject(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'QatarCare Rejection',
            'res_model': 'qcm.qatarcare.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_prescription_id': self.id,
            }
        }

    # def action_schedule_payment(self):
    #     for rec in self:
    #         rec.state = 'scheduled'
    #         emails = []
    #
    #         if rec.patient_id and rec.patient_id.email:
    #             emails.append((rec.patient_id, "Patient"))
    #
    #         if rec.liaison_officer_id and rec.liaison_officer_id.partner_id.email:
    #             emails.append((rec.liaison_officer_id.partner_id, "Liaison Officer"))
    #
    #         for person, label in emails:
    #             rec._send_email_to_partner(
    #                 person,
    #                 subject=f"{label} Notification – Prescription {rec.name} Scheduled",
    #                 body=f"The prescription {rec.name} is scheduled for payment at pharmacy {rec.pharmacy_id.name or 'N/A'} on {rec.scheduled_date or 'unspecified date'}."
    #             )
    def action_schedule_payment(self):
        for rec in self:
            # Validate required scheduling data
            missing = []
            if not rec.scheduled_date:
                missing.append(_("Scheduled Payment Date & Time"))
            if not rec.pharmacy_id:
                missing.append(_("Pharmacy"))
            if not rec.liaison_officer_id:
                missing.append(_("QatarCare Liaison Officer"))
            if missing:
                raise UserError(_("Please fill the following before scheduling:\n- %s") % ("\n- ".join(missing)))

            # Save state
            rec.state = 'scheduled'

            # Prepare recipients: patient + liaison officer
            recipients = []
            if rec.patient_id and getattr(rec.patient_id, 'email', False):
                recipients.append(rec.patient_id)
            if rec.liaison_officer_id and rec.liaison_officer_id.partner_id and rec.liaison_officer_id.partner_id.email:
                recipients.append(rec.liaison_officer_id.partner_id)

            # Compose a clear message
            when_str = fields.Datetime.to_string(rec.scheduled_date)  # render with server TZ; UI shows it nicely
            pharmacy_name = rec.pharmacy_id.name or _("N/A")
            subject = _("Prescription %s Scheduled for Payment") % (rec.name,)
            body = _(
                "The prescription <b>%s</b> is scheduled for payment at pharmacy <b>%s</b> on <b>%s</b>."
            ) % (rec.name, pharmacy_name, when_str)

            # Send notifications
            for partner in recipients:
                rec._send_email_to_partner(partner, subject=subject, body=body)
    def action_mark_paid(self):
        self.write({'state': 'paid', 'payment_validated': True})

    def action_mark_settled(self):
        self.write({'state': 'settled', 'payment_validated': True})

    def action_print_prescription(self):
        return self.env.ref('qcm.action_report_prescription').report_action(self)

    def action_preview_prescription(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/qcm/prescription/preview/{self.id}',
            'target': 'new',  # opens in new tab
        }
    def _send_email_to_partner(self, partner, subject, body):
        if not partner.email:
            raise UserError(_("Missing email for: %s") % partner.name)

        mail_values = {
            'subject': subject,
            'body_html': f"<p>{body}</p>",
            'email_to': partner.email,
            'author_id': self.env.user.partner_id.id,
            'model': self._name,
            'res_id': self.id,
        }
        self.env['mail.mail'].sudo().create(mail_values).send()
        mail_values = {
            'subject': subject,
            'body_html': f"<p>{body}</p>",
            'email_to': 'test@team63221.testinator.com',
            'author_id': self.env.user.partner_id.id,
            'model': self._name,
            'res_id': self.id,
        }
        self.env['mail.mail'].sudo().create(mail_values).send()