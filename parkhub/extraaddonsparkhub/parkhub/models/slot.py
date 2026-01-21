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

from odoo import api, fields, models, _
from odoo.exceptions import UserError

class ParkingSlots(models.Model):
    _name = "parking.slots"
    _inherit = ['mail.thread']
    _description = "Parking slots"

    def block_slot(self):
        if self.status == 'not_available':
            raise UserError(_("This slot is already allotted and can't be blocked."))
        if not self.status == 'blocked':
            self.status = 'blocked'

    def unblock_slot(self):
        if self.status == 'blocked':
            self.status = 'available'
        else:
            raise UserError(_("This slot is not blocked yet."))

    name = fields.Char(string="Name", required=True)
    active = fields.Boolean(default=True)
    zone_id = fields.Many2one('parking.zone', required=True)
    floor_id = fields.Many2one('parking.floor', related="zone_id.floor_id", store=True)
    status = fields.Selection([('available','Available'),('not_available','Not Available'),('blocked','Blocked')], string="Status", default="available")
    description = fields.Text("Description", tracking=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.user.company_id, tracking=True)
    vehicle_type = fields.Many2one(related="zone_id.vehicle_type")

    _sql_constraints = [
        ('name_zone_uniq', 'unique(name, zone_id)', 'Slot name must be unique !'),
    ]


    def booking_button_box(self):
        return {
            'name':'Show Booking plans',
            'domain':[('slot_id','=',self.id)],
            'view_mode': 'tree',
            'res_model': 'parking.booking',
            'views': [[False, "tree"],[False,'form']],
            'type': 'ir.actions.act_window',
        }
