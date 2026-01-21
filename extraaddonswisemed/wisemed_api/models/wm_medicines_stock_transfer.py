# -*- coding:utf-8 -*-
#############################################################################
#
#    thinkIT ring SRL
#
#    Copyright (C) 2025-TODAY thinkIT ring SRL(<https://think-it.ro>)
#    Author: Radu Ichim (radu.ichim@think-it.ro)
#
#    Modified from Cybrosys Technologies(<https://www.cybrosys.com>)
#    Initial Author: Sruthi Pavithran (odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
from odoo import api, models
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class WMMedicinesStockTransfer(models.Model):
    _name = 'stock.wm_medicines_stock_transfer'

    @api.model
    def move_product(self, product_id, source_location_id, dest_location_id, quantity, origin, movement_type):
      
        # Step 1: Get the Internal Transfer picking type
        if (movement_type == 5):
            picking_type = self.env['stock.picking.type'].search([
                ('code', '=', 'internal'),
                ('sequence_code', '=', 'INT'),
                ('warehouse_id', '!=', False)
            ], limit=1)
        else: 
            #search for out
            picking_type = self.env['stock.picking.type'].search([
                ('code', '=', 'outgoing'),
                ('sequence_code', '=', 'OUT'),
                ('warehouse_id', '!=', False)
            ], limit=1)

        if not picking_type:
            raise UserError("No Internal Transfer Picking Type found. Please configure it in Inventory settings.")

        # Step 2: Validate the product
        product = self.env['product.product'].search([('id', '=', product_id)], limit=1)
        if not product:
            raise UserError(f"Product with ID {product_id} does not exist.")
        if not product.uom_id:
            raise UserError(f"Product '{product.name}' does not have a unit of measure configured.")

        # Step 3: Validate source and destination locations
        source_location = self.env['stock.location'].search([('id', '=', source_location_id)], limit=1)
        if not source_location:
            raise UserError(f"Invalid source location with ID {source_location_id}.")

        dest_location = self.env['stock.location'].search([('id', '=', dest_location_id)], limit=1)
        if not dest_location:
            raise UserError(f"Invalid destination location with ID {dest_location_id}.")

        _logger.info(f"Source Location: {source_location.display_name} ({source_location.id})")
        _logger.info(f"Destination Location: {dest_location.display_name} ({dest_location.id})")

        # Step 4: Create a Stock Picking (Internal Transfer)
        picking = self.env['stock.picking'].create({
            'picking_type_id': picking_type.id,
            'location_id': source_location.id,
            'location_dest_id': dest_location.id,
            'origin':origin, 
        })

        # Step 5: Create a Stock Move for the product
        stock_move = self.env['stock.move'].create({
            'picking_id': picking.id,
            'product_id': product.id,
            'name': f"Transfer {quantity} units of {product.display_name}",
            'product_uom_qty': quantity,
            'product_uom': product.uom_id.id,
            'location_id': source_location.id,
            'location_dest_id': dest_location.id,
        })

        # Step 6: Confirm the Picking
        picking.action_confirm()

        # Step 7: Validate the Picking
        try:
            picking.button_validate()
        except Exception as e:
            raise UserError(f"Failed to validate the picking: {str(e)}")

        _logger.info(f"Successfully transferred {quantity} units of {product.display_name} "
                     f"from {source_location.display_name} to {dest_location.display_name}.")

        return {
            'picking_id': picking.id,
            'picking_name': picking.name,
            'state': picking.state,
            'message': f"Successfully transferred {quantity} units of {product.display_name} "
                       f"from {source_location.display_name} to {dest_location.display_name}.",
        }

