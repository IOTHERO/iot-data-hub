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
struct CloudItem { String kind; String payload; bool retain; };
static std::deque<CloudItem> cloudBox;

// Attempt 0: random 0..10 s. Attempt k: 10 s * 2^(k-1), capped at 5 min, +-20 %.
static uint32_t reconnectDelayMs(int attempt) {
  if (attempt <= 0) return random(0, RECONNECT_FIRST_MAX_MS + 1);
  uint32_t base = RECONNECT_FIRST_MAX_MS << min(attempt - 1, 10);
  if (base > RECONNECT_CAP_MS) base = RECONNECT_CAP_MS;
  return base + (int32_t)(base * (int32_t)random(-20, 21) / 100);
}

bool cloudUp() { return cloud && cloud->connected(); }

static void holdForCloud(const char *kind, const String &payload, bool retain) {
  if (cloudBox.size() >= 64) cloudBox.pop_front();
  cloudBox.push_back({kind, payload, retain});
}

static void flushCloudBox() {
  while (cloudUp() && !cloudBox.empty()) {
    CloudItem q = cloudBox.front();
    cloudBox.pop_front();
    cloud->publish(pfx + q.kind, q.payload, q.retain ? 1 : 0, q.retain);
  }
}

// Commands aimed at a module (d/<id>/cmd, or one Modbus write). Held only while THAT module
// is offline. A module that is reachable is still commanded while the server link is down;
// the ack then waits in cloudBox. The same command_id is handed to the module once.
// 64 entries; an expires_at in the past is dropped, matching the native command contract.
struct CmdHold { String moduleId; String payload; String cid; };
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
  if (!cloudUp()) { holdForCloud(kind, payload, false); return; }
  cloud->publish(pfx + kind, payload, important ? 1 : 0, false);
}

void cloudEnvelope(const String &moduleId, const char *kind, const String &payload) {
  String out = "{\"d\":\"" + moduleId + "\",\"k\":\"" + kind + "\",\"p\":" + (payload.length() ? payload : String("{}")) + "}";
  if (!cloudUp()) { holdForCloud("up", out, false); return; }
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
    int r = trySendCommand(*m, payload, cid);
    if (r == 0) {
      holdCommand(m->id, payload, cid);
      m->lastCmdId = cid;
      m->lastCmdStatus = "queued";
      hlog(2, "cmd %s queued for %s", cid.c_str(), m->id.c_str());
    } else if (r < 0) {
      hlog(1, "cmd %s for %s dropped", cid.c_str(), m->id.c_str());
    }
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
  }
}

static void onCloudConnected() {
  cloudSessionStart = millis();
  cloudWasUp = true;
  hlog(2, "server link up");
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

static void rememberCommand(const String &cid) {
  if (!cid.length() || alreadyDelivered(cid)) return;
  if (cmdOnce.size() >= 64) cmdOnce.pop_front();
  cmdOnce.push_back(cid);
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
  if (commandExpired(payload)) {
    hlog(1, "command %s for %s expired", cid.c_str(), m.id.c_str());
    rememberCommand(cid);
    failCommand(m.id, cid, "expired");
    return -1;
  }
  if (m.rtu) {
    if (!m.online) return 0;
    bool ok = rtuSend(m, "cmd", payload);
    rememberCommand(cid);
    m.lastCmdId = cid;
    m.lastCmdStatus = ok ? "sent" : "failed";
    return ok ? 1 : -1;
  }
  if (!broker || !m.online) return 0;
  broker->publish("d/" + m.id + "/cmd", payload, 1, false);
  rememberCommand(cid);
  m.lastCmdId = cid;
  m.lastCmdStatus = "sent";
  return 1;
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
}

static void flushModuleCommands(const String &moduleId) {
  if (flushingCmds) return;
  flushingCmds = true;
  for (size_t i = 0; i < cmdBox.size();) {
    if (cmdBox[i].moduleId != moduleId) { i++; continue; }
    Module *m = findModule(moduleId);
    if (!m) { cmdBox.erase(cmdBox.begin() + i); continue; }
    String cid = cmdBox[i].cid;
    int r = trySendCommand(*m, cmdBox[i].payload, cid);
    if (r == 0) { flushingCmds = false; return; }
    cmdBox.erase(cmdBox.begin() + i);
    if (r > 0) hlog(2, "queued cmd %s -> %s", cid.c_str(), moduleId.c_str());
  }
  flushingCmds = false;
}

static void dropExpiredCommands() {
  if (!clockValid()) return;
  for (size_t i = 0; i < cmdBox.size();) {
    if (!commandExpired(cmdBox[i].payload)) { i++; continue; }
    hlog(1, "command %s expired while waiting", cmdBox[i].cid.c_str());
    rememberCommand(cmdBox[i].cid);
    failCommand(cmdBox[i].moduleId, cmdBox[i].cid, "expired");
    cmdBox.erase(cmdBox.begin() + i);
  }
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
    if (String(d["command_id"] | "") == m->lastCmdId) m->lastCmdStatus = d["status"] | "";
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
  int r = trySendCommand(*m, out, cid);
  if (r == 0) {
    holdCommand(m->id, out, cid);
    m->lastCmdStatus = "queued";
    hlog(2, "%s queued %s %s=%s", by, m->id.c_str(), tag.c_str(), valueJson.c_str());
    return true;
  }
  if (r < 0) { err = commandExpired(out) ? "expired" : "bus"; return false; }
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
  cloudBegin();
}

static void cloudEnsure() {
  // 4G only when LAN and Wi-Fi are both down, data mode is on, and the server link is plain MQTT.
  bool gsm = S.gsmData && gsmDataUp() && !anyLink() && !S.cloudTls;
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
