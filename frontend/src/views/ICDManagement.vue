<template>
  <div>
    <!-- 标题与操作区 -->
    <div class="ohms-panel" style="margin-bottom: 16px;">
      <div style="display: flex; gap: 12px; align-items: center; flex-wrap: wrap;">
        <span class="ohms-title" style="font-size: 15px;">ICD MANAGEMENT / ICD管理</span>
        <span class="ohms-dim" style="font-size: 12px;">标准格式ICD导入 · 自动解析 · 功能模型生成</span>
        <span style="flex: 1;"></span>
        <span class="ohms-dim">
          已加载: <span class="ohms-cyan">{{ members.length }}</span> 个成员系统
          <span v-if="icdLoaded" class="ohms-green">✓</span>
          <span v-else class="ohms-red">✗</span>
        </span>
      </div>
      <div style="display: flex; gap: 12px; align-items: center; margin-top: 12px; flex-wrap: wrap;">
        <input ref="fileInput" type="file" accept=".json,.xml" style="display: none;" @change="onFileChange" />
        <el-button type="primary" @click="pickFile" :loading="importing">
          导入ICD文件
        </el-button>
        <el-button type="danger" @click="clearIcd" :disabled="!icdLoaded">清除已导入 ICD</el-button>
        <el-badge :value="importIssueCount" :hidden="!importIssueCount">
          <el-button @click="resultDrawerVisible = true" :disabled="!importResult">导入结果</el-button>
        </el-badge>
        <span v-if="selectedFile" class="ohms-dim" style="font-size: 12px;">
          已选: <span class="ohms-cyan">{{ selectedFile }}</span>
        </span>
      </div>
    </div>

    <!-- 功能模型概览 -->
    <el-card style="margin-bottom: 16px;">
      <template #header>
        <span>◆ AHMU功能模型 (MemberModel)</span>
      </template>

      <div class="icd-split-layout">
        <!-- 左侧 ATA 章节单选列表 -->
        <div class="ata-list-panel">
          <div class="panel-title ohms-dim">ATA 章节</div>
          <div class="ata-list">
            <div v-for="g in ataList" :key="g.id" class="ata-group">
              <div
                class="ata-item"
                :class="{ 'ata-item-selected': selectedAta === g.ata }"
                @click="onToggleAta(g.ata)"
              >
                <span class="ata-radio-dot" :class="{ 'ata-radio-dot-on': selectedAta === g.ata }"></span>
                <span class="ata-ata">{{ g.ata ? 'ATA ' + g.ata : '未分类' }}</span>
                <span v-if="g.abbr" class="ata-abbr ohms-dim">{{ g.abbr }}</span>
              </div>
              <!-- 装备类别 (选中章节时展开) -->
              <div v-if="selectedAta === g.ata" class="ata-category-list">
                <div v-for="c in g.categories" :key="c.category" class="ata-category-group">
                  <div
                    class="ata-category-item"
                    :class="{ 'ata-category-selected': selectedCategory === c.category }"
                    @click="onToggleCategory(c.category)"
                  >
                    <span class="ata-radio-dot" :class="{ 'ata-radio-dot-on': selectedCategory === c.category }"></span>
                    <span class="ata-category-text">{{ c.category }}</span>
                  </div>
                  <!-- 装备名称 (选中类别时展开) -->
                  <div v-if="selectedCategory === c.category" class="ata-member-list">
                    <div
                      v-for="m in c.members"
                      :key="m.name"
                      class="ata-member-item"
                      :class="{ 'ata-member-selected': selectedMember === m.name }"
                      @click="onToggleMember(m.name)"
                    >
                      <span class="ata-radio-dot" :class="{ 'ata-radio-dot-on': selectedMember === m.name }"></span>
                      <span class="ata-member-text">{{ m.name }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div v-if="!ataList.length" class="ohms-dim" style="text-align: center; padding: 40px;">
            暂无ICD数据, 请先导入ICD文件
          </div>
        </div>

        <!-- 右侧消息帧展示区 -->
        <div class="frame-panel">
          <div class="panel-title">
            <span>消息帧列表</span>
            <span v-if="selectedPath" class="ohms-dim" style="margin-left: 8px;">{{ selectedPath }}</span>
            <span v-else class="ohms-dim" style="margin-left: 8px;">请选择 ATA 章节 / 装备类别 / 装备名称</span>
            <span v-if="frames.length" class="ohms-dim" style="margin-left: 8px;">{{ frames.length }} 帧 · {{ signalTotal }} 信号</span>
          </div>
          <el-table v-if="frames.length" :data="frames" size="small" style="width: 100%;" @row-click="onFrameClick">
            <el-table-column prop="message_id" label="消息帧标识" min-width="260" show-overflow-tooltip />
            <el-table-column prop="protocol" label="协议" width="76" align="center" />
            <el-table-column label="协议标识" min-width="120">
              <template #default="{ row }">
                <span v-if="row.protocol === 'A429'">Label {{ row.label_id }}</span>
                <span v-else-if="row.protocol === 'A825'">CAN 0x{{ (row.can_id || 0).toString(16).toUpperCase() }}</span>
                <span v-else-if="row.protocol === 'A664'">VL {{ row.vl_id }}</span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="signal_count" label="信号数" width="76" align="center" />
            <el-table-column label="操作" width="88" fixed="right" align="center">
              <template #default="{ row }">
                <el-button size="small" text type="primary" @click.stop="onFrameClick(row)">信号字典</el-button>
              </template>
            </el-table-column>
          </el-table>
          <div v-else class="ohms-dim" style="text-align: center; padding: 32px;">
            该 ATA 章节暂无消息帧
          </div>
        </div>
      </div>
    </el-card>

    <!-- 信号字典详情弹窗 -->
    <el-dialog v-model="dictVisible" :title="`信号字典 — ${dictFrame?.message_id || ''}`" width="900px" class="icd-dict-dialog">
      <div v-if="dictFrame" class="ohms-dim" style="font-size: 12px; margin-bottom: 12px;">
        协议 {{ dictFrame.protocol }} ·
        <span v-if="dictFrame.protocol === 'A429'">Label {{ dictFrame.label_id }}</span>
        <span v-else-if="dictFrame.protocol === 'A825'">CAN 0x{{ (dictFrame.can_id || 0).toString(16).toUpperCase() }}</span>
        <span v-else-if="dictFrame.protocol === 'A664'">VL {{ dictFrame.vl_id }} · Port {{ dictFrame.port_id }}</span>
      </div>
      <el-table :data="dictSignals" size="small" style="width: 100%;">
        <el-table-column prop="name" label="信号名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="data_format_type" label="类型" width="75" />
        <el-table-column prop="bit_offset" label="位偏移" width="65" />
        <el-table-column prop="bit_length" label="位长度" width="65" />
        <el-table-column prop="resolution" label="分辨率" width="75" />
        <el-table-column prop="offset" label="偏移量" width="70" />
        <el-table-column prop="unit" label="单位" width="60" />
        <el-table-column prop="ohms_attribute" label="OHMS属性" width="100" show-overflow-tooltip />
        <el-table-column label="范围" width="95">
          <template #default="{ row }">
            {{ row.min_val ?? '—' }}~{{ row.max_val ?? '—' }}
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 导入结果抽屉 (不常驻, 按需查看) -->
    <el-drawer v-model="resultDrawerVisible" title="导入结果" size="520px" class="icd-result-drawer">
      <div v-if="importResult">
        <el-row :gutter="16">
          <el-col :span="6"><div class="stat-item"><div class="ohms-label">消息帧</div><div class="ohms-value">{{ importResult.total_messages }}</div></div></el-col>
          <el-col :span="6"><div class="stat-item"><div class="ohms-label">信号</div><div class="ohms-value">{{ importResult.total_signals }}</div></div></el-col>
          <el-col :span="6"><div class="stat-item"><div class="ohms-label">成员系统</div><div class="ohms-value">{{ importResult.total_members }}</div></div></el-col>
          <el-col :span="6"><div class="stat-item"><div class="ohms-label">冲突</div><div class="ohms-value" :style="{color: importResult.conflicts.length ? '#ff3333' : '#00ff00'}">{{ importResult.conflicts.length }}</div></div></el-col>
        </el-row>
        <div v-if="importResult.db_saved != null" class="ohms-dim" style="margin-top: 8px; font-size: 12px;">
          已入库 <span class="ohms-cyan">{{ importResult.db_saved }}</span> 条信号记录
        </div>

        <div v-if="importResult.conflicts.length" style="margin-top: 12px;">
          <div class="ohms-yellow" style="font-size: 12px; font-weight: 600; margin-bottom: 4px;">冲突 ({{ importResult.conflicts.length }})</div>
          <div v-for="(c, i) in importResult.conflicts.slice(0, 50)" :key="i" class="ohms-yellow" style="font-size: 12px;">⚠ {{ c }}</div>
          <div v-if="importResult.conflicts.length > 50" class="ohms-dim" style="font-size: 12px;">… 共 {{ importResult.conflicts.length }} 条冲突</div>
        </div>

        <div v-if="importResult.errors.length" style="margin-top: 12px;">
          <div class="ohms-red" style="font-size: 12px; font-weight: 600; margin-bottom: 4px;">错误 ({{ importResult.errors.length }})</div>
          <div v-for="(e, i) in importResult.errors.slice(0, 50)" :key="i" class="ohms-red" style="font-size: 12px;">✗ {{ e }}</div>
          <div v-if="importResult.errors.length > 50" class="ohms-dim" style="font-size: 12px;">… 共 {{ importResult.errors.length }} 条错误</div>
        </div>

        <!-- XML 解析报告 -->
        <div v-if="importResult.report" style="margin-top: 12px; border-top: 1px dashed #222; padding-top: 12px;">
          <div class="ohms-dim" style="font-size: 12px; margin-bottom: 8px;">
            解析报告
            <span class="ohms-green" v-if="importResult.report.total_datasets != null">· DS 数据集 {{ importResult.report.total_datasets }}</span>
            <span class="ohms-yellow" v-if="importResult.report.duplicate_signals">· 重名信号 {{ importResult.report.duplicate_signals }} (已自动加后缀)</span>
            <span class="ohms-yellow" v-if="importResult.report.vl_reuse_count">· VL 复用 {{ importResult.report.vl_reuse_count }}</span>
          </div>
          <div v-if="importResult.report.protocol_distribution" style="margin-bottom: 6px;">
            <span class="ohms-dim" style="font-size: 12px;">协议: </span>
            <el-tag v-for="(v, k) in importResult.report.protocol_distribution" :key="k" size="small" style="margin-right: 6px;">{{ k }} {{ v }}</el-tag>
          </div>
          <div v-if="importResult.report.ohms_distribution" style="margin-bottom: 6px;">
            <span class="ohms-dim" style="font-size: 12px;">OHMS属性: </span>
            <el-tag v-for="(v, k) in importResult.report.ohms_distribution" :key="k" size="small" type="warning" style="margin-right: 6px;">{{ k }} {{ v }}</el-tag>
          </div>
          <div v-if="importResult.report.missing_required && importResult.report.missing_required.length" style="margin-top: 6px;">
            <div class="ohms-red" style="font-size: 12px;">⚠ 必填字段缺失 {{ importResult.report.missing_required.length }} 处:</div>
            <div v-for="(m, i) in importResult.report.missing_required.slice(0, 20)" :key="i" class="ohms-yellow" style="font-size: 12px;">  · {{ m }}</div>
          </div>
        </div>
      </div>
      <div v-else class="ohms-dim" style="text-align: center; padding: 40px;">暂无导入结果</div>

      <!-- 导入日志 -->
      <div v-if="importLog.length" style="margin-top: 16px; border-top: 1px dashed #222; padding-top: 12px;">
        <div class="ohms-dim" style="font-size: 12px; font-weight: 600; margin-bottom: 8px;">导入日志 ({{ importLog.length }})</div>
        <div class="log-list">
          <div v-for="(l, i) in importLog" :key="i" class="log-item">
            <span class="log-time ohms-dim">{{ l.timestamp }}</span>
            <span class="log-step">{{ l.step }}</span>
            <span class="log-msg" :class="levelClass(l.level)">{{ l.message }}</span>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const members = ref([])
const icdLoaded = ref(false)
const importing = ref(false)
const importResult = ref(null)
const importLog = ref([])
const resultDrawerVisible = ref(false)   // 导入结果抽屉开关
const frames = ref([])
const selectedFile = ref('')
const fileInput = ref(null)
const atas = ref([])          // ATA 章节聚合: [{ata, members:[{name, frames, signals}]}]

// 信号字典弹窗
const dictVisible = ref(false)
const dictFrame = ref(null)
const dictSignals = ref([])

// ATA 章节 -> 参考系统缩写 (严格按用户提供清单, 一个 ATA 可对应多个缩写)
const ATA_ABBR_MAP = {
  21: ['AMS'], 23: ['COM'], 24: ['EPS'], 26: ['FPS'],
  27: ['FCS', 'HLS'], 28: ['Fuel'], 29: ['HYD'],
  30: ['IDS', 'NAI', 'WHC'], 31: ['Displays', 'FRS'],
  32: ['LGS', 'WTBS'], 33: ['CPA'],
  34: ['IRS', 'ISIS', 'NAV', 'FMS', 'ISS'],
  35: ['COS', 'POS'], 38: ['WWS'], 42: ['IMA'], 45: ['OHMS'],
  46: ['IS'], 47: ['FTIS'], 49: ['APU'], 52: ['DSS'],
  71: ['Propulsion'], 73: ['EEC'], 77: ['EMU'], 78: ['EICU'],
}

// ATA 章节列表 (左侧展示, 含装备类别两级, 按 ATA 升序)
const ataList = computed(() => {
  return atas.value.map(g => {
    const catMap = {}
    g.members.forEach(m => {
      const c = m.category || '(未分类)'
      if (!catMap[c]) catMap[c] = { category: c, frames: 0, signals: 0, members: [] }
      catMap[c].frames += m.frames
      catMap[c].signals += m.signals
      catMap[c].members.push({ name: m.name, frames: m.frames, signals: m.signals })
    })
    return {
      id: 'ata-' + (g.ata || 'unassigned'),
      ata: g.ata,
      abbr: (ATA_ABBR_MAP[g.ata] || []).join('/'),
      categories: Object.values(catMap).sort((a, b) => a.category.localeCompare(b.category)),
    }
  })
})

// 当前选中的 ATA 章节 (null=未选中; ''=未分类章节)
const selectedAta = ref(null)
const selectedGroup = computed(() => {
  return ataList.value.find(g => g.ata === selectedAta.value) || null
})

// 当前选中的装备类别 (null=未选中)
const selectedCategory = ref(null)

// 当前选中的装备名称 (null=未选中)
const selectedMember = ref(null)

// 当前帧列表的信号总数 (用于表头数量展示)
const signalTotal = computed(() => {
  return frames.value.reduce((s, f) => s + (f.signal_count || 0), 0)
})

// 完整索引路径 ATA{ata}.{category}.{name} (随选中层级变化)
const selectedPath = computed(() => {
  if (selectedMember.value) {
    // 反查装备名所属的 ata + category
    for (const g of ataList.value) {
      for (const c of g.categories) {
        if (c.members.some(m => m.name === selectedMember.value)) {
          return `ATA${g.ata}.${c.category}.${selectedMember.value}`
        }
      }
    }
    return selectedMember.value
  }
  if (selectedCategory.value && selectedAta.value !== null) {
    return `ATA${selectedAta.value}.${selectedCategory.value}`
  }
  if (selectedAta.value !== null) {
    const abbr = selectedGroup.value ? selectedGroup.value.abbr : ''
    return `ATA${selectedAta.value}` + (abbr ? ` · ${abbr}` : '')
  }
  return ''
})

// 导入异常数 (冲突 + 错误), 用于「导入结果」按钮角标
const importIssueCount = computed(() => {
  if (!importResult.value) return 0
  return (importResult.value.conflicts?.length || 0) + (importResult.value.errors?.length || 0)
})

const api = (path) => {
  const port = window.location.port === '5173' ? '8443' : window.location.port
  return `http://${window.location.hostname}:${port}${path}`
}

const levelClass = (level) => {
  if (level === 'error') return 'ohms-red'
  if (level === 'warning') return 'ohms-yellow'
  return 'ohms-green'
}

const fetchAll = () => {
  fetch(api('/api/v1/icd/members')).then(r => r.json()).then(data => {
    members.value = data.members || []
    icdLoaded.value = data.is_loaded
  })
  fetch(api('/api/v1/icd/atas')).then(r => r.json()).then(data => {
    atas.value = data.atas || []
  })
  fetch(api('/api/v1/icd/log')).then(r => r.json()).then(data => {
    importLog.value = data.import_log || []
  })
}

const pickFile = () => {
  fileInput.value?.click()
}

const onFileChange = (e) => {
  const file = e.target.files[0]
  if (!file) return
  selectedFile.value = file.name
  uploadFile(file)
  e.target.value = ''
}

const uploadFile = (file) => {
  importing.value = true
  const form = new FormData()
  form.append('file', file)
  fetch(api('/api/v1/icd/upload'), { method: 'POST', body: form })
    .then(r => r.json())
    .then(data => {
      if (data.status === 'ok') {
        importResult.value = data.result
        importLog.value = data.result.import_log || []
        const res = data.result
        const baseMsg = `ICD导入完成: ${res.total_messages}条消息帧, ${res.total_signals}个信号`
        const errCount = res.errors?.length || 0
        const conflictCount = res.conflicts?.length || 0
        if (errCount) {
          ElMessage.error(`${baseMsg}，${errCount} 个错误，请查看「导入结果」`)
        } else if (conflictCount) {
          ElMessage.warning(`${baseMsg}，${conflictCount} 个冲突，请查看「导入结果」`)
        } else {
          ElMessage.success(baseMsg)
        }
        fetchAll()
      } else {
        ElMessage.error(data.message || '导入失败')
      }
    })
    .catch(e => ElMessage.error('导入失败: ' + e.message))
    .finally(() => { importing.value = false })
}

const clearIcd = () => {
  ElMessageBox.confirm(
    '将清空当前已导入的 ICD 数据（含内存、缓存快照与数据库记录），是否继续？',
    '清除已导入 ICD',
    { confirmButtonText: '确认清除', cancelButtonText: '取消', type: 'warning' }
  ).then(() => {
    fetch(api('/api/v1/icd/clear'), { method: 'POST' })
      .then(r => r.json())
      .then(data => {
        if (data.status === 'ok') {
          ElMessage.success('已清除导入的 ICD 数据')
          importResult.value = null
          importLog.value = []
          atas.value = []
          frames.value = []
          selectedAta.value = null
          selectedCategory.value = null
          selectedMember.value = null
          fetchAll()
        } else {
          ElMessage.error(data.message || '清除失败')
        }
      })
      .catch(e => ElMessage.error('清除失败: ' + e.message))
  }).catch(() => { /* 取消 */ })
}

const onToggleAta = (ata) => {
  if (selectedAta.value === ata) {
    // 再次点击已选章节 -> 取消选中
    selectedAta.value = null
    selectedCategory.value = null
    selectedMember.value = null
    frames.value = []
  } else {
    // 选中该章节 (单值状态, 自动取消其他章节)
    selectedAta.value = ata
    selectedCategory.value = null
    selectedMember.value = null
    fetch(api(`/api/v1/icd/frames?ata=${encodeURIComponent(ata ?? '')}`)).then(r => r.json()).then(data => {
      frames.value = data.frames || []
    })
  }
}

const onToggleCategory = (category) => {
  if (selectedCategory.value === category) {
    // 再次点击已选类别 -> 收起装备名
    selectedCategory.value = null
    selectedMember.value = null
    frames.value = []
  } else {
    // 选中该类别 -> 展开装备名 + 列出该类别所有帧
    selectedCategory.value = category
    selectedMember.value = null
    fetch(api(`/api/v1/icd/frames?category=${encodeURIComponent(category)}`)).then(r => r.json()).then(data => {
      frames.value = data.frames || []
    })
  }
}

const onToggleMember = (name) => {
  if (selectedMember.value === name) {
    // 再次点击已选装备 -> 取消选中
    selectedMember.value = null
    frames.value = []
  } else {
    selectedMember.value = name
    fetch(api(`/api/v1/icd/frames?member=${encodeURIComponent(name)}`)).then(r => r.json()).then(data => {
      frames.value = data.frames || []
    })
  }
}

const onFrameClick = (row) => {
  fetch(api(`/api/v1/icd/frame/${encodeURIComponent(row.member_system)}/${encodeURIComponent(row.frame_name)}`))
    .then(r => r.json())
    .then(data => {
      if (data.status === 'ok') {
        dictFrame.value = data.frame
        dictSignals.value = data.frame.signals || []
        dictVisible.value = true
      } else {
        ElMessage.warning(data.message)
      }
    })
}

onMounted(() => {
  fetchAll()
})
</script>

<style scoped>
.stat-item {
  text-align: center;
  padding: 8px;
}

.icd-split-layout {
  display: flex;
  gap: 16px;
  align-items: flex-start;
}
.ata-list-panel {
  min-width: 240px;
  max-width: 360px;
  width: auto;
  flex-shrink: 0;
  border: 1px solid #222;
  border-radius: 4px;
  padding: 12px;
}
.frame-panel {
  flex: 1;
  min-width: 0;
  border: 1px solid #222;
  border-radius: 4px;
  padding: 12px;
}
/* 消息帧表格: 单元格竖向内边距 +1px (small 尺寸 2px -> 3px, 提升可读性) */
.frame-panel :deep(.el-table--small .el-table__cell) {
  padding-top: 3px;
  padding-bottom: 3px;
}
.panel-title {
  font-size: 13px;
  color: #aaa;
  font-weight: 600;
  margin-bottom: 10px;
}
.ata-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.ata-item {
  display: flex;
  align-items: center;
  min-height: 32px;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid transparent;
  border-left: 3px solid transparent;
  cursor: pointer;
  text-align: left;
  box-sizing: border-box;
}
.ata-ata {
  flex-shrink: 0;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  color: var(--ohms-text);
}
.ata-abbr {
  font-size: 11px;
  margin-left: 6px;
  white-space: normal;
  word-break: break-word;
  line-height: 1.4;
}
.ata-item:hover {
  background: rgba(0, 212, 255, 0.06);
}
.ata-item-selected {
  background: rgba(0, 212, 255, 0.16);
  border-color: #00d4ff;
  border-left-color: #00d4ff;
}
.ata-radio-dot {
  width: 14px;
  height: 14px;
  border: 1.5px solid #5f5f68;
  border-radius: 50%;
  margin-right: 8px;
  flex-shrink: 0;
  position: relative;
  box-sizing: border-box;
}
.ata-radio-dot-on {
  border-color: #00d4ff;
}
.ata-radio-dot-on::after {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #00d4ff;
}
.ata-category-list {
  padding-left: 12px;
  margin-left: 8px;
  border-left: 1px solid #2a2a2a;
}
.ata-category-item {
  display: flex;
  align-items: center;
  min-height: 30px;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid transparent;
  border-left: 3px solid transparent;
  cursor: pointer;
  text-align: left;
  box-sizing: border-box;
}
.ata-category-item:hover {
  background: rgba(0, 212, 255, 0.06);
}
.ata-category-selected {
  background: rgba(0, 212, 255, 0.16);
  border-color: #00d4ff;
  border-left-color: #00d4ff;
}
.ata-category-text {
  font-size: 12px;
  white-space: normal;
  word-break: break-word;
  line-height: 1.4;
}
.ata-member-list {
  padding-left: 12px;
  margin-left: 8px;
  border-left: 1px solid #2a2a2a;
}
.ata-member-item {
  display: flex;
  align-items: center;
  min-height: 28px;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid transparent;
  border-left: 3px solid transparent;
  cursor: pointer;
  text-align: left;
  box-sizing: border-box;
}
.ata-member-item:hover {
  background: rgba(0, 212, 255, 0.06);
}
.ata-member-selected {
  background: rgba(0, 212, 255, 0.16);
  border-color: #00d4ff;
  border-left-color: #00d4ff;
}
.ata-member-text {
  font-size: 12px;
  white-space: normal;
  word-break: break-word;
  line-height: 1.4;
}

.log-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 260px;
  overflow-y: auto;
}

.log-item {
  display: flex;
  gap: 12px;
  align-items: baseline;
  font-size: 12px;
  border-bottom: 1px dashed #1a1a1a;
  padding-bottom: 4px;
}

.log-time {
  width: 60px;
  flex-shrink: 0;
}

.log-step {
  width: 70px;
  flex-shrink: 0;
  color: #aaa;
}

.log-msg {
  flex: 1;
  word-break: break-all;
}

/* 移动端响应式: 统计卡片数值适配窄屏 */
@media (max-width: 768px) {
  .stat-item .ohms-value {
    font-size: 18px;
  }
}
</style>

<style>
/* 全局: 信号字典弹窗响应式宽度
   el-dialog 默认 teleport 到 body, scoped 样式无法命中, 需全局样式 */
.icd-dict-dialog {
  max-width: 96vw;
}
</style>
