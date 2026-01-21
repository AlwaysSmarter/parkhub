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

class ParkingZone(models.Model):
    _name = "parking.zone"
    _inherit = ['mail.thread']
    _description = "Parking zone"

    def get_name(self):
        return str(self.floor_id.name)+"/ZN-"+str(self.id).zfill(2)

    name = fields.Char(string="Zone", tracking=True)
    active = fields.Boolean(default=True, tracking=True)
    capacity = fields.Integer("Zone capacity", tracking=True)
    floor_id = fields.Many2one('parking.floor')
    slots = fields.One2many('parking.slots', 'zone_id')
    description = fields.Text("Description", tracking=True)
    if_slots = fields.Boolean("Zone with slots?", tracking=True, required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.user.company_id, tracking=True)
    vehicle_type = fields.Many2one('vehicle.type', tracking=True, ondelete='restrict', required=True)
    map_location_id = fields.Many2one(
        'parkhub.map.location',
        string="Map Location",
        ondelete="cascade"
    )
    latitude = fields.Float(related='map_location_id.latitude', readonly=False)
    longitude = fields.Float(related='map_location_id.longitude', readonly=False)
    geojson = fields.Text(related='map_location_id.geojson', readonly=False)
    map_preview = fields.Char(related='map_location_id.map_preview', readonly=False)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Zone name must be unique !'),
    ]

    def action_view_slots(self):
        slots = self.mapped('slots')
        action = self.env.ref('parkhub.slot_action').read()[0]
        if len(slots) >= 1:
            action['domain'] = [('id', 'in', slots.ids)]
        else:
            action = {'type': 'ir.actions.act_window_close'}
        return action

    def write(self, vals):
        for obj in self:
            if vals.get('if_slots'):
                if vals.get('capacity'):
                    for seat in range(vals.get('capacity')):
                        slot_vals = {'name':obj.name+'/SL-'+str(seat+1), 'status':'available','zone_id':obj.id,'floor_id':obj.floor_id.id}
                        res = self.env['parking.slots'].sudo().create(slot_vals)
                else:
                    raise UserError(_("Zone capacity should be greater than zero."))
            elif vals.get('if_slots') == False:
                obj.slots.unlink()
                obj.capacity = 0
        res = super(ParkingZone, self).write(vals)
        if 'geojson' in vals or 'map_location_id' in vals:
            for zone in self:
                if zone.floor_id:
                    zone.floor_id.update_geojson_from_zones()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('map_location_id'):
                name = vals.get('name', 'Unnamed')
                location = self.env['parkhub.map.location'].create({'name': f'Map for zone {name}'})
                vals['map_location_id'] = location.id
        zones = super(ParkingZone, self).create(vals_list)
        for zone in zones:
            if zone.capacity<0:
                raise UserError(_("Zone capacity cannot be negative."))
            if zone.if_slots and not zone.capacity:
                raise UserError(_("Zone capacity should be greater than zero."))
            if not zone.name:
                zone.name = zone.get_name()
            if zone.capacity >0 and zone.if_slots:
                for seat in range(zone.capacity):
                    vals = {'name':zone.name+'/SL-'+str(seat+1), 'status':'available','zone_id':zone.id,'floor_id':zone.floor_id.id}
                    res = self.env['parking.slots'].sudo().create(vals)
            if zone.floor_id:
                zone.floor_id.update_geojson_from_zones()
        return zones
    @api.onchange('map_location_id')
    def _onchange_map_location_id(self):
        if not self.map_location_id:
            name = self.name or 'Unnamed'
            self.map_location_id = self.env['parkhub.map.location'].new({'name': f'Map for {name}'})

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        if 'map_location_id' not in res:
            res['map_location_id'] = self.env['parkhub.map.location'].create({'name': 'Auto'}).id
        return res

    @api.depends('map_location_id.latitude', 'map_location_id.longitude', 'map_location_id.geojson',
                 'map_location_id.map_preview')
    def _compute_map_location_fields(self):
        for rec in self:
            if rec.map_location_id and rec.map_location_id.ids:
                map_loc = self.env['parkhub.map.location'].browse(rec.map_location_id.ids[0])
                rec.latitude = map_loc.latitude
                rec.longitude = map_loc.longitude
                rec.geojson = map_loc.geojson
                rec.map_preview = map_loc.map_preview
            else:
                rec.latitude = False
                rec.longitude = False
                rec.geojson = False
                rec.map_preview = False
