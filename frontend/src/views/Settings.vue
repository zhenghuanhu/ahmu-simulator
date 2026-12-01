<template>
  <div class="st-container">
    <!-- 顶部标题栏 -->
    <div class="ohms-panel st-toolbar">
      <span class="ohms-title" style="font-size: 14px;">SETTINGS / 配置</span>
      <span class="ohms-dim" style="margin-left: 12px; font-size: 12px;">AHMU 仿真器界面显示与系统配置</span>
    </div>

    <!-- 标签栏中英文显示 -->
    <div class="ohms-panel st-section">
      <div class="st-section-header">
        <span class="ohms-title" style="font-size: 13px;">LABEL DISPLAY / 标签栏显示</span>
      </div>
      <div class="st-section-body">
        <div class="st-desc">
          选择导航标签栏的显示方式，切换后标签栏立即生效：
        </div>
        <el-radio-group v-model="mode" @change="onModeChange">
          <el-radio v-for="opt in LABEL_MODE_OPTIONS" :key="opt.value" :label="opt.value">
            {{ opt.label }}
          </el-radio>
        </el-radio-group>

        <div class="st-current">
          当前模式：<span class="ohms-cyan">{{ currentModeText }}</span>
        </div>

        <div class="st-preview">
          <div class="st-preview-label">标签栏预览：</div>
          <div class="st-preview-tabs">
            <span v-for="t in previewTabs" :key="t.label" class="st-preview-tab">
              {{ formatLabel(t.label, t.title) }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- 故障诊断配置 -->
    <div class="ohms-panel st-section">
      <div class="st-section-header">
        <span class="ohms-title" style="font-size: 13px;">FAULT DIAGNOSIS / 故障诊断配置</span>
      </div>
      <div class="st-section-body">
        <div class="st-desc">
          控制成员系统故障报告的周期自动上报行为，保存后立即生效：
        </div>

        <div class="st-field">
          <span class="st-field-label">故障自动上报</span>
          <el-switch v-model="faultDiag.auto_report_enabled" />
          <span class="st-field-hint">
            {{ faultDiag.auto_report_enabled ? '已启用：成员系统按频率周期自发上报故障' : '已关闭：故障仅通过 ICD 注入手动产生' }}
          </span>
        </div>

        <div class="st-field">
          <span class="st-field-label">自动上报概率</span>
          <el-input-number
            v-model="faultDiag.auto_report_probability"
            :min="0" :max="1" :step="0.001" :precision="3"
            :disabled="!faultDiag.auto_report_enabled"
          />
          <span class="st-field-hint">每个成员每次上报周期产生故障的概率（0~1）</span>
        </div>

        <div class="st-field">
          <span class="st-field-label">上报频率档位</span>
          <span class="st-field-value">{{ faultDiag.report_frequencies.join(' / ') }} Hz</span>
          <span class="st-field-hint">成员系统故障上报频率（仅展示，不可编辑）</span>
        </div>

        <div class="st-actions">
          <el-button type="primary" size="small" @click="saveFaultDiag" :loading="savingFaultDiag">
            保存配置
          </el-button>
          <span v-if="faultDiagSaved" class="ohms-green" style="font-size: 12px;">{{ faultDiagSaved }}</span>
        </div>

        <div class="st-divider"></div>

        <div class="st-actions">
          <el-button type="danger" size="small" @click="clearHistoryReports" :loading="clearingReports">
            清理历史报告
          </el-button>
          <span class="st-field-hint">清除全部故障报告与失效报告（不可恢复）</span>
          <span v-if="clearResult" class="ohms-green" style="font-size: 12px;">{{ clearResult }}</span>
        </div>
      </div>
    </div>

    <!-- 参数监控配置 -->
    <div class="ohms-panel st-section">
      <div class="st-section-header">
        <span class="ohms-title" style="font-size: 13px;">PARAMETER MONITORING / 参数监控配置</span>
      </div>
      <div class="st-section-body">
        <div class="st-desc">
          控制参数监控页面的数据来源。开启「模拟数据」后，将为已启动监控服务的成员系统周期生成模拟参数，
          用于在无真实数据时测试与展示监控显示效果（卡片上会以黄色「模拟数据」标识区分）。
        </div>

        <div class="st-field">
          <span class="st-field-label">模拟数据</span>
          <el-switch v-model="paramSim.simulation_enabled" @change="saveParamSim" />
          <span class="st-field-hint">
            {{ paramSim.simulation_enabled ? '已开启：已启动监控的成员系统将显示模拟参数' : '已关闭：仅显示真实接收的参数数据' }}
          </span>
        </div>

        <div class="st-actions">
          <span v-if="paramSimSaved" class="ohms-green" style="font-size: 12px;">{{ paramSimSaved }}</span>
        </div>
      </div>
    </div>

    <!-- 打印配置 -->
    <div class="ohms-panel st-section">
      <div class="st-section-header">
        <span class="ohms-title" style="font-size: 13px;">PRINT MANAGEMENT / 打印配置</span>
      </div>
      <div class="st-section-body">
        <div class="st-desc">
          控制打印管理模块在无外部打印机时是否由仿真器内置模拟完成打印。开启后，无打印机环境也能完成打印
          （生成 ps 文件、任务状态 Successful）；关闭后，严格依赖外部打印机经 ARINC744A 协议响应，无响应则判打印失败。
        </div>

        <div class="st-field">
          <span class="st-field-label">内置模拟打印</span>
          <el-switch v-model="printCfg.simulated_print_enabled" @change="savePrintCfg" />
          <span class="st-field-hint">
            {{ printCfg.simulated_print_enabled ? '已启用：无外部打印机时由仿真器内置模拟完成打印' : '已禁用：严格依赖外部打印机，无响应判打印失败' }}
          </span>
        </div>

        <div class="st-field">
          <span class="st-field-label">打印输出目录</span>
          <el-input
            v-model="printCfg.output_dir"
            size="small"
            style="width: 300px;"
            placeholder="相对 DATA_DIR 的目录名，或绝对路径"
            @keyup.enter="savePrintDir"
          />
          <el-button size="small" type="primary" @click="savePrintDir" :loading="savingPrintDir">保存目录</el-button>
        </div>

        <div class="st-field">
          <span class="st-field-label"></span>
          <span class="st-field-hint">
            本机实际落盘：{{ printCfg.print_dir_real }}　·　电子盘（真机参考，本机无 A 盘）：{{ printCfg.print_dir }}
          </span>
        </div>

        <div class="st-actions">
          <span v-if="printCfgSaved" class="ohms-green" style="font-size: 12px;">{{ printCfgSaved }}</span>
        </div>
      </div>
    </div>

    <!-- 维护模式调试 -->
    <div class="ohms-panel st-section">
      <div class="st-section-header">
        <span class="ohms-title" style="font-size: 13px;">MAINTENANCE MODE DEBUG / 维护模式调试</span>
      </div>
      <div class="st-section-body">
        <div class="st-desc">
          管理员可一键快速切换系统模式，跳过 30 秒持续计时立即生效。原有 30 秒自动切换机制保持不变。
        </div>

        <div class="st-field">
          <span class="st-field-label">当前模式</span>
          <span class="st-field-value" :class="modeClass">{{ modeText }}</span>
          <span v-if="modeInfo.hold_remaining > 0 && modeInfo.mode !== 'maintenance'" class="st-field-hint">
            （维护条件计时中，剩余 {{ modeInfo.hold_remaining }} 秒后自动进入维护模式）
          </span>
        </div>

        <div class="st-field">
          <span class="st-field-label">快速切换</span>
          <el-button
            size="small"
            type="warning"
            @click="forceMode('maintenance')"
            :loading="switchingMode"
            :disabled="modeInfo.mode === 'maintenance'"
          >
            切换到维护模式
          </el-button>
          <el-button
            size="small"
            @click="forceMode('normal')"
            :loading="switchingMode"
            :disabled="modeInfo.mode === 'normal'"
          >
            切换到正常模式
          </el-button>
          <span v-if="switchResult" class="ohms-green" style="font-size: 12px;">{{ switchResult }}</span>
        </div>

        <div class="st-field">
          <span class="st-field-label">连接状态</span>
          <span class="status-dot" :class="wsConnected ? 'green' : 'red'"></span>
          <span class="st-field-value">{{ wsConnected ? 'LIVE' : 'OFFLINE' }}</span>
          <span class="st-field-label" style="margin-left: 24px; min-width: auto;">当前用户</span>
          <span class="st-field-value">{{ currentUser }}</span>
        </div>
      </div>
    </div>

    <!-- 信号模拟调试 -->
    <div class="ohms-panel st-section">
      <div class="st-section-header">
        <span class="ohms-title" style="font-size: 13px;">SIGNAL SIMULATION / 信号模拟调试</span>
      </div>
      <div class="st-section-body">
        <div class="st-desc">
          模拟 RDCU → ARINC664 离散量消息（维护开关 / 轮载 WOW / 校准空速），用于触发与测试维护模式进入条件。
        </div>

        <!-- 维护开关 -->
        <div class="st-field">
          <span class="st-field-label">维护开关</span>
          <div class="sim-switch">
            <button
              v-for="opt in switchOptions"
              :key="opt.value"
              class="sim-opt"
              :class="{ active: currentSwitch === opt.value }"
              @click="setSignals({ maintenance_switch: opt.value })"
            >{{ opt.label }}</button>
          </div>
        </div>

        <!-- 空/地 (轮载) -->
        <div class="st-field">
          <span class="st-field-label">轮载 WOW</span>
          <div class="sim-switch">
            <button class="sim-opt" :class="{ active: currentWow === true }" @click="setSignals({ All_Gear_WOW: true })">GROUND</button>
            <button class="sim-opt" :class="{ active: currentWow === false }" @click="setSignals({ All_Gear_WOW: false })">AIR</button>
          </div>
        </div>

        <!-- 空速 -->
        <div class="st-field">
          <span class="st-field-label">校准空速</span>
          <div class="sim-airspeed">
            <input v-model.number="airspeedInput" type="number" min="0" max="600" class="sim-input" @keyup.enter="applyAirspeed" />
            <button class="sim-opt" @click="applyAirspeed">SET</button>
            <span class="st-field-hint">&lt;80 维护条件 / &gt;80 正常条件</span>
          </div>
        </div>

        <!-- 条件状态 -->
        <div class="st-field">
          <span class="st-field-label">维护条件</span>
          <div class="sim-conditions">
            <div class="cond-row" v-for="(label, key) in maintCondLabels" :key="key">
              <span class="cond-name">{{ label }}</span>
              <span class="cond-val" :class="modeInfo.conditions?.maintenance?.[key] ? 'ok' : 'no'">
                {{ modeInfo.conditions?.maintenance?.[key] ? 'MET' : 'NOT MET' }}
              </span>
            </div>
            <div class="cond-row">
              <span class="cond-name">HOLD TIMER (30s)</span>
              <span class="cond-val" :class="holding ? 'warn' : 'no'">
                {{ holding ? `${modeInfo.hold_elapsed.toFixed(0)}s / 30s` : 'IDLE' }}
              </span>
            </div>
          </div>
        </div>

        <!-- 测试预设 -->
        <div class="st-field">
          <span class="st-field-label">测试预设</span>
          <div class="sim-presets">
            <button class="sim-preset" @click="preset('maintenance')">
              MAINT COND<br /><small>GT + GND + 70k</small>
            </button>
            <button class="sim-preset" @click="preset('boundary')">
              BOUNDARY<br /><small>DL + GND + 80k</small>
            </button>
            <button class="sim-preset" @click="preset('normal')">
              NORMAL COND<br /><small>NORM + AIR + 90k</small>
            </button>
          </div>
        </div>

        <!-- 当前信号摘要 -->
        <div class="st-field">
          <span class="st-field-label">当前信号</span>
          <div class="sim-summary">
            <div class="sig-line">Switch: <b>{{ switchLabel }}</b></div>
            <div class="sig-line">WOW: <b>{{ currentWow ? 'GROUND' : 'AIR' }}</b></div>
            <div class="sig-line">Airspeed: <b>{{ currentAirspeed }} kts</b></div>
            <div class="sig-line">Mode: <b :class="systemMode === 'maintenance' ? 'txt-yellow' : 'txt-green'">{{ systemMode.toUpperCase() }}</b></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useLabelMode, LABEL_MODE_OPTIONS } from '../composables/useUiConfig'
