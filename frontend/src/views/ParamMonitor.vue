<template>
  <div class="pm-container">
    <!-- ==================== 主视图: 参数选择 ==================== -->
    <template v-if="viewMode === 'select'">
      <!-- 第一行: Select Dispaly Option 单选 -->
      <div class="ohms-panel pm-option-panel">
        <span class="pm-option-label">Select Dispaly Option:</span>
        <el-radio-group v-model="displayOption">
          <el-radio label="list">Parameter Display List</el-radio>
          <el-radio label="ata">ATA System</el-radio>
        </el-radio-group>
      </div>

      <!-- 第二行: 三列 -->
      <div class="pm-three-col">
        <!-- 左列: ATA System Name / Parameter Display List -->
        <div class="ohms-panel pm-col">
          <div class="pm-col-header" :class="{ 'pm-col-header-list': displayOption === 'list' }">
            <template v-if="displayOption === 'ata'">{{ leftColTitle }}</template>
            <template v-else>
              <span class="pm-list-header-name">Display List Name</span>
              <span class="pm-list-header-date">Date Created</span>
            </template>
          </div>
          <div ref="ataBodyRef" class="pm-col-body">
            <template v-if="displayOption === 'ata'">
              <div
                v-for="a in pagedAtaList"
                :key="a.ata"
                class="pm-col-item"
                :class="{ active: selectedAta === a.ata }"
                @click="onSelectAta(a.ata)"
              >
                <span class="pm-ata-text">{{ a.ata }} {{ ataName(a.ata).toUpperCase() }}</span>
              </div>
              <div v-if="ataList.length === 0" class="pm-col-empty">No ATA System</div>
            </template>
            <template v-else>
              <div
                v-for="ql in quickLists"
                :key="ql.id"
                class="pm-col-item pm-list-item"
                :class="{ active: selectedListId === ql.id }"
                @click="onSelectList(ql.id)"
              >
                <span class="pm-list-name">{{ ql.name }}</span>
                <span class="pm-list-date">{{ formatDate(ql.created_at) }}</span>
              </div>
              <div v-if="quickLists.length === 0" class="pm-col-empty">No Parameter Display List</div>
            </template>
          </div>
          <!-- 左列 footer: ata 模式分页 / list 模式 Rename + Delete -->
          <div v-if="displayOption === 'ata'" class="pm-col-footer">
            <div v-if="ataList.length > 0" class="pm-pager">
              <el-button size="small" :disabled="ataPage <= 1" @click="ataPage--">◀</el-button>
              <span class="pm-pager-info">{{ ataPage }} of {{ ataTotalPages }}</span>
              <el-button size="small" :disabled="ataPage >= ataTotalPages" @click="ataPage++">▶</el-button>
            </div>
          </div>
          <div v-else class="pm-col-footer">
            <el-button size="small" @click="renameList" :disabled="!selectedListId">Rename</el-button>
            <el-button size="small" type="danger" @click="deleteList" :disabled="!selectedListId">Delete</el-button>
          </div>
        </div>

        <!-- 中列: Select Parameters to View -->
        <div class="ohms-panel pm-col">
          <div class="pm-col-header">Select Parameters to View</div>
          <div ref="availBodyRef" class="pm-col-body">
            <el-checkbox-group v-model="checkedAvailable" class="pm-check-group">
              <el-checkbox
                v-for="p in pagedAvailableParams"
                :key="p.name"
                :label="p.name"
                class="pm-check-item pm-check-select"
                :class="{ 'pm-check-added': selectedParams.includes(p.name) }"
                :disabled="selectedParams.includes(p.name)"
              >
                {{ p.name }}
              </el-checkbox>
            </el-checkbox-group>
            <div v-if="availableParams.length === 0" class="pm-col-empty">
              {{ displayOption === 'ata' ? 'Select an ATA System first' : 'Select a list first' }}
            </div>
          </div>
          <div class="pm-col-footer">
            <el-checkbox v-model="selectAll" :indeterminate="isIndeterminate" class="pm-check-item">
              all
            </el-checkbox>
            <div v-if="availableParams.length > 0" class="pm-pager">
              <el-button size="small" :disabled="availPage <= 1" @click="availPage--">◀</el-button>
              <span class="pm-pager-info">{{ availPage }} of {{ availTotalPages }}</span>
              <el-button size="small" :disabled="availPage >= availTotalPages" @click="availPage++">▶</el-button>
            </div>
            <el-button size="small" type="primary" @click="addToSelected" :disabled="checkedAvailable.length === 0">
              Add
            </el-button>
          </div>
        </div>

        <!-- 右列: Selected -->
        <div class="ohms-panel pm-col">
          <div class="pm-col-header">Selected</div>
          <div ref="selectedBodyRef" class="pm-col-body">
            <el-checkbox-group v-model="checkedSelected" class="pm-check-group">
              <el-checkbox
                v-for="name in pagedSelectedParams"
                :key="name"
                :label="name"
                class="pm-check-item"
              >
                {{ name }}
              </el-checkbox>
            </el-checkbox-group>
            <div v-if="selectedParams.length === 0" class="pm-col-empty">No selected parameters</div>
          </div>
          <div class="pm-col-footer">
            <div v-if="selectedParams.length > 0" class="pm-pager">
              <el-button size="small" :disabled="selectedPage <= 1" @click="selectedPage--">◀</el-button>
              <span class="pm-pager-info">{{ selectedPage }} of {{ selectedTotalPages }}</span>
              <el-button size="small" :disabled="selectedPage >= selectedTotalPages" @click="selectedPage++">▶</el-button>
            </div>
            <el-button size="small" type="danger" @click="removeFromSelected" :disabled="checkedSelected.length === 0">
              Remove
            </el-button>
          </div>
        </div>
      </div>

      <!-- 底部按钮 -->
      <div class="pm-footer">
        <el-button size="small" @click="saveSelection" :disabled="selectedParams.length === 0">
          Save Selection
        </el-button>
        <el-button size="small" @click="clearSelection" :disabled="selectedParams.length === 0">Clear Selection</el-button>
        <el-button size="small" type="primary" @click="startView" :disabled="selectedParams.length === 0">
          Start View
        </el-button>
      </div>
    </template>

    <!-- ==================== 实时监控视图 ==================== -->
    <template v-else>
      <div class="ohms-panel pm-view-panel">
        <div class="pm-panel-header">
          <span class="ohms-title" style="font-size: var(--pm-fs-panel);">REALTIME PARAMETERS / 实时参数</span>
          <span class="ohms-dim" style="margin-left: 12px; font-size: var(--pm-fs-body);">
            Selected {{ selectedParams.length }} 个参数
          </span>
        </div>
        <div ref="viewBodyRef" class="pm-param-list">
          <!-- 表头 -->
          <div class="pm-param-row pm-param-row-head">
            <span class="pm-param-name">Parameter Name</span>
            <span class="pm-param-value">Value</span>
            <span class="pm-param-unit">Unit</span>
          </div>
          <!-- 数据行 -->
          <div v-for="name in pagedViewParams" :key="name" class="pm-param-row">
            <span class="pm-param-name">{{ name }}</span>
            <span class="pm-param-value" :class="validityClass(realtimeParams[name])">{{ formatValue(realtimeParams[name]) }}</span>
            <span class="pm-param-unit">{{ realtimeParams[name]?.unit || '--' }}</span>
          </div>
          <div v-if="selectedParams.length === 0" class="pm-empty">未选择参数</div>
        </div>
      </div>

      <!-- 右下角按钮 -->
      <div class="pm-footer">
        <div v-if="selectedParams.length > 0" class="pm-pager">
          <el-button size="small" :disabled="viewPage <= 1" @click="viewPage--">◀</el-button>
          <span class="pm-pager-info">{{ viewPage }} of {{ viewTotalPages }}</span>
          <el-button size="small" :disabled="viewPage >= viewTotalPages" @click="viewPage++">▶</el-button>
        </div>
        <el-button size="small" @click="backToSelect">Back</el-button>
        <el-button v-if="!viewPaused" size="small" type="danger" @click="stopView">Stop View</el-button>
        <el-button v-else size="small" type="primary" @click="continueView">Continue</el-button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useWebSocket } from '../composables/useWebSocket'

