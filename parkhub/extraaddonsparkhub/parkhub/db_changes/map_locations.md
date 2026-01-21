Run in 

./odoo-bin shell -c odoo.parkhub.conf -d raduichim 


the following:


floors = env['parking.floor'].search([('map_location_id', '=', False)])
print(f"Found {len(floors)} floors without map_location_id")

for floor in floors:
    print(f"Processing floor: {floor.name}")
    location = env['parkhub.map.location'].create({'name': f'Map for {floor.name or 'Unnamed'}'})
    floor.map_location_id = location.id

env.cr.commit()
print("Committed changes to database.")