import { useWebSocket } from '../composables/useWebSocket'
import { systemMode, setSystemMode } from '../composables/useSystemMode'

const { on, connected: wsConnected } = useWebSocket()

const { labelMode, setLabelMode, formatLabel } = useLabelMode()

const currentUser = ref(sessionStorage.getItem('ahmu_user') || 'TEST')

const mode = ref(labelMode.value)

const previewTabs = [
  { label: 'CENTRAL MAINTENANCE', title: '系统总览' },
  { label: 'CONDITION MONITORING', title: '参数显示' },
  { label: 'AIRCRAFT STATUS', title: '飞机状态消息' },
  { label: 'FAILURE REPORTS', title: '失效报告' },
  { label: 'TIME CYCLE', title: '生命周期' },
]

const currentModeText = computed(() => {
  const m = LABEL_MODE_OPTIONS.find(o => o.value === labelMode.value)
  return m ? m.label : labelMode.value
})

const onModeChange = (val) => {
  setLabelMode(val)
  ElMessage.success(`标签栏显示已切换为：${currentModeText.value}`)
}

// ==================== 故障诊断配置 ====================

const api = (path) => {
  const port = window.location.port === '5173' ? '8443' : window.location.port
  return `http://${window.location.hostname}:${port}${path}`
}

const faultDiag = ref({
  auto_report_enabled: false,
  auto_report_probability: 0.005,
  report_frequencies: [0.25, 0.5, 1.0, 2.0],
})
const savingFaultDiag = ref(false)
const faultDiagSaved = ref('')
const clearingReports = ref(false)
const clearResult = ref('')

