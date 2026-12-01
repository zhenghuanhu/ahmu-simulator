# AHMU 仿真器功能实现内容描述

> 本文档以文字描述当前代码实现的各功能（技术文档「4.3 AHMU 仿真器」章节 4.3.1 ~ 4.3.20）的实现内容，采用「应具备…支持…能够…」句式。
>
> 仅描述**已确认完成并经代码核验**的内容；部分覆盖/硬件项/待确认处已在对应条目标注。

---

## 4.3.1 共享内存 / API

AHMU 仿真器应具备共享内存交互功能，支持通过 mmap 共享内存 + 环形缓冲区实现与系统试验软件平台之间的高效数据交互，能够按 `a664` / `a429` / `control` / `status` 四个区域分区读写，支持双向数据交互与环形缓冲覆盖写入。

## 4.3.2 打印管理

AHMU 仿真器应具备打印管理功能，支持通过 ARINC744A 打印协议向打印机下发打印数据，能够按 150 字节分块发送、处理 ACK 确认与 NAK 重发（最多 3 次），支持无外部打印机时由仿真器内置模拟打印生成 ps 文件与打印结果。

## 4.3.3 地面人机界面

AHMU 仿真器应具备地面人机界面功能，支持通过 Web 界面（Vue 3 + Element Plus）提供故障诊断、参数监控、飞机状态等功能的交互操作入口，能够实时展示系统状态与各类业务数据，支持中英文标签切换。（⚠️ 本功能为界面性功能，无独立可量化性能指标，需依据技术文档原条款确认指标口径）

## 4.3.4 维护模式

AHMU 仿真器应具备维护模式管理功能，支持基于「轮载=地 / 空速<80kts / 维护开关∈{地面测试,数据加载}」三条件同时满足判定进入维护模式，能够对维护条件持续 30 秒计时并自动切换，支持正常模式与维护模式的快速切换及状态查询。

## 4.3.5 通信安全

AHMU 仿真器应具备通信安全防护功能，支持 CRC32 校验（数据包/文件末尾追加，错误则丢弃）、VPN 加密隧道（AES-256-GCM）建立与拆除，能够进行 WiFi 白名单管理（可信 SSID + WPA2-PSK）与可信网络接入认证，支持安全事件日志记录。

## 4.3.6 故障诊断

AHMU 仿真器应具备故障诊断功能，支持接收 400 个成员系统（每成员 6 条故障模型）上报的故障/失效报告，能够进行故障方程级联过滤、FDE 驾驶舱效应关联修正，支持与/或逻辑运算定位根源故障并生成失效报告，支持 512 航段（每航段 2500 条）的故障存储与历史查询。

## 4.3.7 飞机状态消息

AHMU 仿真器应具备飞机状态消息功能，支持生成并发布飞机状态信息（1Hz 周期），能够接收轮载、空速及飞管信息（8 个双源参数，左源失效自动切换右源），支持对飞行航段、飞行阶段（1~15）及全局终止标志的计算与发布；支持接收 FMS（ATA 34）与 IMA（ATA 42）发送的 UTC 日期时间，优先采用 FMS 三路（左/中/右源）日期时间，当三路 FMS 日期时间均无效时自动改用 IMA 日期时间，全部无效时回退系统 UTC。

## 4.3.8 启动测试

AHMU 仿真器应具备启动测试功能，支持按 ARINC624 协议模拟与成员系统的启动测试交互通信，能够经交互式页面触发成员系统执行测试，支持交互式/非交互式两种测试场景，支持指令前与执行期间的成员抑制条件监视及测试结果判定。

## 4.3.9 发动机配平

AHMU 仿真器应具备发动机配平功能，支持对 4 台发动机的 N1 转速配平（配平值范围 ±2.5% N1），能够接收地面 HMI / 驾驶舱 / PMAT 三来源配平指令，支持左右配平通道、每发动机并发控制与 200ms 配平数据上报。

## 4.3.10 数据重置

AHMU 仿真器应具备数据重置管理功能，支持从配置文件读取启用 NVM 重置服务的成员系统列表（52 个成员），能够执行 full / partial / fault_history 三类重置，支持最多 5 个并发重置、重置结果接收存储与日志记录，并响应用户打印指令输出重置结果。

## 4.3.11 生命周期

AHMU 仿真器应具备生命周期管理功能，支持接收飞控模块（FCS_OutputData_TO_OMS_BLK_5，28 字节 / 400ms / VL 21162）的上电运行时间与上电循环计数数据，能够存储并查询成员系统的生命周期数据与获取日志。

## 4.3.12 参数监控

AHMU 仿真器应具备参数监控功能，支持参数基本配置管理（名称/类型/采样频率/精度/单位/是否记录/是否显示等），能够获取参数报告并下发，支持参数有效性校验与按 ATA 章节查询，支持参数快捷访问列表（100 张 × 每张 50~64 参数，哈希索引 O(1) 访问）。

## 4.3.13 构型管理

