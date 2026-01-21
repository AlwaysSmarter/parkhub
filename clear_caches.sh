echo Clearing caches..
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -exec rm -rf {} +
rm -rf ./odoo/.webassets_cache
rm -rf ./web/assets/* 
echo Now run:
echo 
echo ./odoo-bin -c odoo.parkhub.conf -d raduichim -u sol_ol_map_draw --dev=all --stop-after-init