const { on } = useWebSocket()

// 视图状态: select = 参数选择, view = 实时监控
const viewMode = ref('select')
// 监控暂停状态 (Stop View / Continue 切换)
const viewPaused = ref(false)
// Select Dispaly Option 选项: ata = ATA System, list = Parameter Display List
const displayOption = ref('ata')

// 左列数据源
const ataList = ref([])
const quickLists = ref([])
const selectedAta = ref(null)
const selectedListId = ref(null)

// 中列参数 (选中 ATA/列表后加载)
const availableParams = ref([])
const checkedAvailable = ref([])

// 右列已选参数
const selectedParams = ref([])
const checkedSelected = ref([])

// 实时参数值 (WebSocket 推送 + 轮询兜底)
const realtimeParams = ref({})

// 参数完整信息映射 (name -> 参数对象, 用于实时监控视图显示 ATA)
const paramMap = ref({})

let viewTimer = null

// ATA 章节号 -> 完整名称 (对齐需求示例 "31 Integrated Display System")
const ATA_NAMES = {
  21: 'Air Conditioning',
  23: 'Communications',
  24: 'Electrical Power',
  26: 'Fire Protection',
  27: 'Flight Controls',
  28: 'Fuel',
  29: 'Hydraulic Power',
  30: 'Ice and Rain Protection',
  31: 'Integrated Display System',
  32: 'Landing Gear',
  33: 'Lights',
  34: 'Navigation',
  35: 'Oxygen',
  38: 'Water and Waste',
  42: 'Integrated Modular Avionics',
  45: 'Central Maintenance System',
  46: 'Information Systems',
  47: 'Inert Gas System',
  49: 'Airborne Auxiliary Power',
  52: 'Doors',
  71: 'Power Plant',
  73: 'Engine Fuel and Control',
  77: 'Engine Indicating',
  78: 'Exhaust',
}