AHMU 仿真器应具备构型管理功能，支持周期性接收 400 个成员系统的构型报告（7 类构型项），能够与飞机基本构型比对并在不一致时生成构型错误报告，支持 ACR 飞机构型报告查询（硬件/软件/特定数据/软件部件四类）与维护人员主动请求。

## 4.3.14 数据下载

AHMU 仿真器应具备数据下载管理功能，支持从人机界面接收成员系统 NVM 数据获取指令，能够实时显示获取进度，支持 NVM 数据（1KB~256KB）存储与下载日志记录，并支持下载到 PMAT 与打印获取结果。

## 4.3.15 维护接口板

AHMU 仿真器应具备维护接口板功能（硬件项），支持通过工控机千兆以太网口（符合 IEEE802.3）提供维护接口。（🚫 本项为硬件交付项，无独立软件实现，需确认工控机硬件配置）

## 4.3.16 ACARS

AHMU 仿真器应具备 ACARS 数据链通信功能，支持通过 ARINC619 协议接收 CPM 转发的上行链路请求（EOR 标识）并触发下行维护数据，能够下发故障/失效/FDE/构型/事件五类报告（每类最多 20 条），支持 ACK 确认与无 ACK 重发（最多 3 次）。

## 4.3.17 人机界面

AHMU 仿真器应具备人机界面功能，支持各功能独立 Web 页面（系统总览/故障诊断/参数监控/ACARS/打印等 20+ 页面），能够提供维护人员的交互操作界面。（⚠️ 缺「数据上传」独立页面，「连续参数」是否并入参数监控页面待明确）

## 4.3.18 配置文件读取与模型解析

AHMU 仿真器应具备配置文件读取与模型解析功能，支持从配置文件读取数据重置启用成员列表（`nvm_reset_config.json`）。（⚠️ 其余故障诊断/启动测试/构型报告/生命周期模型为代码内置生成，未从 OHMS 维护模型配置工具输出的配置文件加载）

## 4.3.19 ICD 导入

AHMU 仿真器应具备 ICD 导入功能，支持解析 ICD 文件（JSON/XML）为 ICD 条目，能够生成 msgpack 二进制序列化快照缓存以加速后续启动加载，支持成员系统与消息帧的查询。

## 4.3.20 功能模型生成

AHMU 仿真器应具备功能模型生成功能，支持生成故障模型、FDE 驾驶舱效应消息池、ACR 构型目录等功能模型，供各服务启动初始化使用。（⚠️ 与 4.3.18 的边界需依据技术文档原条款明确，当前为代码内置生成）

---

## 附录：8 个双源参数在 ICD（XML）中的来源定位

> 数据来源：`Member_System_all_sender_icd_v6_1_1.xml`。筛选口径：**双源参数**指该参数在 XML 中同时存在两个（或以上）来源（L/R、A/B 通道、多台冗余 LRU）。
>
> 结论：**6 个确认满足「XML 双源」，2 个无法确认**。

