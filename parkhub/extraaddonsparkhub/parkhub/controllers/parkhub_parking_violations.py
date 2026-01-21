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
from odoo import _
from odoo.http import request, route
from .parkhub_api import ParkHubRestApi
from odoo.exceptions import ValidationError

class ParkHubRestApi(ParkHubRestApi):
    @route('/api/parking_violation/<int:violation_id>/report', type='http', auth='user', methods=['GET'],
                csrf=False)
    def download_violation_pdf(self, violation_id, **kwargs):
        # Fetch the violation record
        violation = request.env['parking.violation'].sudo().browse(violation_id)

        if not violation.exists():
            return request.make_response("Violation not found", status=404)

        # Trigger the report generation
        pdf_content, _ = request.env.ref('parkhub.action_report_parking_violation').sudo()._render_qweb_pdf(
            [violation.id])

        # Build the response
        pdf_name = f"Violation_{violation.vehicle_no.replace('/', '')}.pdf"
        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Disposition', f'attachment; filename="{pdf_name}"')
        ]
        return request.make_response(pdf_content, headers=headers)
