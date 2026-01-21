/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { Component, useRef, onMounted } from "@odoo/owl";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { loadLeafletWithDraw } from "@parkhub/lib/leaflet_loader";
class MapField extends Component {
    static template = "parkhub.MapField";
    static props = {
        ...standardFieldProps,
        zoom: { type: String, optional: true },
        context: { type: Object, optional: true },
        domain: { type: Object, optional: true },
        placeholder: { type: String, optional: true },
        string: { type: String, optional: true },
    };
    setup() {
        console.log("OPTIONS SETUP:", this.props.options);
        this.mapRef = useRef("map");
        this.marker = null;
         onMounted(async () => {
            await loadLeafletWithDraw();
            this.initMap();
        });
    }

    initMap() {
        if (!LPH || !this.mapRef.el) return;

        this.zoom = this.props.zoom || 10;
        const lat = this.props.record.data.latitude || 44.4268;  // București
        const lng = this.props.record.data.longitude || 26.1025;
        const geojsonData = this.props.record.data.geojson;

        //this.map = LPH.map(this.mapRef.el).setView([lat, lng], this.zoom);
        this.map = LPH.map(this.mapRef.el, {
            maxZoom: 22,
            center: [lat, lng],
            zoom: this.zoom
        });


        // LPH.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        //   maxNativeZoom: 19, // OSM tiles available only up to z=19
        //   maxZoom: 22,        // Leaflet will upscale beyond native
        //   attribution: '&copy; OpenStreetMap contributors'
        // }).addTo(this.map);
        // Define base layers
        const osmLayer = LPH.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxNativeZoom: 19,
            maxZoom: 22,
            attribution: '&copy; OpenStreetMap contributors'
        });

        const satelliteLayer = LPH.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
            maxNativeZoom: 19,
            maxZoom: 22,
            attribution: '&copy; Esri, Maxar, Earthstar Geographics, and the GIS User Community'
        });

        // Add default layer
        osmLayer.addTo(this.map);

        // Add layer control
        LPH.control.layers({
            "OpenStreetMap": osmLayer,
            "Satellite (Esri)": satelliteLayer
        }).addTo(this.map);


        //add drwaw components
        this.addDrawControl()


        const polyCenter = this.drawGeoPoly(geojsonData);
        const pinLatLng = polyCenter ? [polyCenter.lat, polyCenter.lng] : [lat, lng];
        this.drawMarker(pinLatLng[0], pinLatLng[1], !polyCenter);

    }

    addDrawControl() {
        this.drawnItems = LPH.featureGroup().addTo(this.map);
        // Enable draw controls
        const drawControl = new LPH.Control.Draw({
            edit: {
                featureGroup: this.drawnItems,
                remove: true
            },
            draw: {
                polygon: {
                    allowIntersection: false,
                    showArea: true,
                    drawError: {
                        color: '#e74c3c',
                        message: 'Poligon invalid',
                    },
                    shapeOptions: {
                        color: '#007bff',
                    },
                },
                polyline: false,
                rectangle: false,
                circle: false,
                marker: false,
                circlemarker: false,
            }
        });
        this.map.addControl(drawControl);

        // Capture creation & edits
        this.map.on(LPH.Draw.Event.CREATED, (event) => {
            this.drawnItems.clearLayers();
            this.drawnItems.addLayer(event.layer);
            this.savePolygon();
        });
        this.map.on(LPH.Draw.Event.EDITED, () => this.savePolygon());
        this.map.on(LPH.Draw.Event.DELETED, () => this.savePolygon());
    }

    savePolygon() {
        const geojson = this.drawnItems.toGeoJSON();
        if (geojson.features.length) {
            const polygon = geojson.features[0];
            const data = JSON.stringify(polygon.geometry);
            this.props.record.update({ geojson: data });

            // Optionally update lat/lng to polygon center
            const bounds = this.drawnItems.getBounds();
            const center = bounds.getCenter();
            this.props.record.update({ latitude: center.lat, longitude: center.lng });
        } else {
            // All shapes deleted
            this.props.record.update({ geojson: "" });
        }
    }
    drawGeoPolyOLD(geojsonData) {
        if (!geojsonData) return false;
        try {
            const geojsonParsed = JSON.parse(geojsonData);

            const geoLayer = LPH.geoJSON(geojsonParsed, {
                style: {
                    color: "#007bff",
                    weight: 2,
                    opacity: 0.7,
                    fillOpacity: 0.3,
                }
            });


            // 👇 păstrează în drawnItems pentru editare
            this.drawnItems.clearLayers(); // preventiv
            this.drawnItems.addLayer(geoLayer); // foarte important
            geoLayer.addTo(this.map);

            const bounds = geoLayer.getBounds();
            const center = bounds.getCenter();
            this.map.fitBounds(bounds);
            return center;
        } catch (e) {
            console.warn("Invalid GeoJSON:", e);
            return false;
        }
    }

    drawGeoPoly(geojsonData) {
        if (!geojsonData) return false;
        try {
            const geojsonParsed = JSON.parse(geojsonData);

            // Clear any existing layers
            this.drawnItems.clearLayers();

            const addedLayers = [];

            // Use geoJSON with a custom pointToLayer/ onEachFeature
            LPH.geoJSON(geojsonParsed, {
                style: {
                    color: "#007bff",
                    weight: 2,
                    opacity: 0.7,
                    fillOpacity: 0.3,
                },
                onEachFeature: (feature, layer) => {
                    this.drawnItems.addLayer(layer); // <== ✅ add each layer directly
                    addedLayers.push(layer);
                }
            });

            if (!addedLayers.length) return false;

            const bounds = this.drawnItems.getBounds();
            const center = bounds.getCenter();
            this.map.fitBounds(bounds);
            return center;

        } catch (e) {
            console.warn("Invalid GeoJSON:", e);
            return false;
        }
    }

    drawMarker(lat, lng, draggable = false) {
        // LPH.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        //     attribution: '&copy; OpenStreetMap contributors',
        // }).addTo(this.map);
        //

        this.marker = LPH.marker([lat, lng], { draggable: draggable }).addTo(this.map);

        if (draggable) {
            this.marker.on("dragend", () => {
                const pos = this.marker.getLatLng();
                this.props.record.update({latitude: pos.lat, longitude: pos.lng});
            });
        }
    }

    get style() {
        return "height: 800px; width: 100%;";
    }
}

export const mapField = {
    component: MapField,
    displayName: _t("Map Field"),
    supportedOptions: [
        {
            label: _t("Map zoom"),
            name: "zoom",
            type: "field",
            availableTypes: ["integer", "string"],
            help: _t("Set an integer field to use map zoom."),
        },
    ],
    relatedFields: ({ options }) => {
        console.log('relatedFields');
        console.log(options);
        const relatedFields = [{ name: "display_name", type: "char" }];
        if (options.color_field) {
            relatedFields.push({ name: options.color_field, type: "integer", readonly: false });
        }
        return relatedFields;
    },
    extractProps({ attrs, options, string }, dynamicInfo) {
        console.log('extractProps');
        console.log(options);
        console.log(dynamicInfo);
        return {
            zoom: options.zoom,
            context: dynamicInfo.context,
            domain: dynamicInfo.domain,
            placeholder: attrs.placeholder,
            string,
        };
    },
};

registry.category("fields").add("parkhub.map_field", mapField);