const fetchFaultDiagConfig = () => {
  fetch(api('/api/v1/system/fault-diagnosis-config'))
    .then(r => r.json())
    .then(data => {
      faultDiag.value.auto_report_enabled = !!data.auto_report_enabled
      faultDiag.value.auto_report_probability = data.auto_report_probability ?? 0.005
      if (Array.isArray(data.report_frequencies)) {
        faultDiag.value.report_frequencies = data.report_frequencies
      }
    })
    .catch(() => { /* 忽略 */ })
}

const saveFaultDiag = () => {
  // 校验: 概率需在 0~1
  const p = faultDiag.value.auto_report_probability
  if (p === null || p === undefined || p < 0 || p > 1) {
    ElMessage.warning('自动上报概率需在 0~1 之间')
    return
  }
  savingFaultDiag.value = true
  faultDiagSaved.value = ''
  fetch(api('/api/v1/system/fault-diagnosis-config'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      auto_report_enabled: faultDiag.value.auto_report_enabled,
      auto_report_probability: p,
    }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.status === 'ok') {
        faultDiag.value.auto_report_enabled = data.auto_report_enabled
        faultDiag.value.auto_report_probability = data.auto_report_probability
        faultDiagSaved.value = `已保存并生效：自动上报${data.auto_report_enabled ? '启用' : '关闭'}，概率 ${data.auto_report_probability}`
        ElMessage.success('故障诊断配置已保存并立即生效')
      } else {
        ElMessage.error(data.message || '保存失败')
      }
    })
    .finally(() => { savingFaultDiag.value = false })
}

