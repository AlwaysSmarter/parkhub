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

import json
from odoo import _
from odoo.http import request, route
from .parkhub_api import ParkHubRestApi
from odoo.exceptions import ValidationError

class ParkHubRestApi(ParkHubRestApi):

    @route('/api/vehicles', type='http', auth='none', methods=['POST'], csrf=False)
    def add_vehicle(self, **kwargs):
        self.check_login(request)
        try:
            vehicle_data = json.loads(request.httprequest.data or '{}')
        except Exception:
            return self.return_json_error(_("Invalid JSON in request body"), 400)

        user = request.env.user
        partner_id = user.partner_id.id
        if not partner_id:
            return self.return_json_error(_("User is not linked to a client (partner)"), 403)

        vehicle_data['partner_id'] = partner_id  # Force ownership

        # Resolve vehicle_type by name if needed
        if 'vehicle_type_id' not in vehicle_data and 'vehicle_type' in vehicle_data:
            vehicle_type_name = vehicle_data.pop('vehicle_type')
            vehicle_type = request.env['vehicle.type'].sudo().search([
                ('name', 'ilike', vehicle_type_name)
            ], limit=1)

            if not vehicle_type:
                return self.return_json_error(_("Vehicle type '%s' not found") % str(vehicle_type_name), 400)

            vehicle_data['vehicle_type_id'] = vehicle_type.id

        if 'vehicle_type_id' not in vehicle_data:
            return self.return_json_error(_("Missing required field 'vehicle_type_id' or 'vehicle_type'"), 400)

        # Check for duplicate plate number for the same partner
        existing = request.env['parkhub.client.vehicle'].sudo().search([
            ('plate_number', '=', vehicle_data.get('plate_number')),
            ('partner_id', '=', partner_id)
        ], limit=1)

        if existing:
            return self.return_json_error(_("Vehicle with plate '%s' already exists.") % str(vehicle_data.get('plate_number')), 409)

        try:
            vehicle = request.env['parkhub.client.vehicle'].sudo().create(vehicle_data)
            return self.return_json_reponse({
                'id': vehicle.id,
                'name': vehicle.name,
                'model': vehicle.model,
                'fuel_type': vehicle.fuel_type,
                'plate_number': vehicle.plate_number,
                'vehicle_type_id': vehicle.vehicle_type_id.id
            })
        except Exception as e:
            return self.return_json_error(str(e))

    @route('/api/vehicles/<int:vehicle_id>', type='http', auth='none', methods=['PUT'], csrf=False)
    def edit_vehicle(self, vehicle_id, **kwargs):
        self.check_login(request)
        try:
            vehicle_data = json.loads(request.httprequest.data or '{}')
        except Exception:
            return self.return_json_error(_("Invalid JSON in request body"), 400)

        user = request.env.user
        partner_id = user.partner_id.id

        vehicle = request.env['parkhub.client.vehicle'].sudo().browse(vehicle_id)
        if not vehicle.exists() or vehicle.partner_id.id != partner_id:
            return self.return_json_error(_("Vehicle not found or unauthorized"), 403)

        # Resolve vehicle_type if provided as name
        if 'vehicle_type_id' not in vehicle_data and 'vehicle_type' in vehicle_data:
            vehicle_type_name = vehicle_data.pop('vehicle_type')
            vehicle_type = request.env['vehicle.type'].sudo().search([
                ('name', 'ilike', vehicle_type_name)
            ], limit=1)

            if not vehicle_type:
                return self.return_json_error(_("Vehicle type '%s' not found") % str(vehicle_type_name), 400)

            vehicle_data['vehicle_type_id'] = vehicle_type.id

        # Ensure vehicle_type_id is present
        if 'vehicle_type_id' not in vehicle_data and not vehicle.vehicle_type_id:
            return self.return_json_error(_("Missing required 'vehicle_type_id' or 'vehicle_type'"), 400)

        # Prevent duplicate plate_number (only if being changed)
        new_plate = vehicle_data.get('plate_number')
        if new_plate and new_plate != vehicle.plate_number:
            existing = request.env['parkhub.client.vehicle'].sudo().search([
                ('plate_number', '=', new_plate),
                ('partner_id', '=', partner_id),
                ('id', '!=', vehicle_id)
            ], limit=1)

            if existing:
                return self.return_json_error(_("Another vehicle with plate '%s' already exists.") % str(new_plate), 409)

        try:
            vehicle.write(vehicle_data)
            return self.return_json_reponse({'id': vehicle.id, 'updated': True})
        except Exception as e:
            return self.return_json_error(str(e))

    @route('/api/vehicles/<int:vehicle_id>', type='http', auth='none', methods=['DELETE'], csrf=False)
    def delete_vehicle(self, vehicle_id, **kwargs):
        self.check_login(request)
        user = request.env.user
        partner_id = user.partner_id.id

        vehicle = request.env['parkhub.client.vehicle'].sudo().browse(vehicle_id)
        if not vehicle.exists() or vehicle.partner_id.id != partner_id:
            return self.return_json_error(_("Vehicle not found or unauthorized"), 403)

        vehicle.unlink()
        return self.return_json_reponse({'deleted': True})

    @route('/api/vehicles', type='http', auth='none', methods=['GET'], csrf=False)
    def list_vehicles(self, **kwargs):
        self.check_login(request)
        user = request.env.user
        partner_id = user.partner_id.id

        # Base domain: restrict to vehicles owned by logged-in user
        domain = [('partner_id', '=', partner_id)]

        try:
            data = json.loads(request.httprequest.data or '{}')
        except Exception:
            return self.return_json_error(_("Invalid JSON in request body"), 400)

        # Secure: remove any partner_id filters
        extra_filters = data.get('filters', [])
        if not isinstance(extra_filters, list):
            return self.return_json_error(_("'filters' must be a list"), 400)

        for filt in extra_filters:
            if isinstance(filt, list) and filt[0] == 'partner_id':
                continue  # skip partner_id override
            domain.append(filt)

        fields = data.get('fields', [])
        if not fields:
            fields = [
                'id', 'name', 'model', 'vehicle_type_id', 'fuel_type', 'plate_number', 'partner_id'
            ]

        vehicles = request.env['parkhub.client.vehicle'].sudo().search_read(domain, fields)
        return self.return_json_reponse(vehicles)
