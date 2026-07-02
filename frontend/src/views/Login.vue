<template>
  <div class="auth-container">
    <div class="auth-card">

      <!-- ── 左侧品牌区 ── -->
      <div class="auth-brand">
        <div class="deco-circle deco-circle-1"></div>
        <div class="deco-circle deco-circle-2"></div>
        <div class="brand-inner">
          <div class="brand-logo">
            <el-icon :size="34"><Reading /></el-icon>
          </div>
          <h1 class="brand-title">错题本</h1>
          <p class="brand-tagline">拍个照片，错题自动分析</p>
          <ul class="feature-list">
            <li v-for="f in features" :key="f">
              <span class="feature-dot"></span>{{ f }}
            </li>
          </ul>
        </div>
      </div>

      <!-- ── 右侧表单区 ── -->
      <div class="auth-form-side">
        <div class="form-header">
          <h2>欢迎回来</h2>
          <p>还没账号？<router-link to="/register" class="switch-link">立即注册</router-link></p>
        </div>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          class="auth-form"
          size="large"
          @submit.prevent="handleLogin"
        >
          <el-form-item prop="username">
            <el-input
              v-model="form.username"
              placeholder="用户名 / 邮箱"
              :prefix-icon="User"
              clearable
            />
          </el-form-item>

          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="密码"
              :prefix-icon="Lock"
              show-password
            />
          </el-form-item>

          <div class="form-row-between">
            <el-checkbox v-model="rememberMe" class="remember-cb">记住我</el-checkbox>
            <el-link type="primary" :underline="false" class="forgot-link" @click="handleForgotPassword">忘记密码</el-link>
          </div>

          <el-button
            type="primary"
            native-type="submit"
            :loading="loading"
            class="submit-btn"
          >{{ loading ? '登录中…' : '登 录' }}</el-button>
        </el-form>
      </div>

    </div>

    <el-dialog v-model="resetDialogVisible" title="申请重置密码" width="460px">
      <el-form :model="resetForm" label-width="90px">
        <el-form-item label="账号或邮箱">
          <el-input v-model="resetForm.account" placeholder="请输入用户名或邮箱" clearable />
        </el-form-item>
        <el-form-item label="申请说明">
          <el-input
            v-model="resetForm.reason"
            type="textarea"
            :rows="3"
            placeholder="例如：忘记密码，无法登录"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="resetSubmitting" @click="submitResetRequest">提交申请</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/modules/auth'
import { authApi } from '@/api'
import { ElMessage } from 'element-plus'
import { User, Lock, Reading } from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref(null)
const loading = ref(false)
const rememberMe = ref(false)
const resetDialogVisible = ref(false)
const resetSubmitting = ref(false)
const resetForm = reactive({ account: '', reason: '' })

const features = [
  'OCR 扫描，3 秒录入错题',
  'AI 帮你找到难点在哪',
  '复习计划，不二刷同一题',
]

const form = reactive({ username: '', password: '' })

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '至少 6 位', trigger: 'blur' },
  ],
}

const handleLogin = async () => {
  if (loading.value) return
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    loading.value = true
    try {
      // 登录前清除可能残留的管理员 token
      await authStore.logout()

      const res = await authStore.login(form.username, form.password)
      if (res.success) {
        // 管理员账号不能登录用户端
        if (res.role === 'admin') {
          await authStore.logout()
          ElMessage.warning('管理员请从管理端登录')
          router.push('/admin/login')
          return
        }
        ElMessage.success('登录成功，欢迎回来！')
        router.push('/')
      } else {
        ElMessage.error(res.error || '登录失败')
      }
    } catch {
      ElMessage.error('登录失败，请稍后重试')
    } finally {
      loading.value = false
    }
  })
}

const handleForgotPassword = () => {
  resetForm.account = form.username || ''
  resetForm.reason = ''
  resetDialogVisible.value = true
}

