<template>
  <div class="ohms-layout">
    <!-- 顶部导航 - 两排斜角标签 -->
    <div class="top-nav">
      <div class="nav-row nav-row-main">
        <!-- 恒定渲染 <a>: 不用 <component :is> 在 router-link/span 间切换,
             该写法在模式切换(component↔element 类型变化)时会导致 Vue patch 丢失节点,
             泄漏裸文本节点(表现为标签重复/黑底白字窄条) -->
        <a
          v-for="item in mainTabs"
          :key="item.path"
          :href="isTabAllowed(item.path) ? item.path : undefined"
          class="nav-tab"
          :class="{ active: isTabAllowed(item.path) && route.path === item.path, disabled: !isTabAllowed(item.path) }"
          :title="!isTabAllowed(item.path) ? tabLockReason(item.path) : ''"
          :aria-disabled="!isTabAllowed(item.path)"
          @click.prevent="onTabClick(item.path)"
        >
          <span class="nav-tab-en">{{ labelMode === 'zh' ? item.title : item.label }}</span>
          <span v-if="labelMode === 'bilingual'" class="nav-tab-zh">{{ item.title }}</span>
        </a>
      </div>
      <div class="nav-row nav-row-sub">
        <a
          v-for="item in subTabs"
          :key="item.path"
          :href="isTabAllowed(item.path) ? item.path : undefined"
          class="nav-tab"
          :class="{ active: isTabAllowed(item.path) && route.path === item.path, disabled: !isTabAllowed(item.path) }"
          :title="!isTabAllowed(item.path) ? tabLockReason(item.path) : ''"
          :aria-disabled="!isTabAllowed(item.path)"
          @click.prevent="onTabClick(item.path)"
        >
          <span class="nav-tab-en">{{ labelMode === 'zh' ? item.title : item.label }}</span>
          <span v-if="labelMode === 'bilingual'" class="nav-tab-zh">{{ item.title }}</span>
        </a>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <router-view />
    </div>
  </div>
</template>

<script setup>
import { watch, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useWebSocket } from '../composables/useWebSocket'
import { systemMode, setSystemMode, isPathAllowed, fallbackPath, fetchSystemMode } from '../composables/useSystemMode'
import { useLabelMode } from '../composables/useUiConfig'

const route = useRoute()
const router = useRouter()
const { on } = useWebSocket()
const { labelMode } = useLabelMode()

const mainTabs = [
  { path: '/dashboard', label: 'CENTRAL MAINTENANCE', title: '系统总览' },
  { path: '/params', label: 'PARAMETER MONITORING', title: '参数监控' },
  { path: '/settings', label: 'SETTINGS', title: '配置' },
  { path: '/about', label: 'ABOUT', title: '关于' },
  { path: '/login', label: 'LOGOUT', title: '退出' },
]

const subTabs = [
  // 维护模式功能 (连续排列, 便于维护操作)
  { path: '/groundtest', label: 'STARTUP TEST', title: '启动测试' },
  { path: '/dataload', label: 'DATA LOAD', title: '数据加载' },
  { path: '/nvmreset', label: 'DATA RESET', title: '数据重置' },
  { path: '/nvmdownload', label: 'DATA DOWNLOAD', title: '数据下载' },
  { path: '/lifecycle', label: 'TIME CYCLE', title: '生命周期' },
  // 正常模式功能
  { path: '/aircraft', label: 'AIRCRAFT STATUS', title: '飞机状态消息' },
  { path: '/fault', label: 'FAULT DIAGNOSIS', title: '故障诊断' },
  { path: '/enginetrim', label: 'ENGINE TRIM', title: '发动机配平' },
  { path: '/events', label: 'EVENT REPORTS', title: '事件报告' },
  { path: '/print', label: 'PRINT', title: '打印管理' },
  { path: '/acars', label: 'ACARS', title: 'ACARS管理' },
  { path: '/commsecurity', label: 'COMM SECURITY', title: '通信安全防护' },
  { path: '/config', label: 'CONFIGURATION MANAGEMENT', title: '构型管理' },
  { path: '/icd', label: 'ICD MANAGEMENT', title: 'ICD管理' },
]

const isTabAllowed = (path) => isPathAllowed(path)

// TAB 点击: 禁用态直接忽略; LOGOUT 走登出; 其余 SPA 内部跳转 (始终 preventDefault 避免整页刷新)
const onTabClick = (path) => {
  if (!isTabAllowed(path)) return
  if (path === '/login') {
    logout()
    return
  }
  if (route.path !== path) router.push(path)
}

const tabLockReason = (path) => {
  if (systemMode.value === 'maintenance') {
    return '维护模式下仅可执行启动测试、数据加载、数据重置、数据下载、生命周期相关功能'
  }
  return '正常模式下不可执行启动测试、数据加载、数据重置、数据下载、生命周期 (需维护模式)'
}

// ---------- 模式变化处理 ----------

watch(systemMode, () => {
  // 模式变化后, 若当前页面不再可访问则跳转
  if (route.path !== '/login' && !isPathAllowed(route.path)) {
    router.push(fallbackPath())
  }
})

watch(() => route.path, (p) => {
  if (p !== '/login' && !isPathAllowed(p)) {
    router.push(fallbackPath())
  }
})

const logout = () => {
  sessionStorage.removeItem('ahmu_token')
  sessionStorage.removeItem('ahmu_user')
  router.push('/login')
}

let pollTimer = null

// 全局系统模式同步: 供路由守卫与各页面判断可用性 (模式详情与信号模拟面板已迁移至「配置」页)
onMounted(async () => {
  on('mode_change', (data) => { setSystemMode(data.mode) })
  await fetchSystemMode()
  // 2s 轮询兜底同步全局模式
  pollTimer = setInterval(fetchSystemMode, 2000)
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.ohms-layout {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #000000;
}

.top-nav {
  background: #000000;
  padding: 4px 4px 0 4px;
  flex-shrink: 0;
}

.nav-row {
  display: flex;
  gap: 4px;
  margin-bottom: 4px;
}

.nav-row-main .nav-tab,
.nav-row-sub .nav-tab {
  flex: 1;
  text-align: center;
}

.nav-tab {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 5px 8px;
  background: #444444;
  color: #dddddd;
  text-decoration: none;
  line-height: 1.3;
  clip-path: polygon(10px 0, 100% 0, calc(100% - 10px) 100%, 0 100%);
  /* 不使用 transition: clip-path + transition 会触发 Chrome 合成层残留(幽灵标签), 状态须瞬时切换 */
  white-space: nowrap;
  user-select: none;
}

/* 标签英文行 (双语/纯英文模式) */
.nav-tab-en {
  font-size: 11px;
  font-weight: bold;
  text-transform: uppercase;
  letter-spacing: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
}

/* 标签中文行 (仅双语模式) */
.nav-tab-zh {
  font-size: 10px;
  font-weight: normal;
  letter-spacing: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
}

.nav-tab:hover {
  background: #666666;
  color: #ffffff;
}

.nav-tab.active {
  background: #888888;
  color: #ffffff;
}

/* 模式禁用的标签 */
.nav-tab.disabled {
  background: #1a1a1a;
  color: #555555;
  cursor: not-allowed;
  border-bottom: 2px solid #333333;
  font-weight: normal;
}

.nav-tab.disabled:hover {
  background: #1a1a1a;
  color: #555555;
}

.main-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  background: #000000;
}
</style>