const ataName = (ata) => ATA_NAMES[ata] || ''

// 左列标题: 根据 Select Dispaly Option 动态切换
const leftColTitle = computed(() =>
  displayOption.value === 'ata' ? 'ATA System Name' : 'Parameter Display List')

// ==================== 列表分页 (动态每页条数, 依据容器可用高度) ====================
const ataPage = ref(1)
const availPage = ref(1)
const selectedPage = ref(1)
const viewPage = ref(1)

// 动态每页条数 (ResizeObserver 依据容器高度与列表项实际高度计算)
const ataPageSize = ref(8)
const availPageSize = ref(8)
const selectedPageSize = ref(8)
const viewPageSize = ref(8)

// 列表容器引用
const ataBodyRef = ref(null)
const availBodyRef = ref(null)
const selectedBodyRef = ref(null)
const viewBodyRef = ref(null)

const ataTotalPages = computed(() => Math.max(1, Math.ceil(ataList.value.length / ataPageSize.value)))
const availTotalPages = computed(() => Math.max(1, Math.ceil(availableParams.value.length / availPageSize.value)))
const selectedTotalPages = computed(() => Math.max(1, Math.ceil(selectedParams.value.length / selectedPageSize.value)))
const viewTotalPages = computed(() => Math.max(1, Math.ceil(selectedParams.value.length / viewPageSize.value)))

