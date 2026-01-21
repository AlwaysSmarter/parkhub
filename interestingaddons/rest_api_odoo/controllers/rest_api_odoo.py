# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2024-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Sruthi Pavithran (odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
import json
import logging
from datetime import datetime

from odoo import http, fields
from odoo.http import Controller, request, route, Response

from odoo.http import request

_logger = logging.getLogger(__name__)


class RestApi(http.Controller):
    """This is a controller which is used to generate responses based on the
    api requests"""

    def auth_api_key_v2(self, api_key, token):
        """Authenticate the API key and create a session."""
        request.session.db = 'raduichim'
        db_name = request.session.db
        _logger.info(f"Attempting authentication for db: {db_name} with API key: {api_key}")

        user = request.env['res.users'].sudo().search([('api_key', '=', api_key)], limit=1)
        if not user:
            _logger.error(f"API Key not found or invalid for db: {db_name}")
            return ("<html><body><h2>Invalid <i>API Key</i>!</h2></body></html>")
        try:
            request.session.authenticate(request.session.db, user.login, token)
            _logger.info(f"Authenticated user: {user} on db: {request.session.db} with {token}")
            return True
        except Exception as e:
            _logger.error(f"Authentication failed for db: {db_name}, user: {user.login}. Error: {str(e)}")
            return ("<html><body><h2>Authentication Failed!</h2></body></html>")

    def auth_api_key(self, api_key):
        """This function is used to authenticate the api-key when sending a
        request"""
        user_id = request.env['res.users'].sudo().search([('api_key', '=', api_key)])
        if api_key is not None and user_id:
             response = True
        elif not user_id:
            response = ('<html><body><h2>Invalid <i>API Key</i> '
                        '!</h2></body></html>')
        else:
            response = ("<html><body><h2>No <i>API Key</i> Provided "
                        "!</h2></body></html>")
        return response

    def generate_response(self, method, model, rec_id):
        """This function is used to generate the response based on the type
        of request and the parameters given"""
        option = request.env['connection.api'].search(
            [('model_id', '=', model)], limit=1)
        model_name = option.model_id.model
        if method != 'DELETE':
            data = json.loads(request.httprequest.data)
        else:
            data = {}
        fields = []
        if data:
            for field in data['fields']:
                fields.append(field)
        if not fields and method != 'DELETE':
            return ("<html><body><h2>No fields selected for the model"
                    "</h2></body></html>")
        if not option:
            return ("<html><body><h2>No Record Created for the model"
                    "</h2></body></html>")
        try:
            if method == 'GET':
                fields = []
                for field in data['fields']:
                    fields.append(field)
                if not option.is_get:
                    return ("<html><body><h2>Method Not Allowed"
                            "</h2></body></html>")
                else:
                    datas = []
                    if rec_id != 0:
                        partner_records = request.env[
                            str(model_name)
                        ].search_read(
                            domain=[('id', '=', rec_id)],
                            fields=fields
                        )

                        # Manually convert datetime fields to string format
                        for record in partner_records:
                            for key, value in record.items():
                                if isinstance(value, datetime):
                                    record[key] = value.isoformat()
                        data = json.dumps({
                            'records': partner_records
                        })
                        datas.append(data)
                        return request.make_response(data=datas)
                    else:
                        partner_records = request.env[
                            str(model_name)
                        ].search_read(
                            domain=[],
                            fields=fields
                        )

                        # Manually convert datetime fields to string format
                        for record in partner_records:
                            for key, value in record.items():
                                if isinstance(value, datetime):
                                    record[key] = value.isoformat()

                        data = json.dumps({
                            'records': partner_records
                        })
                        datas.append(data)
                        return request.make_response(data=datas)
        except:
            return ("<html><body><h2>Invalid JSON Data"
                    "</h2></body></html>")
        if method == 'POST':
            if not option.is_post:
                return ("<html><body><h2>Method Not Allowed"
                        "</h2></body></html>")
            else:
                try:
                    data = json.loads(request.httprequest.data)
                    datas = []
                    new_resource = request.env[str(model_name)].create(
                        data['values'])
                    partner_records = request.env[
                        str(model_name)].search_read(
                        domain=[('id', '=', new_resource.id)],
                        fields=fields
                    )
                    new_data = json.dumps({'New resource': partner_records, })
                    datas.append(new_data)
                    return request.make_response(data=datas)
                except:
                    return ("<html><body><h2>Invalid JSON Data"
                            "</h2></body></html>")
        if method == 'PUT':
            if not option.is_put:
                return ("<html><body><h2>Method Not Allowed"
                        "</h2></body></html>")
            else:
                if rec_id == 0:
                    return ("<html><body><h2>No ID Provided"
                            "</h2></body></html>")
                else:
                    resource = request.env[str(model_name)].browse(
                        int(rec_id))
                    if not resource.exists():
                        return ("<html><body><h2>Resource not found"
                                "</h2></body></html>")
                    else:
                        try:
                            datas = []
                            data = json.loads(request.httprequest.data)
                            resource.write(data['values'])
                            partner_records = request.env[
                                str(model_name)].search_read(
                                domain=[('id', '=', resource.id)],
                                fields=fields
                            )
                            new_data = json.dumps(
                                {'Updated resource': partner_records,
                                 })
                            datas.append(new_data)
                            return request.make_response(data=datas)

                        except:
                            return ("<html><body><h2>Invalid JSON Data "
                                    "!</h2></body></html>")
        if method == 'DELETE':
            if not option.is_delete:
                return ("<html><body><h2>Method Not Allowed"
                        "</h2></body></html>")
            else:
                if rec_id == 0:
                    return ("<html><body><h2>No ID Provided"
                            "</h2></body></html>")
                else:
                    resource = request.env[str(model_name)].browse(
                        int(rec_id))
                    if not resource.exists():
                        return ("<html><body><h2>Resource not found"
                                "</h2></body></html>")
                    else:

                        records = request.env[
                            str(model_name)].search_read(
                            domain=[('id', '=', resource.id)],
                            fields=['id', 'display_name']
                        )
                        remove = json.dumps(
                            {"Resource deleted": records,
                             })
                        resource.unlink()
                        return request.make_response(data=remove)

    @http.route(['/send_request'], type='http',
                auth='none',
                methods=['GET', 'POST', 'PUT', 'DELETE'], csrf=False)
    def fetch_data(self, **kw):
        """This controller will be called when sending a request to the
        specified url, and it will authenticate the api-key and then will
        generate the result"""
        http_method = request.httprequest.method
        api_key = request.httprequest.headers.get('api-key')
        auth_api = self.auth_api_key(api_key)
        model = kw.get('model')
        username = request.httprequest.headers.get('login')
        password = request.httprequest.headers.get('password')
        request.session.authenticate(request.session.db, username,
                                     password)
        model_id = request.env['ir.model'].search(
            [('model', '=', model)])
        if not model_id:
            return ("<html><body><h3>Invalid model, check spelling or maybe "
                    "the related "
                    "module is not installed"
                    "</h3></body></html>")

        if auth_api == True:
            if not kw.get('Id'):
                rec_id = 0
            else:
                rec_id = int(kw.get('Id'))
            result = self.generate_response(http_method, model_id.id, rec_id)
            return result
        else:
            return auth_api

    @http.route(['/odoo_connect'], type="http", auth="none", csrf=False,
                methods=['GET'])
    def odoo_connect(self, **kw):
        """This is the controller which initializes the api transaction by
        generating the api-key for specific user and database"""

        username = request.httprequest.headers.get('login')
        password = request.httprequest.headers.get('password')
        db = request.httprequest.headers.get('db')
        try:
            request.session.update(http.get_default_session(), db=db)
            auth = request.session.authenticate(request.session.db, username,
                                                password)
            user = request.env['res.users'].browse(auth)
            api_key = request.env.user.generate_api(username)
            datas = json.dumps({"Status": "auth successful",
                                "User": user.name,
                                "api-key": api_key})
            return request.make_response(data=datas)
        except:
            return ("<html><body><h2>wrong login credentials"
                    "</h2></body></html>")

    @http.route(['/create_parking_booking'], type="http", auth="none", csrf=False,
                methods=['POST', 'GET'])
    def create_parking_booking(self, **kwargs):
        try:
            _logger.info("Received booking request: %s", kwargs)
            _logger.info("Received booking headers: %s", request.httprequest.headers)
            api_key = request.httprequest.headers.get('api-key')
            token = request.httprequest.headers.get('password')
            auth_api = self.auth_api_key_v2(api_key, token)
            if auth_api != True:
                return auth_api

            # http_method = request.httprequest.method
            # api_key = request.httprequest.headers.get('api-key')
            # #auth_api = self.auth_api_key(api_key)
            # model = kwargs.get('model')
            # username = request.httprequest.headers.get('login')
            # password = request.httprequest.headers.get('password')
            # request.session.authenticate(request.session.db, username,
            #                              password)

            # Support both JSON and HTTP params
            if request.httprequest.content_type == 'application/json':
                data = request.jsonrequest
            else:
                if request.httprequest.method == "POST":
                    data = request.params
                else:
                    data = kwargs

            model_name = data.get('model', None)
            if model_name != 'parking.booking':
                return {"error": "Invalid model"}

            # Extract booking data
            customer_name = data.get('customer', 'Ion Vasile')
            company_name = data.get('company', 'Primaria  Chiajna')
            vehicle_no = data.get('vehicle_no', 'B111YYY')
            vehicle_type_name = data.get('vehicle_type', 'Autoturisme')
            check_in = fields.Datetime.now()

            # Check if vehicle already has an active booking
            existing_booking = request.env['parking.booking'].sudo().search([
                ('vehicle_no', '=', vehicle_no),
                ('check_out', '=', False),  # No checkout means it's active
                ('state', '!=', 'released')
            ], limit=1)

            if existing_booking:
                result = {
                    "success":False, "error": f"Vehicle {vehicle_no} already has an active booking (Booking ID: {existing_booking.id})."
                }
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            # Ensure Company Exists
            company = request.env['res.company'].sudo().search([('name', '=', company_name)], limit=1)
            if not company:
                result = {
                    "success":False, "error": "Company not found"
                }
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            # Ensure Customer Exists (or create new one)
            customer = request.env['res.partner'].sudo().search([('name', '=', customer_name)], limit=1)
            if not customer:
                customer = request.env['res.partner'].sudo().create({
                    'name': customer_name,
                    'complete_name': customer_name,
                    'company_id': company.id,
                    'lang':'en_US',
                    'customer_rank': 1,  # Ensure it's a customer
                    'is_company': False,  # Ensures it's treated as a person, set True for companies
                    'type': 'contact',  # Mark as a customer
                    'active': True,  # Mark as a customer
                    'email': f"{customer_name.lower().replace(' ', '.')}@mailinator.com",  # Dummy email if required
                })
                request.env.cr.commit()

                customer = request.env['res.partner'].sudo().search([('name', '=', customer_name)], limit=1)
                if not customer:
                    result = {
                        "success": False, "error": "Customer not found"
                    }
                    return Response(
                        json.dumps(result),
                        content_type='application/json',
                        status=200
                    )

            # Ensure Vehicle Type Exists
            vehicle_type = request.env['vehicle.type'].sudo().search([('name', '=', vehicle_type_name)], limit=1)
            if not vehicle_type:
                result = {
                    "success": False, "error": "Vehicle type not found"
                }
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            # Find the first available pricing for this vehicle type
            pricing = request.env['parking.pricing'].sudo().search([
                ('vehicle_type', '=', vehicle_type.id),
                ('company_id', '=', company.id),
            ], order='id asc', limit=1)

            if not pricing:
                result = {
                    "success": False, "error": "No pricing found for this vehicle type."
                }
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            # Find the first available parking zone
            available_zone = request.env['parking.zone'].sudo().search([
                ('floor_id', 'in', pricing.floor_ids.ids),
                ('active', '=', True)
            ], order='id asc', limit=1)

            if not available_zone:
                result = {
                    "success": False, "error": "No available parking zones."
                }
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            # Find the first available slot in the selected zone
            available_slot = request.env['parking.slots'].sudo().search([
                ('zone_id', '=', available_zone.id),
                ('status', '=', 'available')
            ], order='id asc', limit=1)

            if not available_slot:
                result = {
                    "success": False, "error": "No available parking slots in the selected zone."
                }
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            # Mark slot as "not available"
            available_slot.sudo().write({'status': 'not_available'})
            request.env.cr.commit()

            # Calculate total price based on pricing rules
            total_amount = pricing.fixed_price

            # Create Parking Booking
            booking = request.env['parking.booking'].sudo().create({
                'customer': customer.id,
                'customer_name': customer.name,
                'company_id': company.id,
                'vehicle_type': vehicle_type.id,
                'vehicle_no': vehicle_no,
                'check_in': check_in,
                'state': 'new',
                'pricing': pricing.id,
                'currency_id': company.currency_id.id,
                'zone_id': available_zone.id,
                'floor_id': available_zone.floor_id.id,
                'slot_id': available_slot.id,
                'pricelist_id': pricing.pricelist_id.id,
                'total_amount': total_amount,
                'advance_amount' : 0.00
            })
            request.env.cr.commit()

            result =  {
                "success": True,
                "message": f"Booking created successfully with ID: {booking.id}",
                "booking_id": booking.id
            }

            try:
                # Return JSON response
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )
            except Exception as e:
                # Return an error response
                return Response(
                    json.dumps({'error': str(e)}),
                    content_type='application/json',
                    status=500
                )

        except Exception as e:
            _logger.error("Error creating booking: %s", str(e))
            return {"error": str(e)}

    @http.route('/upload_proof', type='http',
                    auth='none',
                    methods=['POST'], csrf=False)
    def upload_proof_image(self, **kwargs):
            api_key = request.httprequest.headers.get('api-key')
            token = request.httprequest.headers.get('password')
            auth_api = self.auth_api_key_v2(api_key, token)
            if auth_api != True:
                return auth_api

            # Support both JSON and HTTP params
            if request.httprequest.content_type == 'application/json':
                data = request.jsonrequest
            else:
                if request.httprequest.method == "POST":
                    data = request.params
                else:
                    data = kwargs
            """
            API to upload proof images for a parking booking.

            :param booking_id: int - ID of the parking.booking record
            :param image_1: str (base64) - Proof image 1 (optional)
            :param image_2: str (base64) - Proof image 2 (optional)
            :return: dict - Success or failure message
            """

            try:
                booking_id = data.get('booking_id')
                if booking_id == "":
                    raise Exception("Empty booking_id")
                image = data.get("image")
                if image == "":
                    raise Exception("Empty image")

                # Fetch the parking booking record
                booking = request.env['parking.booking'].sudo().browse(booking_id)

                if not booking.exists():
                    return {"status": "error", "message": "Booking not found"}

                update_values = {}

                if image:
                    if booking.proof_image_1 is None:
                        # Process image 1
                        update_values['proof_img_1'] = image
                        update_values['proof_im_1_at'] = fields.Datetime.now()
                    else:
                        update_values['proof_img_2'] = image
                        update_values['proof_im_2_at'] = fields.Datetime.now()

                # Update the booking record
                booking.sudo().write(update_values)

                result = {"success": True, "message": "Image uploaded successfully"}
                # Return JSON response
                return Response(
                    json.dumps(result),
                    content_type='application/json',
                    status=200
                )

            except Exception as e:
                return Response(
                    json.dumps({'error': str(e)}),
                    content_type='application/json',
                    status=500
                )