const clearHistoryReports = () => {
  ElMessageBox.confirm(
    '将清除全部历史故障报告与失效报告，此操作不可恢复，是否继续？',
    '清理历史报告',
    { confirmButtonText: '确认清理', cancelButtonText: '取消', type: 'warning' },
  )
    .then(() => {
      clearingReports.value = true
      clearResult.value = ''
      fetch(api('/api/v1/system/fault-history-clear'), { method: 'POST' })
        .then(r => r.json())
        .then(data => {
          if (data.status === 'ok') {
            clearResult.value = `已清理：故障报告 ${data.fault_reports_cleared} 条、失效报告 ${data.failure_reports_cleared} 条`
            ElMessage.success(clearResult.value)
          } else {
            ElMessage.error(data.message || '清理失败')
          }
        })
        .finally(() => { clearingReports.value = false })
    })
    .catch(() => { /* 用户取消 */ })
}

// ==================== 参数监控配置 ====================

const paramSim = ref({
  simulation_enabled: false,
})
const paramSimSaved = ref('')

const fetchParamSim = () => {
  fetch(api('/api/v1/params/simulation-config'))
    .then(r => r.json())
    .then(data => {
      paramSim.value.simulation_enabled = !!data.simulation_enabled
    })
    .catch(() => { /* 忽略 */ })
}

