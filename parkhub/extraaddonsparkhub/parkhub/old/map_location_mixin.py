from odoo import models, fields, api

class MapLocationMixin(models.AbstractModel):
    _name = 'parkhub.map.location.mixin'
    _description = "Mixin for map location attachment"

    map_location_id = fields.Many2one(
        'parkhub.map.location',
        string="Map Location",
        ondelete="cascade"
    )

    latitude = fields.Float(related='map_location_id.latitude', readonly=False)
    longitude = fields.Float(related='map_location_id.longitude', readonly=False)
    geojson = fields.Text(related='map_location_id.geojson', readonly=False)
    map_preview = fields.Char(related='map_location_id.map_preview', readonly=False)

    @api.onchange('map_location_id')
    def _onchange_map_location_id(self):
        if not self.map_location_id:
            display_name = self.name if hasattr(self, 'name') else self._origin.display_name
            self.map_location_id = self.env['parkhub.map.location'].new({
                'name': f'Map for {display_name}',
            })

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("map_location_id"):
                name = vals.get("name", "Unnamed")
                map_location = self.env['parkhub.map.location'].create({'name': f'Map for {name}'})
                vals["map_location_id"] = map_location.id
        return super(MapLocationMixin, self).create(vals_list)


    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        if 'map_location_id' not in res:
            res['map_location_id'] = self.env['parkhub.map.location'].create({'name': 'Auto'}).id
        return res

    def ensure_map_location(self):
        """Ensure all records have a map_location_id."""
        for record in self:
            if not record.map_location_id:
                name = record.name if hasattr(record, 'name') else record.display_name
                record.map_location_id = self.env['parkhub.map.location'].create({'name': f'Map for {name}'})
