/** @odoo-module **/

export async function loadLeafletWithDraw() {
    if (window.LPH) {
        return window.LPH;
    }
    console.log('Will load leaflet,js');
    await loadScript("/parkhub/static/src/lib/leaflet/leaflet.js");
    console.log('Will load leaflet.css');
    await loadCSS("/parkhub/static/src/lib/leaflet/leaflet.css");

    console.log('Will load leaflet_draw.js');
    await loadScript("/parkhub/static/src/lib/leaflet.draw/leaflet.draw.js");
    console.log('Will load leaflet_draw.css');
    await loadCSS("/parkhub/static/src/lib/leaflet.draw/leaflet.draw.css");

    window.LPH = window.L;

    return window.LPH; // Leaflet with Draw loaded
}
function loadScript(src) {
    return new Promise((resolve, reject) => {
        const el = document.createElement("script");
        el.src = src;
        el.onload = resolve;
        el.onerror = reject;
        document.head.appendChild(el);
    });
}

function loadCSS(href) {
    return new Promise((resolve, reject) => {
        const el = document.createElement("link");
        el.rel = "stylesheet";
        el.href = href;
        el.onload = resolve;
        el.onerror = reject;
        document.head.appendChild(el);
    });
}