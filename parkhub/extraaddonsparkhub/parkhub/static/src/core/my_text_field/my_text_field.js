/** @odoo-module */

import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component, xml } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class MyTextField extends Component {

    /**
    * @param {boolean} newValue
    */
    onChange(newValue) {
        this.props.update(newValue);
    }
}

MyTextField.template = 'parkhub.MyTextField';
MyTextField.props = {
    ...standardFieldProps,
};
MyTextField.supportedTypes = ["char"];
export const activeMyTextField = { component: MyTextField,};
registry.category("fields").add("my_text_field", activeMyTextField);