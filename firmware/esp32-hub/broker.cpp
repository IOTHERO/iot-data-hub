// The hub's network core.
//  1. A small MQTT server for the modules (PicoMQTT). A module sets its "server" to this hub with
//     its device id and secret; topics are the platform's own (d/<id>/telemetry|state|ack|...).
//  2. The module list: online state, address, firmware, latest values, offline alarms.
//  3. The link to the server (OPC platform) as ONE device, h/<hubId>/...  (contract document):
//       hub -> server   h/<hubId>/state        retained {"state":"online|offline",...}
//                       h/<hubId>/up           {"d":"<module>","k":"telemetry|state|ack|pairing|local_log|ota_status","p":{...}}
//                       h/<hubId>/alarm        {"code","text","at","active"}
//                       h/<hubId>/scene_log    {"entries":[{"at","scene","by"}]}
//       server -> hub   h/<hubId>/down         {"type":"cmd|rules|config|ota|firmware","d":"<module>","p":{...}}   passed to the module
//                                              {"type":"registry","modules":[{id,secret,name,alias}]}
//                                              {"type":"scenes","scenes":[...]}   {"type":"scene_run","id"}
//                                              {"type":"hubconfig",...}  {"type":"time","server_time"}  {"type":"ack"}
// When the server is gone nothing here stops: modules keep talking to the hub.
// Uplink from that gap waits in cloudBox and is flushed once on the next link.
// A command for a module that is offline waits in cmdBox and is sent once when that module is back.

#include <WiFiClientSecure.h>
#include <PicoMQTT.h>
#include <ArduinoJson.h>
#include <deque>
#include <HTTPClient.h>
#include <Update.h>
#include <esp_task_wdt.h>
#include <mbedtls/sha256.h>
#include <sodium.h>
#include "core.h"

// ---------------------------------------------------------------- the module server ------------
static uint32_t enrollUntil = 0;
static uint32_t cmdSeq = 0;

void enrollmentOpen(uint16_t seconds) {
  enrollUntil = millis() + (uint32_t)seconds * 1000UL;
  if (!enrollUntil) enrollUntil = 1;
  hlog(2, "enrollment open for %u s", seconds);
}

uint16_t enrollmentLeft() {
  if (!enrollUntil) return 0;
  int32_t left = (int32_t)(enrollUntil - millis());
  if (left <= 0) { enrollUntil = 0; return 0; }
  return (uint16_t)(left / 1000 + 1);
}

static bool idOk(const String &s) {
  if (s.length() < 3 || s.length() > 32) return false;
  for (char c : s) if (!(isLowerCase(c) || isDigit(c) || c == '_' || c == '-')) return false;
  return true;
}

class LocalBroker : public PicoMQTT::ServerLocalSubscribe {
 public:
  using ServerLocalSubscribe::ServerLocalSubscribe;

 protected:
  // The module signs in with username = device id, password = device secret.
  PicoMQTT::ConnectReturnCode auth(const char *clientId, const char *user, const char *pass) override {
    String id = user ? user : "", secret = pass ? pass : "";
    Module *m = nullptr;
    for (auto &x : modules) if (x.id == id) m = &x;
    if (m) {
      if (moduleSecretOk(*m, secret)) return PicoMQTT::CRC_ACCEPTED;
      hlog(1, "module %s: wrong secret", id.c_str());
      return PicoMQTT::CRC_BAD_USERNAME_OR_PASSWORD;
    }
    if (enrollmentLeft() && idOk(id) && secret.length() && modules.size() < MAX_MODULES) {
      Module n;                                         // enrollment window open: accept and remember it
      n.id = id;
      n.secret = secret;
      n.name = id;
      for (int i = 1; i <= 99 && n.alias.isEmpty(); i++) {
        String a = "m" + String(i);
        bool used = false;
        for (auto &x : modules) if (x.alias == a) used = true;
        if (!used) n.alias = a;
      }
      modules.push_back(n);
      registrySave();
      hlog(2, "module %s enrolled as %s", id.c_str(), n.alias.c_str());
      return PicoMQTT::CRC_ACCEPTED;
    }
    hlog(2, "unknown module %s refused", id.c_str());
    return PicoMQTT::CRC_NOT_AUTHORIZED;
  }
};

static LocalBroker *broker = nullptr;

// ---------------------------------------------------------------- server link -------------------
static WiFiClient plainNet;
static bool cloudOnGsm = false;                         // the server socket is the modem, not lwIP
static WiFiClientSecure tlsNet;
static PicoMQTT::Client *cloud = nullptr;
static String pfx;                                      // h/<hubId>/ with the topic prefix
static int cloudAttempt = 0;
static uint32_t cloudSessionStart = 0;
static uint32_t lostSince = 0;
static bool cloudWasUp = false, lostAlarmed = false;
// What happened while the server was gone. Flushed once on the next link; the server drops
// a repeated eid, and scene_log rows are also dropped when (at, scene, by) was already kept.
struct CloudItem {
  String eid, kind, payload;
  bool retain;
  uint8_t tries;
  uint32_t nextMs;
};
static std::deque<CloudItem> cloudBox;
static uint32_t spoolSeq = 1;
static uint32_t spoolGen = 0;
// 8 KB is the journal budget inside the 64 KB NVS (settings, registry, scenes and the CA share it).
// One telemetry envelope is a few hundred bytes, so about one sample from each of 32 modules fits.
// It is an outage buffer, not a historian: a full journal drops a lower-priority record, and an
// alarm is refused rather than overwritten by another alarm. Online telemetry is not journaled;
// writing every sample would wear a flash page out in days.
static constexpr size_t SPOOL_BYTES = 8192;
static constexpr size_t SPOOL_MAX = 48;

