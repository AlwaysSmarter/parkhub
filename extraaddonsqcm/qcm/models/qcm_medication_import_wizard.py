from odoo import models, fields
import base64
import csv
import io

class QCMMedicationImportWizard(models.TransientModel):
    _name = 'qcm.medication.import.wizard'
    _description = 'Import Medications from CSV'

    upload_file = fields.Binary(string="CSV File", required=True)
    filename = fields.Char(string="Filename")

    def safe_strip(self, value):
        return value.strip() if isinstance(value, str) else ""
    def action_import_medications(self):
        if not self.upload_file:
            return

        file_data = base64.b64decode(self.upload_file)
        file_io = io.StringIO(file_data.decode("utf-8"))
        reader = csv.DictReader(file_io, delimiter=';')

        for row in reader:
            name = self.safe_strip(row.get("Drug Name"))
            substance_name = self.safe_strip(row.get("Active Substance"))
            route_name = self.safe_strip(row.get("Route"))
            dose = self.safe_strip(row.get("Dose"))
            notes = self.safe_strip(row.get("Notes"))

            # Create or find active substance
            substance = self.env['qcm.active.substance'].search(
                [('name', '=', substance_name)], limit=1)
            if not substance and substance_name:
                substance = self.env['qcm.active.substance'].create({
                    'name': substance_name,
                    'is_active': True,
                })

            # Create or find route
            route = self.env['qcm.medication.route'].search(
                [('name', '=', route_name)], limit=1)
            if not route and route_name:
                route = self.env['qcm.medication.route'].create({
                    'name': route_name,
                    'is_active': True,
                })

            # Create medication
            self.env['qcm.medication'].create({
                'name': name,
                'active_substance_id': substance.id if substance else False,
                'route_id': route.id if route else False,
                'concentration': dose,
                'notes': notes,
                'is_active': True,
            })
