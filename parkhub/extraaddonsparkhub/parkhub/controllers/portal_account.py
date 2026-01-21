# -*- coding: utf-8 -*-
##########################################################################
# Author      : Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# Copyright(c): 2016-Present Webkul Software Pvt. Ltd.
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# License URL :<https://store.webkul.com/license.html/>
##########################################################################
from odoo import http
from odoo.http import request
import logging
from odoo.addons.portal.controllers.portal import CustomerPortal

_logger = logging.getLogger(__name__)
class PortalAccount(CustomerPortal):  
    def _prepare_portal_layout_values(self):
        values = super(PortalAccount, self)._prepare_portal_layout_values()
        booking = request.env['parking.booking'].sudo()
        domain = []
        booking_count  = booking.search_count(domain)
        values.update({
            'booking_count': booking_count,
        })
        return values
     
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'booking_count' in counters:
            booking_count = request.env['parking.booking'].sudo().search_count([]) 
            values['booking_count'] = booking_count
        return values
    
    @http.route(['/my/booking/'], type='http', auth="user", website=True)
    def resume_tree_data(self, page=1, date_begin=None, date_end=None, sortby=None, **kw):
        values = self._prepare_portal_layout_values()
        booking_id = request.env['parking.booking'].sudo()
        
        domain = []
        booking = booking_id.sudo().search(domain, limit=self._items_per_page)
        request.session['my_session_history'] = booking.ids[:100]
        values.update({
        'date': date_begin,
        'booking': booking.sudo(),
        'page_name': 'booking',
        'default_url': '/my/booking',
        })
        return request.render("parkhub.tmp_booking_data", values)

    #for opining each bookings
    @http.route('/my/booking/booking_id=<int:booking_id>', type='http', auth='public', methods=['GET'],website='True', access_token='none')
    def main_floor(self,booking_id, **kw):
        booking_data = request.env['parking.booking'].browse(booking_id)
        return request.render('parkhub.tmp_bookingdata_info', {'records':booking_data})