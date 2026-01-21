# parkhub/controllers/client_vehicle_portal.py
from odoo import http
from odoo.http import request
from odoo import _

class ParkhubClientVehiclePortal(http.Controller):

    @http.route(['/my/vehicles'], type='http', auth="user", website=True)
    def portal_vehicles(self, **kwargs):
        partner = request.env.user.partner_id
        vehicles = request.env['parkhub.client.vehicle'].sudo().search([('partner_id', '=', partner.id)])
        return request.render("parkhub.parkhub_client_vehicle_template_portal_list", {
            'vehicles': vehicles,
        })

    @http.route(['/my/vehicles/add'], type='http', auth="user", website=True, csrf=False)
    def portal_add_vehicle(self, **post):
        Vehicle = request.env['parkhub.client.vehicle'].sudo()
        VehicleType = request.env['vehicle.type'].sudo()
        partner = request.env.user.partner_id

        if post and 'make' in post:
            Vehicle.create({
                'partner_id': partner.id,
                'name': post.get('make'),
                'model': post.get('model'),
                'fuel_type': post.get('fuel_type'),
                'plate_number': post.get('plate'),
                'vehicle_type_id': int(post.get('vehicle_type_id', 0)) or False,
            })
            return request.redirect('/my/vehicles')

        return request.render("parkhub.parkhub_client_vehicle_template_portal_form", {
            'vehicle': None,
            'vehicle_types': VehicleType.search([]),
        })

    @http.route(['/my/vehicles/<int:vehicle_id>/edit'], type='http', auth="user", website=True, csrf=False)
    def portal_edit_vehicle(self, vehicle_id, **post):
        Vehicle = request.env['parkhub.client.vehicle'].sudo()
        VehicleType = request.env['vehicle.type'].sudo()
        vehicle = Vehicle.browse(vehicle_id)

        if not vehicle or vehicle.partner_id.id != request.env.user.partner_id.id:
            return request.not_found()

        if post and 'make' in post:
            vehicle.write({
                'name': post.get('make'),
                'model': post.get('model'),
                'fuel_type': post.get('fuel_type'),
                'plate_number': post.get('plate'),
                'vehicle_type_id': int(post.get('vehicle_type_id', 0)) or False,
            })
            return request.redirect('/my/vehicles')

        return request.render("parkhub.parkhub_client_vehicle_template_portal_form", {
            'vehicle': vehicle,
            'vehicle_types': VehicleType.search([]),
        })
