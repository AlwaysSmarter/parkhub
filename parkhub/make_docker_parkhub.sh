rm -f requirements.txt
rm -rf extraaddonsparkhub

cp ../requirements.txt .
cp -r ../extraaddonsparkhub .
docker buildx create --use
docker buildx build --platform linux/amd64 -t parkhub-odoo17-amd64 --load .