const saveParamSim = () => {
  paramSimSaved.value = ''
  fetch(api('/api/v1/params/simulation-config'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ simulation_enabled: paramSim.value.simulation_enabled }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.status === 'ok') {
        paramSim.value.simulation_enabled = data.simulation_enabled
        paramSimSaved.value = `模拟数据已${data.simulation_enabled ? '开启' : '关闭'}，参数监控页面即时生效`
        ElMessage.success(`模拟数据${data.simulation_enabled ? '开启' : '关闭'}`)
      } else {
        ElMessage.error(data.message || '保存失败')
      }
    })
    .catch(() => ElMessage.error('Network error'))
}

// ==================== 打印配置 ====================

const printCfg = ref({
  simulated_print_enabled: true,
  output_dir: 'printlog',
  print_dir: 'A:\\printlog',
  print_dir_real: '',
})
const printCfgSaved = ref('')
const savingPrintDir = ref(false)

const fetchPrintCfg = () => {
  fetch(api('/api/v1/print/config'))
    .then(r => r.json())
    .then(data => {
      printCfg.value.simulated_print_enabled = !!data.simulated_print_enabled
      printCfg.value.output_dir = data.output_dir || 'printlog'
      printCfg.value.print_dir = data.print_dir || 'A:\\printlog'
      printCfg.value.print_dir_real = data.print_dir_real || ''
    })
    .catch(() => { /* 忽略 */ })
}

const savePrintCfg = () => {
  printCfgSaved.value = ''
  fetch(api('/api/v1/print/config'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ simulated_print_enabled: printCfg.value.simulated_print_enabled }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.status === 'ok') {
        printCfg.value.simulated_print_enabled = data.simulated_print_enabled
        printCfgSaved.value = `内置模拟打印已${data.simulated_print_enabled ? '启用' : '禁用'}，打印管理模块即时生效`
        ElMessage.success(`内置模拟打印${data.simulated_print_enabled ? '启用' : '禁用'}`)
      } else {
        ElMessage.error(data.message || '保存失败')
      }
    })
    .catch(() => ElMessage.error('后端服务不可达，请确认 AHMU 仿真器已启动'))
}

const savePrintDir = () => {
  const dir = (printCfg.value.output_dir || '').trim()
  if (!dir) {
    ElMessage.warning('打印输出目录不能为空')
    return
  }
  savingPrintDir.value = true
  printCfgSaved.value = ''
  fetch(api('/api/v1/print/config'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ output_dir: dir }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.status === 'ok') {
        printCfg.value.output_dir = data.output_dir
        printCfg.value.print_dir = data.print_dir
        printCfg.value.print_dir_real = data.print_dir_real
        printCfgSaved.value = `打印输出目录已更新：${data.print_dir_real}`
        ElMessage.success('打印输出目录已保存')
      } else {
        ElMessage.error(data.message || '保存失败')
      }
    })
    .catch(() => ElMessage.error('后端服务不可达，请确认 AHMU 仿真器已启动'))
    .finally(() => { savingPrintDir.value = false })
}

// ==================== 维护模式调试 ====================

const modeInfo = ref({
  mode: 'normal',
  hold_remaining: 0,
  hold_elapsed: 0,
  hold_duration: 30,
  conditions: null,
  signals: null,
})
const switchingMode = ref(false)
const switchResult = ref('')

const modeText = computed(() => {
  const m = modeInfo.value.mode
  if (m === 'maintenance') return '维护模式 (MAINTENANCE)'
  if (m === 'transitioning') return '切换中 (TRANSITIONING)'
  return '正常模式 (NORMAL)'
})

