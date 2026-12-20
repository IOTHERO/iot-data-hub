# توپولوژی سیستم

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | معمار |
| برچسب دسترسی | ENGINEERING |
| وضعیت شواهد | SOURCE VERIFIED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

نمودار توپولوژی بر اساس معماری تأییدشده در مخزن (SOURCE VERIFIED).

```mermaid
flowchart TB
  subgraph Field[فیلد ساختمان]
    H[TiTi Hub ESP32]
    R[Relay-8]
    I[Input-8]
    H <-->|MQTT 1883 / RS485| R
    H <-->|MQTT / RS485| I
  end
  subgraph DMZ[شبکه سایت]
    MQ[EMQX MQTT]
    API[hub-api FastAPI]
    DB[(PostgreSQL Timescale)]
  end
  subgraph Clients[کلاینت‌ها]
    WEB[Customer Web /app]
    FL[Flutter mobile]
    ENG[Engineer frontend]
    MK[Maker]
  end
  H -->|h hub_id TLS opt| MQ
  R -->|d id or via hub| MQ
  I -->|d id or via hub| MQ
  MQ --> API
  API --> DB
  WEB --> API
  FL --> API
  ENG --> API
  MK --> API
```

**توضیح:** مسیر `d/<id>/…` برای ماژول مستقل یا پشت هاب؛ envelope `h/<hub>/up` برای رله از هاب.

### هم‌راستایی با خط پایه مخزن

تمام دستورها و نام سرویس‌ها برای commit `efa88731331f60bf62ca605afbbe80c4acb7b641` روی شاخه `platform` نوشته شده‌اند. پس از هر ارتقا، `DOCUMENTATION_VERSION_HISTORY_FA.md` و `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` را بازبینی کنید.

### مرز مسئولیت

مشتری: بهره‌برداری روزمره و گزارش خرابی. پیمانکار نصب: کابل‌کشی و SAT میدانی طبق EXEC. مدیر سرور: patch، backup و بازیابی. سازنده: provision و خط تولید.

## ارجاعات

- `docs/hardware/hub.md`
- `deploy/docker-compose.yml`
