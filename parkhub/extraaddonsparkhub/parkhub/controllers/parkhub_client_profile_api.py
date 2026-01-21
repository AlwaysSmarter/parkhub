# -*- coding: utf-8 -*-
import magic
import json
import base64
from odoo.http import request, route
from .parkhub_api import ParkHubRestApi

class ParkHubRestApi(ParkHubRestApi):

    @route('/api/profile', type='http', auth='none', methods=['GET'], csrf=False)
    def get_profile(self, **kwargs):
        self.check_login(request)
        user = request.env.user
        partner = user.partner_id

        fields = [
            'id', 'name', 'email', 'phone', 'mobile',
            'company_id', 'lang', 'tz'
        ]

        profile_data = partner.read(fields)[0]
        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        profile_data['image'] = f"{base_url}/api/profile_image"
        if isinstance(profile_data['company_id'], bool):
            profile_data['company_id'] = 0
        if isinstance(profile_data['phone'], bool):
            profile_data['phone'] = ''
        if isinstance(profile_data['mobile'], bool):
            profile_data['mobile'] = ''


        return self.return_json_reponse(profile_data)
    @route('/api/profile_image/<int:user_id>', type='http', auth='none', methods=['GET'], csrf=False)
    def get_profile_image(self, user_id, **kwargs):
        # self.check_login(request)
        # user = request.env.user
        # partner = user.partner_id
        #
        #
        # is_manager = user.has_group('parkhub.group_parkhub_manager')
        # is_controller = user.has_group('parkhub.group_parkhub_controller') or user.has_group('parkhub.group_parkhub_controller_supervisor') or user.has_group('parkhub.group_parkhub_controller_commander')
        # if not is_manager and not is_controller:
        #     user_id = user.id

        foundUser = request.env['res.partner'].sudo().browse(user_id)


        if not foundUser or not foundUser.exists():
            return request.make_response("Not found", headers=[('Content-Type', 'text/plain')], status=404)

        if not foundUser.image_1920:
            return request.make_response("No image", headers=[('Content-Type', 'text/plain')], status=404)


        image_data = base64.b64decode(foundUser.image_1920)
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
                ('Content-Disposition', f'inline; filename=avatar_{user_id}.{extension}')
            ],
            status=200
        )


    @route('/api/profile', type='http', auth='none', methods=['PUT'], csrf=False)
    def update_profile(self, **kwargs):
        self.check_login(request)
        try:
            values = json.loads(request.httprequest.data or '{}')
        except Exception:
            return self.return_json_error("Invalid JSON in request body", 400)

        user = request.env.user
        partner = user.partner_id

        allowed_fields = ['name', 'email', 'phone', 'mobile']
        update_vals = {key: values[key] for key in allowed_fields if key in values}

        try:
            partner.sudo().write(update_vals)
            return self.return_json_reponse({'updated': True})
        except Exception as e:
            return self.return_json_error(str(e))

    @route('/api/profile/image', type='http', auth='none', methods=['PUT'], csrf=False)
    def upload_profile_image(self, **kwargs):
        self.check_login(request)
        user = request.env.user
        partner = user.partner_id

        try:
            data = json.loads(request.httprequest.data or '{}')
            image_base64 = data.get('image_base64')
            if not image_base64:
                return self.return_json_error("Missing image_base64 field", 400)

            partner.sudo().write({'image_1920': image_base64})
            return self.return_json_reponse({'image_uploaded': True})
        except Exception as e:
            return self.return_json_error(str(e))
