import { createServer } from "node:http";
import { randomBytes } from "node:crypto";
import { readFile } from "node:fs/promises";
import { joinSession, createCanvas, CanvasError } from "@microsoft/copilot-sdk/extension";
import { status, start, stop } from "./simulator.mjs";

const servers = new Map();
const html = await readFile(new URL("./index.html", import.meta.url), "utf8");

async function startServer() {
    const token = randomBytes(24).toString("hex");
    const server = createServer(async (req, res) => {
        const base = `http://127.0.0.1:${server.address().port}`;
        res.setHeader("Cache-Control", "no-store");
        res.setHeader("X-Content-Type-Options", "nosniff");
        res.setHeader("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'");
        if (req.headers.host !== new URL(base).host || (req.headers.origin && req.headers.origin !== base)) {
            res.writeHead(403).end();
            return;
        }
        const path = req.url?.split("?")[0];
        if (req.method === "GET" && path === `/${token}/`) {
            res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }).end(html);
            return;
        }
        const action = path?.match(new RegExp(`^/${token}/(status|start|stop)$`))?.[1];
        if (!action || (action === "status" ? req.method !== "GET" : req.method !== "POST") ||
            (req.method === "POST" && req.headers.origin !== base)) {
            res.writeHead(404).end();
            return;
        }
        try {
            const result = await ({ status, start, stop })[action]();
            res.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify(result));
        } catch (error) {
            res.writeHead(400, { "Content-Type": "application/json" }).end(JSON.stringify({ error: error.message }));
        }
    });
    await new Promise((resolve, reject) => {
        server.once("error", reject);
        server.listen(0, "127.0.0.1", resolve);
    });
    return { server, url: `http://127.0.0.1:${server.address().port}/${token}/` };
}

await joinSession({
    canvases: { definitions: [createCanvas({
        id: "android-auto",
        displayName: "Android Auto",
        description: "Start and stop the Android Auto Desktop Head Unit and inspect its connection.",
        inputSchema: { type: "object", properties: {}, additionalProperties: false },
        actions: [
            { name: "status", description: "Inspect the simulator and connected Android devices.", handler: status },
            { name: "start", description: "Start the Desktop Head Unit using the connected phone.", handler: async () => {
                try { return await start(); } catch (error) { throw new CanvasError("dhu_start_failed", error.message); }
            } },
            { name: "stop", description: "Stop the Desktop Head Unit started by this extension.", handler: stop },
        ],
        open: async ({ instanceId }) => {
            let entry = servers.get(instanceId);
            if (!entry) {
                entry = await startServer();
                servers.set(instanceId, entry);
            }
            return { title: "Android Auto", url: entry.url };
        },
        onClose: async ({ instanceId }) => {
            const entry = servers.get(instanceId);
            if (entry) {
                servers.delete(instanceId);
                await new Promise((resolve) => entry.server.close(resolve));
            }
        },
    })] },
});