const pagedAtaList = computed(() => ataList.value.slice((ataPage.value - 1) * ataPageSize.value, ataPage.value * ataPageSize.value))
const pagedAvailableParams = computed(() => availableParams.value.slice((availPage.value - 1) * availPageSize.value, availPage.value * availPageSize.value))
const pagedSelectedParams = computed(() => selectedParams.value.slice((selectedPage.value - 1) * selectedPageSize.value, selectedPage.value * selectedPageSize.value))
const pagedViewParams = computed(() => selectedParams.value.slice((viewPage.value - 1) * viewPageSize.value, viewPage.value * viewPageSize.value))

// 页码越界自动修正
watch(ataTotalPages, (t) => { if (ataPage.value > t) ataPage.value = t })
watch(availTotalPages, (t) => { if (availPage.value > t) availPage.value = t })
watch(selectedTotalPages, (t) => { if (selectedPage.value > t) selectedPage.value = t })
watch(viewTotalPages, (t) => { if (viewPage.value > t) viewPage.value = t })

// 动态每页条数: 监听容器尺寸 + 列表数据变化, 按「可用高度 / 列表项实际占位」重新适配
function observePageSize(bodyRef, sizeRef, itemSelector, dataRef) {
  let observer = null
  const recalc = (entry) => {
    const el = bodyRef.value
    if (!el) return
    const items = el.querySelectorAll(itemSelector)
    let itemH = 32
    if (items.length >= 2) {
      // 用相邻两项的 offsetTop 差值作为实际行高(含间距), 避免溢出
      itemH = items[1].offsetTop - items[0].offsetTop
    } else if (items.length === 1) {
      itemH = items[0].offsetHeight + 4
    }
    // 可用高度: 优先用 ResizeObserver entry.contentRect.height(不含 padding); 无 entry 时用 clientHeight 减 padding
    let usable
    if (entry) {
      usable = entry.contentRect.height
    } else {
      const cs = getComputedStyle(el)
      usable = el.clientHeight - parseFloat(cs.paddingTop || '0') - parseFloat(cs.paddingBottom || '0')
    }
    // 减去列表项之前的顶部占用(如表头): 第一个项相对容器的顶部偏移
    if (items.length >= 1) {
      const topOffset = items[0].getBoundingClientRect().top - el.getBoundingClientRect().top
      if (topOffset > 0) usable -= topOffset
    }
    const size = Math.max(1, Math.floor(usable / Math.max(1, itemH)) - 1)
    if (size !== sizeRef.value) sizeRef.value = size
  }
  const startObserve = () => {
    if (observer) observer.disconnect()
    observer = new ResizeObserver((entries) => recalc(entries[0]))
    if (bodyRef.value) observer.observe(bodyRef.value)
  }
  // 监听 bodyRef 变化(v-if 切换导致元素出现/消失), 元素出现时重新测量并 observe
  watch(bodyRef, (el) => {
    if (el) {
      nextTick(() => {
        recalc()
        startObserve()
      })
    } else if (observer) {
      observer.disconnect()
      observer = null
    }
  }, { immediate: true })
  // 监听列表数据变化(增删项), 待 DOM 更新后重新测量行高并适配每页条数
  if (dataRef) {
    watch(dataRef, () => { nextTick(recalc) })
  }
  onUnmounted(() => { if (observer) observer.disconnect() })
}

observePageSize(ataBodyRef, ataPageSize, '.pm-col-item', ataList)
observePageSize(availBodyRef, availPageSize, '.pm-check-item', availableParams)
observePageSize(selectedBodyRef, selectedPageSize, '.pm-check-item', selectedParams)
observePageSize(viewBodyRef, viewPageSize, '.pm-param-row:not(.pm-param-row-head)', selectedParams)

const api = (path) => {
  const port = window.location.port === '5173' ? '8443' : window.location.port
  return `http://${window.location.hostname}:${port}${path}`
}

const fetchAtas = () => {
  fetch(api('/api/v1/params/atas'))
    .then(r => r.json())
    .then(data => { ataList.value = data.items || [] })
    .catch(() => { /* 忽略 */ })
}