static int spoolRank(const char *kind, const String &payload) {
  if (!strcmp(kind, "alarm")) return 6;
  if (!strcmp(kind, "ack")) return 5;
  if (!strcmp(kind, "scene_log")) return 4;
  if (!strcmp(kind, "up")) {
    if (payload.indexOf("\"k\":\"ack\"") >= 0) return 5;
    if (payload.indexOf("\"k\":\"local_log\"") >= 0) return 3;
    if (payload.indexOf("\"k\":\"telemetry\"") >= 0) return 0;
    return 2;
  }
  return 1;
}

static uint32_t crc32(const uint8_t *data, size_t n) {
  uint32_t c = 0xFFFFFFFFu;
  for (size_t i = 0; i < n; i++) {
    c ^= data[i];
    for (int b = 0; b < 8; b++) c = (c & 1) ? (c >> 1) ^ 0xEDB88320u : c >> 1;
  }
  return ~c;
}

static String spoolRows() {
  JsonDocument d;
  JsonArray a = d.to<JsonArray>();
  for (auto &q : cloudBox) {
    JsonObject o = a.add<JsonObject>();
    o["eid"] = q.eid;
    o["k"] = q.kind;
    o["p"] = q.payload;
    o["r"] = q.retain;
    o["t"] = q.tries;
  }
  String rows;
  serializeJson(d, rows);
  return rows;
}

// The slot is written first. The pointer key is written after it. A power cut in the slot
// leaves the pointer on the previous generation, which still has a matching checksum.
static void spoolSave() {
  while (cloudBox.size() > 1 && spoolRows().length() + 96 > SPOOL_BYTES) {
    int worst = 0;
    int worstRank = spoolRank(cloudBox[0].kind.c_str(), cloudBox[0].payload);
    for (size_t i = 1; i < cloudBox.size(); i++) {
      int r = spoolRank(cloudBox[i].kind.c_str(), cloudBox[i].payload);
      if (r < worstRank) { worst = (int)i; worstRank = r; }
    }
    if (worstRank >= 6 && spoolRank(cloudBox[worst].kind.c_str(), cloudBox[worst].payload) >= 6) {
      hlog(1, "spool over %u bytes; an alarm was not kept", (unsigned)SPOOL_BYTES);
    }
    cloudBox.erase(cloudBox.begin() + worst);
  }
  String rows = spoolRows();
  if (rows.length() + 96 > SPOOL_BYTES) {
    hlog(1, "spool record larger than the NVS budget; not stored");
    cloudBox.clear();
    return;
  }
  uint32_t sum = crc32((const uint8_t *)rows.c_str(), rows.length());
  spoolGen++;
  JsonDocument w;
  w["gen"] = spoolGen;
  w["seq"] = spoolSeq;
  w["crc"] = sum;
  w["rows"] = rows;
  String blob;
  serializeJson(w, blob);
  const char *slot = (spoolGen & 1) ? "spool1" : "spool2";
  if (!nvsWriteBlob(slot, blob)) {
    hlog(1, "spool save failed (%u bytes)", blob.length());
    return;
  }
  if (!nvsWriteBlob("spoolp", slot)) hlog(1, "spool pointer save failed");
}

static bool spoolTake(const String &raw) {
  if (!raw.length()) return false;
  JsonDocument d;
  if (deserializeJson(d, raw) || !d.is<JsonObject>()) return false;
  String rows = d["rows"] | "";
  uint32_t sum = crc32((const uint8_t *)rows.c_str(), rows.length());
  if (!rows.length() || sum != (uint32_t)(d["crc"] | 0)) return false;
  JsonDocument rowsDoc;
  if (deserializeJson(rowsDoc, rows) || !rowsDoc.is<JsonArray>()) return false;
  cloudBox.clear();
  for (JsonObject o : rowsDoc.as<JsonArray>()) {
    CloudItem q;
    q.eid = o["eid"] | "";
    q.kind = o["k"] | "";
    q.payload = o["p"] | "";
    q.retain = o["r"] | false;
    q.tries = o["t"] | 0;
    q.nextMs = 0;
    if (!q.eid.length() || !q.kind.length()) continue;
    bool dup = false;
    for (auto &have : cloudBox) if (have.eid == q.eid) dup = true;
    if (!dup) cloudBox.push_back(q);
  }
  spoolGen = d["gen"] | 0;
  spoolSeq = d["seq"] | 1;
  for (auto &q : cloudBox) {
    char *end = nullptr;
    unsigned long n = strtoul(q.eid.c_str(), &end, 16);
    if (end && *end == 0 && n >= spoolSeq) spoolSeq = (uint32_t)n + 1;
  }
  return true;
}

static void spoolLoad() {
  String pointer = nvsReadBlob("spoolp");
  String primary = nvsReadBlob(pointer == "spool2" ? "spool2" : "spool1");
  String backup = nvsReadBlob(pointer == "spool2" ? "spool1" : "spool2");
  if (!spoolTake(primary) && !spoolTake(backup) && !spoolTake(nvsReadBlob("spool"))) {
    hlog(2, "spool empty");
    return;
  }
  hlog(2, "spool restored %u records", (unsigned)cloudBox.size());
}

// Attempt 0: random 0..10 s. Attempt k: 10 s * 2^(k-1), capped at 5 min, +-20 %.
static uint32_t reconnectDelayMs(int attempt) {
  if (attempt <= 0) return random(0, RECONNECT_FIRST_MAX_MS + 1);
  uint32_t base = RECONNECT_FIRST_MAX_MS << min(attempt - 1, 10);
  if (base > RECONNECT_CAP_MS) base = RECONNECT_CAP_MS;
  return base + (int32_t)(base * (int32_t)random(-20, 21) / 100);
}

