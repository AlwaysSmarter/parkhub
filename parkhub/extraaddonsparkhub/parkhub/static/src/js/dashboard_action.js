/** @odoo-module **/

import { Component, onMounted, onWillStart} from '@odoo/owl';
import { registry } from "@web/core/registry";
import { jsonrpc } from "@web/core/network/rpc_service";
import { loadBundle } from "@web/core/assets";
const actionRegistry = registry.category("actions");
import { useService } from "@web/core/utils/hooks";

var D3_COLORS = ["#1C6CD8","#A4C4EF","#ffbb78","#2ca02c","#98df8a","#d62728", "#ff9896","#9467bd","#c5b0d5","#8c564b","#c49c94","#e377c2","#f7b6d2","#aec7e8", "#7f7f7f","#c7c7c7","#bcbd22","#dbdb8d","#17becf","#9edae5"];

export class ParkingDashboard extends Component {
	
		setup(){
			this.action = useService('action')
			this.rpc = useService("rpc");
			onWillStart(() => {
				loadBundle({
					jsLibs: [
						'/web/static/lib/Chart/Chart.js'
					],
				});
				this.willStart();

			})
			onMounted(()=>{
				this.start();
			})
		}

		async start() {
			var self = this;
			await jsonrpc("/parkhub/dashboard_data", {'line_stage':'week','pie_stage':'week', 'floor_id':false,'search':false}).then(function (result)
			{
					var parking_dashboard_template =$(result['parking_dashboard_template']);
					parking_dashboard_template.appendTo('.parking_dashboard_div');
			});
			$('._action').on('click', function(e){
				self.on_action(e);
			});
			
			$('.parking_search_btn').on('click', function(e){
				self.search_btn_click(e);
			});

			$('.parking_side_nav').on('click', function(e){
				self.parking_side_nav_on_click(e);
			});

			$('.ds_sidepanel_floor').on('click', function(e){
				self.ds_sidepanel_floor_on_click(e);
			});

			$('.ds_sidepanel_zone').on('click', function(e){
				self.ds_sidepanel_zone_on_click(e);
			});

			$('.ds_sidepanel_stats').on('click', function(e){
				self.ds_sidepanel_stats_on_click(e);
			});

			$('#parking_line_date_change').on('click', function(e){
				self.reload_stats_graph(e);
			});

			$('#parking_pie_obj_change').on('click', function(e){
				self.reload_stats_graph(e);
			});
			
		$('.floor_heading').on('click', function(e){
			self.ds_sidepanel_selected_floor(e);
		});

		$('#parking_selected_floor_line_change').on('click', function(e){
			self.reload_floor_graph(e);
		});

		$('#parking_selected_floor_pie_change').on('click', function(e){
			self.reload_floor_graph(e);
		});
			
		}

