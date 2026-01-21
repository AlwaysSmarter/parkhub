# -*- coding: utf-8 -*-
##########################################################################
# Author      : thinkIT ring SRL (think-it.ro)
# Initial Author : Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# Copyright(c): 2016-Present
##########################################################################

"""
Main Flow of the Parking Booking Model:
This model manages the lifecycle of a parking reservation:

1. A user (portal or controller) creates a booking with:
   - Customer name (registered or anonymous)
   - Vehicle info (type, plate number)
   - Time slot (check-in, checkout auto computed)
   - Pricing is selected based on vehicle type

2. The model calculates:
   - Duration
   - Price based on pricing rules (fixed/additional)
   - Advance payments, balance

3. The booking can optionally generate an invoice.
4. Status progresses: `new → allotted → invoiced → released`.
5. Proofs (images/GPS) can be attached by controllers.

Bonus:
- The model supports both portal and internal users.
- Optional: floor/zone/slot assignment (legacy or future use).
"""

import math
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from datetime import timedelta

import logging
_logger = logging.getLogger(__name__)

ANONYMOUS_USER_NAME  = 'Anonymous Customer'
ANONYMOUS_USER_EMAIL = 'anonymous@local.parkhub.ro'
class ParkingBooking(models.Model):
    _name = "parking.booking"
    _inherit = ['mail.thread']
    _description = "Parking Booking Record"
    _order = "create_date desc"


    # === BASIC BOOKING METADATA ===
    name = fields.Char(string=_("Booking No."), default=lambda self: _('New'))  # Auto-numbered later
    active = fields.Boolean(default=True, groups='parkhub.parkhub_manager')

    # === CUSTOMER DETAILS ===
    customer = fields.Many2one('res.partner', tracking=True, ondelete='restrict')
    customer_name = fields.Char(_("Customer Name"), required=True, tracking=True)

    # === VEHICLE DETAILS ===
    vehicle_no = fields.Char(_('Plate No.'), tracking=True, required=True)
    vehicle_type = fields.Many2one('vehicle.type', tracking=True, ondelete='restrict', required=True)

    # === BOOKING STATE ===
    state = fields.Selection([
        ('new', _('New')),
        ('allotted', _('Allotted')),
        ('invoiced', _('Invoiced')),
        ('released', _('Released'))
    ], string=_("Stages"), default="new", required=True, tracking=True)
    possible_violation = fields.Selection([
        ('1', _('Public parking')),
        ('2', _('Park on a disbled spot')),
        ('3', _('Park on sidewalk'))
    ], string=_("Possible violation"), default="1", required=True, tracking=True)

    # === TIMING ===
    check_in = fields.Datetime(_('Check In'), default=lambda self: fields.Datetime.now(), tracking=True, required=True)
    check_out = fields.Datetime(_('Check Out'), tracking=True)

    # === COMPUTED FIELDS ===
    duration = fields.Integer(_('Duration'), compute="_compute_duration", store=True, tracking=True)
    duration_unit = fields.Char(compute='get_duration_unit', required=True)
    duration_selection = fields.Selection(
        selection=[(str(h), f"{h} hour(s)") for h in range(1, 25)],
        string=_("Duration (hours)"),
        help=_("Select how long the booking should last."),
    )

    # === PRICING & PAYMENT ===
    pricing = fields.Many2one('parking.pricing', string="Pricing", ondelete='restrict', tracking=True, domain="[('vehicle_type','=', vehicle_type)]")
    pricelist_id = fields.Many2one('product.pricelist', string='Pricelist')
    currency_id = fields.Many2one("res.currency", string="Currency")
    advance_amount = fields.Monetary(_('Amount Paid'), currency_field='currency_id', tracking=True)
    total_amount = fields.Monetary(_('Total Amount'), currency_field='currency_id', compute="_compute_total_amount",
                                   store=True, tracking=True)

    balance = fields.Monetary(_('Balance'), compute="get_balance", currency_field='currency_id', tracking=True)
    invoice_id = fields.Many2one('account.move', string="Invoice", ondelete='restrict')

    # === LOCATION (Optional Legacy) ===
    company_id = fields.Many2one(
        'res.company',
        string=_('Company'),
        default=lambda self: self.env.company,
        required=True,
        readonly=True  # Optional: makes it uneditable in the UI
    )
    floor_id = fields.Many2one('parking.floor', string="Floor", ondelete='restrict')
    zone_id = fields.Many2one('parking.zone', string="Zone", ondelete='restrict')
    slot_id = fields.Many2one('parking.slots', string="Slot", ondelete='restrict')

    # Optional: dynamic enforcement of zone/slot
    requires_zone = fields.Boolean(related='company_id.requires_zone', readonly=True)
    requires_slot = fields.Boolean(related='company_id.requires_slot', readonly=True)

    # === PROOF DATA ===
    controller_id = fields.Many2one(
        'res.users',
        string='Scan initiated by',
        ondelete='set null'
    )
    proof_img_1 = fields.Binary(_("Proof Image 1"), attachment=True)
    proof_img_2 = fields.Binary(_("Proof Image 2"), attachment=True)
    proof_img_1_gis = fields.Char(_("Lat/Long for Proof Image 1"))
    proof_img_2_gis = fields.Char(_("Lat/Long for Proof Image 2"))
    proof_img_1_attachment_id = fields.Many2one('ir.attachment', string="Proof Image 1 File")
    proof_im_1_at = fields.Datetime(_("Proof Image 1 Uploaded At"))
    proof_im_2_at = fields.Datetime(_("Proof Image 2 Uploaded At"))

    # === OPTIONAL TEXT ===
    description = fields.Text(_("Description"), tracking=True)

    # === FLEXIBLE CUSTOMER/AUTO ===
    client_vehicle_id = fields.Many2one(
        'parkhub.client.vehicle',
        string="Client Vehicle",
        domain="[('partner_id', '=', customer)]"
    )

    @api.depends('check_in', 'check_out', 'duration', 'vehicle_type')
    def _compute_total_amount(self):
        print('Called _compute_total_amount')
        """Triggered when checkout time changes: updates duration and total amount"""
        for record in self:
            if record.check_in and record.check_out and record.pricing:
                record.duration = record.get_duration()
                record.total_amount = record.get_price()
            else:
                record.total_amount = 0.0



    @api.onchange('pricing')
    def onchange_pricing(self):
        print("Called onchange_pricing")
        self.ensure_one()  # ensures that the recordset self contains exactly one record. If not, it raises an exception.
        self.get_duration_unit()
        if self.check_out:
            self._compute_total_amount()
        floor_ids = self.get_floor()
        zone_ids = self.get_zones()
        self.floor_id = floor_ids[0] if floor_ids else False
        self.zone_id = zone_ids[0] if zone_ids else False
        slot_ids = self.get_slots()
        self.slot_id = slot_ids[0] if slot_ids else False
        self.pricelist_id = self.pricing.pricelist_id
        # currency = self.env['res.currency'].search([('id', '=', 19)])
        # self['currency_id'] = currency.id
        if self.company_id:
            self.currency_id = self.company_id.currency_id.id
        else:
            self.currency_id = self.env.user.company_id.currency_id.id

        return {"domain": {'floor_id': [('id', 'in', floor_ids)], 'zone_id': [('id', 'in', zone_ids)],
                           'slot_id': [('id', 'in', slot_ids)]}}
    @api.onchange('check_in', 'duration_selection')
    def _compute_check_out_from_duration(self):
        """Compute check_out based on selected duration in hours."""
        print('Called _compute_check_out_from_duration')
        for rec in self:
            if rec.check_in and rec.duration_selection:
                try:
                    hours = int(rec.duration_selection)
                    rec.check_out = rec.check_in + timedelta(hours=hours)
                except Exception as e:
                    _logger.error(_("Invalid duration selected: %s"), e)

    @api.depends('total_amount','advance_amount')
    def get_balance(self):
        """Computes balance to be paid"""
        for obj in self:
            if obj.customer and obj.customer.is_pass:
                obj.balance = 0
            else:
                obj.balance = obj.total_amount - obj.advance_amount

    @api.depends('check_in', 'check_out', 'pricing')
    def _compute_duration(self):
        for record in self:
            if record.check_in and record.check_out:
                record.duration = record.get_duration()
            else:
                record.duration = 0
    @api.onchange('advance_amount')
    def onchange_advance_amount(self):
        """
        Validates payment logic
        The advance_amount field in your parking.booking model represents how much the customer has paid in advance toward the total parking fee.
        Purpose of advance_amount:
            It is a partial or full payment the customer makes before the booking is completed or released.

            It is used in conjunction with total_amount to calculate the balance (what remains to be paid).

        balance = total_amount - advance_amount


        Validation (from onchange_advance_amount()):

            Cannot be negative

            Cannot exceed the total_amount

            Requires that a check_out time is already set

        Release check (in release_parking()):

            If the booking is not fully paid (payment_state != 'paid'), it prevents release.

            If balance remains, it is added to advance_amount upon release to zero out the balance:

            self.advance_amount += self.balance

        """
        self.ensure_one()  #ensures that the recordset self contains exactly one record. If not, it raises an exception.
        if self.advance_amount <0 :
            raise UserError(_("Amount paid can't be negative."))
        if self.advance_amount and not self.check_out:
            raise UserError(_("Please enter Check-Out time first."))
        if self.advance_amount > self.total_amount:
            raise UserError(_("Advance payment can't be greater than Total amount to be paid."))


    @api.onchange('vehicle_type','company_id')
    def get_pricing_domain(self):
        print('Called get_pricing_domain')
        """Filters available pricings by vehicle type"""
        self.ensure_one()  #ensures that the recordset self contains exactly one record. If not, it raises an exception.
        self.pricing = False
        domain = [('vehicle_type','=', self.vehicle_type.id)]
        if self.company_id:
            domain += [('company_id', '=', self.company_id.id)]
        pricing_ids =  self.env['parking.pricing'].search(domain)
        if pricing_ids:
            self.pricing = pricing_ids[0]
        return {'domain': {'pricing': domain}}

    from odoo.exceptions import ValidationError

    @api.constrains('vehicle_no', 'check_in', 'check_out')
    #prevent double booking
    def _check_overlapping_bookings(self):
        for booking in self:
            if not booking.vehicle_no or not booking.check_in or not booking.check_out:
                continue

            new_start = booking.check_in
            new_end = booking.check_out

            domain = [
                ('id',          '!=', booking.id),
                ('vehicle_no',  '=',  booking.vehicle_no),
                ('check_in',    '<',  new_end),
                ('check_out',   '>',  new_start),
            ]

            overlapping = self.env['parking.booking'].sudo().search(domain, limit=1)
            if overlapping:
                raise ValidationError(_(
                    "The vehicle with plate number %s already has a booking #%d (%s,%s) that overlaps with the selected time range #%d (%s, %s)."
                ) % (booking.vehicle_no, overlapping.id, overlapping.check_in, overlapping.check_out, booking.id, booking.check_in, booking.check_out))

    @api.onchange('proof_img_1')
    def _onchange_proof_img_1(self):
        """Automatically set timestamp when the first image is uploaded."""
        if self.proof_img_1:
            self.proof_im_1_at = fields.Datetime.now()

    @api.onchange('proof_img_2')
    def _onchange_proof_img_2(self):
        """Automatically set timestamp when the second image is uploaded."""
        if self.proof_img_2:
            self.proof_im_2_at = fields.Datetime.now()


    @api.onchange('pricelist_id')
    def onchange_pricelist(self):
        print("Called onchange_pricelist")
        self.ensure_one()  # ensures that the recordset self contains exactly one record. If not, it raises an exception.
        self.get_pricing_domain()

    @api.onchange('customer')
    def onchange_customer(self):
        print("Called onchange_customer")
        self.client_vehicle_id = False
        if self.customer:
            self.customer_name = self.customer.name

    @api.onchange('zone_id')
    def onchange_zone_id(self):
        print("Called onchange_zone_id")
        slot_ids = self.get_slots()
        self.slot_id = slot_ids[0] if slot_ids else False
        return {"domain": {'slot_id': [('id', 'in', slot_ids)]}}

    @api.onchange('client_vehicle_id')
    def _onchange_client_vehicle(self):
        if self.client_vehicle_id:
            self.vehicle_no = self.client_vehicle_id.plate_number
            self.vehicle_type = self.client_vehicle_id.vehicle_type_id.id


    # === MAIN LOGIC ===
    def get_duration(self):
        """Returns the duration in hours/days/months based on pricing"""
        if self.check_in and self.check_out:
            if self.check_out < self.check_in:
                _logger.warning(f"Invalid duration: check_out < check_in for booking {self.name}")
                return 0  # or return False
            diff = self.check_out - self.check_in
            days, seconds = diff.days, diff.seconds
            if self.pricing.duration_type == 'daily':
                return days
            elif self.pricing.duration_type == 'monthly':
                return (self.check_out.year - self.check_in.year) * 12 + (self.check_out.month - self.check_in.month)
            else:
                return math.ceil( days * 24 + seconds / 3600)

    def calculateduration(self):
        """Returns formatted string: HH:MM from datetime diff - for report"""
        for record in self:
            diff = record.check_out - record.check_in
            days, seconds = diff.days, diff.seconds
            hours = math.ceil(days * 24 + seconds / 3600)
            minutes = (diff.seconds // 60) % 60

            return "%02d:%02d" % (hours, minutes)

    def get_price(self):
        """Computes total price based on pricing rules"""
        if self.pricing:
            extra_hours = self.duration - self.pricing.fixed_duration
            return self.pricing.fixed_price + (
                    math.ceil(extra_hours / self.pricing.additional_duration) * self.pricing.additional_price
            )
        return 0.0

    def get_duration_unit(self):
        """Computes unit name for duration (hour/day/month)"""
        for obj in self:
            if obj.pricing:
                if obj.pricing.duration_type == 'hourly':
                    obj.duration_unit = 'Hour' if obj.duration <=1 else _("Hours")
                elif obj.pricing.duration_type == 'daily':
                    obj.duration_unit = 'Day' if obj.duration <=1 else _("Days")
                else:
                    obj.duration_unit = 'Month' if obj.duration <=1 else _("Months")
            else:
                obj.duration_unit = ''



    def _check_required_fields(self, vals):
        """Internal method to validate required fields based on company rules."""
        if not vals.get('company_id'):
            vals['company_id'] = self.env.company.id
        company_id = vals.get('company_id')
        if isinstance(company_id, (tuple, list)):
            company_id = company_id[0]
        company = self.env['res.company'].browse(company_id)

        if company.requires_zone and not vals.get('zone_id'):
            raise UserError(_("Zone is required for this company."))

        if company.requires_slot and not vals.get('slot_id'):
            raise UserError(_("Slot is required for this company."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if self._context.get('new_booking'):
                vals['state'] = 'allotted'

            if not vals.get('company_id'):
                vals['company_id'] = self.env.company.id

            if vals.get('check_in') and vals.get('check_out'):
                if vals['check_out'] < vals['check_in']:
                    raise UserError(_("Check-out must be after check-in."))

            self._check_required_fields(vals)
            self._update_duration_and_checkout(vals)  # updates check_out and duration based on selection

        bookings = super().create(vals_list)
        anonUser = self.env['parking.booking'].sudo()._get_anonymous_customer()
        for booking in bookings:
            booking.name = "PK" + str(booking.id).zfill(4)

            # Ensure related fields are computed immediately
            booking.get_pricing_domain()
            booking._compute_check_out_from_duration()
            booking._compute_duration()
            booking._compute_total_amount()
            booking.get_balance()

            # Optional: force write total_amount if needed
            if booking.total_amount == 0.0 and booking.pricing:
                booking.total_amount = booking.get_price()

            # Save auto in client's list if not anonymous
            if booking.customer and not booking.client_vehicle_id and booking.vehicle_no:
                existing = self.env['parkhub.client.vehicle'].sudo().search([
                    ('partner_id', '=', booking.customer.id),
                    ('plate_number', '=', booking.vehicle_no)
                ], limit=1)

                # save only for non anymous user
                if not existing and anonUser.id != booking.customer.id:
                    self.env['parkhub.client.vehicle'].sudo().create({
                        'partner_id': booking.customer.id,
                        'plate_number': booking.vehicle_no,
                        'name': booking.vehicle_type.name if booking.vehicle_type else '',
                        'vehicle_type_id': booking.vehicle_type.id if booking.vehicle_type else False,
                    })

        return bookings

    def write(self, vals):
        """Validate required fields on update"""
        for record in self:
            # Merge current values with updated ones for validation
            combined_vals = {**record.read()[0], **vals}
            record._check_required_fields(combined_vals)
            record._update_duration_and_checkout(vals)
        return super().write(vals)

    def unlink(self):
        """Allows deletion only in 'new' state"""
        for obj in self:
            if obj.state not in ('new'):
                raise UserError(_("Only bookings in 'New' state can be deleted."))
        return super(ParkingBooking, self).unlink()

    def _update_duration_and_checkout(self, vals):
        """Ensure duration and check_out are synced from duration_selection before saving"""
        check_in = vals.get('check_in') or self.check_in
        duration_sel = vals.get('duration_selection') or self.duration_selection
        if check_in and duration_sel:
            try:
                hours = int(duration_sel)
                vals['check_out'] = check_in + timedelta(hours=hours)
                vals['duration'] = hours
            except Exception as e:
                _logger.warning(_("Invalid duration_selection: %s"), e)

    # ---------- MAIN ACTIONS ----------

    def release_parking(self):
        """Marks booking as released only after payment"""
        if self.invoice_id.payment_state!='paid':
            raise UserError(_("Please do the payment first in order to release it"))
        if self.state == 'invoiced':
            self.state = 'released'
            if self.slot_id:
                self.slot_id.sudo().write({'status': 'available'})
        self.advance_amount += self.balance
        return self.env['message.wizard'].show_message("<h4>"+_("Payment done for Booking ID:")+self.name+"</h4>")

    def _get_anonymous_customer(self):
        """Fallback anonymous partner used for SMS/unknown clients."""
        anonymous = self.env['res.partner'].sudo().search(['|', ('name', '=', 'Anonymous Customer'), ('name', '=', '')], limit=1)

        if not anonymous:
            # Create the partner
            anonymous = self.env['res.partner'].sudo().create({
                'name': ANONYMOUS_USER_NAME,
                'is_company': False,
                'customer_rank': 1,
                'email': ANONYMOUS_USER_EMAIL,  # Required for portal user creation
            })

            # Create a portal user for the partner
            portal_group = self.env.ref('base.group_portal')
            user = self.env['res.users'].sudo().create({
                'name': ANONYMOUS_USER_NAME,
                'login': ANONYMOUS_USER_EMAIL,
                'email': ANONYMOUS_USER_EMAIL,
                'partner_id': anonymous.id,
                'groups_id': [(6, 0, [portal_group.id])],
            })

        else:
            portal_group = self.env.ref('base.group_portal')
            added = False

            for user in anonymous.user_ids:
                if not user.has_group('base.group_portal'):
                    user.sudo().write({'groups_id': [(4, portal_group.id)]})
                    added = True

            if not anonymous.user_ids:
                # Create user if none exists
                user = self.env['res.users'].sudo().create({
                    'name': ANONYMOUS_USER_NAME,
                    'login': ANONYMOUS_USER_EMAIL,
                    'email': ANONYMOUS_USER_EMAIL,
                    'partner_id': anonymous.id,
                    'groups_id': [(6, 0, [portal_group.id])],
                })

        return anonymous

    def create_parking_invoice(self, confirm_invoice=False):
        """Creates an invoice and links it to the booking, using guest customer if needed"""
        if not confirm_invoice:
            confirm_invoice = self.env.context.get('confirm_invoice', False)

        self.ensure_one()

        if self.state == 'new':
            self.book_now()
        # 💡 Ensure currency is set — this is critical to avoid null in account.move
        if not self.currency_id:
            self.currency_id = self.company_id.currency_id or self.env.company.currency_id
            if not self.currency_id:
                raise UserError(_("No currency set on the booking or company!"))
        # Use existing customer or fallback to guest
        partner = self.customer or self._get_anonymous_customer()

        invoice_obj = {
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': fields.Date.today(),
            'currency_id': self.currency_id.id,  # must be guaranteed at this point
            'invoice_line_ids': [(0, 0, {
                'name': self.name or _('Parking Booking'),
                'price_unit': self.total_amount or 0.0,
                'quantity': 1.0,
            })],
        }
        invoice = self.env['account.move'].create(invoice_obj)
        # 🔄 Optionally confirm (post) the invoice
        if confirm_invoice:
            invoice.action_post()

        if self.state == 'allotted':
            self.invoice_id = invoice.id
            self.state = 'invoiced'

        return self.open_invoice_link(), invoice

    def open_invoice_link(self):
        """Opens the linked invoice form"""
        return {
            'name': _('Invoices'),
            'domain': [('id', 'in', [self.invoice_id.id])],
            'view_type': 'form',
            'res_model': 'account.move',
            'view_id': self.env.ref('account.view_move_form').id,
            'type': 'ir.actions.act_window',
            'res_id': self.invoice_id.id,
            'view_mode': 'form'
        }

    def book_now(self):
        """Used to move to 'allotted' or 'released' state"""
        if self.customer and self.customer.is_pass:
            self.state = 'released'
        else:
            self.state = 'allotted'
        return True

    def get_checkout(self):
        """Opens checkout popup wizard"""
        self.ensure_one()  # ensures that the recordset self contains exactly one record. If not, it raises an exception.
        view_id = self.env.ref('parkhub.booking_form_wizard')

        return {
            'name': "Checkout",
            'view_mode': 'form',
            'view_id': view_id.id,
            'res_model': 'parking.booking',
            'res_id': self.id,
            'type': 'ir.actions.act_window',
            'target': 'new', #this is a popup
        }


    def get_customer_for_invoice(self):
        """Used to force invoice customer selection"""
        self.ensure_one()  #ensures that the recordset self contains exactly one record. If not, it raises an exception.
        if self.customer:
            return self.create_parking_invoice()
        else:
            #If customer is missing a select cusotmer popup window will appear
            view_id = self.env.ref('parkhub.booking_customer_selection_wizard')
            return {
                'name': _("Customer"),
                'view_mode': 'form',
                'view_id': view_id.id,
                'res_model': 'parking.booking',
                'res_id': self.id,
                'type': 'ir.actions.act_window',
                'target': 'new',
            }

    def print_receipt(self):
        """Triggers receipt printing"""
        return self.env.ref('parkhub.parking_receipt').report_action(self)

    def get_floor(self):
        print("Called get_floor")
        if self.company_id:
            return self.pricing.floor_ids.filtered(lambda obj : obj.company_id == self.company_id and obj.active == True).ids if self.pricing else []
        else:
            return self.pricing.floor_ids.ids if self.pricing else []

    def get_zones(self):
        print("Called get_zones")
        if self.company_id:
            return self.pricing.zones.filtered(lambda obj : obj.company_id == self.company_id and obj.active == True).ids if self.pricing else []
        else:
            return self.pricing.zones.ids if self.pricing else []

    def get_slots(self):
        print("Called get_slots")
        slots = []
        if self.zone_id:
            for obj in self.zone_id.slots:
                if self.company_id:
                    if obj.status == 'available' and obj.company_id.id == self.company_id.id:
                        slots.append(obj.id)
                else:
                    if obj.status == 'available':
                        slots.append(obj.id)
        return slots

    # === PORTAL LOGIC ===

    def create_new_booking(self):
        self.ensure_one()  #ensures that the recordset self contains exactly one record. If not, it raises an exception.
        view_id = self.env.ref('parkhub.booking_form_view')
        return {
            'name': _("Booking"),
            'view_mode': 'form',
            'view_id': view_id.id,
            'res_model': 'parking.booking',
            'res_id': self.id,
            'type': 'ir.actions.act_window',
        }


