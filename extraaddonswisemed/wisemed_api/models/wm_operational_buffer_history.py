# -*- coding:utf-8 -*-
#############################################################################
#
#    thinkIT ring SRL
#
#    Copyright (C) 2025-TODAY thinkIT ring SRL(<https://think-it.ro>)
#    Author: Radu Ichim (radu.ichim@think-it.ro)
#
#    Modified from Cybrosys Technologies(<https://www.cybrosys.com>)
#    Initial Author: Sruthi Pavithran (odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
from odoo import models, fields

class WisemedOperationalBufferHistory(models.Model):
    _name = 'wisemed.operational.buffer.history'
    _description = 'WiseMED Operational Buffer History (Virtual Consumption Tracker)'
    _rec_name = 'product_id'
    _order = 'id desc'

    product_id = fields.Many2one('product.product', required=True, ondelete='cascade')
    location_id = fields.Many2one('stock.location', required=True, ondelete='cascade')
    quantity_available = fields.Float(required=True, default=0.0)
    quantity_consumed = fields.Float(required=True, default=0.0)
    unit_size = fields.Float(string="Unit Size (Base UoM)", required=True)
    unit_price = fields.Float(string="Unit Price", required=True)
    product_lot = fields.Char(string="Lot Number")
    product_expirationdate = fields.Datetime(string="Lot Expiration Date")
    origin_fisa_id = fields.Char(string="File ID")
    origin_serviciu_id = fields.Char(string="Service ID")
    create_date = fields.Datetime(string="Created On", readonly=True)
    note = fields.Char(string="Note")

    _sql_constraints = [
        # No uniqueness constraint — multiple entries for same product/location/price allowed
    ]

    _table_args = (
        'INDEX (product_id)',
        'INDEX (location_id)',
        'INDEX (unit_price)',
    )