bool cloudUp() { return cloud && cloud->connected(); }

static bool journalKind(const char *kind, const String &payload) {
  return spoolRank(kind, payload) >= 3;          // local_log, scene_log, ack, alarm
}

static void holdForCloud(const char *kind, const String &payload, bool retain) {
  int rank = spoolRank(kind, payload);
  if (cloudBox.size() >= SPOOL_MAX) {
    int worst = -1, worstRank = rank;
    for (size_t i = 0; i < cloudBox.size(); i++) {
      int r = spoolRank(cloudBox[i].kind.c_str(), cloudBox[i].payload);
      if (r < worstRank) { worst = (int)i; worstRank = r; }
    }
    if (worst < 0) {
      hlog(1, "spool full; %s not stored", kind);
      return;
    }
    cloudBox.erase(cloudBox.begin() + worst);
    hlog(1, "spool full; dropped a lower-priority record");
  }
  CloudItem q;
  char eid[9];
  snprintf(eid, sizeof eid, "%08lx", (unsigned long)spoolSeq++);
  q.eid = eid;
  q.kind = kind;
  q.payload = payload;
  if (q.payload.indexOf("\"eid\"") < 0 && q.payload.endsWith("}"))
    q.payload = q.payload.substring(0, q.payload.length() - 1) + ",\"eid\":\"" + q.eid + "\"}";
  for (auto &have : cloudBox) {
    if (have.eid == q.eid) return;                 // one record per id, including after a restart
  }
  q.retain = retain;
  q.tries = 0;
  q.nextMs = 0;
  cloudBox.push_back(q);
  spoolSave();
}

static void flushCloudBox() {
  if (!cloudUp()) return;
  uint32_t now = millis();
  for (auto &q : cloudBox) {
    if (q.tries >= 8) continue;
    if (q.nextMs && (int32_t)(now - q.nextMs) < 0) continue;
    cloud->publish(pfx + q.kind, q.payload, q.retain ? 1 : 0, q.retain);
    q.tries++;
    uint32_t wait = 1000u << min((int)q.tries, 8);
    if (wait > 300000) wait = 300000;
    q.nextMs = now + wait;
  }
}

static void spoolAck(const String &eid) {
  for (auto it = cloudBox.begin(); it != cloudBox.end(); ++it) {
    if (it->eid == eid) { cloudBox.erase(it); spoolSave(); return; }
  }
}

// Commands aimed at a module (d/<id>/cmd, or one Modbus write). Held only while THAT module
// is offline. A module that is reachable is still commanded while the server link is down;
// the ack then waits in cloudBox. The same command_id is handed to the module once.
// 64 entries; an expires_at in the past is dropped, matching the native command contract.
struct CmdHold { String moduleId; String payload; String cid; bool inflight = false; };
static std::deque<CmdHold> cmdBox;
static std::deque<String> cmdOnce;
static bool flushingCmds = false;

static String commandIdOf(const String &payload);
static bool commandExpired(const String &payload);
static int trySendCommand(Module &m, const String &payload, const String &cid);
static void holdCommand(const String &moduleId, const String &payload, const String &cid);
static void flushModuleCommands(const String &moduleId);
static void dropExpiredCommands();

void cloudPublishHub(const char *kind, const String &payload) {
  bool important = !strcmp(kind, "alarm") || !strcmp(kind, "ack") || !strcmp(kind, "scene_log");
  // Critical records stay until spool_ack, even while the link looks up. Telemetry is journaled
  // only while the link is down, so a live sample does not rewrite flash on every poll.
  if (!cloudUp() || journalKind(kind, payload)) {
    holdForCloud(kind, payload, false);
    if (cloudUp()) flushCloudBox();
    return;
  }
  cloud->publish(pfx + kind, payload, important ? 1 : 0, false);
}

void cloudEnvelope(const String &moduleId, const char *kind, const String &payload) {
  String out = "{\"d\":\"" + moduleId + "\",\"k\":\"" + kind + "\",\"p\":" + (payload.length() ? payload : String("{}")) + "}";
  if (!cloudUp() || journalKind("up", out)) {
    holdForCloud("up", out, false);
    if (cloudUp()) flushCloudBox();
    return;
  }
  cloud->publish(pfx + "up", out, 0, false);
}

static String isoAfter(int seconds) {
  time_t t = nowUtc() + seconds;
  tm u;
  gmtime_r(&t, &u);
  char b[25];
  strftime(b, sizeof b, "%Y-%m-%dT%H:%M:%SZ", &u);
  return String(b);
}

static void publishHubState() {
  JsonDocument d;
  d["state"] = "online";
  d["firmware"] = FW_VERSION;
  d["local_addr"] = netAddr();
  const char *link = "down";
  if (ethUp()) link = "lan";
  else if (wifiUp()) link = "wifi";
  else if (cloudOnGsm) link = "gsm";
  d["link"] = link;
  d["modules"] = modules.size();
  d["online"] = modulesOnline();
  d["time_ok"] = clockValid();
  d["gsm_modem"] = gsmModemName();
  String out;
  serializeJson(d, out);
  cloud->publish(pfx + "state", out, 1, true);
}

static void publishSnapshots() {                        // after (re)connecting: what the hub knows now
  for (auto &m : modules) {
    JsonDocument d;
    d["state"] = m.online ? "online" : "offline";
    d["firmware"] = m.firmware;
    d["local_addr"] = m.addr;
    String s;
    serializeJson(d, s);
    cloudEnvelope(m.id, "state", s);
    JsonDocument t;
    JsonObject v = t["values"].to<JsonObject>();
    for (auto &x : m.values) v[x.tag] = x.v;
    String ts;
    serializeJson(t, ts);
    cloudEnvelope(m.id, "telemetry", ts);
  }
}