const modeClass = computed(() => {
  const m = modeInfo.value.mode
  if (m === 'maintenance') return 'ohms-yellow'
  if (m === 'transitioning') return 'ohms-yellow'
  return 'ohms-green'
})

const fetchModeInfo = () => {
  fetch(api('/api/v1/system/mode'))
    .then(r => r.json())
    .then(data => {
      modeInfo.value.mode = data.mode || 'normal'
      modeInfo.value.hold_remaining = data.hold_remaining ?? 0
      modeInfo.value.hold_elapsed = data.hold_elapsed ?? 0
      modeInfo.value.hold_duration = data.hold_duration ?? 30
      modeInfo.value.conditions = data.conditions
      modeInfo.value.signals = data.signals
      setSystemMode(data.mode)
      airspeedInput.value = data.signals?.Voted_Calibrated_Airspeed ?? 0
    })
    .catch(() => { /* 忽略 */ })
}

// ==================== 信号模拟调试 ====================

const airspeedInput = ref(0)

const switchOptions = [
  { value: 'normal', label: 'NORMAL' },
  { value: 'ground_test', label: 'GROUND TEST' },
  { value: 'data_load', label: 'DATA LOAD' },
]

const maintCondLabels = {
  wow_is_ground: 'AIR/GND = GROUND (WOW=True)',
  airspeed_below_80: 'AIRSPEED < 80 kts',
  switch_in_test_position: 'SWITCH = GT / DL',
}

// 当前信号值 (来自后端)
const currentSwitch = computed(() => modeInfo.value.signals?.maintenance_switch || 'normal')
const currentWow = computed(() => modeInfo.value.signals?.All_Gear_WOW !== false)
const currentAirspeed = computed(() => modeInfo.value.signals?.Voted_Calibrated_Airspeed ?? 0)
const switchLabel = computed(() =>
  ({ normal: 'NORMAL', ground_test: 'GROUND TEST', data_load: 'DATA LOAD' })[currentSwitch.value] || currentSwitch.value)
const holding = computed(() => modeInfo.value.hold_elapsed > 0 && modeInfo.value.hold_remaining > 0)

