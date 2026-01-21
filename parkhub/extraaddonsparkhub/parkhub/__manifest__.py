# -*- coding: utf-8 -*-
{
    "name": "ParkHUB",

    "summary": """
        ParKHUB from HDI
    """,

    "description": """
        ParKHUB from HDI
    """,

    "author": "Hubul de Inovare SRL",
    "website": "https://www.huuldeinovare.ro",

    "category": "Parking",
    "version": "0.1",

    "depends": ['account','website','portal',"base", "web", "spd_leaflet_map"],

    "application": True,
    "installable": True,
    "auto_install": False,

    "data": [
        # Security
        "security/parkhub_security.xml",
        "security/ir.model.access.csv",
        #FPR
        "views/extensions/extend_companies.xml",
        "wizard/msg_wizard_view.xml",
        "wizard/creat_slot_view.xml",

        "views/booking_view.xml",
        "views/pricing_view.xml",
        "views/vehicle_type_view.xml",
        "views/slot_view.xml",
        "views/zone_view.xml",
        "views/floor_view.xml",
        "views/report_view.xml",
        "views/dashboard_view.xml",
        "views/portal/booking_view.xml",
        "views/menu_view.xml",
        "views/pass_view.xml",

        "report/receipt_template.xml",
        "report/parking_receipt.xml",
        "views/template.xml",

        "views/portal/floor_tpl.xml",
        "views/portal/client_dashboard_tpl.xml",
        "views/portal/booking_tpl.xml",
        "views/portal/floor_tpl.xml",
        "views/portal/slot_tpl.xml",
        "views/portal/financial_tpl.xml",
        "views/portal/website_menu_view.xml",
        #BEFORE FPR
        "security/parkhub_client_vehicle_security.xml",

        #Reports
        "views/reports/report_parking_violation.xml",
        "views/reports/report_parking_violation_document.xml",

        "views/map_location_views.xml",
        #"views/parking_floor_view.xml",
        #"views/parking_floor_leaflet_map_view.xml",
        "views/parking_violations.xml",

        # New: Vehicle client management
        "views/client_vehicle_views.xml",
        "views/res_users_views.xml",
        "views/connection_api_views.xml",

        "views/portal/client_vehicle_portal_templates.xml",

        #"views/extensions/extend_parking_booking_view.xml",


    ],

    "assets": {
        "web.assets_backend": [
            "parkhub/static/src/lib/leaflet_loader.js",
            "parkhub/static/src/core/**/*",

            "parkhub/static/src/xml/dashboard.xml",
            "parkhub/static/src/js/**/*",
            "parkhub/static/src/scss/**/*",
        ],
        "web.assets_frontend": [
            "parkhub/static/src/js/add_parking.js",
        ],
    },

    "license": "AGPL-3",

    "demo": ["data/demo.xml"],
    "price"                :  99,
    "currency"             :  "USD",
}