const fetchQuickLists = () => {
  fetch(api('/api/v1/params/quicklists'))
    .then(r => r.json())
    .then(data => { quickLists.value = data.items || [] })
    .catch(() => { /* 忽略 */ })
}

// 按 ATA 加载参数 (中列)
const fetchParamList = (ata = null) => {
  const q = ata ? `?ata=${ata}` : ''
  fetch(api(`/api/v1/params/list${q}`))
    .then(r => r.json())
    .then(data => {
      availableParams.value = data.items || []
      // 同步参数完整信息映射
      const m = {}
      ;(data.items || []).forEach(p => { m[p.name] = p })
      paramMap.value = { ...paramMap.value, ...m }
    })
    .catch(() => { /* 忽略 */ })
}

// 选择 ATA
const onSelectAta = (ata) => {
  selectedAta.value = ata
  checkedAvailable.value = []
  fetchParamList(ata)
}

// 选择 Parameter Display List
const onSelectList = (id) => {
  selectedListId.value = id
  checkedAvailable.value = []
  const ql = quickLists.value.find(q => q.id === id)
  availableParams.value = (ql?.params || []).map(name => ({ name }))
}

// 可全选参数名 (未添加到 Selected 的可用参数)
const selectableParamNames = computed(() =>
  availableParams.value
    .filter(p => !selectedParams.value.includes(p.name))
    .map(p => p.name)
)

// 全选状态 (勾选所有可全选参数)
const selectAll = computed({
  get: () =>
    selectableParamNames.value.length > 0 &&
    selectableParamNames.value.every(n => checkedAvailable.value.includes(n)),
  set: (val) => {
    checkedAvailable.value = val ? [...selectableParamNames.value] : []
  },
})

// 半选状态 (部分选中)
const isIndeterminate = computed(() => {
  const checked = checkedAvailable.value.filter(n => selectableParamNames.value.includes(n))
  return checked.length > 0 && checked.length < selectableParamNames.value.length
})

// Add: 中列勾选参数加入右列
const addToSelected = () => {
  checkedAvailable.value.forEach(name => {
    if (!selectedParams.value.includes(name)) selectedParams.value.push(name)
  })
  checkedAvailable.value = []
}

// Remove: 右列勾选参数移出
const removeFromSelected = () => {
  selectedParams.value = selectedParams.value.filter(n => !checkedSelected.value.includes(n))
  checkedSelected.value = []
}

// Save Selection: 保存为 Parameter Display List
const saveSelection = () => {
  if (selectedParams.value.length === 0) {
    ElMessage.warning('请先在 Selected 选择参数')
    return
  }
  ElMessageBox.prompt(
    '请输入 Parameter Display List 名称',
    'Save Selection',
    {
      confirmButtonText: 'Save',
      cancelButtonText: 'Cancel',
      inputValue: 'Parameter Display List',
      inputValidator: (v) => (v && v.trim() ? true : '名称不能为空'),
    },
  )
    .then(({ value }) => {
      fetch(api('/api/v1/params/quicklists'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: value.trim(), params: selectedParams.value }),
      })
        .then(r => r.json())
        .then(data => {
          if (data.status === 'ok') {
            ElMessage.success(`Parameter Display List 已保存 (${selectedParams.value.length} 个参数)`)
            fetchQuickLists()
          } else {
            ElMessage.error(data.message || '保存失败')
          }
        })
        .catch(() => ElMessage.error('Network error'))
    })
    .catch(() => { /* 取消 */ })
}

// Clear Selection: 一次性清空 Selected 列的所有参数
const clearSelection = () => {
  if (selectedParams.value.length === 0) return
  selectedParams.value = []
  checkedSelected.value = []
  ElMessage.success('已清空 Selected 参数')
}

