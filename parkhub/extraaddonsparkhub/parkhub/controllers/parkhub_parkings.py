# -*- coding: utf-8 -*-
#################################################################################
#
#    ThinkIT Ring SRL, Radu ICHIM
#    Copyright (C) 2025 ThinkIT Ring SRL (<https://www.thinkitring.com>).
#    Derived work based on Cybrosys' parkhub_api module.
#
#    This file is part of the parkhub_api module.
#    License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl-3.0.html)
#
#################################################################################
import base64
import magic
import json
import math
from odoo.http import route, request
from odoo import _
from shapely.geometry import shape, Point
from shapely.errors import ShapelyError
from .parkhub_api import ParkHubRestApi

def haversine_distance(lat1, lon1, lat2, lon2):
    """Return distance in meters between two lat/lon points."""
    R = 6371000  # Earth radius in meters
    φ1, φ2 = math.radians(lat1), math.radians(lat2)
    Δφ = math.radians(lat2 - lat1)
    Δλ = math.radians(lon2 - lon1)

    a = math.sin(Δφ/2)**2 + math.cos(φ1) * math.cos(φ2) * math.sin(Δλ/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

class ParkHubRestApi(ParkHubRestApi):

    @route('/api/parkings', type='http', auth='none', methods=['GET'], csrf=False)
    def get_filtered_parkings(self, **kwargs):
        admin_user = request.env.ref('base.user_admin')
        request.env = request.env(user=admin_user.id)

        try:
            data = json.loads(request.httprequest.data or '{}')
        except Exception:
            return {'success': False, 'error': "Invalid JSON body"}

        name_filter = data.get('name')
        lat = data.get('lat')
        lon = data.get('long')

        domain = [('active', '=', True)]
        if name_filter:
            domain.append(('name', 'ilike', name_filter))

        floors = request.env['parking.floor'].sudo().search(domain)
        results = []

        for floor in floors:
            try:
                result = {
                    'id': floor.id,
                    'name': floor.name if floor.name else 'Unnamed Parking',
                    'description': floor.description if floor.description else '',
                    'city': floor.city if floor.city else '',
                    'state': floor.state_id.name if floor.state_id else '',
                    'country': floor.country_id.name if floor.country_id else '',
                    'street': floor.street if floor.street else '',
                    'zip': floor.zip if floor.zip else '',
                    'latitude': floor.latitude if floor.latitude else 0.00,
                    'longitude': floor.longitude if floor.longitude else 0.00,
                    'booked': floor.booked if floor.booked else 0,
                    'available': floor.available if floor.available else 0,
                    'floor_capacity': floor.floor_capacity  if floor.floor_capacity else 0,
                    'geojson': json.loads(floor.geojson) if floor.geojson else {'type': 'Polygon', 'coordinates': []},
                    'image_url': f'/parking_image/{floor.id}',
                }

                if lat is not None and lon is not None and floor.geojson:
                    try:
                        geojson_obj = json.loads(floor.geojson)
                        polygon = shape(geojson_obj)
                        point = Point(float(lon), float(lat))  # GeoJSON is (lon, lat)

                        if polygon.contains(point):
                            result['distance_meters'] = 0
                        else:
                            distance = haversine_distance(
                                float(lat), float(lon),
                                float(floor.latitude), float(floor.longitude)
                            )
                            result['distance_meters'] = round(distance, 2)
                    except (ValueError, ShapelyError, TypeError) as e:
                        result['distance_meters'] = None

                results.append(result)

            except Exception as inner_err:
                continue  # Skip problematic floor entries silently

        return self.return_json_reponse(results)


    @route('/api/parking_image/<int:floor_id>', type='http', auth='public', methods=['GET'], csrf=False)
    def get_parking_image(self, floor_id, **kwargs):
        floor = request.env['parking.floor'].sudo().browse(floor_id)
        if not floor or not floor.exists():
            return request.make_response("Not found", headers=[('Content-Type', 'text/plain')], status=404)

        if not floor.image:
            return request.make_response("No image", headers=[('Content-Type', 'text/plain')], status=404)

        image_data = base64.b64decode(floor.image)
        mime = magic.Magic(mime=True)
        mime_type = mime.from_buffer(image_data)
        extension = mime_type.split('/')[-1]

        mime_type = {
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'gif': 'image/gif',
            'svg': 'image/svg+xml',
            'bmp': 'image/bmp',
        }.get(mime_type, 'application/octet-stream')

        return request.make_response(
            image_data,
            headers=[
                ('Content-Type', mime_type),
                ('Content-Length', str(len(image_data))),
                ('Content-Disposition', f'inline; filename=partner_{floor_id}.{extension}')
            ],
            status=200
        )