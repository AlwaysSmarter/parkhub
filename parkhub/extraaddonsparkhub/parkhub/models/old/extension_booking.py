from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ParkingBooking(models.Model):
    _inherit = 'parking.booking'

    # FLEXIBLE CUSTOMER/AUTO
    client_vehicle_id = fields.Many2one(
        'parkhub.client.vehicle',
        string="Client Vehicle",
        domain="[('partner_id', '=', customer)]"
    )

    @api.onchange('client_vehicle_id')
    def _onchange_client_vehicle(self):
        if self.client_vehicle_id:
            self.vehicle_no = self.client_vehicle_id.plate_number
            self.vehicle_type = self.client_vehicle_id.vehicle_type_id.id

    @api.onchange('customer')
    def _onchange_customer(self):
        self.client_vehicle_id = False

    @api.model_create_multi
    def create(self, vals_list):
        bookings = super().create(vals_list)

        anonUser = self.env['parking.booking'].sudo()._get_anonymous_customer()
        for booking in bookings:
            # If customer exists and client_vehicle not used
            if booking.customer and not booking.client_vehicle_id and booking.vehicle_no:
                existing = self.env['parkhub.client.vehicle'].sudo().search([
                    ('partner_id', '=', booking.customer.id),
                    ('plate_number', '=', booking.vehicle_no)
                ], limit=1)

                #save only for non anymous user
                if not existing and anonUser.id != booking.customer.id:
                    self.env['parkhub.client.vehicle'].sudo().create({
                        'partner_id': booking.customer.id,
                        'plate_number': booking.vehicle_no,
                        'name': booking.vehicle_type.name if booking.vehicle_type else '',
                        'vehicle_type_id': booking.vehicle_type.id if booking.vehicle_type else False,
                    })

        return bookings
