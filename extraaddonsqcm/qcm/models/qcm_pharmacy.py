from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class QCMPharmacy(models.Model):
    _name = 'qcm.pharmacy'
    _description = 'Pharmacy'

    name = fields.Char(required=True)
    partner_id = fields.Many2one(
        'res.partner', string="Contact",
        domain="[('is_company', '=', True)]"
    )
    address = fields.Char()
    phone = fields.Char()
    email = fields.Char()
    is_active = fields.Boolean(default=True)