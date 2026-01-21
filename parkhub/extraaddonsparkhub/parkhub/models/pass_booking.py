# -*- coding: utf-8 -*-
##########################################################################
# Author      : Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# Copyright(c): 2016-Present Webkul Software Pvt. Ltd.
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# License URL :<https://store.webkul.com/license.html/>
##########################################################################
from odoo import fields, models

from odoo import fields, models

class PassBooking(models.Model):
    _name = "pass.booking"
    _description = "Parking Pass Definition"

    name = fields.Char(string="Pass Name", required=True)
    price = fields.Float(string="Price", required=True)
    vehicle_type = fields.Many2one('vehicle.type', string="Vehicle Type", required=True)
    duration_days = fields.Integer(string="Duration (Days)", required=True)
    zone_ids = fields.Many2many('parking.zone', string="Valid in Zones")
    description = fields.Text(string="Description")

            
class CustomerPass(models.Model):
    _name = "customer.pass"
    _inherit = ['mail.thread']
    _description = "Customer"

    type=fields.Many2one('pass.booking',required=True,string="Type")
    name=fields.Many2one('res.partner',string="Customer")
    status=fields.Selection([('new','New'),('submitted','Submitted'),('approved','Approved')],string="Status",default='new')
    create_uid = fields.Many2one('res.users', 'Created by', index=True, readonly=True, tracking=True)
    create_date = fields.Datetime('Created on', index=True, readonly=True, tracking=True)

    def submit(self):       
        self.write({"status":"submitted"})
        
    def approved(self):
        for record in self:
            record.write({"status":"approved"})
            record.name.write({'is_pass':True})