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
import json
import logging
import pytz
from datetime import datetime,timedelta,date
_logger=logging.getLogger(__name__)
class ParkingData(http.Controller):
    @http.route('/parkingfloor/', type='http', auth='public', methods=['GET'],website='True')
    def floor_data(self, **kw):
        floor_data = request.env['parking.floor'].sudo().search([])
        booking_data=request.env['parking.booking'].sudo().search([])   
        values ={
                    'records': floor_data,
                    'bookings':booking_data
                } 
        return request.render('parkhub.tmp_floor_data', values)
    
    #passing data through model using http request

    @http.route(['/create-booking/'], type='http', auth='public', methods=['POST'],website='True' ,csrf=True)
    def create_booking(self, **data):
        customername=data["customer_name"]
        vehicle_type=data["vehicle_type"]
        check_in_time = data["check_in"].translate( { ord("T"): " " } )
        check_out_time=data["check_out"].translate( { ord("T"): " " } )

        if request.env.user.has_group('base.group_public'):
            customer=request.env['res.partner'].sudo().search([("name",'=',customername)])
            pricing=request.env['parking.pricing'].sudo().search([("floor_ids",'=',int(vehicle_type))])
        else:
            customer=request.env['res.partner'].search([("name",'=',customername)])
            pricing=request.env['parking.pricing'].search([("floor_ids",'=',int(vehicle_type))])  

        user_tz = request.env.user.tz or pytz.utc
        local = pytz.timezone(user_tz)
        display_date_result = datetime.strftime(pytz.utc.localize(datetime.strptime(check_in_time[2:],"%y-%m-%d %H:%M")).astimezone(local),"%d/%m/%Y %H:%M")
        display_date_result_check_out = datetime.strftime(pytz.utc.localize(datetime.strptime(check_out_time[2:],"%y-%m-%d %H:%M")).astimezone(local),"%d/%m/%Y %H:%M")
        check_in=datetime.strptime(display_date_result, "%d/%m/%Y %H:%M")+timedelta(hours=1)
        check_out=datetime.strptime(display_date_result_check_out, "%d/%m/%Y %H:%M")+timedelta(hours=1)
        data.update({'check_in':check_in,'check_out':check_out,'pricing':pricing.id,'customer':customer[0].id})
        request.env['parking.booking'].sudo().create(data)
    
        return request.redirect('/parkingfloor/')
    #passing data through model using json
    @http.route(['/create-booking-new/'], type='json', auth='public',website='True' ,csrf=False, methods=['POST'])
    def create_new_booking(self,**kw):
        data=json.loads(request.httprequest.data)
        parking_data=data.get('params').get('args')[0]
        customername=parking_data["customer_name"]
        vehicle_type=parking_data["vehicle_type"]
        check_in_time = parking_data["check_in"].translate( { ord("T"): " " } )
        check_out_time=parking_data["check_out"].translate( { ord("T"): " " } )
         
        if request.env.user.has_group('base.group_portal'):
            customer=request.env['res.partner'].sudo().search([("name",'=',customername)])
            pricing=request.env['parking.pricing'].sudo().search([("vehicle_type",'=',int(vehicle_type))])
            currency = request.env['res.currency'].sudo().search([('id', '=', 19)])
        else:
            customer=request.env['res.partner'].search([("name",'=',customername)])
            pricing=request.env['parking.pricing'].search([("vehicle_type",'=',int(vehicle_type))])
            currency = request.env['res.currency'].search([('id', '=', 19)])
            
        floor = pricing.floor_ids
        zone = pricing.zones
        for record in zone:
            slot = request.env['parking.slots'].sudo().search([('status','=','available'),('zone_id','=',record.id)])
            if slot:
                break

        if not slot:
            return request.env['ir.ui.view']._render_template('parkhub.slot_unavailable')
        slot[0].status='not_available'
        check_in=datetime.strptime(check_in_time, "%Y-%m-%d %H:%M")+timedelta(hours=-5, minutes=-30)
        check_out=datetime.strptime(check_out_time, "%Y-%m-%d %H:%M")+timedelta(hours=-5, minutes=-30)
        parking_data.update({'check_in':check_in,'check_out':check_out,'pricing':pricing.id,'customer':customer[0].id,'currency_id':currency.id,'floor_id':floor[0].id,'zone_id':zone[0].id,'slot_id':slot[0].id})
        parking_info=request.env['parking.booking'].sudo().create(parking_data)
        invoice = request.env['account.move'].sudo().create({
            'move_type': 'out_invoice',
            'partner_id': parking_info.customer.id,
            'invoice_date': date.today(),
            'currency_id': parking_info.currency_id.id,
            'invoice_line_ids': [(0, 0, {
                'name': parking_info.name,
                'price_unit': parking_info.total_amount,
                'quantity': 1.0,
            })],
        })
        parking_info.write({'invoice_id':invoice.id,"state":"invoiced"})
        return request.env['ir.ui.view']._render_template('parkhub.temp_invoice',{'invoices':invoice})
    
    @http.route('/parkingfloor/floor_id=<int:floor_id>', type='http', auth='public', methods=['GET'],website='True')
    def floor_info(self,floor_id, **kw):
        floor_data = request.env['parking.floor'].sudo().browse(floor_id)
        
        return request.render('parkhub.tmp_floor_info', {'records':floor_data})