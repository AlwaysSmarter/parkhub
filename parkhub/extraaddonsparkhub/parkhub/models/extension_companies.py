from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    requires_zone = fields.Boolean(
        string="Requires Zone",
        default=False,
        help="Enable this if zone selection is mandatory for bookings."
    )
    requires_slot = fields.Boolean(
        string="Requires Slot",
        default=False,
        help="Enable this if slot selection is mandatory for bookings."
    )
