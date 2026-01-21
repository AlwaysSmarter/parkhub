from odoo import models, fields, api
from odoo.exceptions import UserError
import json

class MapLocation(models.Model):
    _name = 'parkhub.map.location'

    name = fields.Char(string="Name")
    latitude = fields.Float(string="Latitude", digits=(16, 6))
    longitude = fields.Float(string="Longitude", digits=(16, 6))
    geojson = fields.Text("GeoJSON Polygon")

    auto_latitude = fields.Float(string="Auto Latitude", compute="_compute_center_from_geojson", store=True)
    auto_longitude = fields.Float(string="Auto Longitude", compute="_compute_center_from_geojson", store=True)

    map_preview = fields.Char(string="Map Preview") #, compute="_compute_dummy", store=False)  # just to bind the widget

    @api.depends('geojson')
    def _compute_center_from_geojson(self):
        for rec in self:
            rec.auto_latitude = 0.0
            rec.auto_longitude = 0.0
            if rec.geojson:
                try:
                    geo = json.loads(rec.geojson)
                    coords = geo.get('coordinates', [])
                    if geo.get('type') == 'Polygon' and coords:
                        ring = coords[0]  # outer ring
                        if ring:
                            lats = [pt[1] for pt in ring]
                            lngs = [pt[0] for pt in ring]
                            rec.auto_latitude = sum(lats) / len(lats)
                            rec.auto_longitude = sum(lngs) / len(lngs)
                    else:
                        raise UserError("GeoJSON must be of type 'Polygon' with valid coordinates.")
                except (ValueError, TypeError, KeyError) as e:
                    raise UserError(f"Invalid GeoJSON format: {e}")

    @api.onchange('geojson')
    def _onchange_geojson_sync_coords(self):
        for rec in self:
            if rec.geojson:
                rec.latitude = rec.auto_latitude
                rec.longitude = rec.auto_longitude

    def _compute_dummy(self):
        for record in self:
            record.map_preview = ""