| # | 双源参数 | XML 来源位置 | ATA 成员系统 | 对应参数 | 匹配依据 / 备注 |
| --- | --- | --- | --- | --- | --- |
| 1 | `air_ground_status`（空地状态） | `HF_AUDIOMANAGEMENTUNIT_LCLASS…L352…Weight_On_Wheels_Discrete`(7841) + `…_RCLASS…`(11454)；`HF_FSECUCLASS…L320…WOW`(62203)、`HF_FGMCCLASS…L273…Weight_On_Wheels`(64260) | AMU（ATA 23）、FSECU（ATA 27）、FGMC（ATA 28） | `Weight_On_Wheels_Discrete`/`WOW`/`Weight_On_Wheels`（DIS 1=地/0=空） | ✅ AMU_L/R 双源 + FSECU/FGMC 多源；代码别名 `All_Gear_WOW` 在 XML 中不存在 |
| 2 | `airspeed`（空速） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_ADA20.DS7.Voted_Calibrated_Airspeed`：FCM_1(51018)+FCM_2(55343)+FCM_3(59668) | FCM 飞控模块（ATA 27） | `Voted_Calibrated_Airspeed`（FLOAT 32，knots） | ✅ FCM_1/2/3 三台冗余 |
| 3 | `ground_speed`（地速） | `APP_FMBA_NAV…L312_Ground_Speed`(101668) + `APP_FMS_NAV…`(107293) + `HF_INERTIALREFERENCEUNIT…L312`(108493) + `HF_BDNR…L112_GNSS_Gnd_Spd`(113057) | FMS 导航（ATA 34）、IRU 惯导（ATA 3443）、BDNR 北斗（ATA 34） | `Ground_Speed`（BNR 16/19，knots） | ✅ 跨系统多源 |
| 4 | `fcm_corrected_altitude_rate`（高度变化率） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_ADA20.DS3.Voted_Altitude_Rate`：FCM_1(51000)+FCM_2(55325)+FCM_3(59650) | FCM 飞控模块（ATA 27） | `Voted_Altitude_Rate`（FLOAT 32，ft/min） | ✅ FCM_1/2/3 三台冗余 |
| 5 | `engine_thrust_lever_angle`（油门推力角度） | `HF_FLIGHT_CONTROL_MODULE_CLASS…Engine_TLA_Not_TOGA`(51730/56055/60380)；`HF_EEC_CHCLASS…TLA_Not_At_Idle_During_Start`(180344/182975/185606/188237) | FCM（ATA 27）、EEC 发动机电子控制器（ATA 73） | `Engine_TLA_Not_TOGA`、`TLA_Not_At_Idle_During_Start`（DIS 1bit） | ✅ FCM/EEC 多源；但无油门角度数值信号 |
| 6 | `flight_altitude`（飞行高度） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_ADA20.DS2.Voted_Pressure_Altitude`：FCM_1(50997)+FCM_2(55322)+FCM_3(59647) | FCM 飞控模块（ATA 27） | `Voted_Pressure_Altitude`（FLOAT 32，ft） | ✅ FCM_1/2/3 三台冗余 |
| 7 | `brake_status`（刹车状态） | 不确定 —— XML 中未找到 | — | — | ⚠️ **不确定**：XML 无 `Brake_Pressure` 信号（仅飞控 `Speedbrake_*` 减速板）；信息缺失 |
| 8 | `maintenance_switch_position`（维护开关位置） | 不确定 —— XML 中无位置参数 DP | — | — | ⚠️ **不确定**：XML 无位置参数定义（仅 `Ground_Test_Enabled`(51317)、`Maintenance_Switch_Fault`(93476) 单源/故障信号） |

**筛选说明**：满足「XML 双源」的参数共 6 个（#1~#6），双源形态分三类——同型多台冗余（空速/高度变化率/高度，FCM_1/2/3）、跨系统多源（地速 FMS/IRU/BDNR、轮载 AMU/FSECU/FGMC）、离散位多源（油门 FCM/EEC）。无法确认的 2 个（#7 刹车、#8 维护开关）均因 XML 中无对应信号/位置参数而如实标注「不确定」，未编造对应关系。

---

## 附录：UTC 日期时间多源优先级选择（需求 S012）

> 需求来源：X-TC-AHMU-飞机状态消息-S012（OHMS-ER-AHMU-2474 / 2475 / 2476）。
> 核心要求：优先接收 FMS（ATA 34）日期时间；当 3 路 FMS 日期时间均无效时，改用 IMA（ATA 42）日期时间。

### 数据模型

飞机状态服务内维护 4 路 UTC 时间源，每路含 `date`、`time`、`valid`、`updated_at`：

| 时间源 | 含义 | 来源 |
| --- | --- | --- |
| `fms_left` | FMS 左源日期时间 | ATA 34 FMS |
| `fms_center` | FMS 中源日期时间 | ATA 34 FMS |
| `fms_right` | FMS 右源日期时间 | ATA 34 FMS |
| `ima` | IMA 日期时间 | ATA 42 IMA |

### 仲裁优先级

```
fms_left → fms_center → fms_right → ima → system(系统 UTC 兜底)
```

- 按优先级依次取第一个 `valid=True` 且日期时间非空、格式合法的来源；
- FMS 三路均无效时落到 IMA；
- IMA 也无效时回退系统当前 UTC（保证消息永不缺时间）。

### 超时失效机制（TTL）

- 每路时间源记录 `updated_at`（末次注入时间，`time.monotonic`）；
- 发布周期内检查：距末次更新超过 `utc_ttl_ms`（默认 5000ms）时置 `valid=False`；
- 对应 ICD `TransmissionIntervalMinimum` / `DataAvailability` 语义，保证 FMS 停止发送后自动降级到 IMA。

### 接收接口

- HTTP：`POST /aircraft-status/utc`，请求体 `{"source", "date", "time", "valid"}`；
- UDP（34820）：接收消息支持 `utc` 子对象，`{"utc": {"source", "date", "time", "valid"}}`；
- 兼容：旧 `utc_time` 单字段自动映射为 `ima` 源。

### 消息字段与 ICD 对应

- 广播消息新增 `utc_source` 字段（`fms_left`/`fms_center`/`fms_right`/`ima`/`system`），供前端展示与抓包校验；
- `utc_date` / `utc_time` 取自仲裁结果；
- ICD 对应：`A429_Aircraft_Status_Msg.DS_4.L150_UTC_Time`（时分秒）、`DS_7.L260_UTC_Date`（年月日）、`DS_17.L125_UTC_BCD`。

### 验证用例

| 场景 | 操作 | 期望 |
| --- | --- | --- |
| S1 | FMS 三路 + IMA 同时发不同时间 | 采用 FMS 左源 |
| S2 | FMS 左源失效 | 采用 FMS 中源 |
| S3 | FMS 三路均失效 | 采用 IMA |
| S4 | FMS + IMA 全部失效 | 回退系统 UTC |
| S5 | FMS 停止发送超过 TTL | 超时自动切 IMA |
