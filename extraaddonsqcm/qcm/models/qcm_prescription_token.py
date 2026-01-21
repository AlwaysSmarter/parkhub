from odoo import models, fields
import secrets

class QcmPrescriptionToken(models.Model):
    _name = 'qcm.prescription.token'
    _description = 'Secure Token for Prescription Actions'
    _rec_name = 'token'

    token = fields.Char(required=True, index=True, default=lambda self: secrets.token_urlsafe(32))
    prescription_id = fields.Many2one('qcm.prescription', required=True, ondelete='cascade')
    user_id = fields.Many2one('res.users', required=True, ondelete='restrict')
    role_type = fields.Selection([
        ('client', 'Client Supervisor'),
        ('qatarcare', 'QatarCare Admin')
    ], required=True)
    action_type = fields.Selection([
        ('review', 'Start Review'),
        ('approve', 'Approve'),
        ('reject', 'Reject')
    ], required=True)
    is_used = fields.Boolean(default=False)
    expire_at = fields.Datetime(string="Expiration Time")
