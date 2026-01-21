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

class VehicleType(models.Model):
    _name = "vehicle.type"
    _inherit = ['mail.thread']
    _description = "Vehicle Type"

    name = fields.Char(string="Name", required=True, tracking=True)
    sequence = fields.Integer(string='Sequence')
    active = fields.Boolean(default=True)
    create_uid = fields.Many2one('res.users', 'Created by', index=True, readonly=True, tracking=True)
    create_date = fields.Datetime('Created on', index=True, readonly=True, tracking=True)
    description = fields.Text("Description", tracking=True)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Vehicle Type must be unique !'),
    ]
