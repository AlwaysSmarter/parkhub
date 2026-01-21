# -*- coding: utf-8 -*-
##########################################################################
#
#    Copyright (c) 2017-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#
##########################################################################
import calendar
from datetime import datetime,timedelta
from calendar import monthrange
from odoo import models, http, fields, api, _
from odoo.http import request
from werkzeug.urls import url_join
from odoo.addons.website_sale.controllers.main import TableCompute, QueryURL
import logging
_logger = logging.getLogger(__name__)

PPR = 20
PPG = 4

class ParkingDashboard(http.Controller):

    def _get_floor_search_domain(self, search):
        domain = []
        if search:
            for srch in search.split(" "):
                domain += [('name', 'ilike', srch)]
        return domain

    def get_booked_slots(self, start, end):
        bookings = request.env['parking.booking'].search([]).filtered(lambda obj: obj.check_in.date() >= start and obj.check_in.date() <= end and obj.state == 'allotted')
        return len(bookings)

    def get_vahicle_type_data(self):
        vehicle_types = request.env['vehicle.type'].search([])
        dashboard_vehicle_types_data = {}
        for vt in vehicle_types:
            slots_data = []
            slots = request.env['parking.slots'].search([('vehicle_type','=',vt.id)])
            name = vt.name+ ' ('+ str(len(slots)) +') Slots'
            for sl in slots:
                slots_data.append((sl.name, sl.status))
            dashboard_vehicle_types_data[name] = slots_data
        return dashboard_vehicle_types_data

    def overall_occupied_line_stats(self, line_stage):
        today = fields.date.today()
        labels = []
        data = []
        index = ''
        if line_stage == 'week':
            days = 7
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            cnt = [0]*days
            counts = {}
            labels = [(start + timedelta(days=day)).strftime('%A') for day in range(0, days)]
            for i in range(days):
                date = start + timedelta(days=i)
                cnt[i] =  self.get_booked_slots(date, date)
            counts['count'] = cnt
            data.append(counts)
        elif line_stage == 'month':
            days = monthrange(today.year, today.month)[1]
            this_month = calendar.monthcalendar(today.year, today.month)
            no_of_week = len(this_month)
            cnt = [0]*no_of_week
            i = 0
            counts = {}
            for w in this_month:
                first_date = w[0] if w[0]!=0 else 1
                last_date = w[-1] if w[-1]!=0 else [i for i in this_month[-1] if i > 0][-1]
                sd = datetime(today.year, today.month, first_date)
                ld =  datetime(today.year, today.month, last_date)
                cnt[i] = self.get_booked_slots(sd.date(), ld.date())
                i += 1
            counts['count'] = cnt
            data.append(counts)
            labels = ["Week-"+str(week+1) for week in range(0, no_of_week)]
        elif line_stage == 'year':
            days = 12
            cnt = [0]*days
            counts = {}
            i = 0
            labels = [m[:3] for m in list(calendar.month_name)[1:]]
            for mon in range(1,len(list(calendar.month_name)[1:])):
                bookings = request.env['parking.booking'].search([]).filtered(lambda obj: obj.check_in.month == mon and obj.state == 'allotted')
                cnt[i] = len(bookings)
                i += 1
            counts['count'] = cnt
            data.append(counts)
        return {'labels':labels,'data':data}

    def overall_occupied_pie_stats(self, pie_stage):
        today = fields.date.today()
        slots = request.env['parking.slots'].search([])
        if pie_stage == 'week':
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            occupied = request.env['parking.booking'].search([]).filtered(lambda obj: obj.check_in.date() >= start and obj.check_in.date() <= end and obj.state == 'allotted')
        elif pie_stage == 'month':
            occupied = request.env['parking.booking'].search([]).filtered(lambda obj: obj.check_in.month >= today.month and obj.state == 'allotted')
        else:
            occupied = request.env['parking.booking'].search([]).filtered(lambda obj: obj.check_in.year >= today.year and obj.state == 'allotted')
        floors_with_zones = request.env['parking.floor'].search([('if_zones','=',True)])
        gateway_data = {}
        for fl in floors_with_zones:
            fl_occupied = occupied.filtered(lambda obj:obj.floor_id.id == fl.id)
            fl_available = slots.filtered(lambda obj:obj.floor_id.id == fl.id)
            gateway_data[fl.name] = {
                'id': fl.id,
                'name': fl.name,
                'occupied' : len(fl_occupied),
                'available': len(fl_available) - len(fl_occupied),
            }
        return gateway_data

    def selected_floor_line_stats(self, line_stage, floor_id):
        today = fields.date.today()
        labels = []
        data = []
        available = []
        cnt = {}
        vehicle_types = request.env['vehicle.type'].search([])
        labels = vehicle_types.mapped('name')
        bookings = request.env['parking.booking'].search([('floor_id','=',floor_id)])
        total = bookings
        if line_stage == 'week':
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            bookings = bookings.filtered(lambda obj: obj.check_in.date() >= start and obj.check_in.date() <= end and obj.state == 'allotted')
        elif line_stage == 'month':
            bookings = bookings.filtered(lambda obj: obj.check_in.month >= today.month and obj.state == 'allotted')
        elif line_stage == 'year':
            bookings = bookings.filtered(lambda obj: obj.check_in.year >= today.year and obj.state == 'allotted')
        for vt in vehicle_types:
            occupied = len(bookings.filtered(lambda obj: obj.vehicle_type.id == vt.id))
            aval = len(total.filtered(lambda obj: obj.vehicle_type.id == vt.id))
            data.append(occupied)
            available.append(aval - occupied)
        return {'labels':labels,'data':{'occupied':data,'available':available}}

    def selected_floor_pie_stats(self, pie_stage, floor_id):
        today = fields.date.today()
        bookings = request.env['parking.booking'].search([('floor_id','=',floor_id)])
        total = bookings
        if pie_stage == 'week':
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            occupied = bookings.filtered(lambda obj: obj.check_in.date() >= start and obj.check_in.date() <= end and obj.state == 'allotted')
        elif pie_stage == 'month':
            occupied = bookings.filtered(lambda obj: obj.check_in.month == today.month and obj.state == 'allotted')
        else:
            occupied = bookings.filtered(lambda obj: obj.check_in.year == today.year and obj.state == 'allotted')
        zones = request.env['parking.zone'].search([('floor_id','=',floor_id)])
        floor_graph_data = {}
        for zn in zones:
            occupied_count = len(occupied.filtered(lambda obj: obj.zone_id.id == zn.id))
            total_zn = len(total.filtered(lambda obj: obj.zone_id.id == zn.id))
            floor_graph_data[zn.name] = {
                'id': zn.id,
                'name': zn.name,
                'occupied' : occupied_count,
                'available': total_zn - occupied_count,
            }
        return floor_graph_data

    @http.route(['/parkhub/dashboard_data'], type="json", auth="user")
    def load_dashboard(self,line_stage='week',pie_stage='week', floor_id=None,search=None,**kw):
        floor_id = int(floor_id) if floor_id else None
        domain = []
        if search:
            domain = self._get_floor_search_domain(search)
        domain += [('if_zones','=',True)]
        floors_with_zones = request.env['parking.floor'].search(domain)
        total_floors = len(floors_with_zones)
        values= {
            'floor_data': floors_with_zones,
            'total_floors': total_floors,
            'total_zone': request.env['parking.zone'].search_count([]),
            'available_slots': request.env['parking.slots'].search_count([('status','=','available')]),
            'occupied_slots': request.env['parking.booking'].search_count([('state','=','allotted')]),
            'dashboard_vehicle_types_data': self.get_vahicle_type_data(),
            'keep': QueryURL('/parkhub/dashboard_data/floors', search=search),
            'search_term': search,
        }

        parking_dashboard_template = request.env['ir.qweb']._render('parkhub.parking_dashboard_template', values)
        data = {'parking_dashboard_template':parking_dashboard_template,'values':values}
        return data

    @http.route(['/parkhub/dashboard_data/stats'], type="json", auth="user")
    def load_dashboard_stats(self,line_stage='week',pie_stage='week', floor_id=None,search=None,**kw):
        floor_id = int(floor_id) if floor_id else False
        values= {
            'total_zone': request.env['parking.zone'].search_count([('floor_id','=',floor_id)]),
            'available_slots': request.env['parking.slots'].search_count([('floor_id','=',floor_id),('status','=','available')]),
            'occupied_slots': request.env['parking.booking'].search_count([('floor_id','=',floor_id),('state','=','allotted')]),
            'overall_occupied_line_stats': self.overall_occupied_line_stats(line_stage),
            'overall_occupied_pie_stats': self.overall_occupied_pie_stats(pie_stage),
            'selected_floor_line_stats': self.selected_floor_line_stats(line_stage, floor_id),
            'selected_floor_pie_stats': self.selected_floor_pie_stats(pie_stage, floor_id),
            'selected_floor': request.env['parking.floor'].browse(floor_id).id,
            'selected_floor_name': request.env['parking.floor'].browse(floor_id).name,
        }
        parking_floor_template =  request.env['ir.qweb']._render('parkhub.parking_selected_floor_template', values)
        return {'parking_floor_template':parking_floor_template,'values':values}
