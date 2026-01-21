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
import logging
from datetime import datetime
from odoo.http import Controller, request, route, Response
from .jwt_utils import verify_jwt_token


class ThinkITRestApi(Controller):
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
    def _get_response(self, model_name, fields, filters):
        found_records = request.env[
            str(model_name)
        ].sudo().search_read(
            domain=filters,
            fields=fields
        )

        # Manually convert datetime fields to string format
        for record in found_records:
            for key, value in record.items():
                if isinstance(value, datetime):
                    record[key] = value.isoformat()

        return self.return_json_reponse(found_records)
    def generate_response(self, method, model_rec, rec_id):
        """This function is used to generate the response based on the type
        of request and the parameters given"""
        allowed_gets = ['vehicle.type']
        if (method == 'GET') and (model_rec.model not in allowed_gets):
            model_obj = request.env['connection.api'].search(
                [('model_id', '=', model_rec.id)], limit=1)
            if not model_obj:
                return self.return_json_error(f"You are not allowed to access the given model Code MODEL-ERR-{model_rec.model}")

            model_name = model_obj.model_id.model
        else:
            model_name = model_rec.model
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
                    if (model_rec.model not in allowed_gets) and model_obj and not model_obj.is_get:
                        return self.return_json_error(f"Method Not Allowed ({method})")

                    if rec_id != 0:
                        filters = [('id', '=', rec_id)] + filters
                    return self._get_response(model_name, fields, filters)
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
