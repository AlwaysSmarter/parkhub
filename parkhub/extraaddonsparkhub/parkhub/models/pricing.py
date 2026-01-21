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

class ParkingPricing(models.Model):
    _name = "parking.pricing"
    _inherit = ['mail.thread']
    _description = "Parking Pricing"

    def get_name(self):
        for obj in self:
            if obj.floor_ids and obj.vehicle_type and obj.duration_type:
                obj.name = obj.floor_ids[0].name+'/'+obj.vehicle_type.name +' @ '+ str(obj.fixed_price) + '/' + str(obj.fixed_duration) +' '+ obj.duration_type

    def current_capacity(self):
        for record in self:
            count = 0
            for obj in record.zones:
                for sl in obj.slots:
                    if sl.status == 'available':
                        count += 1
            record.available_slots = count

    def check_price_negative(self, vals):
        if vals.get('fixed_price') and vals.get('fixed_price') <0 or vals.get('additional_price') and vals.get('additional_price') <0 or vals.get('fixed_duration') and vals.get('fixed_duration') <0 or vals.get('additional_duration') and vals.get('additional_duration')<0:
            raise UserError(_("Price Amount or Duration can't be negative."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self.check_price_negative(vals)
        res = super(ParkingPricing, self).create(vals_list)
        res.get_zones()
        return res

    def write(self, vals):
        self.check_price_negative(vals)
        return super(ParkingPricing, self).write(vals)

    @api.onchange('vehicle_type')
    def get_zones(self):
        self.zones = False
        rec = self.env['parking.zone'].search([('vehicle_type','=',self.vehicle_type.id)])
        if rec:
            self.zones=rec
    def open_booking(self):
        action_vals = {
            'name': _('Bookings'),
            'domain': [('pricing', '=', self.id)],
            'view_mode': 'tree,form',
            'res_model': 'parking.booking',
            'view_id': False,
            'type': 'ir.actions.act_window',
        }
        return action_vals

    @api.onchange('duration_type')
    def get_duration_unit_type(self):
        for obj in self:
            if obj.duration_type == 'hourly':
                obj.duration_unit_type = 'Hour'
            elif obj.duration_type == 'daily':
                obj.duration_unit_type = 'Day'
            else:
                obj.duration_unit_type = 'Month'

    def _get_default_pricelist_id(self):
        return self.env['product.pricelist'].search([], limit=1)

    name = fields.Char(string="Name", compute="get_name",default=lambda self: _('New'), tracking=True)
    active = fields.Boolean(default=True, tracking=True, groups='parkhub.parkhub_manager')
    vehicle_type = fields.Many2one('vehicle.type',required=True, tracking=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.user.company_id, tracking=True, groups="base.group_multi_company")
    pricelist_id = fields.Many2one('product.pricelist', string='Pricelist', help="Pricelist for current pricing.", default=_get_default_pricelist_id)
    currency_id = fields.Many2one("res.currency", related="pricelist_id.currency_id", string="Currency")
    fixed_price = fields.Monetary('Standard Price', currency_field='currency_id', store=True,help="Fixed rate for initial duration.", tracking=True)
    fixed_duration = fields.Integer('Fixed duration', default=1, help="Initial duration for fixed rate.", tracking=True)
    duration_type = fields.Selection([('hourly','Hourly'),('daily','Daily'),('monthly','Monthly')], default="hourly", string="Duration type",required=True, tracking=True)
    duration_unit_type = fields.Char(compute="get_duration_unit_type", required=True, tracking=True, readonly=True)
    additional_price = fields.Monetary('Additional Price', currency_field='currency_id', store=True,help="Additional rate in case of extra duration.", tracking=True)
    additional_duration = fields.Integer('Additional duration', default=1, help="Extra duration on which additional price will be applied.", tracking=True)
    floor_ids = fields.Many2many('parking.floor', required=True)
    zones = fields.Many2many('parking.zone', domain="[('floor_id','in',floor_ids)]")
    available_slots = fields.Integer("Available Slots", compute="current_capacity")
    description = fields.Text("Description", tracking=True)
