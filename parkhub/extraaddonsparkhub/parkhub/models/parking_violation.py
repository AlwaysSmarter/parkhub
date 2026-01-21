from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import timedelta


class ParkingViolation(models.Model):
    _name = "parking.violation"
    _description = "Parking Violation"
    _inherit = ["mail.thread"]

    booking_id = fields.Many2one("parking.booking", string="Related Booking", required=True)
    vehicle_no = fields.Char(required=True, tracking=True)
    violation_type = fields.Selection([
        ('unpaid', 'Parking without payment'),
        ('disabled', 'Parking on a disabled spot'),
        ('sidewalk', 'Parking on sidewalk'),
    ], default='unpaid', required=True)
    proof_image_1 = fields.Binary("Proof Image 1", attachment=True)
    proof_image_2 = fields.Binary("Proof Image 2", attachment=True)
    proof_image_1_gis = fields.Char("GPS for Image 1")
    proof_image_2_gis = fields.Char("GPS for Image 2")
    officer_id = fields.Many2one("res.users", string="Controller", required=True)
    observed_at = fields.Datetime("Observed At", required=True)
    violation_state = fields.Selection([
        ('draft', 'Draft'),
        ('ticketed', 'Ticket Issued'),
    ], default='draft', tracking=True)
    legal_basis = fields.Text("Legal Basis")
    active = fields.Boolean(default=True)

    def print_ticket(self):
        """Triggers receipt printing"""
        return self.env.ref('parkhub.action_report_parking_violation').report_action(self)