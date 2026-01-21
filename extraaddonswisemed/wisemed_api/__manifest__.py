# -*- coding: utf-8 -*-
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
{
    "name": "WiseMED API for Medical Consumptions",
    "version": "1.0",
    "summary": "API endpoint to automate medical product consumptions integrated with stock operations",
    "description": "Extension for integrating WiseMED with Odoo's stock module, handling fractional consumptions and stock movements.",
    "category": "Stock",
    "author": "thinkIT ring SRL/ Modified from Cybrosys",
    "company": "thinkIT ring SRL",
    "maintainer": "thinkIT ring SRL",
    "website": "https://think-it.ro",
    "depends": ["base", "web", "stock"],
    "data": [
        'security/ir.model.access.csv',
        'views/res_users_views.xml',
        'views/connection_api_views.xml',
        'views/wm_operational_buffer_views.xml',
    ],
    "images": ["static/description/banner.jpg"],
    "assets": {
        "web.assets_backend": [],
        "web.assets_frontend": [],
    },
    "license": "LGPL-3",
    "installable": True,
    "application": False,
    "auto_install": False
}