		willStart () {
			var self = this
			return $.when(
				loadBundle(this),
			).then(function () {
				return self.fetch_data()
			})
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		search_btn_click(ev) {
			ev.preventDefault();
			var search = $('.parking_search_input').val();
			jsonrpc("/parkhub/dashboard_data", {'line_stage':'week','pie_stage':'week', 'floor_id':false,'search':search}).then(function (result) {
            if (result) {
							$('#parking_boxes').html($(result['parking_dashboard_template']).find('#parking_boxes'));
            }
        })
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		create_booking_btn_click(ev) {
			ev.preventDefault();
			jsonrpc("/parking/booking/request", {}).then(function (result) {
            if (result) {
                var $data = $(result)
                $data.appendTo('body')
                $('#parking_create_modal').modal('show')
            }
        })
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		parking_side_nav_on_click(ev) {
			ev.preventDefault();
			var self = this;
			if($('.sidebar_text').hasClass('d-none')){
				$('.side_section').addClass('col-2');
				$('.side_section').removeClass('col-1');
				$('.sidebar_text').removeClass('d-none');
				$('.dashboard_parking_main').removeClass('col-11');
				$('.dashboard_parking_main').addClass('col-10');
			}
			else{
				$('.side_section').removeClass('col-2');
				$('.side_section').addClass('col-1');
				$('.sidebar_text').addClass('d-none');
				$('.dashboard_parking_main').addClass('col-11');
				$('.dashboard_parking_main').removeClass('col-10');
			}
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		ds_sidepanel_floor_on_click(ev) {
			ev.preventDefault();
			$('.ds_floor_active_img').removeClass('d-none');
			$('.ds_floor_deactive_img').addClass('d-none');
			$('.sidebar_floor_text').addClass('sidebar_text_color');
			$('.ds_zone_active_img').addClass('d-none');
			$('.ds_zone_deactive_img').removeClass('d-none');
			$('.sidebar_zone_text').removeClass('sidebar_text_color');
			$('.ds_stats_active_img').addClass('d-none');
			$('.ds_stats_deactive_img').removeClass('d-none');
			$('.sidebar_stats_text').removeClass('sidebar_text_color');
			$('.parking_floor_condition').removeClass('d-none');
			$('.parking_selected_floor_condition').addClass('d-none');
			$('.parking_zone_condition').addClass('d-none');
			$('.parking_stats_condition').addClass('d-none');
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		ds_sidepanel_zone_on_click(ev) {
			ev.preventDefault();
			$('.ds_floor_active_img').addClass('d-none');
			$('.ds_floor_deactive_img').removeClass('d-none');
			$('.sidebar_floor_text').removeClass('sidebar_text_color');
			$('.ds_zone_active_img').removeClass('d-none');
			$('.ds_zone_deactive_img').addClass('d-none');
			$('.sidebar_zone_text').addClass('sidebar_text_color');
			$('.ds_stats_active_img').addClass('d-none');
			$('.ds_stats_deactive_img').removeClass('d-none');
			$('.sidebar_stats_text').removeClass('sidebar_text_color');
			$('.parking_floor_condition').addClass('d-none');
			$('.parking_selected_floor_condition').addClass('d-none');
			$('.parking_zone_condition').removeClass('d-none');
			$('.parking_stats_condition').addClass('d-none');
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		ds_sidepanel_stats_on_click(ev) {
				ev.preventDefault();
				$('.ds_floor_active_img').addClass('d-none');
				$('.ds_floor_deactive_img').removeClass('d-none');
				$('.sidebar_floor_text').removeClass('sidebar_text_color');
				$('.ds_zone_active_img').addClass('d-none');
				$('.ds_zone_deactive_img').removeClass('d-none');
				$('.sidebar_zone_text').removeClass('sidebar_text_color');
				$('.ds_stats_active_img').removeClass('d-none');
				$('.ds_stats_deactive_img').addClass('d-none');
				$('.sidebar_stats_text').addClass('sidebar_text_color');
				$('.parking_floor_condition').addClass('d-none');
				$('.parking_zone_condition').addClass('d-none');
				$('.parking_selected_floor_condition').addClass('d-none');
				$('.parking_stats_condition').removeClass('d-none');
				this.render_line_graph()
				this.render_pie_graph()
		}

		/**
		 * Forces demo data to be installed in a database without demo data installed.
		 *
		 * @private
		 * @param {MouseEvent} ev
		 */
		ds_sidepanel_selected_floor (ev) {
				ev.preventDefault();
				var self = this
				var target = $(ev.currentTarget)
				var selected_floor_id = target.data('selected_floor_id');
				$('.parking_floor_condition').addClass('d-none');
				$('.parking_zone_condition').addClass('d-none');
				$('.parking_stats_condition').addClass('d-none');
				$('.parking_selected_floor_condition').removeClass('d-none');
				$('.selected_floor').val(selected_floor_id);
				$.when(
					self.fetch_data(
						'week',
						'week',
						$('.selected_floor').val()
					)
				).then(function () {
					self.render_floor_bar_graph()
					self.render_floor_pie_graph()
				})
		}

		fetch_data (line_stage='week',pie_stage='week') {
			var self = this
			var selected_floor = $('.selected_floor').val()
			return this.rpc('/parkhub/dashboard_data/stats',{'line_stage':line_stage, 'pie_stage':pie_stage, 'floor_id':selected_floor
			}).then(function (result) {
				$('.parking_selected_floor_condition').html($(result['parking_floor_template']));
				var vals = result['values'];
				self.overall_occupied_line_stats = vals.overall_occupied_line_stats
				self.overall_occupied_pie_stats = vals.overall_occupied_pie_stats
				self.selected_floor_line_stats = vals.selected_floor_line_stats
				self.selected_floor_pie_stats = vals.selected_floor_pie_stats
			})
		}

		on_action (e) {
			var self = this
			e.preventDefault()
			var target = $(e.currentTarget)
			var action = target.data('action');
			var floor_id = target.data('floor_id');
			var selected_floor = target.data('selected_floor_id');
			switch (action) {
				case 'create_booking':
					return this.action.doAction({
						name: 'New Parking Booking',
						type: 'ir.actions.act_window',
						res_model: 'parking.booking',
						views: [[false,'form']],
						context: {'check_val':true},
						target: 'new'
					})
				case 'create_floor_booking':
					return this.action.doAction({
						name: 'New Parking Booking',
						type: 'ir.actions.act_window',
						res_model: 'parking.booking',
						views: [[false,'form']],
						context: {default_floor_id: floor_id},
						target: 'new'
					})
				case 'parking_floor_edit':
					return this.action.doAction({
						type: 'ir.actions.act_window',
						res_model: "parking.floor",
						res_id: floor_id,
						views: [[false, 'form']],
						target: 'current'
					})
				case 'view_zones':
					return this.action.doAction({
						name: 'Zones',
						type: 'ir.actions.act_window',
						res_model: 'parking.zone',
						views: [[false,'list'],[false,'form']],
						context: {'search_default_floor_id': selected_floor},
					})
				case 'avaialable_slots':
					return this.action.doAction({
						name: 'Available Slots',
						type: 'ir.actions.act_window',
						res_model: 'parking.slots',
						views: [[false,'kanban'],[false,'list'],[false,'form']],
						domain: [['status','=','available']],
						context: {'search_default_group_by_zones':1,'search_default_floor_id': selected_floor},
					})
				case 'occupied_slots':
					return this.action.doAction({
						name: 'Booked Slots',
						type: 'ir.actions.act_window',
						res_model: 'parking.booking',
						views: [[false,'kanban'],[false,'list'],[false,'form']],
						domain: [['state','=','allotted']],
						context: {'search_default_group_by_zones':1,'search_default_floor_id': selected_floor},
					})
			}
		}
		//========================= Line and Bar Graph =========================

		reload_stats_graph () {
			var self = this
			var line_selected_option = $('#parking_line_date_change option:selected').val()
			var pie_selected_option = $('#parking_pie_obj_change option:selected').val()
			$.when(
				self.fetch_data(
					line_selected_option,
					pie_selected_option,
					false
				)
			).then(function () {
				self.render_line_graph()
				self.render_pie_graph()
			})
		}

		render_line_graph () {
			$('#line_chart').replaceWith($('<canvas/>',{id: 'line_chart'}))
			var self = this
			self.line_chart = new Chart('line_chart',{
				type: 'line',
				data: {
					labels: self.overall_occupied_line_stats.labels,
					datasets: self.overall_occupied_line_stats.data.map(i => ({
                        backgroundColor: D3_COLORS[1],
                        borderColor: D3_COLORS[0],
						data: i.count,
						label: i.state,
						fill: true,
					})),
				},
				beginAtZero: false,
				options: {
					maintainAspectfirefoxRatio: false,
					legend: {
						display: false,
					},
					scales: {
						xAxes: [{
							gridLines: {
								display: false,
							},
						}],
						yAxes: [{
							gridLines: {
								display: false,
							},
							ticks: {
								precision: 0,
							},
						}],
					},
				},
			})
		}

		reload_floor_graph () {
			var self = this
			var line_selected_option = $('#parking_selected_floor_line_change option:selected').val()
			var pie_selected_option = $('#parking_selected_floor_pie_change option:selected').val()
			var selected_floor = $('.selected_floor').val()
			$.when(
				self.fetch_data(
					line_selected_option,
					pie_selected_option,
					selected_floor
				)
			).then(function () {
				self.render_floor_bar_graph()
				self.render_floor_pie_graph()
			})
		}

		render_floor_bar_graph () {
			$('#floor_bar_chart').replaceWith($('<canvas/>',{id: 'floor_bar_chart'}))
			var self = this;
			self.bar_chart = new Chart('floor_bar_chart',{
				type: 'horizontalBar',
				data: {
					labels: self.selected_floor_line_stats.labels,
          datasets: [
							{
							label: "Occupied",
              backgroundColor: D3_COLORS[0],
							// hoverBackgroundColor: D3_COLORS[1],
              data: Object.values(self.selected_floor_line_stats)[1]['occupied'],
            },
						{
							label: "Available",
              backgroundColor: D3_COLORS[1],
							// hoverBackgroundColor: D3_COLORS[1],
              data: Object.values(self.selected_floor_line_stats)[1]['available'],
            }
					],
          },
				options: {
					xAxes: [{
                ticks: {
									min: 0,
                }
            }],
          yAxes: [{
              stacked: true
          }],
			    indexAxis: 'y',
			    elements: {
			      bar: {
			        borderWidth: 1,
			      }
			    },
			    responsive: true,
			    plugins: {
			      legend: {
			        position: 'right',
			      },
			      title: {
			        display: true,
			        text: ''
			      }
			    }
			  },
			})
		}

		//===================== Pie Graph =================================

		_render_pie_graph(chart_name, data) {
			var self = this;
			self.pie_chart = new Chart(chart_name,{
				type: 'pie',
				data: {
          labels: Object.keys(data),
          datasets: [{
            backgroundColor: Object.values(data).map(function (val, index) {
                return D3_COLORS[index % 20];
            }),
            data: Object.values(data).map(i => i['occupied']),
						hoverOffset: 4,
						offset: 4
          }],
				},
				options: {
					responsive: true,
      		maintainAspectRatio: true,
					legend: {
						position: 'bottom',
						labels: {
							usePointStyle: true,
						},
						onClick: explodePie,
					},
					plugins: {
		        datalabels: {
		            formatter: (value, ctx) => {
		                return value;
		            },
		            color: '#fff',
		        }
		    	}
				},
			})
			var lastindex;
			function explodePie (e, legendItem, legend) {
				const index = legendItem.index;
				var i, ilen, total;
				for (i = 0, ilen = (self.pie_chart.chart.data.datasets || []).length; i < ilen; ++i) {
			    var meta = self.pie_chart.chart.getDatasetMeta(i);
					total = meta.total;
			    // toggle visibility of index if exists
					meta.data.forEach((m) => {
						if(lastindex && lastindex.index == index){
							if (m._index != lastindex.index) {
								m.hidden = !m.hidden;
							}
							else{
								m.hidden = false;
							}
						}
						else if(legendItem.hidden == true){
							if (m._index == index) {
								m.hidden = false;
							}
							else{
								m.hidden = true;
							}
						}
					});
    			}
				lastindex = legendItem;
				self.pie_chart.chart.update();
			}
		}

		render_pie_graph () {
			var self = this;
			$('#pie_chart').replaceWith($('<canvas/>',{id: 'pie_chart'}))
			self._render_pie_graph('pie_chart', self.overall_occupied_pie_stats)
		}

		render_floor_pie_graph () {
			var self = this;
			$('#floor_pie_chart').replaceWith($('<canvas/>',{id: 'floor_pie_chart'}))
			self._render_pie_graph('floor_pie_chart', self.selected_floor_pie_stats)
		}

	}
	ParkingDashboard.template = "dashboard_template";
	actionRegistry.add('parkhub.dashboard',ParkingDashboard)
