<template>
  <div class="login-container">
    <div class="login-panel">
      <h1 class="login-title">Onboard Maintenance System</h1>

      <div class="login-field">
        <label>Username</label>
        <input v-model="form.username" type="text" @keyup.enter="handleLogin" />
      </div>

      <div class="login-field">
        <label>Password</label>
        <input v-model="form.password" type="password" @keyup.enter="handleLogin" />
      </div>

      <div class="login-actions">
        <button class="ohms-btn" :disabled="loading" @click="handleLogin">
          {{ loading ? 'Logging in...' : 'Login' }}
        </button>
      </div>

      <div class="login-version">
        AHMU 仿真器 V{{ version }} · {{ statusText }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const loading = ref(false)
const form = reactive({ username: 'TEST', password: '123456' })

// 版本与授权信息 (登录页底部常驻展示)
const version = ref('')
const licenseStatus = ref('')
const LICENSE_STATUS_TEXT = {
  valid: '授权有效',
  expiring: '授权即将过期',
  expired: '授权已过期',
  unlicensed: '未授权',
  error: '授权异常',
}
const statusText = computed(() => LICENSE_STATUS_TEXT[licenseStatus.value] || '')

const api = (path) => {
  const port = window.location.port === '5173' ? '8443' : window.location.port
  return `http://${window.location.hostname}:${port}${path}`
}

onMounted(() => {
  fetch(api('/api/v1/system/version'))
    .then(r => r.json())
    .then(data => { if (data.version) version.value = data.version.version })
    .catch(() => { /* 忽略 */ })
  fetch(api('/api/v1/system/license'))
    .then(r => r.json())
    .then(data => { if (data.license) licenseStatus.value = data.license.license_status })
    .catch(() => { /* 忽略 */ })
})

const handleLogin = async () => {
  if (!form.username || !form.password) {
    ElMessage.warning('Please enter username and password')
    return
  }
  loading.value = true
  try {
    const url = `/api/v1/auth/login?username=${encodeURIComponent(form.username)}&password=${encodeURIComponent(form.password)}`
    const resp = await fetch(url)
    const text = await resp.text()
    console.log('[Login] HTTP', resp.status, '响应体:', text)
    const data = JSON.parse(text)
    if (data.status === 'ok') {
      try {
        sessionStorage.setItem('ahmu_token', data.token)
        sessionStorage.setItem('ahmu_user', data.user)
      } catch (e) {
        console.error('[Login] sessionStorage 写入失败:', e)
      }
      // ElMessage 在 Element Plus 2.7.0 下渲染可能抛异常, 用 try-catch 隔离, 不影响登录主流程
      try {
        ElMessage.success('Login successful')
      } catch (e) {
        console.error('[Login] ElMessage 渲染失败:', e)
      }
      router.push('/dashboard')
    } else {
      ElMessage.error(data.message || 'Login failed')
    }
  } catch (e) {
    console.error('[Login] 异常:', e)
    ElMessage.error('Network error, please confirm backend service is running')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  height: 100vh;
  width: 100vw;
  background: #000000;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}

.login-panel {
  width: 420px;
  background: #222222;
  border: 2px solid #888888;
  padding: 36px 40px;
  box-shadow: 0 0 0 1px #000000;
}

.login-title {
  color: #ffffff;
  font-size: 18px;
  font-weight: normal;
  text-align: center;
  margin: 0 0 32px 0;
  letter-spacing: 1px;
  font-family: 'Consolas', 'Courier New', monospace;
}

.login-field {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.login-field label {
  color: #ffffff;
  width: 90px;
  font-size: 14px;
  font-family: 'Consolas', 'Courier New', monospace;
}

.login-field input {
  flex: 1;
  background: #000000;
  border: 1px solid #888888;
  color: #ffffff;
  padding: 6px 10px;
  font-size: 14px;
  outline: none;
  font-family: 'Consolas', 'Courier New', monospace;
}

.login-field input:focus {
  border-color: #ffffff;
}

.login-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}

.login-version {
  margin-top: 24px;
  padding-top: 12px;
  border-top: 1px solid #444444;
  text-align: center;
  color: #888888;
  font-size: 12px;
  font-family: 'Consolas', 'Courier New', monospace;
}

.ohms-btn {
  background: #666666;
  border: 2px solid #888888;
  color: #ffffff;
  padding: 6px 28px;
  font-size: 14px;
  cursor: pointer;
  clip-path: polygon(8px 0, 100% 0, calc(100% - 8px) 100%, 0 100%);
  font-family: 'Consolas', 'Courier New', monospace;
}

.ohms-btn:hover:not(:disabled) {
  background: #999999;
  color: #000000;
}

.ohms-btn:disabled {
  background: #444444;
  color: #999999;
  cursor: not-allowed;
}
</style>
