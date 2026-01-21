# -*- coding:utf-8 -*-
#############################################################################
#
#    thinkIT ring SRL
#    Copyright (C) 2025-TODAY thinkIT ring SRL (<https://think-it.ro>)
#    Author: Radu Ichim (radu.ichim@think-it.ro)
#
#    Generalized medical stock consumption module
#    Licensed under LGPL-3
#
#############################################################################

from odoo import models, api
from odoo.exceptions import UserError
import math

class WMStockConsumer(models.Model):
    _name = 'wisemed.stock.handler'
    _description = 'WiseMED Generalized Medical Consumables Handler'

    @api.model
    def process_stock_consumption(self, payload):
        try:
            product_id = int(payload.get("product_code"))
            from_main_stock_id = int(payload.get("from_main_stock"))
            to_consumer_stock_id = int(payload.get("to_consumer_stock"))
            quantity = float(payload.get("quantity", 1))
            subunit = float(payload.get("consuming_sub_unit", 1))
            origin_fisa_id = payload.get("origin_fisa_id")
            origin_serviciu_id = payload.get("origin_serviciu_id")
            origin_text = f"WiseMED F{origin_fisa_id}/S{origin_serviciu_id}"

            # Step 1: Validate stock locations
            loc_obj = self.env["stock.location"]
            from_main = loc_obj.browse(from_main_stock_id)
            to_consumer = loc_obj.browse(to_consumer_stock_id)

            if not from_main.exists() or from_main.usage != 'internal':
                return {"success": False, "error": "Invalid main stock location."}
            if not to_consumer.exists() or to_consumer.usage != 'internal':
                return {"success": False, "error": "Invalid consumer stock location."}

            # Step 2: Get or create operational stock under consumer
            op_name = to_consumer.name + "-OP"
            to_operational = loc_obj.search([
                ("name", "=", op_name),
                ("location_id", "=", to_consumer.id),
                ("usage", "=", "view")  # ✅ Virtual location, not counted in real stock
            ], limit=1)
            if not to_operational:
                to_operational = loc_obj.create({
                    "name": op_name,
                    "location_id": to_consumer.id,
                    "usage": "view"
                })
                self.env.cr.commit()  # ⚠️ safe here only if nothing else was touched
            if not to_operational.exists():
                return {"success": False, "error": "Invalid operational stock location."}

            # Step 3: Get product and UoM factor
            product = self.env["product.product"].browse(product_id)
            if not product.exists():
                return {"success": False, "error": f"Product ID {product_id} not found."}

            # Stock UoM (e.g. flask of 10ml, box of 30 pills)
            stock_uom = product.uom_id
            uom_factor = stock_uom.factor  # How many base units per 1 UoM (1 / uom_factor) number of base units in a unit of measure
            if uom_factor <= 0:
                return {"success": False, "error": "Invalid UoM factor for product."}

            # Calculate total consumption in base units (e.g. ml or pills)
            total_base_units_needed = quantity * subunit

            # Step 3.1: Check virtual operational buffer first
            buffer_model = self.env['wisemed.operational.buffer']
            history_model = self.env['wisemed.operational.buffer.history']

            buffer_entry = buffer_model.search([
                ('product_id', '=', product.id),
                ('location_id', '=', to_operational.id)
            ], limit=1)

            # If I have enough quantity available then I consume it and that's it.
            if buffer_entry and buffer_entry.quantity_available >= total_base_units_needed:
                buffer_entry.quantity_available -= total_base_units_needed
                history_model.create({
                    "product_id": product.id,
                    "location_id": to_operational.id,
                    "quantity_available": buffer_entry.quantity_available,
                    "quantity_consumed": total_base_units_needed,
                    "unit_size": 1 / uom_factor,
                    "unit_price": buffer_entry.unit_price,
                    "origin_fisa_id": origin_fisa_id,
                    "origin_serviciu_id": origin_serviciu_id,
                    "product_lot": buffer_entry.product_lot,
                    "product_expirationdate": buffer_entry.product_expirationdate,
                    "note": origin_text
                })
                return {
                    "success": True,
                    "data": {
                        "message": f"Consumed {total_base_units_needed} base units from virtual operational buffer.",
                        "operational_location_id": to_operational.id,
                        "operational_stock_remaining": buffer_entry.quantity_available,
                        "consumed_base_units_from_operational": total_base_units_needed,
                        "uom_factor": uom_factor,
                        "consumed_legal_full_units": 0,
                        "consumed_lots":[
                            {
                                'lot_name': buffer_entry.product_lot,
                                'expiration_date': buffer_entry.product_expirationdate.isoformat() if buffer_entry.product_expirationdate else None ,
                                "unit_price": buffer_entry.unit_price,
                                'taken_qty': total_base_units_needed
                            },
                        ],
                    }
                }


            # If there is some leftover in the buffer i consume it before transferring the needed stock
            remaining_to_consume = total_base_units_needed
            if buffer_entry:
                if buffer_entry.quantity_available > 0:
                    remaining_to_consume -= buffer_entry.quantity_available
                    # Here I will consume what I have available
                    history_model.create({
                        "product_id": product.id,
                        "location_id": to_operational.id,
                        "quantity_available": 0,
                        "quantity_consumed": buffer_entry.quantity_available,
                        "unit_size": 1 / uom_factor,
                        "unit_price": buffer_entry.unit_price,
                        "origin_fisa_id": origin_fisa_id,
                        "origin_serviciu_id": origin_serviciu_id,
                        "product_lot": buffer_entry.product_lot,
                        "product_expirationdate": buffer_entry.product_expirationdate,
                        "note": origin_text
                    })
                    buffer_entry.quantity_available = 0

            # Determine how many full units of the product are needed to cover the base units
            full_units_required = math.ceil(remaining_to_consume / (1 / uom_factor))
            # This is how much it will be left from full_units in base after I will consume the total_base_units-needed
            leftover_base_units = full_units_required * (1 / uom_factor) - remaining_to_consume

            # Step 4: Check consumer stock (full units)
            consumer_stock = self.env["stock.quant"].read_group([
                ("product_id", "=", product.id),
                ("location_id", "=", to_consumer.id)
            ], ["quantity:sum"], ["product_id"])
            consumer_qty = consumer_stock[0]["quantity"] if consumer_stock else 0.0

            # Step 5: If not enough in consumer, refill from main
            if consumer_qty < full_units_required:
                main_stock = self.env["stock.quant"].read_group([
                    ("product_id", "=", product.id),
                    ("location_id", "=", from_main.id)
                ], ["quantity:sum"], ["product_id"])
                main_qty = main_stock[0]["quantity"] if main_stock else 0.0
                missing = full_units_required - consumer_qty

                if main_qty < missing:
                    return {
                        "success": False,
                        "error": f"Not enough stock. Need {full_units_required}, found {consumer_qty} in consumer and {main_qty} in main."
                    }

                self.env["stock.wm_medicines_stock_transfer"].sudo().move_product(
                    product_id=product.id,
                    source_location_id=from_main.id,
                    dest_location_id=to_consumer.id,
                    quantity=missing,
                    origin=origin_text + " | AUTO REFILL TO CONSUMER",
                    movement_type=5
                )
            # now in consumer I have at least full_units_required

            # query quant before moving to output stock
            quants = self.env['stock.quant'].search([
                ('product_id', '=', product.id),
                ('location_id', '=', to_consumer.id),
                ('quantity', '>', 0)
            ])

            # Sort by expiration date (FEFO) and fallback to in_date
            quants = sorted(quants, key=lambda q: (
                    getattr(q.lot_id, 'life_date', None) or
                    getattr(q.lot_id, 'use_date', None) or
                    getattr(q.lot_id, 'expiration_date', None) or
                    q.in_date or
                    q.create_date
            ))

            quants_arr = []
            for q in quants:
                unit_price = product.standard_price if product.standard_price else 0.0
                lot_name = q.lot_id.name if q.lot_id else None
                lot_expiration = getattr(q.lot_id, 'life_date', None) or \
                                 getattr(q.lot_id, 'use_date', None) or \
                                 getattr(q.lot_id, 'expiration_date', None)


                quants_arr.append({
                    'quantity': q.quantity,
                    'unit_price': unit_price,
                    'lot_name': lot_name,
                    'lot_expiration': lot_expiration
                })

            # Step 6: LEGAL CONSUMPTION → move from consumer to output (customer)
            output_location = self.env['stock.location'].search([('usage', '=', 'customer')], limit=1)
            if not output_location:
                return {"success": False, "error": "No output/customer location found."}

            self.env["stock.wm_medicines_stock_transfer"].sudo().move_product(
                product_id=product.id,
                source_location_id=to_consumer.id,
                dest_location_id=output_location.id,
                quantity=full_units_required,
                origin=origin_text + " | LEGAL CONSUMPTION",
                movement_type=6
            )

            # Step 7: Gather lot and price info for the units consumed
            full_units_remaining = full_units_required
            units_remaining_to_consume = remaining_to_consume

            consumed_lots = []

            lot_name = None
            lot_expiration = None

            for q in quants_arr:
                if full_units_remaining <= 0:
                    break

                take_qty = min(q['quantity'], full_units_remaining)
                take_units = take_qty * (1 / uom_factor)
                consumed_units = min(take_units, units_remaining_to_consume)

                unit_price = q['unit_price']
                lot_name = q['lot_name']
                lot_expiration = q['lot_expiration']

                consumed_lots.append({
                    'lot_name': lot_name,
                    'expiration_date': lot_expiration.isoformat() if lot_expiration else None,
                    'unit_price': unit_price,
                    'taken_stock_qty': take_qty,
                    'consumed_units': consumed_units
                })
                history_model.create({
                    "product_id": product.id,
                    "location_id": to_operational.id,
                    "quantity_available": take_units-consumed_units,
                    "quantity_consumed": consumed_units,
                    "unit_size": 1 / uom_factor,
                    "unit_price": unit_price,
                    "product_lot": lot_name,
                    "product_expirationdate": lot_expiration,
                    "origin_fisa_id": origin_fisa_id,
                    "origin_serviciu_id": origin_serviciu_id,
                    "note": origin_text + " | BUFFER REFILL"
                })
                full_units_remaining -= take_qty
                units_remaining_to_consume -= consumed_units

            # Step 7: Add virtual stock to operational buffer
            if leftover_base_units > 0:
                if buffer_entry:
                    buffer_entry.quantity_available += leftover_base_units
                    buffer_entry.unit_price = unit_price
                    if lot_name != None:
                        buffer_entry.product_lot = lot_name
                    if lot_expiration != None:
                        buffer_entry.product_expirationdate = lot_expiration
                else:
                    self.env['wisemed.operational.buffer'].sudo().create({
                        "product_id": product.id,
                        "location_id": to_operational.id,
                        "quantity_available": leftover_base_units,
                        "unit_size": 1 / uom_factor,
                        "unit_price": unit_price,
                        "origin_fisa_id": origin_fisa_id,
                        "origin_serviciu_id": origin_serviciu_id,
                        "product_lot": lot_name,
                        "product_expirationdate": lot_expiration,
                        "note": origin_text
                    })

            return {
                "success": True,
                "data": {
                    "message": f"Legally consumed {full_units_required} units. {leftover_base_units} base units added back to operational buffer.",
                    "operational_location_id": to_operational.id,
                    "operational_stock_remaining": buffer_entry.quantity_available,
                    "operational_consumed_base_units": total_base_units_needed,
                    "uom_factor": uom_factor,
                    "consumed_legal_full_units": full_units_required,
                    "consumed_lots":consumed_lots
                }
            }

        except Exception as e:
            raise UserError(f"Failed to consume product: {str(e)}")