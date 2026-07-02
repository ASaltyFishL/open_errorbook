<template>
  <div class="profile-settings-container">
    <h2>个人设置</h2>
    <p>管理个人资料和密码</p>
    
    <el-card>
      <template #header>
        <div class="card-header">
          <h3>个人资料</h3>
        </div>
      </template>
      <el-form :model="profileForm" label-width="80px" v-loading="loading">
        <el-form-item label="用户名">
          <el-input v-model="profileForm.username" disabled />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="profileForm.email" />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="profileForm.nickname" />
        </el-form-item>
        <el-form-item label="年级">
          <el-input v-model="profileForm.grade" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSaveProfile" :loading="saving">保存修改</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <h3>修改密码</h3>
        </div>
      </template>
      <el-form :model="passwordForm" label-width="100px">
        <el-form-item label="当前密码">
          <el-input v-model="passwordForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="passwordForm.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="passwordForm.confirm_password" type="password" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleChangePassword" :loading="changingPwd">修改密码</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { authApi } from '@/api'
import { useAuthStore } from '@/store/modules/auth'
import { ElMessage } from 'element-plus'

const authStore = useAuthStore()
const loading = ref(false)
const saving = ref(false)
const changingPwd = ref(false)

const profileForm = reactive({
  username: '',
  email: '',
  nickname: '',
  grade: ''
})

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const loadProfile = async () => {
  loading.value = true
  try {
    const res = await authApi.getProfile()
    if (res?.success && res.user) {
      const u = res.user
      profileForm.username = u.username || ''
      profileForm.email = u.email || ''
      profileForm.nickname = u.nickname || ''
      profileForm.grade = u.grade || ''
      authStore.setUser(u)
    }
  } catch {
    // ignore
  } finally {
    loading.value = false
  }
}

const handleSaveProfile = async () => {
  saving.value = true
  try {
    const res = await authApi.updateProfile({
      email: profileForm.email,
      nickname: profileForm.nickname,
      grade: profileForm.grade
    })
    if (res?.success) {
      ElMessage.success('保存成功')
      authStore.setUser({ ...profileForm })
    } else {
      ElMessage.error(res?.error || '保存失败')
    }
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const handleChangePassword = async () => {
  if (!passwordForm.old_password || !passwordForm.new_password) {
    ElMessage.warning('请填写完整')
    return
  }
  if (passwordForm.new_password !== passwordForm.confirm_password) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  changingPwd.value = true
  try {
    const res = await authApi.changePassword({
      current_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    if (res?.success) {
      ElMessage.success('密码修改成功')
      passwordForm.old_password = ''
      passwordForm.new_password = ''
      passwordForm.confirm_password = ''
    } else {
      ElMessage.error(res?.error || '密码修改失败')
    }
  } catch {
    ElMessage.error('密码修改失败')
  } finally {
    changingPwd.value = false
  }
}

onMounted(() => {
  loadProfile()
})
</script>

<style scoped>
.profile-settings-container {
  padding: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.card-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: bold;
}
</style>
