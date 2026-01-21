from odoo import http, fields
from odoo.exceptions import AccessDenied
from odoo.http import request
import secrets
from ..utils.api_base import ThinkITRestApi

class QcmPrescriptionPortal(ThinkITRestApi):

    @http.route('/qcm/prescription/action/<string:token>', type='http', auth="none", csrf=False, website=True)
    def handle_token_action(self, token, **kwargs):
        try:
            # ✅ Now continue normal logic
            token_obj = request.env['qcm.prescription.token'].sudo().search([('token', '=', token)], limit=1)
            if not token_obj or not token_obj.user_id:
                raise AccessDenied()
            request.session.db = request.env.cr.dbname
            request.session.uid = token_obj.user_id.id
            request.update_env(user=token_obj.user_id.id)
            request.session.login()

            # ✅ Proper session token setup
            if not request.session.session_token:
                request.session.session_token = secrets.token_urlsafe(32)
                request.session.save()

        except Exception as e:
            return request.render("qcm.error_template", {'error': f"Access denied: {e}"})


        # Execute the action with correct env
        env = request.env(user=token_obj.user_id.id)
        prescription = env['qcm.prescription'].browse(token_obj.prescription_id.id)

        try:
            if token_obj.action_type == 'review':
                prescription.action_start_client_review()
            elif token_obj.action_type == 'approve':
                prescription.action_client_approve()
            elif token_obj.action_type == 'reject':
                return request.redirect(f'/qcm/prescription/reject/{prescription.id}')
        except Exception as e:
            return request.render("qcm.error_template", {'error': f"Action failed: {e}"})

        return request.redirect(f'/web#id={prescription.id}&model=qcm.prescription&view_type=form')
