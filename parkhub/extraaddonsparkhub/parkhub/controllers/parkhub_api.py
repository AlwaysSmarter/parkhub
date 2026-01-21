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
from odoo import http,_
from odoo.http import Controller, request, route, Response
from ..utils.api_base import ThinkITRestApi


_logger = logging.getLogger(__name__)


class ParkHubRestApi(ThinkITRestApi):
    @route(['/api/settings'], type="http", auth="none", csrf=False,
           methods=['GET'])
    def get_apisettings(self, **kw):
        """This is the controller which initializes the api transaction by
        generating the api-key for specific user and database"""
        db = request.env.cr.dbname
        try:
            payload = {
                'client': 'ParkHub',
            }

            return self.return_json_reponse(payload)
        except Exception as error:
            return self.return_json_error(_("An error occurred. %s") % str(error))
    @route(['/api/auth/genapikey'], type="http", auth="none", csrf=False,
           methods=['GET'])
    def gen_apikey(self, **kw):
        """This is the controller which initializes the api transaction by
        generating the api-key for specific user and database"""

        username = request.httprequest.headers.get('login')
        password = request.httprequest.headers.get('password')
        db = request.env.cr.dbname
        try:
            request.session.update(http.get_default_session(), db=db)
            user_id = request.session.authenticate(request.db, username, password)
            if not user_id:
                return json.dumps({"error": _("Invalid Username or Password.")})
            env = request.env(user=request.env.user.browse(user_id))
            #env['res.users.apikeys.description'].check_access_make_key()
            token = env['res.users.apikeys']._generate("", username)
            api_key = request.env.user.generate_api(username)
            payload = {
                'user_id': user_id,
                'username': username,
                'token': token,
                'apikey': api_key,
            }

            return self.return_json_reponse(payload)
        except Exception as error:
            return self.return_json_error( _("An error occurred. %s") % str(error))


    @route(['/api/req'], type='http',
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

        model_rec = request.env['ir.model'].sudo().search(
            [('model', '=', model)])
        if not model_rec:
            return json.dumps({
                "success": False,
                "message": _("Invalid model (%s), check spelling or maybe the related module is not installed") % str(model)
            })

        if not kw.get('Id'):
            rec_id = 0
        else:
            rec_id = int(kw.get('Id'))

        result = self.generate_response(request.httprequest.method, model_rec, rec_id)
        return result

