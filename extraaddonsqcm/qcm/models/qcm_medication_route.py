from odoo import models, fields

class QCMMedicationRoute(models.Model):
    _name = 'qcm.medication.route'
    _description = 'Medication Route'

    name = fields.Char(string="Route Name", required=True)
    code = fields.Char(string="Code")
    description = fields.Text(string="Description")
    is_active = fields.Boolean(default=True)
