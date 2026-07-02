<template>
  <div class="auth-container">
    <div class="auth-card auth-card--wide">

      <!-- ── 左侧品牌区 ── -->
      <div class="auth-brand">
        <div class="deco-circle deco-circle-1"></div>
        <div class="deco-circle deco-circle-2"></div>
        <div class="brand-inner">
          <div class="brand-logo">
            <el-icon :size="34"><Reading /></el-icon>
          </div>
          <h1 class="brand-title">带上错题本</h1>
          <p class="brand-tagline">拍个照片，就开始整理错题</p>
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
          <h2>创建账号</h2>
          <p>已有账号？<router-link to="/login" class="switch-link">立即登录</router-link></p>
        </div>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          class="auth-form"
          size="large"
          @submit.prevent="handleRegister"
        >
          <!-- 用户名 + 昵称 -->
          <div class="input-row">
            <el-form-item prop="username" class="row-item">
              <el-input v-model="form.username" placeholder="用户名" clearable>
                <template #prefix><el-icon><User /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item prop="nickname" class="row-item">
              <el-input v-model="form.nickname" placeholder="昵称（选填）" clearable>
                <template #prefix><el-icon><Avatar /></el-icon></template>
              </el-input>
            </el-form-item>
          </div>

          <!-- 邮箱 -->
          <el-form-item prop="email">
            <el-input v-model="form.email" type="email" placeholder="邮箱地址" clearable>
              <template #prefix><el-icon><Message /></el-icon></template>
            </el-input>
          </el-form-item>

          <!-- 密码 -->
          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="设置密码（至少 6 位）"
              show-password
              @input="calcStrength"
            >
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
            <div v-if="form.password" class="strength-row">
              <div class="strength-bars">
                <span v-for="n in 4" :key="n" class="bar" :class="{ active: strength.score >= n, [`lv${strength.score}`]: strength.score >= n }"></span>
              </div>
              <span class="strength-label" :class="strength.level">{{ strength.text }}</span>
            </div>
          </el-form-item>

          <!-- 确认密码 -->
          <el-form-item prop="confirmPassword">
            <el-input v-model="form.confirmPassword" type="password" placeholder="确认密码" show-password>
              <template #prefix><el-icon><CircleCheck /></el-icon></template>
            </el-input>
          </el-form-item>

          <!-- 年级 -->
          <el-form-item prop="grade">
            <el-input v-model="form.grade" placeholder="年级（选填，如：高一）" clearable>
              <template #prefix><el-icon><School /></el-icon></template>
            </el-input>
          </el-form-item>

          <!-- 协议 -->
          <el-form-item class="agree-item">
            <el-checkbox v-model="form.agree">
              已阅读并同意
              <a href="#" class="policy-link" @click.prevent>《用户协议》</a>
              和
              <a href="#" class="policy-link" @click.prevent>《隐私政策》</a>
            </el-checkbox>
          </el-form-item>

          <el-button
            type="primary"
            native-type="submit"
            :loading="loading"
            class="submit-btn"
          >{{ loading ? '注册中…' : '立即注册' }}</el-button>
        </el-form>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, reactive, h } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Reading, User, Avatar, Message, Lock, CircleCheck } from '@element-plus/icons-vue'
import { authApi } from '@/api'

// 自定义 School 图标
const School = {
  name: 'School',
  render: () => h('svg', { viewBox: '0 0 24 24', fill: 'currentColor' }, [
    h('path', { d: 'M12 3L1 9l4 2.18v6L12 21l7-3.82v-6l2-1.09V17h2V9L12 3m6.82 6L12 12.72 5.18 9 12 5.28 18.82 9M17 15.99l-5 2.73-5-2.73v-3.72L12 15l5-2.73v3.72z' })
  ])
}

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)

const features = [
  'OCR 扫描，3 秒录入错题',
  'AI 帮你找到难点在哪',
  '复习计划，不二刷同一题',
]

const form = reactive({
  username: '', nickname: '', email: '',
  password: '', confirmPassword: '', grade: '', agree: false,
})

const strength = reactive({ score: 0, level: '', text: '' })

