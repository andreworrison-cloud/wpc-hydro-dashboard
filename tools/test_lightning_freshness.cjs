/* Exercise loaded lightning layers through stalled updates, expiry and recovery. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('app.js', 'utf8');
function extract(name) {
    const start = source.indexOf('function ' + name + '(');
    assert.ok(start >= 0, name);
    return source.slice(source.slice(start - 6, start) === 'async ' ? start - 6 : start, source.indexOf('\n}', start) + 2);
}
const scan = Date.parse('2026-12-09T17:20:00Z');
const iso = value => new Date(value).toISOString();
function context() {
    let now = scan + 10 * 60000;
    class Clock extends Date { static now() { return now; } }
    const layer = () => ({options: {opacity: 0}, setOpacity(value) { this.options.opacity = value; }, setBounds() {}, setUrl() {}});
    const glm = layer(), lc = layer(), selected = new Set([glm, lc]);
    const boxes = Object.fromEntries(['glm-time-box', 'lightningcast-time-box', 'glm-trend-card'].map(id => [id, {style: {}, innerHTML: ''}]));
    const config = {name: 'GLM', layer: glm, defaultOpacity: 1, productRole: 'controlled_mosaic'};
    const glmMetadata = {window_start_utc: iso(scan - 5 * 60000), window_end_utc: iso(scan), maximum_value: 0};
    const c = {
        Date: Clock, console: {warn() {}, error() {}},
        GLM_FRESHNESS_LIMIT_MINUTES: 45, LIGHTNING_DELAY_WARNING_MINUTES: 20, LIGHTNING_FRESHNESS_INTERVAL_MS: 30000,
        GLM_LAYER_CONFIGS: [config], glmConfigByName: new Map([['GLM', config]]),
        glmMetadataByName: new Map([['GLM', glmMetadata]]), glmReadyNames: new Set(['GLM']),
        LIGHTNINGCAST_LAYER_NAME: 'LightningCast', lightningCastLayer: lc,
        lightningCastReady: true, lightningCastMetadata: {scan_time_utc: iso(scan), forecast_window_start_utc: iso(scan), forecast_window_end_utc: iso(scan + 60 * 60000)},
        glmManifestCheckInFlight: false, lightningCastManifestCheckInFlight: false,
        map: {hasLayer: item => selected.has(item)}, document: {hidden: false, getElementById: id => boxes[id]},
        formatMetadataUTC: value => value || 'Unknown', refreshLegendDockSummary() {},
        updateGLMTrendCard() {}, fetchGLMManifest: async () => { throw Error('offline'); },
        fetchLightningCastManifest: async () => { throw Error('offline'); },
        window: {setInterval(fn, interval) { c.timer = {fn, interval}; }},
        advance(minutes) { now = scan + minutes * 60000; }, boxes, selected, config, glm, lc
    };
    vm.createContext(c);
    c.load = (...names) => vm.runInContext(names.map(extract).join('\n'), c);
    c.load('createLightningOpacityTarget', 'glmFreshness', 'lightningCastFreshness',
        'glmCompletenessText', 'formatGLMTimeBox', 'formatLightningCastTimeBox',
        'updateGLMTimeBox', 'updateLightningCastTimeBox', 'applyLightningFreshnessState',
        'commitGLMRasterMetadata', 'refreshGLMFromManifest', 'refreshLightningCastFromManifest');
    config.opacityTarget = c.createLightningOpacityTarget(glm, 0.6, () => c.glmFreshness(c.glmMetadataByName.get('GLM')).available);
    c.lightningCastOpacityTarget = c.createLightningOpacityTarget(lc, 0.7, () => c.lightningCastFreshness(c.lightningCastMetadata).available);
    return c;
}
let count = 0;
async function check(name, test) { await test(); count++; console.log('PASS ' + name); }
(async () => {
    await check('fresh zero-lightning data remains available; delay and expiry use product times', () => {
        const c = context(), m = c.glmMetadataByName.get('GLM');
        c.applyLightningFreshnessState();
        assert.equal(c.glm.options.opacity, 0.6);
        assert.equal(c.lc.options.opacity, 0.7);
        assert.match(c.boxes['glm-time-box'].innerHTML, /Maximum: 0/);
        c.advance(20); assert.equal(c.glmFreshness(m).delayed, false);
        c.advance(21); assert.equal(c.glmFreshness(m).delayed, true);
        assert.equal(c.lightningCastFreshness(c.lightningCastMetadata).available, true);
        c.advance(45); assert.equal(c.glmFreshness(m).available, true);
        c.advance(45 + 1 / 60000); assert.equal(c.glmFreshness(m).available, false);
        c.advance(60 - 1 / 60000); assert.equal(c.lightningCastFreshness(c.lightningCastMetadata).available, true);
        c.advance(60); assert.equal(c.lightningCastFreshness(c.lightningCastMetadata).expired, true);
        assert.equal(c.lightningCastFreshness(c.lightningCastMetadata).available, false);
    });
    await check('failed polling hides expired products and reports actual stale/expired status', async () => {
        const c = context(); c.advance(95);
        assert.equal(await c.refreshGLMFromManifest(), false);
        assert.equal(await c.refreshLightningCastFromManifest(), false);
        assert.equal(c.glm.options.opacity, 0); assert.equal(c.lc.options.opacity, 0);
        assert.match(c.boxes['glm-time-box'].innerHTML, /STALE — GLM hidden/);
        assert.match(c.boxes['lightningcast-time-box'].innerHTML, /EXPIRED — LightningCast hidden/);
        assert.equal(c.glmManifestCheckInFlight, false); assert.equal(c.lightningCastManifestCheckInFlight, false);
    });
    await check('independent age timer hides stale layers even while network refreshes are stalled', () => {
        const c = context(); c.applyLightningFreshnessState();
        const block = source.match(/window\.setInterval\(\(\) => \{\n    if \(!document\.hidden\) applyLightningFreshnessState\(\);\n\}, LIGHTNING_FRESHNESS_INTERVAL_MS\);/);
        assert.ok(block); vm.runInContext(block[0], c);
        assert.equal(c.timer.interval, 30000);
        c.glmManifestCheckInFlight = true; c.lightningCastManifestCheckInFlight = true;
        c.advance(70); c.timer.fn();
        assert.equal(c.glm.options.opacity, 0); assert.equal(c.lc.options.opacity, 0);
    });
    await check('expiry and recovery retain selected opacity and never reactivate unchecked layers', () => {
        const c = context(); c.advance(95); c.applyLightningFreshnessState();
        c.config.opacityTarget.setOpacity(0.35); c.lightningCastOpacityTarget.setOpacity(0.45);
        assert.equal(c.glm.options.opacity, 0); assert.equal(c.lc.options.opacity, 0);
        c.selected.clear();
        const current = {window_start_utc: iso(scan + 85 * 60000), window_end_utc: iso(scan + 90 * 60000), maximum_value: 0};
        c.commitGLMRasterMetadata({config: c.config, metadata: current, bounds: [], rasterUrl: 'new.png', opacity: c.config.opacityTarget.options.opacity});
        c.lightningCastMetadata = {scan_time_utc: iso(scan + 90 * 60000), forecast_window_end_utc: iso(scan + 150 * 60000)};
        c.applyLightningFreshnessState();
        assert.equal(c.glm.options.opacity, 0.35); assert.equal(c.lc.options.opacity, 0.45);
        assert.equal(c.selected.size, 0);
        c.config.opacityTarget.setOpacity(0); c.advance(100); c.applyLightningFreshnessState();
        assert.equal(c.glm.options.opacity, 0, 'explicit zero opacity survives updates');
    });
    await check('missing or impossible times are hidden instead of treated as fresh', () => {
        const c = context();
        assert.equal(c.glmFreshness({}).available, false);
        assert.equal(c.glmFreshness({window_end_utc: iso(scan + 60 * 60000)}).available, false);
        assert.equal(c.lightningCastFreshness({scan_time_utc: iso(scan)}).available, false);
        assert.equal(c.lightningCastFreshness({scan_time_utc: iso(scan), forecast_window_end_utc: iso(scan - 1)}).available, false);
    });
    await check('stale trend card suppresses current classifications and metrics', () => {
        const c = context(); c.advance(95);
        c.getGLMTrendPayload = () => ({window_end_utc: iso(scan), domains: {}});
        c.load('updateGLMTrendCard'); c.updateGLMTrendCard();
        const html = c.boxes['glm-trend-card'].innerHTML;
        assert.match(html, /STALE — trend hidden/);
        assert.doesNotMatch(html, /Real-Time Diagnostic|Current 5-min|Latest 5-min contributions/);
    });
    console.log(`${count} lightning freshness scenarios passed.`);
})().catch(error => { console.error(error); process.exitCode = 1; });
