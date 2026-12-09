/* Real dashboard functions: timeout recovery, source-time expiry and preferences. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {state: nwmState} = require('../nwm_freshness.js');
const source = fs.readFileSync('app.js', 'utf8');
const origin = Date.parse('2026-12-09T17:00:00Z');
const iso = hours => new Date(origin + hours * 3600000).toISOString();
const flush = async () => { for (let i = 0; i < 30; i++) await Promise.resolve(); };
function extract(name) {
    const start = source.indexOf('function ' + name + '(');
    assert.ok(start >= 0, name);
    return source.slice(source.slice(start - 6, start) === 'async ' ? start - 6 : start, source.indexOf('\n}', start) + 2);
}
function context() {
    let time = origin, serial = 0;
    const timers = new Map(), images = [];
    class Clock extends Date { static now() { return time; } }
    class Image { constructor() { images.push(this); } set src(value) { this.url = value; } }
    const c = {
        Date: Clock, AbortController, Image, console: {warn() {}, error() {}, log() {}},
        document: {getElementById: () => null},
        window: {
            setTimeout(fn, delay) { timers.set(++serial, {fn, delay}); return serial; },
            clearTimeout(id) { timers.delete(id); },
            setInterval(fn, delay) { c.interval = {fn, delay}; }
        },
        LIGHTNING_METADATA_TIMEOUT_MS: 15000, LIGHTNING_IMAGE_TIMEOUT_MS: 20000,
        advance(hours) { time = origin + hours * 3600000; }, timers, images,
        fire(delay) {
            const found = [...timers].find(([, item]) => item.delay === delay);
            assert.ok(found, `expected ${delay}ms timer`);
            timers.delete(found[0]); found[1].fn();
        }
    };
    c.setInterval = c.window.setInterval;
    vm.createContext(c);
    c.load = (...names) => vm.runInContext(names.map(extract).join('\n'), c);
    c.load('fetchLightningJSON', 'createLightningOpacityTarget');
    return c;
}
const raster = () => ({options: {opacity: 0}, setOpacity(v) { this.options.opacity = v; }, setBounds(v) { this.bounds = v; }, setUrl(v) { this.url = v; }});
function abortingFetch(url, {signal}) {
    return new Promise((resolve, reject) => signal.addEventListener('abort', () => reject(Error('aborted'))));
}
function hrrrContext() {
    const c = context();
    const diagnostic = {key: 'hrrr_max_ratio', label: 'HRRR maximum', legendType: 'ratio', layer: raster()};
    const tle = {key: 'median_ratio', label: 'HRRR median', legendType: 'ratio', layer: raster()};
    const selected = new Set([diagnostic.layer, tle.layer]);
    Object.assign(c, {
        selected, map: {hasLayer: layer => selected.has(layer)},
        diagnostic, tle, HRRR_DIAGNOSTIC_LAYER_CONFIGS: [diagnostic], HRRR_TLE_LAYER_CONFIGS: [tle],
        HRRR_ALL_LAYER_CONFIGS: [diagnostic, tle], hrrrTLEReady: true, hrrrTLEManifestCheckInFlight: false,
        hrrrTLEMetadata: {hrrr_diagnostic_valid_start_utc: iso(0), hrrr_diagnostic_valid_end_utc: iso(4),
            common_valid_start_utc: iso(-1), common_valid_end_utc: iso(3), members_available: 6,
            latest_hrrr_diagnostic_cycle_utc: iso(-1), latest_cycle_utc: iso(-2), neighborhood_km: 40},
        updateHRRRDiagnosticTimeBox() {}, updateHRRRTLETimeBox() {}, updateLegends() {},
        formatHRRRTLEUTC: v => v, formatUTC: v => v.toISOString(),
        hrrrTLELegendShell: (title, subtitle, rows, footer) => ({title, subtitle, footer}), hrrrTLEDiscreteRows: rows => rows
    });
    c.load('hrrrGuidanceFreshness', 'applyHRRRFreshnessState', 'hrrrGuidanceStatusHTML',
        'formatHRRRDiagnosticTimeBox', 'formatHRRRTLETimeBox', 'hrrrTLELayerValidText',
        'refreshHRRRTLEFromManifest', 'fetchHRRRTLEMetadata', 'preloadActiveHRRRRasters', 'buildHRRRTLELegendHTML');
    c.hrrrOpacityTargets = new Map(c.HRRR_ALL_LAYER_CONFIGS.map(config => [config.layer,
        c.createLightningOpacityTarget(config.layer, 1, () => c.hrrrTLEReady && c.hrrrGuidanceFreshness(config).available)]));
    return c;
}
function prepareHRRRRefresh(c) {
    const next = {...c.hrrrTLEMetadata, generated_utc: iso(0.5), bounds: [[23, -125], [50, -66]]};
    Object.assign(c, {HRRR_TLE_METADATA_URL: 'hrrr.json', fetch: async () => ({ok: true, json: async () => next}),
        validateHRRRTLEMetadata: m => m, hrrrTLERasterUrl: config => config.key + '.png'});
    return next;
}
let count = 0;
async function check(name, run) { await run(); count++; console.log('PASS ' + name); }
(async () => {
    await check('lightning metadata fetch timeout aborts and clears its timer', async () => {
        const c = context(); c.fetch = abortingFetch;
        const pending = c.fetchLightningJSON('manifest.json');
        c.fire(15000); await assert.rejects(pending, /aborted/); assert.equal(c.timers.size, 0);
    });
    await check('lightning deadline also covers a stalled JSON response body', async () => {
        const c = context();
        c.fetch = async (url, {signal}) => ({ok: true, json: () => new Promise((resolve, reject) => signal.addEventListener('abort', () => reject(Error('body aborted'))))});
        const pending = c.fetchLightningJSON('metadata.json');
        await flush(); c.fire(15000); await assert.rejects(pending, /body aborted/);
        assert.equal(c.timers.size, 0);
    });
    await check('GLM refresh lock releases after timeout and the same feed can recover', async () => {
        const c = context();
        Object.assign(c, {GLM_MANIFEST_URL: 'manifest.json', GLM_LAYER_CONFIGS: [], GLM_MANIFEST_RETRY_DELAYS_MS: [0],
            glmReadyNames: new Set(['GLM']), glmManifestCheckInFlight: false, glmLastManifestVersion: 'old',
            applyLightningFreshnessState() {}, fetchGLMMetadata: async () => true, fetch: abortingFetch});
        c.load('fetchGLMManifest', 'glmManifestVersion', 'refreshGLMFromManifest');
        const pending = c.refreshGLMFromManifest();
        assert.equal(c.glmManifestCheckInFlight, true); assert.equal(await c.refreshGLMFromManifest(), false);
        c.fire(15000); assert.equal(await pending, false); assert.equal(c.glmManifestCheckInFlight, false);
        assert.equal(c.glmLastManifestVersion, 'old');
        c.fetch = async () => ({ok: true, json: async () => ({metadata_mode: 'glm_dashboard_v1', window_end_utc: iso(0), generated_time_utc: iso(0.1)})});
        assert.equal(await c.refreshGLMFromManifest(), true); assert.notEqual(c.glmLastManifestVersion, 'old');
    });
    await check('LightningCast image timeout releases the lock and unchanged manifest retries successfully', async () => {
        const c = context();
        const meta = {scan_time_utc: iso(0), generated_time_utc: iso(0.1)};
        const manifest = {manifest_mode: 'lightningcast_dashboard_manifest_v1', ...meta};
        Object.assign(c, {LIGHTNINGCAST_MANIFEST_URL: 'manifest.json', LIGHTNINGCAST_METADATA_URL: 'metadata.json', LIGHTNINGCAST_IMAGE_URL: 'raster.png',
            LIGHTNINGCAST_MANIFEST_RETRY_DELAYS_MS: [0], lightningCastReady: true, lightningCastManifestCheckInFlight: false,
            lightningCastLastManifestVersion: 'old', lightningCastLayer: raster(), lightningCastOpacityTarget: {sync() {}},
            applyLightningFreshnessState() {}, updateLightningCastTimeBox() {}, updateLegends() {},
            validateLightningCastMetadata: m => ({metadata: m, bounds: []}),
            fetch: async url => ({ok: true, json: async () => url.startsWith('manifest') ? manifest : meta})});
        c.load('fetchLightningCastManifest', 'lightningCastManifestVersion', 'lightningCastRasterUrl', 'preloadLightningCastImage',
            'fetchLightningCastMetadata', 'refreshLightningCastFromManifest');
        const pending = c.refreshLightningCastFromManifest(); await flush();
        assert.equal(c.images.length, 1); c.fire(20000);
        assert.equal(await pending, false); assert.equal(c.lightningCastManifestCheckInFlight, false);
        assert.equal(c.lightningCastLastManifestVersion, 'old'); assert.equal(c.images[0].onload, null);
        const recovered = c.refreshLightningCastFromManifest(); await flush();
        c.images[1].onload(); assert.equal(await recovered, true);
        assert.notEqual(c.lightningCastLastManifestVersion, 'old'); assert.equal(c.timers.size, 0);
    });
    await check('deterministic HRRR maximum and TLE median have distinct correct legends', () => {
        const c = hrrrContext();
        assert.match(c.buildHRRRTLELegendHTML(c.diagnostic).subtitle, /^Maximum.*1\/3\/6-h/);
        assert.match(c.buildHRRRTLELegendHTML(c.tle).subtitle, /^Median of member/);
        assert.match(c.buildHRRRTLELegendHTML({...c.diagnostic, diagnostic: true, label: 'RRFS'}).subtitle, /^Maximum/);
    });
    await check('HRRR deterministic and TLE expire against their separate valid periods', () => {
        const c = hrrrContext(); c.advance(3);
        c.applyHRRRFreshnessState();
        assert.equal(c.hrrrGuidanceFreshness(c.tle).expired, true);
        assert.equal(c.hrrrGuidanceFreshness(c.diagnostic).available, true);
        assert.equal(c.tle.layer.options.opacity, 0); assert.equal(c.diagnostic.layer.options.opacity, 1);
        assert.match(c.formatHRRRTLETimeBox(c.tle, c.hrrrTLEMetadata), /EXPIRED — guidance hidden/);
        assert.doesNotMatch(c.formatHRRRDiagnosticTimeBox(c.diagnostic, c.hrrrTLEMetadata), /EXPIRED/);
        c.advance(4); c.applyHRRRFreshnessState(); assert.equal(c.diagnostic.layer.options.opacity, 0);
    });
    await check('HRRR age timer and failed polling suppress expired loaded guidance', async () => {
        const c = hrrrContext();
        const block = source.match(/window\.setInterval\(applyHRRRFreshnessState, 30000\);/);
        assert.ok(block); vm.runInContext(block[0], c); assert.equal(c.interval.delay, 30000);
        c.advance(5); c.interval.fn(); assert.equal(c.diagnostic.layer.options.opacity, 0);
        c.fetchHRRRTLEManifest = async () => { throw Error('offline'); };
        assert.equal(await c.refreshHRRRTLEFromManifest(), false);
        assert.equal(c.hrrrTLEManifestCheckInFlight, false); assert.equal(c.tle.layer.options.opacity, 0);
    });
    await check('HRRR fresh package restores chosen opacity after expiry, including explicit zero', async () => {
        const c = hrrrContext(); c.advance(5); c.applyHRRRFreshnessState();
        c.hrrrOpacityTargets.get(c.diagnostic.layer).setOpacity(0.35);
        c.hrrrOpacityTargets.get(c.tle.layer).setOpacity(0);
        assert.equal(c.diagnostic.layer.options.opacity, 0);
        const next = {...c.hrrrTLEMetadata, hrrr_diagnostic_valid_start_utc: iso(4), hrrr_diagnostic_valid_end_utc: iso(16),
            common_valid_start_utc: iso(3), common_valid_end_utc: iso(15), bounds: []};
        Object.assign(c, {HRRR_TLE_METADATA_URL: 'hrrr.json', fetch: async () => ({ok: true, json: async () => next}),
            validateHRRRTLEMetadata: m => m, hrrrTLERasterUrl: config => config.key + '.png', preloadDashboardRaster: async () => {}});
        assert.equal(await c.fetchHRRRTLEMetadata(), true);
        assert.equal(c.diagnostic.layer.options.opacity, 0.35); assert.equal(c.tle.layer.options.opacity, 0);
    });
    await check('no selected HRRR overlays means no background image preloads', async () => {
        const c = hrrrContext(), next = prepareHRRRRefresh(c), loaded = [];
        c.selected.clear(); c.preloadDashboardRaster = async url => { loaded.push(url); };
        assert.equal(await c.fetchHRRRTLEMetadata(), true);
        assert.equal(loaded.length, 0); assert.equal(c.hrrrTLEMetadata, next);
    });
    await check('only the selected HRRR subset is preloaded at full native raster URLs', async () => {
        const c = hrrrContext(), loaded = [];
        prepareHRRRRefresh(c); c.selected.delete(c.tle.layer);
        c.preloadDashboardRaster = async url => { loaded.push(url); };
        assert.equal(await c.fetchHRRRTLEMetadata(), true);
        assert.deepEqual(loaded, ['hrrr_max_ratio.png']);
    });
    await check('failed selected HRRR image preserves old visible URLs, metadata and opacity', async () => {
        const c = hrrrContext(), previous = c.hrrrTLEMetadata;
        prepareHRRRRefresh(c);
        c.diagnostic.layer.setUrl('old-diagnostic.png'); c.tle.layer.setUrl('old-tle.png');
        c.hrrrOpacityTargets.get(c.diagnostic.layer).setOpacity(0.35);
        c.preloadDashboardRaster = async url => { if (url === 'median_ratio.png') throw Error('image unavailable'); };
        await assert.rejects(c.fetchHRRRTLEMetadata(), /image unavailable/);
        assert.equal(c.hrrrTLEMetadata, previous);
        assert.equal(c.diagnostic.layer.url, 'old-diagnostic.png'); assert.equal(c.tle.layer.url, 'old-tle.png');
        assert.equal(c.diagnostic.layer.options.opacity, 0.35);
    });
    await check('HRRR loads at most two images together and includes selections made during loading', async () => {
        const c = hrrrContext(), previous = c.hrrrTLEMetadata;
        prepareHRRRRefresh(c);
        const third = {key: 'ffg_1h', label: '1h', layer: raster()};
        c.HRRR_ALL_LAYER_CONFIGS.push(third);
        c.hrrrOpacityTargets.set(third.layer, c.createLightningOpacityTarget(third.layer, 1, () => c.hrrrGuidanceFreshness(third).available));
        const pending = new Map(); let active = 0, maximum = 0;
        c.preloadDashboardRaster = url => new Promise(resolve => {
            active++; maximum = Math.max(maximum, active);
            pending.set(url, () => { active--; resolve(); });
        });
        const loading = c.fetchHRRRTLEMetadata(); await flush();
        assert.equal(pending.size, 2); assert.equal(c.hrrrTLEMetadata, previous);
        c.selected.add(third.layer);
        pending.get('hrrr_max_ratio.png')(); pending.get('median_ratio.png')(); await flush();
        assert.equal(pending.has('ffg_1h.png'), true); assert.equal(c.hrrrTLEMetadata, previous);
        pending.get('ffg_1h.png')(); assert.equal(await loading, true);
        assert.equal(maximum, 2); assert.notEqual(c.hrrrTLEMetadata, previous);
    });
    await check('NWM refresh, expiry and recovery preserve the opacity slider choice', async () => {
        const c = context();
        Object.assign(c, {nwmMetadata: {valid_time_iso: iso(0)}, nwmLayer: raster(),
            NWMFreshness: {state: m => nwmState(m, c.Date.now())}, NWM_IMAGE_URL: 'soil.png'});
        c.nwmOpacityTarget = c.createLightningOpacityTarget(c.nwmLayer, 1, () => !!c.nwmMetadata && !c.NWMFreshness.state(c.nwmMetadata).hidden);
        c.load('refreshNWMFreshness', 'fetchNWMMetadata');
        c.advance(1); c.nwmOpacityTarget.setOpacity(0.4); c.refreshNWMFreshness();
        assert.equal(c.nwmLayer.options.opacity, 0.4);
        c.advance(6); c.refreshNWMFreshness(); assert.equal(c.nwmLayer.options.opacity, 0);
        c.nwmOpacityTarget.setOpacity(0.25); assert.equal(c.nwmLayer.options.opacity, 0);
        c.fetch = async () => ({ok: true, json: async () => ({valid_time_iso: iso(6)})});
        c.applySoilRasterMetadata = ({layer, opacity}) => layer.setOpacity(opacity);
        await c.fetchNWMMetadata(); assert.equal(c.nwmLayer.options.opacity, 0.25);
        c.nwmOpacityTarget.setOpacity(0); c.refreshNWMFreshness(); assert.equal(c.nwmLayer.options.opacity, 0);
    });
    await check('MPD expiry removes only ended discussions even when requests fail or hang', async () => {
        const c = context();
        const ended = {feature: {properties: {valid_end_utc: iso(0)}}};
        const active = {feature: {properties: {valid_end_utc: iso(2)}}};
        const unknown = {feature: {properties: {}}};
        const retained = new Set([ended, active, unknown]);
        let eroClears = 0, release;
        Object.assign(c, {mpdLayer: {eachLayer: f => [...retained].forEach(f), removeLayer: item => retained.delete(item)},
            eroLayer: {clearLayers: () => { eroClears++; }}, fetch: async () => ({ok: false})});
        c.load('pruneExpiredMPDs', 'fetchWPCData');
        await c.fetchWPCData(); assert.equal(retained.has(ended), false); assert.equal(retained.has(active), true);
        assert.equal(retained.has(unknown), true); assert.equal(eroClears, 0);
        const block = source.match(/setInterval\(pruneExpiredMPDs, 30000\);/);
        assert.ok(block); vm.runInContext(block[0], c);
        c.fetch = () => new Promise((resolve, reject) => { release = reject; });
        const stalled = c.fetchWPCData(); c.advance(3); c.interval.fn();
        assert.equal(retained.has(active), false); assert.equal(retained.has(unknown), true);
        release(Error('offline')); await stalled; assert.equal(eroClears, 0);
    });
    console.log(`${count} dashboard resilience scenarios passed.`);
})().catch(error => { console.error(error); process.exitCode = 1; });
