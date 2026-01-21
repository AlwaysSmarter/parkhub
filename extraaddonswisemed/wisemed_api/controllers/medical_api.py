# -*- coding: utf-8 -*-
#################################################################################
#
#    ThinkIT Ring SRL, Radu ICHIM
#    Copyright (C) 2025 ThinkIT Ring SRL (<https://www.thinkitring.com>).
#    Derived work based on Cybrosys' wisemed_api module.
#
#    This file is part of the wisemed_api module.
#    License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl-3.0.html)
#
#################################################################################
import json
import logging
from datetime import datetime
import requests
from odoo import http
from odoo.http import Controller, request, route, Response
from ..jwt_utils import verify_jwt_token, create_jwt_token

_logger = logging.getLogger(__name__)


class WMRestApi(Controller):
    """This is a controller which is used to generate responses based on the
    api requests"""
    def _del_response(self, model_obj, rec_id):
        resource = request.env[str(str(model_obj.model_id.model))].browse(
            int(rec_id))

        if not resource.exists():
            return self.return_json_error("Resource not found")
        records = request.env[
            str(str(model_obj.model_id.model))].search_read(
            domain=[('id', '=', resource.id)],
            fields=['id', 'display_name']
        )
        remove = json.dumps({"Resource deleted": records, })
        resource.unlink()
        return  self.return_json_reponse({})
    def _put_response(self, model_obj, rec_id, data, return_fields):
        resource = request.env[str(model_obj.model_id.model)].browse(
            int(rec_id))
        if not resource.exists():
            return self.return_json_error("Resource not found")

        resource.write(data['values'])
        found_records = request.env[
            str(model_obj.model_id.model)].search_read(
            domain=[('id', '=', resource.id)],
            fields=return_fields
        )
        datas = []
        datas.append(found_records)
        return  self.return_json_reponse(datas)
    def _post_response(self, model_obj, data, return_fields):
        datas = []
        new_resource = request.env[str(model_obj.model_id.model)].create(
            data['values'])
        found_records = request.env[
            str(model_obj.model_id.model)].search_read(
            domain=[('id', '=', new_resource.id)],
            fields=return_fields
        )
        new_data = json.dumps({'New resource': found_records, })
        datas.append(new_data)
        return self.return_json_reponse(datas)
    def _get_response(self, model_obj, fields, filters):
        found_records = request.env[
            str(model_obj.model_id.model)
        ].search_read(
            domain=filters,
            fields=fields
        )

        # Manually convert datetime fields to string format
        for record in found_records:
            for key, value in record.items():
                if isinstance(value, datetime):
                    record[key] = value.isoformat()

        return self.return_json_reponse(found_records)
    def generate_response(self, method, model_id, rec_id):
        """This function is used to generate the response based on the type
        of request and the parameters given"""
        model_obj = request.env['connection.api'].search(
            [('model_id', '=', model_id)], limit=1)
        if not model_obj:
            return self.return_json_error(f"No Record Created for the model 2 {model_id}")

        model_name = model_obj.model_id.model
        data = json.loads(request.httprequest.data)
        fields = []
        filters = []
        if data:
            if 'fields' in data:
                for field in data['fields']:
                    fields.append(field)
            if 'filters' in data:
                filters = data['filters']  # Retrieve filters from the body
        if not fields and method != 'DELETE':
            return self.return_json_error("No fields selected for the model")

        try:
            match method:
                case 'GET':
                    if not model_obj.is_get:
                        return self.return_json_error(f"Method Not Allowed ({method})")

                    if rec_id != 0:
                        filters = [('id', '=', rec_id)] + filters
                    return self._get_response(model_obj, fields, filters)
                case 'POST':
                    if not model_obj.is_post:
                        return self.return_json_error(f"Method Not Allowed ({method})")

                    try:
                        data = json.loads(request.httprequest.data)
                        return self._post_response(model_obj, data, fields)
                    except:
                        return self.return_json_error("Invalid JSON Data")
                case 'PUT':
                    if not model_obj.is_put:
                        return self.return_json_error(f"Method Not Allowed ({method})")
                    if rec_id == 0:
                        return self.return_json_error("No ID Provided")

                    try:
                        data = json.loads(request.httprequest.data)
                        return self._put_response(model_obj, rec_id, data, fields)
                        return self._put_response(model_obj, rec_id, data, fields)
                    except:
                        return self.return_json_error("Invalid JSON Data")
                case 'DELETE':
                    if not model_obj.is_delete:
                        return self.return_json_error(f"Method Not Allowed ({method})")
                    if rec_id == 0:
                        return self.return_json_error("No ID Provided")

                    return self._del_response(model_obj, rec_id)
        except:
            return self.return_json_error(f"Invalid JSON Data - Fields: {fields}<br>Filters: {filters}<br>Model: {model}")
    def return_json_reponse(self, obj, status=200):
        return Response(
            json.dumps({'success':True, 'data':obj}), status=status,
            headers={'Content-Type': 'application/json'}
        )
    def return_json_error(self, error, status=500):
        return Response(
            json.dumps({'success': False,  "error": f"{error}"}), status=status,
            headers={'Content-Type': 'application/json'}
        )

    def check_login(self, request):
        """
        Authenticates a request using a Bearer JWT token.
        Token must be signed with the user's own API key.
        """
        auth_header = request.httprequest.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return self.return_json_error("Missing or invalid Authorization header", 401)

        token = auth_header.split(' ')[1]
        payload = verify_jwt_token(token, request.env)
        if not payload:
            return self.return_json_error("Invalid or expired token", 401)

        request.session.db = request.env.cr.dbname

        user = request.env['res.users'].sudo().browse(payload.get('user_id'))
        if not user.exists():
            return self.return_json_error("User not found", 401)

        try:
            # Authenticate the session as the user
            # request.session.authenticate(request.session.db, user.login, 'admin')
            # request.session.uid = user.id
            request.update_env(user=user.id)
        except Exception as e:
            return self.return_json_error("Authentication failed", 401)

        return True
    def auth_api_key(self, api_key, token):
        """Authenticate the API key and create a session."""

        request.session.db = request.env.cr.dbname #request.session.db = 'odoo_medinvest'
        db_name = request.session.db
        _logger.info(f"Attempting authentication for db: {db_name} with API key: {api_key}")

        user = request.env['res.users'].sudo().search([('api_key', '=', api_key)], limit=1)
        if not user:
            _logger.error(f"API Key not found or invalid for db: {db_name}")
            return self.return_json_error("Invalid API Key", 401)
        try:
            request.session.authenticate(request.session.db, user.login, token)
            _logger.info(f"Authenticated user: {user} on db: {request.session.db} with {token}")
            return True
        except Exception as e:
            _logger.error(f"Authentication failed for db: {db_name}, user: {user.login}. Error: {str(e)}")
            return self.return_json_error("Authentication failed", 401)

    @route(['/auth/login'], type="http", auth="none", csrf=False,
           methods=['GET'])
    def api_login(self, **kw):
        """This is the controller which initializes the api transaction by
        generating the api-key for specific user and database"""

        username = request.httprequest.headers.get('login')
        password = request.httprequest.headers.get('password')
        db = request.env.cr.dbname
        try:
            request.session.update(http.get_default_session(), db=db)
            user_id = request.session.authenticate(request.db, username, password)
            if not user_id:
                return json.dumps({"error": "Invalid Username or Password."})
            env = request.env(user=request.env.user.browse(user_id))
            env['res.users.apikeys.description'].check_access_make_key()
            token = env['res.users.apikeys']._generate("", username)
            api_key = request.env.user.generate_api(username)
            payload = {
                'user_id': user_id,
                'username': username,
                'token': token,
                'apikey': api_key,
            }

            return self.return_json_reponse({
                "data": payload,
            })
        except Exception as error:
            return self.return_json_error( f"An error occured. {error}")

    @route(['/send_request'], type='http',
           auth='none',
           methods=['GET', 'POST', 'PUT', 'DELETE'], csrf=False)
    def send_request(self, **kw):
        """This controller will be called when sending a request to the
        specified url, and it will authenticate the api-key and then will
        generate the result"""
        request.session.logout()  # Ensure no session data is active

        is_loggedin = self.check_login(request)
        if is_loggedin != True:
            return is_loggedin

        model = kw.get('model')

        model_id = request.env['ir.model'].sudo().search(
            [('model', '=', model)])
        if not model_id:
            return json.dumps({
                "success": False,
                "message": f"Invalid model ({model}), check spelling or maybe the related module is not installed"
            })

        if not kw.get('Id'):
            rec_id = 0
        else:
            rec_id = int(kw.get('Id'))

        result = self.generate_response(request.httprequest.method, model_id.id, rec_id)
        return result

    @route(['/stock_movement_internal'], type='http',
           auth='none',
           methods=['GET', 'POST', 'PUT', 'DELETE'], csrf=False)
    def stock_move_internal(self, **kw):
        """This controller will be called when sending a request to the
        specified url, and it will authenticate the api-key and then will
        generate the result"""

        is_loggedin = self.check_login(request)
        if is_loggedin != True:
            return is_loggedin

        product_id = kw.get('prid')
        source_location_id = kw.get('slid')
        dest_location_id = kw.get('dlid')
        quantity = kw.get('q')
        origin = kw.get('origin')

        try:
            # Call your `move_product` method
            result = request.env['stock.wm_medicines_stock_transfer'].sudo().move_product(
                product_id=product_id,  # Product ID
                source_location_id=source_location_id,  # Source Location ID
                dest_location_id=dest_location_id,  # Destination Location ID
                quantity=quantity,  # Quantity to move
                origin=origin,  # Origin of the stock movement
                movement_type=5  # Stock movement type

            )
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

    @route(['/stock_movement_sale'], type='http',
           auth='none',
           methods=['GET', 'POST', 'PUT', 'DELETE'], csrf=False)
    def stock_move_sale(self, **kw):
        """This controller will be called when sending a request to the
        specified url, and it will authenticate the api-key and then will
        generate the result"""
        is_loggedin = self.check_login(request)
        if is_loggedin != True:
            return is_loggedin

        product_id = kw.get('prid')
        source_location_id = kw.get('slid')
        dest_location_id = kw.get('dlid')
        quantity = kw.get('q')
        origin = kw.get('origin')

        try:
            # Call your `move_product` method
            result = request.env['stock.wm_medicines_stock_transfer'].sudo().move_product(
                product_id=product_id,  # Product ID
                source_location_id=source_location_id,  # Source Location ID
                dest_location_id=dest_location_id,  # Destination Location ID
                quantity=quantity,  # Quantity to move
                origin=origin,  # Origin of the stock movement
                movement_type=2  # Stock movement type
            )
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

    @http.route(['/stock/consume'], type='http', auth='none', methods=['POST'], csrf=False)
    def medical_consume(self, **kwargs):
        # JWT Auth
        is_loggedin = self.check_login(request)
        if is_loggedin != True:
            return is_loggedin

        try:
            payload = json.loads(request.httprequest.data)
            result = request.env['wisemed.stock.handler'].sudo().process_stock_consumption(payload)
            if result['success']:
                return self.return_json_reponse(result['data'])
            else:
                return self.return_json_error(result['error'], 500)
            # return Response(
            #     json.dumps(result), status=200,
            #     headers={'Content-Type': 'application/json'}
            # )
        except Exception as e:
            return self.return_json_error(str(e), 500)

    @http.route(['/products/with_uom_details'], type='http', auth='none', methods=['GET'], csrf=False)
    def get_products_with_uom(self, **kw):
        # JWT check
        is_loggedin = self.check_login(request)
        if is_loggedin != True:
            return is_loggedin

        query = kw.get('q', '').strip()
        domain = []
        if query:
            domain = [('name', 'ilike', query)]

        products = request.env['product.product'].sudo().search_read(
            domain,
            fields=['id', 'name', 'default_code', 'uom_id', 'standard_price', 'list_price']
        )

        response_data = []
        for prod in products:
            uom_id = prod['uom_id'][0] if prod['uom_id'] else None
            uom_data = request.env['uom.uom'].sudo().browse(uom_id) if uom_id else None

            base_uom_name = None
            if uom_data:
                base_uom = request.env['uom.uom'].sudo().search([
                    ('category_id', '=', uom_data.category_id.id),
                    ('factor', '=', 1.0)
                ], limit=1)
                base_uom_name = base_uom.name if base_uom else None

            response_data.append({
                'id': prod['id'],
                'name': prod['name'],
                'default_code': prod['default_code'],
                'uom_id': uom_data.id if uom_data else None,
                'uom_name': uom_data.name if uom_data else None,
                'uom_factor': uom_data.factor if uom_data else None,
                'base_uom_name': base_uom_name,
                'cost_price': prod['standard_price'],
                'selling_price': prod['list_price']
            })

        return self.return_json_reponse(response_data)