const submitResetRequest = async () => {
  if (resetSubmitting.value) return
  if (!resetForm.account.trim()) {
    ElMessage.warning('请填写账号或邮箱')
    return
  }

  resetSubmitting.value = true
  try {
    const res = await authApi.requestPasswordReset({
      account: resetForm.account.trim(),
      reason: resetForm.reason?.trim() || undefined,
    })
    if (res?.success) {
      ElMessage.success(res.message || '申请已提交')
      resetDialogVisible.value = false
    } else {
      ElMessage.error(res?.error || '提交失败')
    }
  } catch {
    ElMessage.error('提交失败，请稍后重试')
  } finally {
    resetSubmitting.value = false
  }
}
</script>

<style scoped>
/* ── 页面底 ── */
.auth-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
  background: #f0f2f5;
}

/* ── 卡片 ── */
.auth-card {
  display: flex;
  width: 100%;
  max-width: 880px;
  min-height: 520px;
  background: #fff;
  border-radius: 18px;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.11);
}

/* ── 左侧品牌区 ── */
.auth-brand {
  position: relative;
  flex: 0 0 42%;
  background: linear-gradient(150deg, #1b5eab 0%, #2572c8 55%, #1e5fad 100%);
  padding: 52px 36px 52px 40px;
  display: flex;
  align-items: flex-start;
  overflow: hidden;
  color: #fff;
}

.deco-circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.07);
  pointer-events: none;
}
.deco-circle-1 { width: 300px; height: 300px; top: -80px; right: -100px; }
.deco-circle-2 { width: 200px; height: 200px; bottom: -60px; left: -60px; }

.brand-inner {
  position: relative;
  z-index: 1;
  padding-top: 12px;
}

.brand-logo {
  width: 60px;
  height: 60px;
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.24);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 22px;
}

.brand-title {
  font-size: 30px;
  font-weight: 800;
  letter-spacing: -0.5px;
  margin: 0 0 8px;
}

.brand-tagline {
  font-size: 14px;
  opacity: 0.78;
  margin: 0 0 32px;
  line-height: 1.6;
}

.feature-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-list li {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  opacity: 0.9;
}

.feature-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.7);
  flex-shrink: 0;
}

/* ── 右侧表单区 ── */
.auth-form-side {
  flex: 1;
  padding: 52px 48px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.form-header {
  margin-bottom: 32px;
}

.form-header h2 {
  font-size: 26px;
  font-weight: 700;
  color: #1a202c;
  margin: 0 0 6px;
  letter-spacing: -0.3px;
}

.form-header p {
  font-size: 14px;
  color: #8492a6;
  margin: 0;
}

.switch-link {
  color: #409eff;
  font-weight: 500;
  text-decoration: none;
}
.switch-link:hover { text-decoration: underline; }

/* ── 表单 ── */
.auth-form :deep(.el-form-item) {
  margin-bottom: 18px;
}

.auth-form :deep(.el-input__wrapper) {
  border-radius: 9px;
  box-shadow: 0 0 0 1px #dcdfe6;
  transition: box-shadow 0.2s cubic-bezier(0.25, 0.46, 0.45, 0.94);
}

.auth-form :deep(.el-input__wrapper:hover),
.auth-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px #409eff;
}

.form-row-between {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 2px 0 24px;
}

.remember-cb :deep(.el-checkbox__label) {
  font-size: 13px;
  color: #606266;
}

.forgot-link {
  font-size: 13px;
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  border-radius: 9px;
  letter-spacing: 1px;
  transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1),
              box-shadow 0.2s cubic-bezier(0.25, 0.46, 0.45, 0.94);
}

.submit-btn:not(.is-loading):hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(64, 158, 255, 0.4);
}

/* ── 响应式 ── */
@media (max-width: 680px) {
  .auth-container { padding: 0; align-items: stretch; }
  .auth-card { flex-direction: column; border-radius: 0; min-height: 100vh; }
  .auth-brand { flex: 0 0 auto; padding: 40px 28px; }
  .feature-list { display: none; }
  .auth-form-side { padding: 40px 28px; flex: 1; }
}
</style>
