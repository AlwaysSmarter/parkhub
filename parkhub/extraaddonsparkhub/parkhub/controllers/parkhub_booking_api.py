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
import json
from datetime import timedelta, datetime, timezone

from odoo.http import request, route
from .parkhub_api import ParkHubRestApi
from odoo.exceptions import UserError
from odoo import fields,_

class ParkHubRestApi(ParkHubRestApi):

    def _return_booking_json(self, booking, invoice, violation_data, existing_invoice = False):
        if not invoice:
            invoice = booking.invoice_id
        # Ensure the invoice partner has portal access
        portal_group = request.env.ref('base.group_portal')
        if portal_group and portal_group.id not in invoice.partner_id.user_ids.mapped('groups_id').ids:
            for user in invoice.partner_id.user_ids:
                user.sudo().write({'groups_id': [(4, portal_group.id)]})

        # Create access token if needed
        if not invoice.access_token:
            invoice.sudo()._portal_ensure_token()

        # Build public invoice link
        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        public_url = f"{base_url}/my/invoices/{invoice.id}?access_token={invoice.access_token}"

        response = {
            'existing': existing_invoice,
            'booking': {
                'id': booking.id,
                'name': booking.name,
                'vehicle_no': booking.vehicle_no,
                'check_in_date': booking.check_in.strftime('%Y-%m-%d') if booking.check_in else None,
                'check_in_hour': booking.check_in.strftime('%H:%M') if booking.check_in else None,
                'check_out_date': booking.check_out.strftime('%Y-%m-%d') if booking.check_out else None,
                'check_out_hour': booking.check_out.strftime('%H:%M') if booking.check_out else None,

                'floor_id': booking.floor_id.id,
                'zone_id': booking.zone_id.id if booking.zone_id else None,
                'slot_id': booking.slot_id.id if booking.slot_id else None,
                'duration': booking.duration,
                'total_amount': booking.total_amount,
            },
            'invoice': {
                'id': invoice.id,
                'amount_total': invoice.amount_total,
                'currency': invoice.currency_id.name,
                'state': invoice.state,
                'payment_state': invoice.payment_state,
                'public_url': public_url
            },
            'violation': violation_data
        }
        return response

    @staticmethod
    def clean_base64_padded(data):
        if not data:
            return None
        # Fix base64 padding
        missing_padding = len(data) % 4
        if missing_padding != 0:
            data += '=' * (4 - missing_padding)
        return data
    @route('/api/book-parking', type='http', auth='none', methods=['POST'], csrf=False)
    def book_parking(self, **kwargs):
        self.check_login(request)

        try:
            data = json.loads(request.httprequest.data or '{}')
        except Exception:
            return self.return_json_error(_("Invalid JSON in request body"), 400)

        vehicle_type_id = data.get("vehicle_type_id")
        vehicle_type_name = data.get("vehicle_type")
        possible_violation = data.get("possible_violation")

        if not possible_violation:
            data["possible_violation"] = "1"

        if not vehicle_type_id and vehicle_type_name:
            vehicle_type = request.env['vehicle.type'].sudo().search([
                ('name', 'ilike', vehicle_type_name)
            ], limit=1)
            if not vehicle_type:
                return self.return_json_error(_("Vehicle type '%s' not found") % str(vehicle_type_name), 400)
            data['vehicle_type_id'] = vehicle_type.id


        required_fields = ['floor_id', 'vehicle_type_id', 'vehicle_no', 'duration_selection']
        missing = [f for f in required_fields if not data.get(f)]
        if missing:
            missing_str = ', '.join(missing)
            return self.return_json_error(_("Missing required fields: %s") % str(missing_str), 400)

        user = request.env.user
        partner = user.partner_id

        is_manager = user.has_group('parkhub.group_parkhub_manager')
        is_controller = user.has_group('parkhub.group_parkhub_controller') or user.has_group(
            'parkhub.group_parkhub_controller_supervisor') or user.has_group(
            'parkhub.group_parkhub_controller_commander')
        if not is_controller and not is_manager:
            data.pop('proof_image', None)
            data.pop('proof_image_gis', None)
            #I am on a normal customer
            if not partner:
                return self.return_json_error(_("User has no linked client partner."), 403)
        else:
            #controller always sends pictures as proofs cannot create bookings for someone wihout proofs
            proof_image = data.get("proof_image")
            proof_image_gps = data.get("proof_image_gis")

            if not proof_image or not proof_image_gps:
                return self.return_json_error(_("Proof image not uploaded or the position is not set."), 403)

            controller_id = user.id #not changed yet
            client_vehicle = request.env['parkhub.client.vehicle'].sudo().search([('plate_number', '=', data['vehicle_no'])],
                                                                                 limit=1)

            if client_vehicle:
                partner = client_vehicle.partner_id
                # ensure we use the correct vehicle_type from the registry
                vehicle_type_id = client_vehicle.vehicle_type_id.id
            else:
                # fallback to anonymous
                partner = request.env['parking.booking']._get_anonymous_customer()


        # Compute check-in and check-out based on now and duration
        check_in = fields.Datetime.now()
        try:
            hours = int(data['duration_selection'])
            check_out = check_in + timedelta(hours=hours)
        except Exception:
            return self.return_json_error(_("Invalid duration selection"), 400)

        # Check for duplicate active booking
        overlapping = request.env['parking.booking'].sudo().search([
            ('vehicle_no', '=', data['vehicle_no']),
            ('state', 'in', ['new', 'allotted', 'invoiced']),
            ('check_out', '>', check_in),
            ('check_in', '<', check_out),
        ], limit=1)

        shoudCreate = True
        if overlapping:
            if not is_controller and not is_manager:
                return self.return_json_reponse(self._return_booking_json(overlapping, overlapping.invoice_id, True))
            else:
                shoudCreate = False

            #i am on a booking - i

        violation = None
        if shoudCreate:
            # Create new booking
            vals = {
                'customer': partner.id,
                'customer_name': partner.name,
                'vehicle_no': data['vehicle_no'],
                'vehicle_type': data['vehicle_type_id'],
                'possible_violation': data["possible_violation"],
                'floor_id': data['floor_id'],
                'zone_id': data.get('zone_id'),
                'slot_id': data.get('slot_id'),
                'duration_selection': str(data['duration_selection']),
                'check_in': check_in,
                'state': 'allotted',
                'company_id': request.env.company.id,
            }

            try:
                booking = request.env['parking.booking'].with_context(new_booking=True).sudo().create(vals)

                # Trigger onchange-like recomputations manually
                booking._compute_check_out_from_duration()
                booking._compute_duration()
                booking._compute_total_amount()
                booking.get_balance()

                # Force recompute fields and refresh from DB
                booking.flush_model()  # Correct method
                booking = booking.sudo().browse(booking.id)  # Reload record

                # Now safe to generate invoice
                invoice_action = booking.create_parking_invoice(confirm_invoice=True)
                invoice = booking.invoice_id

            except UserError as e:
                return self.return_json_error(str(e))
            except Exception as e:
                return self.return_json_error(_("Booking failed: %s") % str(e), 500)
        else:
            booking = overlapping
            invoice = booking.invoice_id
            # Try to find a violation linked to this booking
            violation = request.env['parking.violation'].sudo().search([
                ('booking_id', '=', booking.id)
            ], limit=1)

        try:
            if is_manager or is_controller:
                # Handle late proof image submission (controller only)

                proof_image = self.clean_base64_padded(data.pop("proof_image", None))
                proof_image_gps = data.pop("proof_image_gis", None)
                proof_time = fields.Datetime.now()
                proof_time_for_compare = datetime.now(timezone.utc)
                check_in = booking.check_in
                if check_in.tzinfo is None:
                    check_in = check_in.replace(tzinfo=timezone.utc)

                if proof_image and proof_image_gps and not violation:
                    base64.b64decode(proof_image)
                    # Store in appropriate field
                    if not booking.proof_img_1:
                        booking.write({
                            'proof_img_1': proof_image,
                            'proof_img_1_gis': proof_image_gps,
                            'proof_im_1_at': proof_time,
                            'controller_id': controller_id
                        })

                    # Check if image is submitted late
                    if (proof_time_for_compare - check_in).total_seconds() > 15 * 60:
                        booking.write({
                            'proof_img_2': proof_image,
                            'proof_img_2_gis': proof_image_gps,
                            'proof_im_2_at': proof_time,
                            'controller_id': controller_id
                        })

                        violation = request.env['parking.violation'].sudo().create({
                            'booking_id': booking.id,
                            'vehicle_no': booking.vehicle_no,
                            'violation_type': 'unpaid',
                            'proof_image_1': proof_image,
                            'proof_image_1_gis': proof_image_gps,
                            'officer_id': controller_id,
                            'observed_at': proof_time,
                            'violation_state': 'draft',
                            'legal_basis': _("Proof submitted more than 15 minutes after booking."),
                        })
        except UserError as e:
            return self.return_json_error(str(e))
        except Exception as e:
            return self.return_json_error(_("Booking failed: %s") % str(e), 500)

        violation_data = None
        if violation:
            base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
            violation_data = {
                'id': violation.id,
                'vehicle_no': violation.vehicle_no,
                'violation_type': violation.violation_type,
                'violation_state': violation.violation_state,
                'observed_at': violation.observed_at.isoformat() if violation.observed_at else None,
                'legal_basis': violation.legal_basis,
                'controller_name': violation.officer_id.name if violation.officer_id else '',
                'proof_image_url': f"{base_url}/web/image/parking.violation/{violation.id}/proof_image_1"
            }

        return self.return_json_reponse(self._return_booking_json(booking, invoice, violation_data, False))

    @route('/api/bookings', type='http', auth='none', methods=['GET'], csrf=False)
    def get_bookings(self, **kwargs):
        self.check_login(request)
        user = request.env.user
        partner = user.partner_id

        domain = []

        try:
            data = json.loads(request.httprequest.data or '{}')
            if not data or len(data) == 0:
                data = kwargs
        except Exception:
            return {'success': False, 'error': "Invalid JSON body"}

        # Security scope
        is_manager = user.has_group('parkhub.group_parkhub_manager')
        is_controller = user.has_group('parkhub.group_parkhub_controller') or user.has_group('parkhub.group_parkhub_controller_supervisor') or user.has_group('parkhub.group_parkhub_controller_commander')

        # 1. Portal user: only see own bookings
        if not (is_manager or is_controller):
            domain += [('customer', '=', partner.id)]

        # 2. Filters
        plate = data.get('vehicle_no')
        floor_id = data.get('floor_id')
        target_dt = fields.Datetime.now()

        date_str = data.get('datetime')  # ISO formatted datetime string
        if date_str != None and date_str != "":
            try:
                target_dt = datetime.fromisoformat(date_str)
            except ValueError:
                return self.return_json_error(_("Invalid datetime format. Use ISO8601."), 400)
        domain.append(('check_in', '<=', target_dt))
        domain.append(('check_out', '>=', target_dt))

        if plate:
            domain.append(('vehicle_no', 'ilike', plate))
        if floor_id:
            domain.append(('floor_id', '=', int(floor_id)))


        bookings = request.env['parking.booking'].sudo().search(domain)

        result = []
        for b in bookings:
            booking = {
                'id': b.id,
                'booking_no': b.name,
                'vehicle_no': b.vehicle_no,
                'vehicle_type': b.vehicle_type.name,
                'check_in': b.check_in.isoformat() if b.check_in else '',
                'check_out': b.check_out.isoformat() if b.check_out else '',
                'duration': b.duration,
                'total_amount': b.total_amount,
                'advance_amount': b.advance_amount,
                'balance': b.balance,
                'state': b.state,
                'floor': b.floor_id.name if b.floor_id else '',
                'zone': b.zone_id.name if b.zone_id else '',
                'slot': b.slot_id.name if b.slot_id else '',
            }
            invoice = b.invoice_id
            base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
            if invoice:
                booking['invoice'] = {
                    'id': invoice.id,
                    'amount_total': invoice.amount_total,
                    'currency': invoice.currency_id.name,
                    'state': invoice.state,
                    'payment_state': invoice.payment_state,
                    'public_url': f"{base_url}/my/invoices/{invoice.id}?access_token={invoice.access_token}"
                }

            violation = request.env['parking.violation'].sudo().search([
                ('booking_id', '=', b.id)
            ], limit=1)
            if violation:
                booking['violation'] = {
                    'id': violation.id,
                    'vehicle_no': violation.vehicle_no,
                    'violation_type': violation.violation_type,
                    'violation_state': violation.violation_state,
                    'observed_at': violation.observed_at.isoformat() if violation.observed_at else None,
                    'legal_basis': violation.legal_basis,
                    'controller_name': violation.officer_id.name if violation.officer_id else '',
                    'proof_image_url': f"{base_url}/web/image/parking.violation/{violation.id}/proof_image_1"
                }

            result.append(booking)

        return self.return_json_reponse(result)
