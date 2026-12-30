# Phase 7 architecture

```mermaid
flowchart LR
  MQTT[MQTT / HTTP ingest] --> Ingest[Ingest.telemetry]
  Ingest --> Driver[NativeDriver.receive]
  Driver --> Hub[Hub._on_samples]
  Hub --> Live[Live cache + WebSocket]
  Hub --> Hist[HistoryFilter]
  Hist --> DB[(samples)]
  Hub --> TH[TelemetryHubService]
  TH --> Thr[(telemetry_thresholds)]
  TH --> Alm[(telemetry_alarms)]
  TH --> Ev[(device_events)]
  API[/api/platform/my/] --> Store[TelemetryHubStore]
  Store --> Thr
  Store --> Alm
  Store --> Ev
```

- **Plant YAML alarms** (`config/alarms.yaml` → `alarm_events`) are unchanged.  
- **Platform thresholds** are a parallel path for `platform.devices.*` tags only.