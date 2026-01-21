import base64
import os

from odoo import models, fields, api
from odoo.tools import file_path


class QCMPatient(models.Model):
    _name = 'qcm.patient'
    _description = 'Patient'

    name = fields.Char(required=True)
    partner_id = fields.Many2one('res.partner', string='Contact', required=False)

    country_id = fields.Many2one('res.country')
    email = fields.Char(string='Email')
    mobile = fields.Char(string='Mobile')

    qid = fields.Char(string="QID")
    gender = fields.Selection([('male', 'Masculine'), ('female', 'Feminine')], string="Gender")
    birth_date = fields.Date(string="Date of Birth")
    age = fields.Integer(string="Age", compute='_compute_age', store=True)
    nationality_id = fields.Many2one('res.country', string="Nationality")

    # Qatar address style
    area = fields.Char(string="Area / District")
    street_name = fields.Char(string="Street")
    building = fields.Char(string="Building No.")
    zone = fields.Char(string="Zone")

    # Patient image
    image_1920 = fields.Image("Patient Image")

    _sql_constraints = [
        ('qid_unique', 'unique(qid)', 'QID must be unique.'),
    ]

    @api.model
    def create(self, vals):
        # If partner_id not given, create one automatically
        if not vals.get('partner_id'):
            partner = self.env['res.partner'].create({
                'name': vals.get('name'),
                'email': vals.get('email'),
                'mobile': vals.get('mobile'),
                'country_id': vals.get('country_id'),
                'image_1920': vals.get('image_1920'),
                'street': vals.get('street_name'),
                'street2': f"Building {vals.get('building')}, Zone {vals.get('zone')}, Area {vals.get('area')}",
                'type': 'contact',
            })
            vals['partner_id'] = partner.id

        rec = super().create(vals)
        rec._sync_partner_fields()
        return rec

    def write(self, vals):
        result = super().write(vals)
        self._sync_partner_fields()
        return result

    def _sync_partner_fields(self):
        for rec in self:
            if rec.partner_id:
                partner_vals = {
                    'name': rec.name,
                    'email': rec.email,
                    'mobile': rec.mobile,
                    'country_id': rec.country_id.id,
                    'image_1920': rec.image_1920,
                    'street': rec.street_name,
                    'street2': f"Building {rec.building or ''}, Zone {rec.zone or ''}, Area {rec.area or ''}",
                }
                rec.partner_id.write(partner_vals)
            else:
                partner = self.env['res.partner'].create({
                    'name': rec.name,
                    'email': rec.email,
                    'mobile': rec.mobile,
                    'country_id': rec.country_id.id,
                    'image_1920': rec.image_1920,
                    'street': rec.street_name,
                    'street2': f"Building {rec.building or ''}, Zone {rec.zone or ''}, Area {rec.area or ''}",
                    'type': 'contact',
                })
                rec.partner_id = partner.id

    @api.onchange('gender')
    def _onchange_gender_set_default_image(self):
        """Change the image based on gender if not set."""
        if self.gender and not self.image_1920:
            img_path = file_path(f'qcm/static/img/{self.gender}_patient.png')
            if img_path and os.path.exists(img_path):
                with open(img_path, 'rb') as f:
                    self.image_1920 = base64.b64encode(f.read())

    @api.depends('birth_date')
    def _compute_age(self):
        for rec in self:
            if rec.birth_date:
                today = fields.Date.today()
                rec.age = today.year - rec.birth_date.year - (
                    (today.month, today.day) < (rec.birth_date.month, rec.birth_date.day)
                )
            else:
                rec.age = 0
