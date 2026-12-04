import { test } from "node:test";
import assert from "node:assert/strict";
import { configFor, normalizeSettings } from "./settings.mjs";
import { sendCommand } from "./simulator.mjs";

test("wide preset uses the supported 720p stream and cropped margins", () => {
    const config = configFor({ display: "wide", dpi: 200, input: "rotary", instrumentCluster: true });
    assert.match(config, /resolution = 1280x720\nmarginheight = 220\ncropmargins = true/);
    assert.match(config, /dpi = 200\nnormalizedpi = false\ninputmode = rotary\ninstrumentcluster = true/);
});

test("rejects unknown settings and values, including injected config", () => {
    assert.throws(() => normalizeSettings({ display: "720p\nresolution=other" }), /Invalid simulator setting/);
    assert.throws(() => normalizeSettings({ extra: true }), /Invalid simulator setting/);
    assert.throws(() => normalizeSettings({ dpi: "160" }), /Invalid simulator setting/);
});

test("rejects unknown debug commands and commands without a running simulator", async () => {
    await assert.rejects(sendCommand("quit"), /Unknown simulator command/);
    await assert.rejects(sendCommand("home"), /Start the Desktop Head Unit/);
});
