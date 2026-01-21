# parkhub/models/client_vehicle.py
from odoo import models, fields, _, api
from odoo.exceptions import UserError

class ClientVehicle(models.Model):
    _name = 'parkhub.client.vehicle'
    _description = 'ParkHUB Client Vehicle'

    name = fields.Char(string=_('Make'), required=True)
    model = fields.Char(string=_('Model'), required=False)
    vehicle_type_id = fields.Many2one(
        'vehicle.type',
        string=_('Vehicle Type'),
        required=True,
        help=_("Parking-compatible type (e.g., Small Car, SUV, Bus).")
    )
    fuel_type = fields.Selection([
        ('gasoline', _('Gasoline')),
        ('diesel', _('Diesel')),
        ('hybrid', _('Hybrid')),
        ('electric', _('Electric')),
    ], string=_('Fuel Type'), required=False)
    plate_number = fields.Char(string=_('Plate Number'), required=True)
    partner_id = fields.Many2one('res.partner', string=_('Client'), required=True, ondelete='cascade')

    @api.model
    def create(self, vals):
        partner = self.env['res.partner'].browse(vals.get('partner_id'))
        if not partner:
            raise UserError(_('A partner is required.'))

        portal_group = self.env.ref('base.group_portal')
        added = False
        for user in partner.user_ids:
            if not user.has_group('base.group_portal'):
                user.write({'groups_id': [(4, portal_group.id)]})
                added = True

        if not partner.user_ids:
            raise UserError(_('Vehicles can only be registered for clients who signed up through the site.'))

        return super().create(vals)