// Delete: 删除选中的 Parameter Display List
const deleteList = () => {
  if (!selectedListId.value) return
  const ql = quickLists.value.find(q => q.id === selectedListId.value)
  ElMessageBox.confirm(
    `确定删除 Parameter Display List「${ql?.name || ''}」？`,
    'Delete',
    { confirmButtonText: 'Delete', cancelButtonText: 'Cancel', type: 'warning' },
  )
    .then(() => {
      fetch(api(`/api/v1/params/quicklists/${selectedListId.value}`), { method: 'DELETE' })
        .then(r => r.json())
        .then(data => {
          if (data.status === 'ok') {
            ElMessage.success('Parameter Display List 已删除')
            selectedListId.value = null
            availableParams.value = []
            fetchQuickLists()
          } else {
            ElMessage.error(data.message || '删除失败')
          }
        })
        .catch(() => ElMessage.error('Network error'))
    })
    .catch(() => { /* 取消 */ })
}

// Rename: 重命名选中的 Parameter Display List
const renameList = () => {
  if (!selectedListId.value) return
  const ql = quickLists.value.find(q => q.id === selectedListId.value)
  ElMessageBox.prompt(
    '请输入新的列表名称',
    'Rename',
    {
      confirmButtonText: 'Save',
      cancelButtonText: 'Cancel',
      inputValue: ql?.name || '',
      inputValidator: (v) => (v && v.trim() ? true : '名称不能为空'),
    },
  )
    .then(({ value }) => {
      fetch(api(`/api/v1/params/quicklists/${selectedListId.value}?name=${encodeURIComponent(value.trim())}`), { method: 'PUT' })
        .then(r => r.json())
        .then(data => {
          if (data.status === 'ok') {
            ElMessage.success('列表已重命名')
            fetchQuickLists()
          } else {
            ElMessage.error(data.message || '重命名失败')
          }
        })
        .catch(() => ElMessage.error('Network error'))
    })
    .catch(() => { /* 取消 */ })
}

// Start View: 跳转实时监控视图, 开始实时刷新
const startView = () => {
  if (selectedParams.value.length === 0) {
    ElMessage.warning('请先在 Selected 勾选参数')
    return
  }
  viewMode.value = 'view'
  viewPaused.value = false
  refreshRealtime()
  viewTimer = setInterval(refreshRealtime, 1000)
}

// 实时值刷新: 轮询参数列表, 提取 Selected 参数的最新值
const refreshRealtime = () => {
  fetch(api('/api/v1/params/list'))
    .then(r => r.json())
    .then(data => {
      const m = {}
      ;(data.items || []).forEach(p => { m[p.name] = p })
      realtimeParams.value = m
      paramMap.value = { ...paramMap.value, ...m }
    })
    .catch(() => { /* 忽略 */ })
}

// Back: 返回参数选择视图
const backToSelect = () => {
  stopRealtimeTimer()
  viewPaused.value = false
  viewMode.value = 'select'
}

// Stop View: 暂停参数监控 (停止更新, 保持当前页面与参数状态)
const stopView = () => {
  stopRealtimeTimer()
  viewPaused.value = true
  ElMessage.info('参数监控已暂停')
}

// Continue: 恢复参数监控 (继续更新)
const continueView = () => {
  refreshRealtime()
  viewTimer = setInterval(refreshRealtime, 1000)
  viewPaused.value = false
  ElMessage.success('参数监控已恢复')
}

const stopRealtimeTimer = () => {
  if (viewTimer) {
    clearInterval(viewTimer)
    viewTimer = null
  }
}

const formatValue = (p) => {
  if (p?.value === undefined || p?.value === null) return '--'
  if (typeof p.value === 'number') return p.value.toFixed(p.value % 1 === 0 ? 0 : 2)
  return p.value
}