static void toModule(const String &idOrAlias, const String &topic, const String &payload) {
  Module *m = findModule(idOrAlias);
  if (!m) { hlog(1, "server message for unknown module %s", idOrAlias.c_str()); return; }
  if (topic == "cmd") {
    String cid = commandIdOf(payload);
    holdCommand(m->id, payload, cid);
    flushModuleCommands(m->id);
    return;
  }
  if (m->rtu) { rtuSend(*m, topic, payload); return; }        // on the RS-485 bus
  if (broker) broker->publish("d/" + m->id + "/" + topic, payload, 1, false);
}

static void applyHubConfig(JsonObjectConst c) {
  JsonDocument out;
  if (c["local"].is<JsonObjectConst>()) {
    JsonObject l = out["local"].to<JsonObject>();
    l["enabled"] = c["local"]["enabled"] | S.localEnabled;
    if ((c["local"]["key"] | "")[0]) l["key"] = c["local"]["key"];
    if (c["local"]["port"].is<int>()) l["port"] = c["local"]["port"];
  }
  if (c["sms"].is<JsonObjectConst>()) {
    JsonObject g = out["gsm"].to<JsonObject>();
    g["smsEnabled"] = c["sms"]["enabled"] | S.smsEnabled;
    if ((c["sms"]["key"] | "")[0]) g["smsKey"] = c["sms"]["key"];
    if (c["contacts"].is<JsonArrayConst>()) g["contacts"] = c["contacts"];
    if ((c["sms"]["lang"] | "")[0]) g["smsLang"] = c["sms"]["lang"];
  }
  if (c["holidays"].is<JsonArrayConst>()) out["holidays"] = c["holidays"];
  if (c["utc_offset_min"].is<int>()) out["net"]["utcOffsetMin"] = c["utc_offset_min"];
  String j;
  serializeJson(out, j);
  String bad = settingsApply(j);
  if (bad.length()) hlog(1, "hubconfig from server refused at %s", bad.c_str());
  else settingsSave();
}

static long long isoEpoch(const char *s) {
  int y, mo, d, h, mi, se;
  if (sscanf(s, "%d-%d-%dT%d:%d:%d", &y, &mo, &d, &h, &mi, &se) != 6) return 0;
  y -= mo <= 2;
  long long era = (y >= 0 ? y : y - 399) / 400, yoe = y - era * 400;
  long long doy = (153 * (mo > 2 ? mo - 3 : mo + 9) + 2) / 5 + d - 1;
  long long days = era * 146097 + yoe * 365 + yoe / 4 - yoe / 100 + doy - 719468;
  return days * 86400 + h * 3600 + mi * 60 + se;
}

struct FwHold { bool on = false; String release, fetch, sha, job, version; uint32_t size = 0; };
static FwHold fwHold;

static void holdFirmware(JsonDocument &d) {
  fwHold.on = true;
  fwHold.release = String(d["p"]["release_id"] | 0);
  fwHold.fetch = d["p"]["fetch"] | "";
  fwHold.sha = d["p"]["sha256"] | "";
  fwHold.job = d["p"]["job_id"] | "";
  fwHold.version = d["p"]["version"] | "";
  fwHold.size = d["p"]["size"] | 0;
}

static void offerModuleFirmware(const String &dev) {
  JsonDocument o;
  o["job_id"] = fwHold.job;
  o["version"] = fwHold.version;
  o["sha256"] = fwHold.sha;
  o["size"] = fwHold.size;
  String lan = "";
  if (netAddr().length())
    lan = "http://" + netAddr() + ":" + String(S.localPort) + "/fw/" + fwHold.release;
  o["url"] = lan;
  String body;
  serializeJson(o, body);
  toModule(dev, "ota", body);
}

bool fwLookup(const String &release, String &fetch) {
  if (!fwHold.on || fwHold.release != release) return false;
  if (!fwHold.fetch.startsWith("http://")) return false;
  fetch = fwHold.fetch;
  return true;
}

