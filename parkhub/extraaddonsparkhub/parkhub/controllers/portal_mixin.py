from odoo import fields, models
import logging
from odoo.http import request
_logger = logging.getLogger(__name__)

class PortalMixin(models.Model):
    _inherit = "portal_mixin"