// 格式化创建时间 (后端 naive UTC ISO -> 本地 YYYY-MM-DD HH:mm)
const formatDate = (iso) => {
  if (!iso) return '--'
  // 后端 created_at 为 naive UTC(datetime.utcnow)，补 'Z' 标记为 UTC 后按本地时区展示
  const normalized = /Z$|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + 'Z'
  const d = new Date(normalized)
  if (isNaN(d.getTime())) return iso
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const validityClass = (p) => ({
  'ohms-red': p?.validity === 'out_of_range',
  'ohms-yellow': p?.validity === 'invalid',
  'ohms-dim': p?.validity === 'unavailable',
  'ohms-cyan': !p?.validity || p?.validity === 'valid',
})

onMounted(() => {
  fetchAtas()
  fetchQuickLists()
  fetchParamList()

  // WebSocket 实时推送 (监控服务运行时)
  on('param_update', (data) => {
    realtimeParams.value = data
  })
})

onUnmounted(() => {
  stopRealtimeTimer()
})
</script>

<style scoped>
/* 标题含单位(如 1Hz), 关闭全局 uppercase 避免 Hz→HZ */
.ohms-title {
  text-transform: none;
}

.pm-container {
  --pm-fs-panel: 12px;
  --pm-fs-body: 11px;
  --pm-fs-aux: 10px;
  --pm-fs-value: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: 100%;
  overflow-y: auto;
  padding: 4px;
}

/* 第一行: Select Dispaly Option */
.pm-option-panel {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px 16px;
}

.pm-option-label {
  color: #ccc;
  font-size: 13px;
  font-weight: bold;
}

/* 单选按钮: 未选中空心圆, 选中实心 + 内点, 互斥由 el-radio-group 保证 */
.pm-option-panel :deep(.el-radio) {
  margin-right: 20px;
}
.pm-option-panel :deep(.el-radio__inner) {
  background: transparent;
  border: 1px solid #00d4ff;
  border-radius: 50%;
}
.pm-option-panel :deep(.el-radio__input.is-checked .el-radio__inner) {
  background: #00d4ff;
  border-color: #00d4ff;
}
.pm-option-panel :deep(.el-radio__input.is-checked .el-radio__inner::after) {
  background: #000000;
  width: 6px;
  height: 6px;
}
.pm-option-panel :deep(.el-radio__label) {
  color: #ffffff;
}

/* 第二行: 三列 */
.pm-three-col {
  display: flex;
  gap: 10px;
  align-items: stretch;
  flex: 1;
  min-height: 320px;
}

.pm-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 0;
  overflow: hidden;
}

.pm-col-header {
  padding: 10px 14px;
  border-bottom: 1px solid #555;
  background: #1f1f1f;
  color: #fff;
  font-size: var(--pm-fs-panel);
  font-weight: bold;
}

/* list 模式列标题: 两列对齐列表项(名称/日期) */
.pm-col-header-list {
  display: flex;
  align-items: center;
  padding: 10px 12px;
}
.pm-col-header-list::before {
  content: '';
  width: 13px;
  height: 13px;
  flex-shrink: 0;
}
.pm-col-header-list .pm-list-header-name {
  flex: 1;
  margin-left: 8px;
}
.pm-col-header-list .pm-list-header-date {
  flex-shrink: 0;
}

.pm-col-body {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.pm-col-footer {
  padding: 8px 14px;
  border-top: 1px solid #555;
  display: flex;
  justify-content: flex-end;
}

.pm-col-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  margin-bottom: 2px;
  border: 1px solid transparent;
  border-radius: 3px;
  cursor: pointer;
  font-size: var(--pm-fs-body);
  color: #ddd;
  outline: none;
}

/* ATA 文本占满列宽, 超长省略 */
.pm-ata-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 左列选择项: 白色实心圆指示器 (未选中无青色边框) */
.pm-col-item::before {
  content: '';
  width: 13px;
  height: 13px;
  background: #ffffff;
  border-radius: 50%;
  flex-shrink: 0;
  box-sizing: border-box;
}

.pm-col-item.active {
  color: #00d4ff;  /* 选中字体青色 (无背景/覆盖层高亮) */
}

