# -*- coding: utf-8 -*-
import json

import jwt
from odoo.http import request, route
from odoo import http, fields, _
from odoo.exceptions import UserError, ValidationError
from .parkhub_api import ParkHubRestApi
from datetime import timedelta, datetime

# Replace with your actual shared secret
JWT_SECRET = "your_shared_secret_here"

class ParkHubRestApi(ParkHubRestApi):
    @route('/api/payment/webhook', type='http', auth='none', methods=['POST'], csrf=False)
    def payment_webhook(self, **kwargs):
        admin_user = request.env.ref('base.user_admin')
        request.env = request.env(user=admin_user.id)

        try:
            data = json.loads(request.httprequest.data or '{}')
        except Exception:
            return self.return_json_error("Invalid JSON", 400)

        auth_header = request.httprequest.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return self.return_json_error("Missing or invalid Authorization header", 401)

        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return self.return_json_error("JWT has expired", 401)
        except jwt.InvalidTokenError:
            return self.return_json_error("Invalid JWT token", 401)

        vehicle_plate = data.get("plate_number")
        amount = float(data.get("amount", 0))
        parking_id = int(data.get("parking_id", 0))
        method = data.get("payment_method", "").lower()
        at_datetime_str = data.get("at_datetime", "") #Format "yyyy-mm-dd hh:nn:ss",
        try:
            at_datetime = datetime.strptime(at_datetime_str, "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            at_datetime = fields.Datetime.now()

        # vehicle_type handling
        vehicle_type_id = data.get("vehicle_type_id")
        vehicle_type_name = data.get("vehicle_type")

        if not vehicle_type_id and vehicle_type_name:
            vt = request.env['vehicle.type'].sudo().search([('name', 'ilike', vehicle_type_name)], limit=1)
            if not vt:
                return self.return_json_error(f"Vehicle type '{vehicle_type_name}' not found", 400)
            vehicle_type_id = vt.id

        if not vehicle_plate or not amount or not vehicle_type_id or not parking_id:
            return self.return_json_error("Missing plate_number, amount, parking_id or vehicle_type_id", 400)

        now = fields.Datetime.now()
        #Mark all bookings as inactive where check_out < now():
        expired = request.env['parking.booking'].sudo().search([
            ('active', '=', True),
            ('check_out', '<', now),
        ])
        for b in expired:
            # only release fully‐paid bookings
            if b.state == 'invoiced' and (b.invoice_id.state == 'paid' or b.invoice_id.payment_state == 'paid'):
                b.sudo().release_parking()
        # now mark them inactive
        expired.write({'active': False})


        try:
            booking = request.env['parking.booking'].sudo().search([
                ('vehicle_no', '=', vehicle_plate),
                ('active', '=', True),
                ('invoice_id', '!=', False),
                ('check_in', '<=', at_datetime),
                ('check_out', '>=', at_datetime),
            ], limit=1)


        except Exception as e:
            return self.return_json_error(_("Cannot retrieve booking at this time: %s") % str(e), 400)

        if booking:
            if booking.invoice_id and (booking.invoice_id.state == 'paid' or booking.invoice_id.payment_state == 'paid'):
                # Expired → mark inactive
                return self.return_json_error(_("Vehicle %s already has an active booking during this time.") % vehicle_plate)

        if not booking:
            # 1) Try to find a registered client vehicle (and its partner)
            client_vehicle = request.env['parkhub.client.vehicle'].sudo().search([('plate_number', '=', vehicle_plate)], limit=1)

            if client_vehicle:
                partner = client_vehicle.partner_id
                # ensure we use the correct vehicle_type from the registry
                vehicle_type_id = client_vehicle.vehicle_type_id.id
            else:
                # fallback to anonymous
                partner = request.env['parking.booking']._get_anonymous_customer()


            company = request.env['res.company'].sudo().search([], limit=1)
            if not company:
                raise UserError(_("No company found to assign journal to."))

            try:
                price_per_hour = self.get_price_per_hour(vehicle_type_id, company.id, parking_id)
                duration = max(1, int(amount / price_per_hour))  # Always at least 1 hour
            except Exception as e:
                return self.return_json_error(f"Cannot calculate duration from amount: {str(e)}", 400)

            booking = request.env['parking.booking'].with_context(new_booking=True).sudo().create({
                'customer': partner.id,
                'customer_name': partner.name,
                'vehicle_no': vehicle_plate,
                'vehicle_type': vehicle_type_id,
                'floor_id': parking_id,
                'duration_selection': str(duration),
                'check_in': at_datetime,
                'state': 'allotted',
                'company_id': company.id,
            })

            try:
                booking.create_parking_invoice(confirm_invoice=True)
            except Exception as e:
                return self.return_json_error(f"Failed to create invoice: {str(e)}", 500)

        invoice = booking.invoice_id


        request.env['parkhub.payment'].sudo().create({
            'booking_id': booking.id,
            'invoice_id': invoice.id,
            'vehicle_no': vehicle_plate,
            'amount_paid': amount,
            'payment_method': method,
            'extra_data': json.dumps(data),
            'transaction_time': fields.Datetime.now(),
        })

        try:
            journal = self.get_or_create_parkhub_journal()
        except Exception as e:
            return self.return_json_error(_("Failed to get or create journal: %s")%str(e), 500)

        try:
            payment_register = request.env['account.payment.register'].with_context(
                active_model='account.move',
                active_ids=[invoice.id]
            ).sudo().create({
                'payment_date': fields.Date.today(),
                'amount': amount,
                'journal_id': journal.id,
            })
            payment_register.action_create_payments()
        except Exception as e:
            return self.return_json_error(_("Failed to register payment: %s") % str(e), 500)

        return self.return_json_reponse({
            "success": True,
            "invoice_id": invoice.id,
            "booking_id": booking.id,
            "status": invoice.payment_state
        })

    def get_or_create_parkhub_journal(self):
        company = request.env['res.company'].sudo().search([], limit=1)
        if not company:
            raise UserError(_("No company found to assign journal to."))

        journal = request.env['account.journal'].sudo().search([
            ('name', '=', 'ParkHUB Payments'),
            ('type', '=', 'bank'),
            ('company_id', '=', company.id)
        ], limit=1)

        if journal:
            return journal

        account = request.env['account.account'].sudo().search([
            ('account_type', '=', 'asset_cash'),
            ('company_id', '=', company.id)
        ], limit=1)

        if not account:
            account = request.env['account.account'].sudo().create({
                'name': 'ParkHUB Bank',
                'code': 'PKHBB',
                'account_type': 'asset_cash',
                'company_id': company.id,
                'reconcile': True,
            })

        journal = request.env['account.journal'].sudo().create({
            'name': 'ParkHUB Payments',
            'type': 'bank',
            'code': 'PKHB',
            'company_id': company.id,
            'currency_id': company.currency_id.id,
            'default_account_id': account.id,
        })

        return journal

    def get_price_per_hour(self, vehicle_type_id, company_id, floor_id):
        pricing = request.env['parking.pricing'].sudo().search([
            ('vehicle_type', '=', vehicle_type_id),
            ('company_id', '=', company_id),
            ('floor_ids', 'in', floor_id),
            ('duration_type', '=', 'hourly'),
        ], limit=1)

        if not pricing:
            raise UserError(_("No hourly pricing rule found for this vehicle type and floor."))

        if pricing.fixed_price <= 0 or pricing.fixed_duration <= 0:
            raise UserError(_("Invalid pricing configuration: fixed price and duration must be positive."))

        return pricing.fixed_price / pricing.fixed_duration
