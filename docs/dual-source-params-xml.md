# 8 个双源参数在 ICD（XML）中的来源定位

> 数据来源：`Member_System_all_sender_icd_v6_1_1.xml`（项目内上传副本 `backend/cache/uploaded_20261013_233800.xml`）。
>
> 筛选口径：**双源参数**指「该参数在 XML 中同时存在两个（或以上）来源」——如左/右（L/R）、通道 A/B、多台冗余 LRU（FCM_1/2/3 等）。以下 8 个参数取自飞机状态消息功能的 `dual_source_params` 配置。
>
> 结论：**6 个确认满足「XML 双源」，2 个无法确认（XML 中无对应信号）**。

## 1–8 双源参数定位表

| # | 双源参数 | XML 来源位置 | ATA 成员系统 | 对应参数 | 匹配依据 / 备注 |
| --- | --- | --- | --- | --- | --- |
| 1 | `air_ground_status`（空地状态） | `HF_AUDIOMANAGEMENTUNIT_LCLASS…L352_AMU_Maintenance_Word_3.Weight_On_Wheels_Discrete`(7841) + `HF_AUDIOMANAGEMENTUNIT_RCLASS…Weight_On_Wheels_Discrete`(11454)；另有 `HF_FSECUCLASS…L320…WOW`(62203)、`HF_FGMCCLASS…L273_fuelSystem_Status.Weight_On_Wheels`(64260) | AMU（ATA 23，HF_AMU_1/2）、FSECU（ATA 27）、FGMC（ATA 28） | `Weight_On_Wheels_Discrete`（L352）/ `WOW`（L320）/ `Weight_On_Wheels`（L273），DIS 1=地/0=空 | ✅ 双源：AMU_L/R 构成 L/R 双源，另有 FSECU、FGMC 多源；注意代码别名 `All_Gear_WOW` 在 XML 中不存在 |
| 2 | `airspeed`（空速） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_ADA20.DS7.Voted_Calibrated_Airspeed`：FCM_1(51018) + FCM_2(55343) + FCM_3(59668) | FCM 飞控模块（ATA 27，HF_FCM_1/2/3） | `Voted_Calibrated_Airspeed`（FLOAT 32，knots，30~450） | ✅ 双源：FCM_1/2/3 三台冗余，满足双源 |
| 3 | `ground_speed`（地速） | `APP_FMBA_NAV_CLASS…L312_Ground_Speed.Ground_Speed`(101668) + `APP_FMS_NAV…L312_Ground_Speed`(107293) + `HF_INERTIALREFERENCEUNIT_CLASS…L312_Ground_Speed`(108493) + `HF_BDNR_CLASS…L112_GNSS_Gnd_Spd.Ground_Speed`(113057) | FMS 导航（ATA 34，APP_FMBA_NAV/APP_FMS_NAV）、IRU 惯导（ATA 3443，HF_INERTIALREFERENCEUNIT_1/2/3）、BDNR 北斗（ATA 34，HF_BDNR_L/R） | `Ground_Speed`（BNR 16/19，knots） | ✅ 双源：FMS/IRU/BDNR 多源，满足双源 |
| 4 | `fcm_corrected_altitude_rate`（高度变化率） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_ADA20.DS3.Voted_Altitude_Rate`：FCM_1(51000) + FCM_2(55325) + FCM_3(59650) | FCM 飞控模块（ATA 27，HF_FCM_1/2/3） | `Voted_Altitude_Rate`（FLOAT 32，ft/min，±20000） | ✅ 双源：FCM_1/2/3 三台冗余，满足双源 |
| 5 | `engine_thrust_lever_angle`（油门推力角度） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_AF20.DS17.Engine_TLA_Not_TOGA`：FCM_1/2/3(51730/56055/60380)；`HF_EEC_CHCLASS.A664_Msg_EEC_Discrete.DS4.TLA_Not_At_Idle_During_Start`：EEC_L/R CHA/CHB(180344/182975/185606/188237) | FCM 飞控模块（ATA 27）、EEC 发动机电子控制器（ATA 73，HF_EEC_L/R CHA/CHB） | `Engine_TLA_Not_TOGA`、`TLA_Not_At_Idle_During_Start`（均为 DIS 1bit） | ✅ 双源：FCM/EEC 多源；但 XML 中无油门角度数值信号，仅两个 DIS 位 |
| 6 | `flight_altitude`（飞行高度） | `HF_FLIGHT_CONTROL_MODULE_CLASS.FCS_Output_ADA20.DS2.Voted_Pressure_Altitude`：FCM_1(50997) + FCM_2(55322) + FCM_3(59647) | FCM 飞控模块（ATA 27，HF_FCM_1/2/3） | `Voted_Pressure_Altitude`（FLOAT 32，ft，-2000~50000） | ✅ 双源：FCM_1/2/3 三台冗余，满足双源 |
| 7 | `brake_status`（刹车状态） | 不确定 —— XML 中未找到 | — | — | ⚠️ **不确定**：全 XML 无 `Brake_Pressure` 信号（仅有 `Speedbrake_*` 减速板信号，属飞控 FCM，非起落架刹车）；信息缺失，无法确认双源 |
| 8 | `maintenance_switch_position`（维护开关位置） | 不确定 —— XML 中无位置参数 DP | — | — | ⚠️ **不确定**：XML 中无维护开关位置（normal/ground_test/data_load）的参数定义；仅有 `Ground_Test_Enabled`(51317，属 FCM 离散位) 与 `Maintenance_Switch_Fault`(93476，属 LGCU 故障信号)，均为单源/故障信号，非位置双源 |

## 筛选说明

1. **满足「XML 双源」的参数共 6 个（#1~#6）**，其双源形态分为三类：
   - **同型多台冗余**：空速、高度变化率、飞行高度均由 FCM_1/2/3 三台飞控模块发布（ATA 27）；
   - **跨系统多源**：地速由 FMS 导航（ATA 34）、IRU 惯导（ATA 3443）、BDNR 北斗（ATA 34）多系统发布；轮载由 AMU（ATA 23）、FSECU（ATA 27）、FGMC（ATA 28）多系统发布，其中 AMU_L/R 为明确的 L/R 双源；
   - **离散位多源**：油门仅有 `Engine_TLA_Not_TOGA`（FCM）与 `TLA_Not_At_Idle_During_Start`（EEC）两个离散位，无角度数值信号。

2. **无法确认的参数共 2 个（#7、#8）**：
   - `brake_status`：XML 中不存在 `Brake_Pressure`（刹车压力）信号；
   - `maintenance_switch_position`：XML 中不存在维护开关位置参数的 DP 定义（该开关在 XML 中仅为独立成员系统 `HF_Maintenance_Switch_A`，其位置信息不通过 A664/A429 消息承载）。

3. **未编造任何对应关系**：上表中「不确定」项均如实标注原因（信息缺失 / 仅单源 / 非位置信号），未补充 XML 中不存在的信号。
