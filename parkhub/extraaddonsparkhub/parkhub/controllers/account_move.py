from odoo import fields, models
from odoo.http import request

class AccountMove(models.Model):
    _inherit = "account.move"


    def get_reciept(self):
        x=request.env['parking.booking'].search([('name','=',self.invoice_line_ids.name)]) 
        