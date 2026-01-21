import base64
import os

from odoo import models, fields, api
from odoo.tools import file_path

class QCMMedication(models.Model):
    _name = 'qcm.medication'
    _description = 'Medication Catalog'

    name = fields.Char(string="Medication Name", required=True)
    code = fields.Char(string="Internal Code")
    route_id = fields.Many2one('qcm.medication.route', string="Administration Route")
    active_substance_id = fields.Many2one('qcm.active.substance', string="Active Substance")
    concentration = fields.Char(string="Concentration")
    dosage_form = fields.Char(string="Dosage Form")
    manufacturer = fields.Char(string="Manufacturer", default="Roche")
    notes = fields.Text(string="Notes")
    is_active = fields.Boolean(string="Active", default=True)
    requires_consent = fields.Boolean(string="Requires Consent")

    image = fields.Image(string="Image", default=lambda self: self._get_default_image())

    @api.model
    def _get_default_image(self):
        img_path = file_path('qcm/static/img/pharmaceutical.jpg')
        if img_path and os.path.exists(img_path):
            with open(img_path, 'rb') as f:
                return base64.b64encode(f.read())
        return False