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
from odoo.tools.safe_eval import json


class ParkingFloor(models.Model):
    _name = "parking.floor"
    _inherit = ['mail.thread']
    _description = "Parking floor"

    name = fields.Char(string="Floor", tracking=True)
    color = fields.Integer("Color Index", default=0)
    active = fields.Boolean(default=True, tracking=True)
    zones = fields.One2many('parking.zone', 'floor_id')
    slots = fields.Many2many('parking.slots', compute="get_slots")
    config_id = fields.Many2one('parking.pricing')
    description = fields.Text("Description", tracking=True)
    if_zones = fields.Boolean("Floor with zones?", tracking=True)
    floor_capacity = fields.Integer("Floor capacity",compute="get_floor_capacity", tracking=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.user.company_id, tracking=True)
    booked = fields.Integer(compute="get_bookings")
    available = fields.Integer(compute="get_bookings")
    website_size_x = fields.Integer('Size X', default=1)
    website_size_y = fields.Integer('Size Y', default=1)
    image=fields.Image(string="Image")
    street=fields.Char()
    state_id=fields.Many2one('res.country.state',  ondelete='restrict', domain="[('country_id', '=?', country_id)]")
    city=fields.Char()
    country_id=fields.Many2one('res.country', ondelete='restrict')
    zip=fields.Char()

    # map_location_id = fields.Many2one(
    #     'parkhub.map.location',
    #     string="Map Location",
    #     ondelete="cascade"
    # )
    # latitude = fields.Float(related='map_location_id.latitude', readonly=False)
    # longitude = fields.Float(related='map_location_id.longitude', readonly=False)
    # geojson = fields.Text(related='map_location_id.geojson', readonly=False)
    # map_preview = fields.Char(related='map_location_id.map_preview', readonly=False)
    map_preview = fields.Char(string="Map Preview")  # , compute="_compute_dummy", store=False)  # just to bind the widget
    geojson = fields.Text("GeoJSON Polygon")
    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Floor name must be unique !'),
    ]

    def get_name(self):
        for obj in self:
                obj.name = "FL-"+str(obj.id).zfill(2)

    def action_view_slots(self):
        slots = self.mapped('slots')
        action = self.env.ref('parkhub.slot_action').read()[0]
        if len(slots) >= 1:
            action['domain'] = [('id', 'in', slots.ids)]
            action['context'] = {'group_by' : 'zone_id'}
        else:
            action = {'type': 'ir.actions.act_window_close'}
        return action

    def get_bookings(self):
        for obj in self:
            obj.booked = 0
            obj.available = 0
            if obj.if_zones:
                for zone_id in obj.zones:
                    if zone_id.if_slots:
                        obj.booked += len(zone_id.slots.filtered(lambda obj: obj.status == 'not_available'))
                        obj.available += len(zone_id.slots.filtered(lambda obj: obj.status == 'available'))

    def get_slots(self):
        slots = []
        for zone in self.zones:
            if zone.if_slots:
                slots += zone.slots.ids
        self.slots = slots

    def get_floor_capacity(self):
        for obj in self:
            obj.floor_capacity = 0
            if obj.zones:
                obj.floor_capacity =  len(obj.zones)
                if not obj.if_zones:
                    obj.if_zones = True

    def update_geojson_from_zones(self):
        for floor in self:
            features = []
            for zone in floor.zones:
                if zone.geojson:
                    try:
                        geom = json.loads(zone.geojson)
                        features.append({
                            "type": "Feature",
                            "properties": {
                                "zone_id": zone.id,
                                "name": zone.name,
                                "vehicle_type": zone.vehicle_type.name if zone.vehicle_type else "",
                            },
                            "geometry": geom,
                        })
                    except Exception as e:
                        print(f"[ERROR] Invalid geojson for zone {zone.name}: {e}")
            floor.geojson = json.dumps({
                "type": "FeatureCollection",
                "features": features,
            }) if features else False

    def write(self, vals):
        if vals.get('if_zones') and not vals.get('zones'):
            raise UserError(_("Floor capacity should be greater than zero."))
        elif vals.get('if_zones') == False:
            for obj in self:
                for zone_id in obj.zones:
                    zone_id.slots.unlink()
                    zone_id.capacity = 0
                obj.zones.unlink()
                obj.floor_capacity = 0
        return super(ParkingFloor, self).write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        # for vals in vals_list:
        #     if not vals.get('map_location_id'):
        #         name = vals.get('name', 'Unnamed')
        #         location = self.env['parkhub.map.location'].create({'name': f'Map for {name}'})
        #         vals['map_location_id'] = location.id
        floors = super(ParkingFloor, self).create(vals_list)
        for floor in floors:
            if not floor.name:
                floor.get_name()
            if floor.if_zones and not floor.zones:
                raise UserError(_("Floor capacity should be greater than zero."))
        return floors

    # @api.onchange('map_location_id')
    # def _onchange_map_location_id(self):
    #     if not self.map_location_id:
    #         name = self.name or 'Unnamed'
    #         self.map_location_id = self.env['parkhub.map.location'].new({'name': f'Map for {name}'})

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        # if 'map_location_id' not in res:
        #     res['map_location_id'] = self.env['parkhub.map.location'].create({'name': 'Auto'}).id
        return res

    @api.onchange('country_id')
    def _onchange_country_id(self):
        for records in self:
            if records.country_id and records.country_id != records.state_id.country_id:
                records.state_id = False

    # @api.depends('map_location_id.latitude', 'map_location_id.longitude', 'map_location_id.geojson',
    #              'map_location_id.map_preview')
    # def _compute_map_location_fields(self):
    #     for rec in self:
    #         if rec.map_location_id and rec.map_location_id.ids:
    #             map_loc = self.env['parkhub.map.location'].browse(rec.map_location_id.ids[0])
    #             rec.latitude = map_loc.latitude
    #             rec.longitude = map_loc.longitude
    #             rec.geojson = map_loc.geojson
    #             rec.map_preview = map_loc.map_preview
    #         else:
    #             rec.latitude = False
    #             rec.longitude = False
    #             rec.geojson = False
    #             rec.map_preview = False
