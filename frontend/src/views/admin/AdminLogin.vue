<template>
  <div class="admin-login-page">
    <div class="login-box">
      <div class="login-header">
        <el-icon class="header-icon"><Monitor /></el-icon>
        <h2>管理员登录</h2>
        <p class="subtitle">智能错题本 · 后台管理系统</p>
      </div>

      <el-form :model="form" :rules="rules" ref="formRef" class="login-form" @submit.prevent="handleLogin">
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            placeholder="请输入管理员账号"
            size="large"
            :prefix-icon="User"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            size="large"
            :prefix-icon="Lock"
            show-password
          />
        </el-form-item>
        <el-alert
          v-if="errorMsg"
          :title="errorMsg"
          type="error"
          show-icon
          :closable="false"
          style="margin-bottom:12px"
        />
        <el-button
          type="primary"
          size="large"
          native-type="submit"
          :loading="loading"
          class="login-btn"
        >
          登录
        </el-button>
        <div class="back-link">
          <el-link type="info" @click="router.push('/login')">← 返回用户端登录</el-link>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/store/modules/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const formRef = ref(null)
const loading = ref(false)
const errorMsg = ref('')

onMounted(() => {
  // 进入管理员登录页时，清除残留的用户端 token。
  // 避免用户端已登录的 token 自动被复用到管理端。
  authStore.logout()

  // 路由守卫跳转时带的提示
  if (route.query.error === 'needAdmin') {
    errorMsg.value = '该账号不是管理员，请使用管理员账号登录'
  }
})

const form = ref({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

import { User, Lock, Monitor } from '@element-plus/icons-vue'

const handleLogin = async () => {
  if (loading.value) return
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  errorMsg.value = ''

  // 管理员登录前先彻底清除旧 token
  await authStore.logout()

  const result = await authStore.adminLogin(form.value.username, form.value.password)
  loading.value = false

  if (result.success) {
    router.push('/admin/dashboard')
  } else {
    errorMsg.value = result.error || '登录失败，请检查账号和密码'
  }
}
</script>

<style scoped>
.admin-login-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #1d2535 0%, #2c3e5e 60%, #1a2847 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.login-box {
  background: #fff;
  border-radius: 12px;
  padding: 42px 40px 36px;
  width: 380px;
  box-shadow: 0 20px 60px rgba(0,0,0,.35);
}

.login-header { text-align: center; margin-bottom: 28px; }
.header-icon { font-size: 48px; color: #409EFF; display: block; margin: 0 auto 12px; }
.login-header h2 { color: #1d2535; margin: 0 0 6px; font-size: 22px; }
.subtitle { color: #909399; font-size: 13px; margin: 0; }

.login-form .login-btn { width: 100%; margin-top: 4px; }
.back-link { text-align: center; margin-top: 16px; }
</style>
