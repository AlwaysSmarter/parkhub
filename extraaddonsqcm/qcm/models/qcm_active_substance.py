from odoo import models, fields

class QCMActiveSubstance(models.Model):
    _name = 'qcm.active.substance'
    _description = 'Active Substance'

    name = fields.Char(string="Substance Name", required=True)
    code = fields.Char(string="Code")
    description = fields.Text(string="Description")
    is_active = fields.Boolean(default=True)
