/** @odoo-module **/

import { unique } from "@web/core/utils/arrays";
import { visitXML } from "@web/core/utils/xml";
import { archParseBoolean } from "@web/views/utils";

export class MapArchParser {
    parse(arch) {
        console.log('MapArchParser.parse');
        const archInfo = {
            fieldNames: [],
            fieldNamesMarkerPopup: [],
        };

        visitXML(arch, (node) => {
            switch (node.tagName) {
                case "leaflet_map":
                    this.visitMap(node, archInfo);
                    break;
                case "field":
                    this.visitField(node, archInfo);
                    break;
            }
        });

        archInfo.fieldNames = unique(archInfo.fieldNames);
        archInfo.fieldNamesMarkerPopup = unique(archInfo.fieldNamesMarkerPopup);

        return archInfo;
    }

    visitMap(node, archInfo) {
        console.log('MapArchParser.visitMap');
        console.log(node);
        // Parsăm toate atributele care se termină în _field
            for (const attr of node.attributes) {
                const name = attr.name;
                const value = attr.value;

                if (name.endsWith("_field") && value) {
                    archInfo.fieldNames.push(value);
                }
            }


        if (node.hasAttribute("limit")) {
            archInfo.limit = parseInt(node.getAttribute("limit"), 10);
        }
        if (node.hasAttribute("panel_title")) {
            archInfo.panelTitle = node.getAttribute("panel_title");
        }
        if (node.hasAttribute("routing")) {
            archInfo.routing = archParseBoolean(node.getAttribute("routing"));
        }
        if (node.hasAttribute("hide_title")) {
            archInfo.hideTitle = archParseBoolean(node.getAttribute("hide_title"));
        }
        if (node.hasAttribute("hide_address")) {
            archInfo.hideAddress = archParseBoolean(node.getAttribute("hide_address"));
        }
        if (node.hasAttribute("hide_name")) {
            archInfo.hideName = archParseBoolean(node.getAttribute("hide_name"));
        }
        if (!archInfo.hideName) {
            archInfo.fieldNames.push("display_name");
        }
        if (node.hasAttribute("default_order")) {
            archInfo.defaultOrder = {
                name: node.getAttribute("default_order"),
                asc: true,
            };
        }
    }
    visitField(node, params) {
        console.log('MapArchParser.visitMfield');
        console.log(node);
        params.fieldNames.push(node.getAttribute("name"));
        params.fieldNamesMarkerPopup.push({
            fieldName: node.getAttribute("name"),
            string: node.getAttribute("string"),
        });
    }
}