static int hexNibble(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

static bool hexBytes(const char *s, uint8_t *out, size_t n) {
  if (!s || strlen(s) != n * 2) return false;
  for (size_t i = 0; i < n; i++) {
    int hi = hexNibble(s[i * 2]), lo = hexNibble(s[i * 2 + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = (uint8_t)((hi << 4) | lo);
  }
  return true;
}

// No pinned key is not an exception: an image without a matching signature is refused.
static const char *digestProblem(const uint8_t dig[32], const char *sigHex, const char *pubHex) {
  if (!pubHex || strlen(pubHex) != 64) return "no_key";
  uint8_t sig[64], pk[32];
  if (!hexBytes(pubHex, pk, 32) || !hexBytes(sigHex ? sigHex : "", sig, 64)) return "signature";
  if (crypto_sign_ed25519_verify_detached(sig, dig, 32, pk) != 0) return "signature";
  return nullptr;
}

static void hubOtaReport(const char *status, const char *error) {
  JsonDocument d;
  d["status"] = status;
  if (error && error[0]) d["error"] = error;
  String s;
  serializeJson(d, s);
  cloudPublishHub("ack", s);
}

static void hubOtaArm(JsonObjectConst p) {
  String url = p["url"] | "";
  String want = p["sha256"] | "";
  if (!url.startsWith("https://")) { hubOtaReport("failed", "https_only"); return; }
  if (!S.cloudCa.length()) { hubOtaReport("failed", "no_ca"); return; }
  WiFiClientSecure cli;
  cli.setCACert(S.cloudCa.c_str());
  HTTPClient http;
  if (!http.begin(cli, url)) { hubOtaReport("failed", "begin"); return; }
  int code = http.GET();
  if (code != HTTP_CODE_OK) { http.end(); hubOtaReport("failed", "http"); return; }
  int len = http.getSize();
  if (!Update.begin(len > 0 ? (size_t)len : UPDATE_SIZE_UNKNOWN)) {
    http.end();
    hubOtaReport("failed", "begin_update");
    return;
  }
  WiFiClient *stream = http.getStreamPtr();
  mbedtls_sha256_context ctx;
  mbedtls_sha256_init(&ctx);
  mbedtls_sha256_starts(&ctx, 0);
  uint8_t buf[1024];
  int left = len;
  uint32_t idleSince = millis();
  while (http.connected() && (len < 0 || left > 0)) {
    esp_task_wdt_reset();
    size_t n = stream->available() ? stream->readBytes(buf, min((size_t)stream->available(), sizeof buf)) : 0;
    if (!n) {
      if (millis() - idleSince > 20000) break;
      delay(10);
      continue;
    }
    idleSince = millis();
    if (Update.write(buf, n) != n) {
      Update.abort();
      mbedtls_sha256_free(&ctx);
      http.end();
      hubOtaReport("failed", "write");
      return;
    }
    mbedtls_sha256_update(&ctx, buf, n);
    if (len > 0) left -= (int)n;
  }
  uint8_t dig[32];
  mbedtls_sha256_finish(&ctx, dig);
  mbedtls_sha256_free(&ctx);
  http.end();
  char hex[65];
  for (int i = 0; i < 32; i++) sprintf(hex + i * 2, "%02x", dig[i]);
  hex[64] = 0;
  if (len > 0 && left > 0) {
    Update.abort();
    hubOtaReport("failed", "short");
    return;
  }
  if (want.length() != 64 || !want.equalsIgnoreCase(hex)) {
    Update.abort();
    hubOtaReport("failed", "sha256");
    return;
  }
  const char *sigProblem = digestProblem(dig, p["sig"] | "", S.fwPub.c_str());
  if (sigProblem) {
    Update.abort();
    hubOtaReport("failed", sigProblem);
    return;
  }
  if (!Update.end(true)) { hubOtaReport("failed", "end"); return; }
  hubOtaReport("done", nullptr);
  delay(300);
  ESP.restart();
}

static void onDown(char *payload) {
  JsonDocument d;
  if (deserializeJson(d, payload)) return;
  String type = d["type"] | "";
  String dev = d["d"] | "";
  String p;
  if (!d["p"].isNull()) serializeJson(d["p"], p);
  if (type == "cmd" || type == "rules" || type == "config" || type == "ota") {
    toModule(dev, type, p);
  } else if (type == "firmware") {
    holdFirmware(d);
    offerModuleFirmware(dev);
  } else if (type == "registry") {
    String m;
    serializeJson(d["modules"], m);
    String bad = registryApply(m, true);
    if (bad.isEmpty()) registrySave();
    else hlog(1, "registry from server refused: %s", bad.c_str());
  } else if (type == "scenes") {
    String s, err;
    serializeJson(d["scenes"], s);
    if (!scenesPut(s, err)) hlog(1, "scenes from server refused: %s", err.c_str());
  } else if (type == "scene_run") {
    String err;
    sceneRun(d["id"] | "", "server", err);
  } else if (type == "hubconfig") {
    applyHubConfig(d.as<JsonObjectConst>());
  } else if (type == "time") {
    long long t = isoEpoch(d["server_time"] | "");
    if (t > 1735689600LL && (!clockValid() || llabs((long long)nowUtc() - t) > 5)) clockSet((time_t)t, "server");
  } else if (type == "ack") {
    alarmAckAll();
  } else if (type == "spool_ack") {
    spoolAck(d["p"]["eid"] | "");
  } else if (type == "hub_firmware") {
    hubOtaArm(d["p"].as<JsonObjectConst>());
  }
}

static void onCloudConnected() {
  cloudSessionStart = millis();
  cloudWasUp = true;
  hlog(2, "server link up");
  for (auto &q : cloudBox) { q.tries = 0; q.nextMs = 0; }
  flushCloudBox();
  publishHubState();
  publishSnapshots();
}

static void onCloudFailed() {                           // the contract's back-off: 0..10 s, then doubling
  cloudAttempt++;
  if (cloud) cloud->reconnect_interval_millis = reconnectDelayMs(cloudAttempt - 1);
}

static void onCloudDropped() {
  bool stable = millis() - cloudSessionStart >= RECONNECT_STABLE_MS;
  cloudAttempt = stable ? 0 : cloudAttempt + 1;
  if (cloud) cloud->reconnect_interval_millis = reconnectDelayMs(cloudAttempt ? cloudAttempt - 1 : 0);
  hlog(1, "server link down");
}

static void cloudBegin() {
  if (!S.cloudEnabled || !S.cloudHost.length() || !S.hubId.length()) return;
  static bool spoolReady = false;
  if (!spoolReady) { spoolLoad(); spoolReady = true; }
  pfx = S.cloudPrefix + "h/" + S.hubId + "/";
  if (S.cloudTls && !cloudOnGsm) {
    if (S.cloudCa.length()) tlsNet.setCACert(S.cloudCa.c_str());   // else: the built-in public CAs, never "insecure"
    cloud = new PicoMQTT::Client(tlsNet, S.cloudHost.c_str(), S.cloudPort, ("hub-" + S.hubId).c_str(),
                                 S.hubId.c_str(), S.hubSecret.c_str(), 5000, S.cloudKeepalive * 1000UL);
  } else {
    Client &link = cloudOnGsm ? gsmNet() : plainNet;    // 4G backup is plain MQTT on the modem
    cloud = new PicoMQTT::Client(link, S.cloudHost.c_str(), S.cloudPort, ("hub-" + S.hubId).c_str(),
                                 S.hubId.c_str(), S.hubSecret.c_str(), 5000, S.cloudKeepalive * 1000UL);
  }
  cloud->will.topic = pfx + "state";
  cloud->will.payload = "{\"state\":\"offline\"}";
  cloud->will.qos = 1;
  cloud->will.retain = true;
  cloud->connected_callback = onCloudConnected;
  cloud->disconnected_callback = onCloudDropped;
  cloud->connection_failure_callback = onCloudFailed;
  cloud->subscribe(pfx + "down", [](char *, char *payload) { onDown(payload); });
  cloud->reconnect_interval_millis = reconnectDelayMs(0);
  cloud->begin();
}

// ---------------------------------------------------------------- module messages ---------------
size_t modulesOnline() {
  size_t n = 0;
  for (auto &m : modules) n += m.online;
  return n;
}

static void setValue(Module &m, const String &tag, double v) {
  for (auto &x : m.values) if (x.tag == tag) { x.v = v; return; }
  if (m.values.size() < MAX_VALUES) m.values.push_back({tag, v});
}

// Time for a module that has no clock of its own (no NTP while the internet is down):
// config {"type":"time","server_time":"<iso utc>","utc_offset_min":N}. A module that does not
// know the type ignores it.
static void pushTime(Module &m) {
  if (!clockValid() || !broker) return;
  broker->publish("d/" + m.id + "/config",
                  "{\"type\":\"time\",\"server_time\":\"" + isoAfter(0) + "\",\"utc_offset_min\":" +
                      String(S.utcOffsetMin) + "}", 1, false);
}

static bool alreadyDelivered(const String &cid) {
  if (!cid.length()) return false;
  for (auto &s : cmdOnce) if (s == cid) return true;
  return false;
}

static void cmdDoneSave();

static void rememberCommand(const String &cid) {
  if (!cid.length() || alreadyDelivered(cid)) return;
  if (cmdOnce.size() >= 64) cmdOnce.pop_front();
  cmdOnce.push_back(cid);
  cmdDoneSave();
}

static void cmdDoneLoad() {
  String raw = nvsReadBlob("cmdDone");
  if (!raw.length()) return;
  JsonDocument d;
  if (deserializeJson(d, raw) || !d.is<JsonArray>()) return;
  cmdOnce.clear();
  for (JsonVariant v : d.as<JsonArray>()) {
    if (!v.is<const char *>()) continue;
    const char *s = v.as<const char *>();
    if (s && s[0] && cmdOnce.size() < 64) cmdOnce.push_back(String(s));
  }
}

static void cmdDoneSave() {
  JsonDocument d;
  JsonArray a = d.to<JsonArray>();
  for (auto &s : cmdOnce) a.add(s);
  String out;
  serializeJson(d, out);
  nvsWriteBlob("cmdDone", out);
}

static bool commandInflight(const String &cid) {
  if (!cid.length()) return false;
  for (auto &q : cmdBox) if (q.cid == cid && q.inflight) return true;
  return false;
}

static String commandIdOf(const String &payload) {
  JsonDocument d;
  if (deserializeJson(d, payload)) return "";
  return String(d["command_id"] | "");
}

static bool commandExpired(const String &payload) {
  if (!clockValid()) return false;
  JsonDocument d;
  if (deserializeJson(d, payload)) return false;
  const char *exp = d["expires_at"] | "";
  if (!exp || !exp[0]) return false;
  long long t = isoEpoch(exp);
  return t > 0 && (long long)nowUtc() > t;
}

// The server and the phone learn a command was not carried out. Without this a full queue
// or an expiry looks like a command that is still in progress.
static void failCommand(const String &moduleId, const String &cid, const char *error) {
  if (!moduleId.length() || !cid.length()) return;
  JsonDocument a;
  a["command_id"] = cid;
  a["status"] = "failed";
  a["error"] = error;
  String out;
  serializeJson(a, out);
  cloudEnvelope(moduleId, "ack", out);
}

// 1 = handed to the module (or already was), 0 = module path is down, -1 = dropped or the bus failed.
static int trySendCommand(Module &m, const String &payload, const String &cid) {
  if (alreadyDelivered(cid)) return 1;
  if (commandInflight(cid)) return 1;                   // sent to module; wait for ack (survives reboot)
  if (commandExpired(payload)) {
    hlog(1, "command %s for %s expired", cid.c_str(), m.id.c_str());
    rememberCommand(cid);
    failCommand(m.id, cid, "expired");
    return -1;
  }
  if (m.rtu) {
    if (!m.online) return 0;
    bool ok = rtuSend(m, "cmd", payload);
    if (!ok) rememberCommand(cid);
    m.lastCmdId = cid;
    m.lastCmdStatus = ok ? "sent" : "failed";
    return ok ? 1 : -1;
  }
  if (!broker || !m.online) return 0;
  broker->publish("d/" + m.id + "/cmd", payload, 1, false);
  m.lastCmdId = cid;
  m.lastCmdStatus = "sent";
  return 1;
}

static void cmdSave() {
  JsonDocument d;
  JsonArray a = d.to<JsonArray>();
  for (auto &q : cmdBox) {
    JsonObject o = a.add<JsonObject>();
    o["m"] = q.moduleId;
    o["p"] = q.payload;
    o["c"] = q.cid;
    if (q.inflight) o["f"] = true;
  }
  String out;
  serializeJson(d, out);
  if (!nvsWriteBlob("cmds", out)) hlog(1, "command queue save failed (%u)", out.length());
}

static void cmdLoad() {
  String raw = nvsReadBlob("cmds");
  if (!raw.length()) return;
  JsonDocument d;
  if (deserializeJson(d, raw) || !d.is<JsonArray>()) {
    hlog(1, "command queue unreadable; nothing restored");
    return;
  }
  cmdBox.clear();
  for (JsonObject o : d.as<JsonArray>()) {
    CmdHold q;
    q.moduleId = o["m"] | "";
    q.payload = o["p"] | "";
    q.cid = o["c"] | "";
    q.inflight = o["f"] | false;
    if (!q.moduleId.length() || !q.payload.length()) continue;
    if (q.cid.length()) {
      bool dup = false;
      for (auto &have : cmdBox) if (have.cid == q.cid) dup = true;
      if (dup) continue;
    }
    if (cmdBox.size() >= 64) break;
    cmdBox.push_back(q);
  }
  hlog(2, "commands restored %u", (unsigned)cmdBox.size());
}

static void holdCommand(const String &moduleId, const String &payload, const String &cid) {
  if (alreadyDelivered(cid)) return;
  if (cid.length()) {
    for (auto &q : cmdBox) if (q.cid == cid) return;
  }
  if (cmdBox.size() >= 64) {
    failCommand(cmdBox.front().moduleId, cmdBox.front().cid, "queue_full");
    rememberCommand(cmdBox.front().cid);
    cmdBox.pop_front();
  }
  cmdBox.push_back({moduleId, payload, cid});
  cmdSave();
}

static void flushModuleCommands(const String &moduleId) {
  if (flushingCmds) return;
  flushingCmds = true;
  bool changed = false;
  for (size_t i = 0; i < cmdBox.size();) {
    if (cmdBox[i].moduleId != moduleId) { i++; continue; }
    Module *m = findModule(moduleId);
    if (!m) { cmdBox.erase(cmdBox.begin() + i); changed = true; continue; }
    String cid = cmdBox[i].cid;
    if (cmdBox[i].inflight) { i++; continue; }           // await module ack; NVS keeps the row
    int r = trySendCommand(*m, cmdBox[i].payload, cid);
    if (r == 0) break;                                 // module offline; keep for restart / reconnect
    if (r < 0) {
      cmdBox.erase(cmdBox.begin() + i);
      changed = true;
      continue;
    }
    cmdBox[i].inflight = true;
    changed = true;
    hlog(2, "queued cmd %s -> %s", cid.c_str(), moduleId.c_str());
    i++;
  }
  flushingCmds = false;
  if (changed) cmdSave();
}

static void dropExpiredCommands() {
  if (!clockValid()) return;
  bool changed = false;
  for (size_t i = 0; i < cmdBox.size();) {
    if (!commandExpired(cmdBox[i].payload)) { i++; continue; }
    hlog(1, "command %s expired while waiting", cmdBox[i].cid.c_str());
    rememberCommand(cmdBox[i].cid);
    failCommand(cmdBox[i].moduleId, cmdBox[i].cid, "expired");
    cmdBox.erase(cmdBox.begin() + i);
    changed = true;
  }
  if (changed) cmdSave();
}

static void markSeen(Module &m) {
  m.lastSeenMs = millis();
  if (!m.online) {
    m.online = true;
    pushTime(m);
    hlog(2, "module %s online", m.id.c_str());
    alarmClear(("module_" + m.id).c_str());
    sceneEvent("module_online", m.id);
    flushModuleCommands(m.id);
  }
}

static void onModuleMessage(char *topic, char *payload) {
  // topic: d/<id>/<kind>[/<sub>] (modules use an empty topic prefix on the hub)
  if (strncmp(topic, "d/", 2)) return;
  char *slash = strchr(topic + 2, '/');
  if (!slash) return;
  String id(String(topic + 2).substring(0, slash - (topic + 2)));
  String kind = slash + 1;
  if (kind == "cmd" || kind == "rules" || kind == "config" || kind == "ota") return;   // our own traffic
  Module *m = nullptr;
  for (auto &x : modules) if (x.id == id) m = &x;
  if (!m) return;

  JsonDocument d;
  bool parsed = !deserializeJson(d, payload);
  bool offlineMsg = false;
  if (kind == "state" && parsed) {
    String st = d["state"] | "";
    if (st == "offline") offlineMsg = true;
    else {
      m->addr = d["local_addr"] | m->addr;
      m->firmware = d["firmware"] | m->firmware;
    }
  } else if (kind == "telemetry" && parsed) {
    for (JsonPairConst kv : d["values"].as<JsonObjectConst>()) {
      if (kv.value().is<bool>()) setValue(*m, kv.key().c_str(), kv.value().as<bool>() ? 1 : 0);
      else if (kv.value().is<float>()) setValue(*m, kv.key().c_str(), kv.value().as<double>());
    }
  } else if (kind == "ack" && parsed) {
    String st = d["status"] | "";
    String ackCid = d["command_id"] | "";
    if (ackCid == m->lastCmdId) m->lastCmdStatus = st;
    if (ackCid.length() && (st == "done" || st == "failed")) {
      rememberCommand(ackCid);
      for (size_t i = 0; i < cmdBox.size();) {
        if (cmdBox[i].cid == ackCid) {
          cmdBox.erase(cmdBox.begin() + i);
          cmdSave();
          break;
        }
        i++;
      }
    }
  }
  if (offlineMsg) {
    if (m->online) {
      m->online = false;
      alarmRaise(("module_" + m->id).c_str(), "Module offline: " + (m->alias.length() ? m->alias : m->id));
      sceneEvent("module_offline", m->id);
    }
  } else {
    markSeen(*m);
  }
  cloudEnvelope(id, kind == "ota/status" ? "ota_status" : kind.c_str(), String(payload));
}

void moduleMessage(const String &id, const char *kind, const String &payload) {
  String topic = "d/" + id + "/" + kind;
  std::vector<char> t(topic.c_str(), topic.c_str() + topic.length() + 1);
  std::vector<char> p(payload.c_str(), payload.c_str() + payload.length() + 1);
  onModuleMessage(t.data(), p.data());
}

bool commandModule(const String &target, const String &valueJson, float pulseS, const char *by, String &err) {
  int colon = target.indexOf(':');
  if (colon <= 0) { err = "target"; return false; }
  Module *m = findModule(target.substring(0, colon));
  String tag = target.substring(colon + 1);
  if (!m) { err = "unknown module"; return false; }
  JsonDocument v;
  if (deserializeJson(v, valueJson) || !(v.is<bool>() || v.is<float>())) { err = "value"; return false; }
  JsonDocument d;
  String cid = "h" + String(++cmdSeq);
  d["command_id"] = cid;
  d["tag"] = tag;
  d["value"] = v.as<JsonVariantConst>();
  if (pulseS > 0) d["pulse_s"] = pulseS;
  if (clockValid()) d["expires_at"] = isoAfter(CMD_EXPIRE_S);
  String out;
  serializeJson(d, out);
  m->lastCmdId = cid;
  holdCommand(m->id, out, cid);
  flushModuleCommands(m->id);
  if (commandExpired(out)) { err = "expired"; return false; }
  if (m->lastCmdStatus == "failed") { err = "bus"; return false; }
  if (m->rtu) hlog(2, "%s -> %s (rtu %u) %s=%s", by, m->id.c_str(), m->rtu, tag.c_str(), valueJson.c_str());
  else hlog(2, "%s -> %s %s=%s", by, m->id.c_str(), tag.c_str(), valueJson.c_str());
  return true;
}

String modulesStateJson() {
  JsonDocument d;
  JsonArray a = d.to<JsonArray>();
  uint32_t now = millis();
  for (auto &m : modules) {
    JsonObject o = a.add<JsonObject>();
    o["id"] = m.id;
    o["name"] = m.name;
    o["alias"] = m.alias;
    o["secretSet"] = m.secret.length() > 0 || m.secretHash.length() > 0;
    if (m.rtu) o["rtu"] = m.rtu;
    o["kind"] = m.input ? "input" : "relay";
    o["online"] = m.online;
    o["age_s"] = m.lastSeenMs ? (long)((now - m.lastSeenMs) / 1000) : -1;
    o["addr"] = m.addr;
    o["fw"] = m.firmware;
    o["cmd"] = m.lastCmdStatus;
    JsonObject v = o["values"].to<JsonObject>();
    for (auto &x : m.values) {
      if (x.tag.startsWith("relay_") || x.tag.startsWith("in_")) v[x.tag] = x.v != 0;
      else v[x.tag] = x.v;
    }
  }
  String out;
  serializeJson(d, out);
  return out;
}

// ---------------------------------------------------------------- begin, loop ------------------
void brokerBegin() {
  broker = new LocalBroker(S.brokerPort);
  broker->subscribe("d/#", onModuleMessage);
  broker->begin();
  cmdLoad();
  cmdDoneLoad();
  cloudBegin();
}

static void cloudEnsure() {
  // 4G only when LAN and Wi-Fi are both down, data mode is on, and the server link is plain MQTT.
  bool gsm = S.gsmData && gsmDataUp() && !anyLink() && !S.cloudTls
             && hostIsPrivate(S.cloudHost.c_str());
  if (cloud && gsm == cloudOnGsm) return;
  if (cloudOnGsm) gsmNet().stop();
  if (cloud) { delete cloud; cloud = nullptr; }
  cloudOnGsm = gsm;
  cloudBegin();
}

void brokerLoop() {
  broker->loop();
  cloudEnsure();
  if (cloud) cloud->loop();
  static uint32_t last = 0;
  uint32_t now = millis();
  if (now - last < 1000) return;
  last = now;
  static uint32_t lastPush = 0;
  if (now - lastPush > 6UL * 3600UL * 1000UL) {          // keep module clocks right
    lastPush = now;
    for (auto &m : modules) if (m.online) pushTime(m);
  }
  for (auto &m : modules) {                             // a silent module is offline
    if (m.online && now - m.lastSeenMs > (uint32_t)S.moduleOfflineS * 1000UL) {
      m.online = false;
      alarmRaise(("module_" + m.id).c_str(), "Module offline: " + (m.alias.length() ? m.alias : m.id));
      sceneEvent("module_offline", m.id);
    }
  }
  dropExpiredCommands();
  flushCloudBox();
  for (auto &m : modules) if (m.online) flushModuleCommands(m.id);
  if (S.cloudEnabled && S.cloudLostAlarmS) {            // the server is gone: say so, keep working
    if (cloudUp()) {
      lostSince = 0;
      if (lostAlarmed) { lostAlarmed = false; alarmClear("cloud_lost"); sceneEvent("cloud_back", ""); }
    } else if (anyLink() || cloudWasUp) {
      if (!lostSince) lostSince = now;
      if (!lostAlarmed && now - lostSince > (uint32_t)S.cloudLostAlarmS * 1000UL) {
        lostAlarmed = true;
        alarmRaise("cloud_lost", "Server link lost (hub keeps working locally)");
        sceneEvent("cloud_lost", "");
      }
    }
  }
}
