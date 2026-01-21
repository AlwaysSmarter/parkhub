from odoo import http
from odoo.http import request

class QcmPrescriptionPreview(http.Controller):

    @http.route('/qcm/prescription/preview/<int:doc_id>', type='http', auth='user')
    def preview_prescription_html(self, doc_id):
        report = request.env.ref('qcm.action_report_prescription')
        html, _ = report._render_qweb_html(report.report_name, [doc_id])
        return request.make_response(html, headers=[('Content-Type', 'text/html')])
