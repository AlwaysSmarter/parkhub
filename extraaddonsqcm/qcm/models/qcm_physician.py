import re

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class QCMPhysician(models.Model):
    _name = 'qcm.physician'
    _description = 'Physician'

    name = fields.Char(required=True)
    user_id = fields.Many2one('res.users', string="User Account")
    partner_id = fields.Many2one('res.partner', string='Contact', required=False)
    employer_id = fields.Many2one(
        'res.partner',
        string='Employer',
        domain="[('is_company', '=', True)]"
    )
    specialty = fields.Char(string='Specialty', required=True)
    mobile_phone = fields.Char(string='Mobile')
    email = fields.Char(string='eMail')
    license_number = fields.Char(string='Licence Number')
    employer = fields.Char(string='Employer')
    can_prescribe = fields.Boolean(string="Can Prescribe", default=True)

    show_btn_create_user = fields.Boolean(compute="_compute_button_visibility", store=False)

    _sql_constraints = [
        ('license_number_uniq', 'unique(license_number)', 'License number must be unique!'),
        ('email_uniq', 'unique(email)', 'Email must be unique!'),
    ]

    def name_get(self):
        result = []
        for record in self:
            name = f"{record.name} – {record.specialty}" if record.specialty else record.name
            result.append((record.id, name))
        return result

    @api.depends('user_id')
    def _compute_button_visibility(self):
        for rec in self:
            rec.show_btn_create_user = not rec.user_id

    @api.constrains('email')
    def _check_email(self):
        for rec in self:
            if rec.email and not re.match(r"[^@]+@[^@]+\.[^@]+", rec.email):
                raise ValidationError("Please enter a valid email address.")

    @api.model
    def create(self, vals):
        if not vals.get('partner_id'):
            partner = self.env['res.partner'].create({
                'name': vals.get('name'),
                'email': vals.get('email'),
                'mobile': vals.get('mobile_phone'),
                'type': 'contact',
            })
            vals['partner_id'] = partner.id

        rec = super().create(vals)
        rec._sync_partner_fields()
        return rec


    def write(self, vals):
        result = super().write(vals)
        if any(field in vals for field in ['name', 'email', 'mobile_phone']):
            self._sync_partner_fields()
        return result

    def _sync_partner_fields(self):
        for rec in self:
            if rec.partner_id:
                updates = {}
                if rec.name:
                    updates['name'] = rec.name
                if rec.email:
                    updates['email'] = rec.email
                if rec.mobile_phone:
                    updates['mobile'] = rec.mobile_phone
                rec.partner_id.write(updates)
            else:
                partner = self.env['res.partner'].create({
                    'name': rec.name,
                    'email': rec.email,
                    'mobile': rec.mobile_phone,
                    'type': 'contact',
                })
                rec.partner_id = partner.id

    def action_create_user(self):
        self.ensure_one()

        if not self.partner_id:
            # Create partner if missing
            partner = self.env['res.partner'].create({
                'name': self.name,
                'email': self.email,
                'mobile': self.mobile_phone,
                'type': 'contact',
            })
            self.partner_id = partner

        if not self.email:
            raise ValidationError("Please provide an email address to use as the login.")

        if self.user_id:
            raise ValidationError("User account already exists for this physician.")

        groups = [
            self.env.ref('qcm.group_qcm_physician').id,
            self.env.ref('base.group_user').id,  # 👈 This is 'User types / Internal User'
        ]

        user = self.env['res.users'].create({
            'name': self.name,
            'login': self.email,
            'email': self.email,
            'partner_id': self.partner_id.id,
            'groups_id': [(6, 0, groups)],
        })

        self.user_id = user

        # Optional: send password reset/invite email
        user.action_reset_password()

    def action_reset_physician_pass(self):
        self.ensure_one()
        if self.user_id:
            self.user_id.action_reset_password()