const calcStrength = () => {
  const p = form.password
  if (!p) { strength.score = 0; strength.level = ''; strength.text = ''; return }
  let s = 0
  if (p.length >= 6) s++
  if (p.length >= 10) s++
  if (/[A-Z]/.test(p) && /[a-z]/.test(p)) s++
  if (/\d/.test(p) && /[^A-Za-z0-9]/.test(p)) s++
  strength.score = Math.min(s, 4)
  const map = { 1: ['weak', '弱'], 2: ['medium', '中'], 3: ['good', '良'], 4: ['strong', '强'] }
  const [l, t] = map[strength.score] || ['', '']
  strength.level = l; strength.text = t
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '3–20 个字符', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不对', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请设置密码', trigger: 'blur' },
    { min: 6, message: '至少 6 位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: (_, v, cb) => v !== form.password ? cb(new Error('两次密码不一致')) : cb(), trigger: 'blur' },
  ],
}

const handleRegister = async () => {
  if (!formRef.value) return
  if (!form.agree) { ElMessage.warning('请先同意用户协议'); return }
  try {
    await formRef.value.validate()
    loading.value = true
    const res = await authApi.register({
      username: form.username, email: form.email,
      password: form.password, nickname: form.nickname, grade: form.grade,
    })
    if (res.success) {
      ElMessage.success('注册成功，请登录')
      router.push('/login')
    } else {
      ElMessage.error('注册失败：' + (res.error || '请稍后重试'))
    }
  } catch (e) {
    if (e?.message) ElMessage.error('注册失败，请稍后重试')
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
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

.auth-card--wide {
  max-width: 980px;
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
  padding: 48px 48px 44px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  overflow-y: auto;
}

.form-header {
  margin-bottom: 28px;

  h2 {
    font-size: 26px;
    font-weight: 700;
    color: #1a202c;
    margin: 0 0 6px;
    letter-spacing: -0.3px;
  }

  p {
    font-size: 14px;
    color: #8492a6;
    margin: 0;
  }
}

.switch-link {
  color: #409eff;
  font-weight: 500;
  text-decoration: none;

  &:hover { text-decoration: underline; }
}

/* ── 表单 ── */
.auth-form {
  :deep(.el-form-item) { margin-bottom: 16px; }

  :deep(.el-input__wrapper) {
    border-radius: 9px;
    box-shadow: 0 0 0 1px #dcdfe6;
    transition: box-shadow 0.2s cubic-bezier(0.25, 0.46, 0.45, 0.94);

    &:hover, &.is-focus { box-shadow: 0 0 0 2px #409eff; }
  }
}

.input-row {
  display: flex;
  gap: 14px;

  .row-item { flex: 1; }
}

/* 密码强度 */
.strength-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
}

.strength-bars {
  display: flex;
  gap: 4px;
  flex: 1;
}

.bar {
  display: block;
  height: 3px;
  flex: 1;
  border-radius: 2px;
  background: #e5e7eb;
  transition: background 0.25s cubic-bezier(0.25, 0.46, 0.45, 0.94);

  &.active {
    &.lv1 { background: #ef4444; }
    &.lv2 { background: #f59e0b; }
    &.lv3 { background: #10b981; }
    &.lv4 { background: #059669; }
  }
}

.strength-label {
  font-size: 12px;
  font-weight: 500;
  min-width: 24px;

  &.weak   { color: #ef4444; }
  &.medium { color: #f59e0b; }
  &.good   { color: #10b981; }
  &.strong { color: #059669; }
}

/* 协议 */
.agree-item {
  :deep(.el-checkbox__label) { font-size: 13px; color: #6b7280; }
  :deep(.el-form-item__content) { margin-bottom: 4px; }
}

.policy-link {
  color: #409eff;
  text-decoration: none;

  &:hover { text-decoration: underline; }
}

/* 提交按钮 */
.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  border-radius: 9px;
  letter-spacing: 0.5px;
  transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1),
              box-shadow 0.2s cubic-bezier(0.25, 0.46, 0.45, 0.94);

  &:not(.is-loading):hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(64, 158, 255, 0.4);
  }
}

/* ── 响应式 ── */
@media (max-width: 680px) {
  .auth-container { padding: 0; align-items: stretch; }
  .auth-card { flex-direction: column; border-radius: 0; min-height: 100vh; }
  .auth-brand { flex: 0 0 auto; padding: 40px 28px; }
  .feature-list { display: none; }
  .auth-form-side { padding: 40px 28px; flex: 1; }
}

@media (max-width: 460px) {
  .input-row { flex-direction: column; gap: 0; }
  .form-header h2 { font-size: 22px; }
}
</style>
