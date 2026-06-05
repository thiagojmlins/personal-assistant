import express from "express";
import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
} from "@whiskeysockets/baileys";
import qrcode from "qrcode-terminal";
import pino from "pino";

const BRIDGE_SECRET = process.env.WHATSAPP_BRIDGE_SECRET || "changeme";
const PORT = parseInt(process.env.BRIDGE_PORT || "3001", 10);
const MAX_STORED = 20;

const logger = pino({ level: "warn" });
const app = express();
app.use(express.json());

// Circular buffer of recent messages
const messages = [];
let connectionStatus = "disconnected";

function addMessage(msg) {
  if (messages.length >= MAX_STORED) messages.shift();
  messages.push(msg);
}

function requireSecret(req, res, next) {
  const secret = req.headers["x-bridge-secret"];
  if (secret !== BRIDGE_SECRET) {
    return res.status(401).json({ error: "Unauthorized" });
  }
  next();
}

app.get("/health", (req, res) => {
  res.json({ status: connectionStatus });
});

app.get("/messages", requireSecret, (req, res) => {
  const limit = Math.min(parseInt(req.query.limit || "5", 10), MAX_STORED);
  res.json({ messages: messages.slice(-limit).reverse() });
});

async function startBaileys() {
  const { state, saveCreds } = await useMultiFileAuthState("./auth_info");
  const { version } = await fetchLatestBaileysVersion();

  const sock = makeWASocket.default({
    version,
    auth: state,
    logger,
    printQRInTerminal: false,
  });

  sock.ev.on("creds.update", saveCreds);

  sock.ev.on("connection.update", ({ connection, lastDisconnect, qr }) => {
    if (qr) {
      console.log("\nScan this QR code with WhatsApp:\n");
      qrcode.generate(qr, { small: true });
    }
    if (connection === "open") {
      connectionStatus = "connected";
      console.log("WhatsApp connected!");
    }
    if (connection === "close") {
      connectionStatus = "disconnected";
      const code = lastDisconnect?.error?.output?.statusCode;
      const shouldReconnect = code !== DisconnectReason.loggedOut;
      console.log(`Disconnected (code ${code}), reconnecting: ${shouldReconnect}`);
      if (shouldReconnect) {
        setTimeout(startBaileys, 5000);
      }
    }
  });

  sock.ev.on("messages.upsert", ({ messages: incoming, type }) => {
    if (type !== "notify") return;
    for (const msg of incoming) {
      if (msg.key.fromMe) continue;
      const body =
        msg.message?.conversation ||
        msg.message?.extendedTextMessage?.text ||
        "[media]";
      const sender = msg.pushName || msg.key.remoteJid?.split("@")[0] || "Unknown";
      const date = new Date(msg.messageTimestamp * 1000).toISOString().slice(0, 16).replace("T", " ");
      addMessage({ from: sender, body, date, jid: msg.key.remoteJid });
    }
  });
}

app.listen(PORT, "127.0.0.1", () => {
  console.log(`WhatsApp bridge listening on 127.0.0.1:${PORT}`);
  startBaileys().catch(console.error);
});
