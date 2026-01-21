from odoo import models, fields

class ParkhubPayment(models.Model):
    _name = 'parkhub.payment'
    _description = 'External Payment Record'

    booking_id = fields.Many2one('parking.booking', string="Booking")
    invoice_id = fields.Many2one('account.move', string="Invoice")
    vehicle_no = fields.Char(string="Vehicle Plate")
    amount_paid = fields.Float(string="Amount Paid")
    payment_method = fields.Selection([
        ('sms', 'SMS Payment'),
        ('card', 'Online Card')
    ], string="Payment Method")
    extra_data = fields.Text(string="Raw Payload")
    transaction_time = fields.Datetime(string="Transaction Time", default=fields.Datetime.now)