.pm-col-item.active::before {
  /* 白色实心圆 + 中心黑色圆点 */
  background: radial-gradient(circle, #000000 0 2.5px, #ffffff 2.5px);
}

/* 列表项两列: Display List Name + Date Created */
.pm-list-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pm-list-date {
  flex-shrink: 0;
  font-size: var(--pm-fs-body);
}

/* 两列表头 (对齐列表项的名称/日期列) */
/* 列表头列名样式 (用于 pm-col-header-list 两列对齐) */
.pm-list-header-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-left: 8px;
}
.pm-list-header-date {
  flex-shrink: 0;
}

.pm-col-empty {
  color: #666;
  font-size: var(--pm-fs-body);
  padding: 20px 10px;
  text-align: center;
}

/* 分页控件 (◀ 1 of 1 ▶, 相对列表居中, 箭头按钮自适应尺寸) */
.pm-pager {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  margin-right: auto;
}

.pm-pager .el-button {
  padding: 0 10px !important;
  min-height: 32px !important;
}

.pm-pager-info {
  color: #ddd;
  font-size: var(--pm-fs-body);
  min-width: 48px;
  text-align: center;
}

/* 中列/右列 checkbox 列表 */
.pm-check-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.pm-check-item {
  margin-right: 0;
  height: auto;
  min-height: 28px;  /* 统一行高 */
  display: flex;
  align-items: center;
}

.pm-check-item :deep(.el-checkbox__label) {
  font-size: var(--pm-fs-body);
  white-space: normal;
  color: #ddd;  /* 默认浅灰, 与其他列表名称一致 */
}

/* 勾选后字体变青色 (中列 + Selected 列统一) */
.pm-check-item.is-checked :deep(.el-checkbox__label) {
  color: #00d4ff;
}

/* 中列(Select Parameters to View)已添加到 Selected 变灰 (优先级最高) */
.pm-check-select.pm-check-added :deep(.el-checkbox__label),
.pm-check-select.pm-check-added.is-checked :deep(.el-checkbox__label) {
  color: #888888;
}

/* 复选框选中态: 勾选框填充 + 边框统一青色, 勾选标记(对勾)白色 */
.pm-check-group :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background-color: #00d4ff;
  border-color: #00d4ff;
}
.pm-check-group :deep(.el-checkbox__input.is-checked .el-checkbox__inner::after) {
  border-color: #ffffff;
}

/* 底部按钮 */
.pm-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 4px 4px 0 4px;
}

/* 实时监控面板 */
.pm-view-panel {
  padding: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.pm-panel-header {
  display: flex;
  align-items: center;
  padding: 10px 14px;
  border-bottom: 1px solid #555;
  background: #1f1f1f;
}

.pm-param-list {
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  flex: 1;
}

.pm-param-row {
  display: flex;
  align-items: center;
  padding: 6px 12px;
  border-bottom: 1px solid #222;
}

.pm-param-row:last-child {
  border-bottom: none;
}

.pm-param-row-head {
  background: #1f1f1f;
  border-bottom: 1px solid #555;
}

.pm-param-row-head .pm-param-name,
.pm-param-row-head .pm-param-value,
.pm-param-row-head .pm-param-unit {
  font-size: var(--pm-fs-aux);
  color: #888;
  font-weight: bold;
}

.pm-param-name {
  flex: 1;
  text-align: left;
  font-size: var(--pm-fs-body);
  color: #ddd;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pm-param-value {
  flex: 0 0 140px;
  text-align: right;
  font-size: var(--pm-fs-value);
  font-weight: bold;
}

.pm-param-unit {
  flex: 0 0 80px;
  text-align: left;
  font-size: var(--pm-fs-aux);
  color: #777;
  padding-left: 12px;
}

.pm-empty {
  color: #666;
  font-size: var(--pm-fs-body);
  padding: 20px;
  text-align: center;
}
</style>
