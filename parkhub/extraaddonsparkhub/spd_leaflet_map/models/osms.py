from odoo import models, fields

class OsmManager(models.Model):
    _name = "osms.osm"
    _description = "OpenStreetMap Layers Manager"
    _inherit = ["mail.thread"]

    name = fields.Char(string="Layer Name", required=True, tracking=True)
    description = fields.Text(string="Description")