const setSignals = async (payload) => {
  try {
    await fetch(api('/api/v1/system/signals'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    fetchModeInfo()
  } catch (e) {
    console.error('信号设置失败:', e)
  }
}

const applyAirspeed = () => {
  if (airspeedInput.value === null || isNaN(airspeedInput.value)) return
  setSignals({ Voted_Calibrated_Airspeed: airspeedInput.value })
}

const preset = (name) => {
  const presets = {
    // 维护模式条件: 地 + 空速70 + 开关=地面测试, 持续30s进入维护模式
    maintenance: { Switch_Ground_Test: true, All_Gear_WOW: true, Voted_Calibrated_Airspeed: 70 },
    // 边界测试: 空速=80 不满足"低于80", 不进入维护模式
    boundary: { Switch_Data_Load: true, All_Gear_WOW: true, Voted_Calibrated_Airspeed: 80 },
    // 正常模式条件: 空 + 空速90 + 开关=正常
    normal: { Switch_Normal: true, All_Gear_WOW: false, Voted_Calibrated_Airspeed: 90 },
  }
  if (presets[name]) {
    setSignals(presets[name])
    airspeedInput.value = presets[name].Voted_Calibrated_Airspeed
  }
}

const forceMode = (target) => {
  const label = target === 'maintenance' ? '维护模式' : '正常模式'
  ElMessageBox.confirm(
    `确定立即切换到${label}？此操作将跳过 30 秒持续计时，立即生效。`,
    '强制切换系统模式',
    { confirmButtonText: '确认切换', cancelButtonText: '取消', type: 'warning' },
  )
    .then(() => {
      switchingMode.value = true
      switchResult.value = ''
      fetch(api(`/api/v1/system/force-mode?mode=${target}&operator=admin`), { method: 'POST' })
        .then(r => r.json())
        .then(data => {
          if (data.status === 'ok') {
            switchResult.value = `已强制切换到${label}（跳过 30 秒计时，操作人 admin）`
            ElMessage.success(switchResult.value)
            fetchModeInfo()
          } else {
            ElMessage.error(data.message || '切换失败')
          }
        })
        .catch(() => ElMessage.error('Network error'))
        .finally(() => { switchingMode.value = false })
    })
    .catch(() => { /* 用户取消 */ })
}

onMounted(() => {
  fetchFaultDiagConfig()
  fetchModeInfo()
  fetchParamSim()
  fetchPrintCfg()
  setInterval(fetchModeInfo, 5000)

  on('mode_change', (data) => { fetchModeInfo() })
})
</script>

<style scoped>
.st-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
  padding: 4px;
}

.st-toolbar {
  display: flex;
  align-items: center;
  padding: 10px 16px;
}

.st-section {
  padding: 0;
}

.st-section-header {
  padding: 10px 14px;
  border-bottom: 1px solid #555;
  background: #1f1f1f;
}

.st-section-body {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.st-desc {
  color: #bbb;
  font-size: 12px;
}

.st-current {
  color: #aaa;
  font-size: 13px;
}

.st-preview {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.st-preview-label {
  color: #888;
  font-size: 12px;
}

.st-preview-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.st-preview-tab {
  background: #444;
  color: #ddd;
  font-size: 12px;
  font-weight: bold;
  text-transform: uppercase;
  padding: 8px 14px;
  clip-path: polygon(8px 0, 100% 0, calc(100% - 8px) 100%, 0 100%);
  letter-spacing: 0.5px;
}

/* 配置字段 */
.st-field {
  display: flex;
  align-items: center;
  gap: 14px;
}

.st-field-label {
  color: #ccc;
  font-size: 13px;
  min-width: 120px;
}

.st-field-hint {
  color: #777;
  font-size: 12px;
}

.st-field-value {
  color: #00ffff;
  font-size: 13px;
}

.st-actions {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 4px;
}

.st-divider {
  border-top: 1px solid #333;
  margin: 4px 0;
}

/* ---------- 信号模拟调试 ---------- */
.sim-switch {
  display: flex;
  gap: 4px;
}

.sim-opt {
  background: #333333;
  color: #ffffff;
  border: 1px solid #666666;
  padding: 6px 12px;
  font-size: 11px;
  font-family: 'Consolas', 'Courier New', monospace;
  cursor: pointer;
  clip-path: polygon(5px 0, 100% 0, calc(100% - 5px) 100%, 0 100%);
  text-transform: uppercase;
}

.sim-opt:hover {
  background: #555555;
}

.sim-opt.active {
  background: #0088aa;
  color: #ffffff;
  border-color: #00ccff;
}

.sim-airspeed {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sim-input {
  background: #000000;
  border: 1px solid #666666;
  color: #00ff00;
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 13px;
  padding: 5px 8px;
  width: 90px;
}

.sim-input:focus {
  outline: none;
  border-color: #00ccff;
}

.sim-conditions {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 320px;
}

.cond-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  font-size: 11px;
  font-family: 'Consolas', 'Courier New', monospace;
}

.cond-name {
  color: #bbbbbb;
}

.cond-val.ok {
  color: #00ff00;
  font-weight: bold;
}

.cond-val.no {
  color: #666666;
}

.cond-val.warn {
  color: #ffff00;
  font-weight: bold;
}

.sim-presets {
  display: flex;
  gap: 6px;
}

.sim-preset {
  background: #222200;
  color: #ffff00;
  border: 1px solid #888800;
  padding: 6px 10px;
  font-size: 10px;
  font-family: 'Consolas', 'Courier New', monospace;
  cursor: pointer;
  text-align: center;
  line-height: 1.4;
  clip-path: polygon(5px 0, 100% 0, calc(100% - 5px) 100%, 0 100%);
}

.sim-preset:hover {
  background: #444400;
}

.sim-preset small {
  color: #aaaa00;
}

.sim-summary {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sim-summary .sig-line {
  color: #bbbbbb;
  font-size: 11px;
  font-family: 'Consolas', 'Courier New', monospace;
}

.sim-summary b {
  color: #ffffff;
}

.txt-green {
  color: #00ff00;
}

.txt-yellow {
  color: #ffff00;
}
</style>
