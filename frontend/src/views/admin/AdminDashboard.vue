<template>
  <div class="admin-dashboard">
    <h2 class="page-title">系统概览</h2>

    <!-- 数据统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6" :md="6" :sm="12" :xs="12" v-for="card in statCards" :key="card.key">
        <el-card class="stat-card" shadow="hover">
          <div class="card-content">
            <div class="card-icon" :style="{ background: card.color }">
              <el-icon :size="24" color="#fff"><component :is="card.icon" /></el-icon>
            </div>
            <div class="card-info">
              <div class="card-value">{{ stats[card.key] ?? '—' }}</div>
              <div class="card-label">{{ card.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 最近注册用户 -->
    <el-card class="section-card" shadow="never">
      <template #header>
        <span class="section-title">
          <el-icon><User /></el-icon> 最近注册用户
        </span>
      </template>
      <el-table :data="recentUsers" size="small" v-loading="loading">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="账号" />
        <el-table-column prop="nickname" label="昵称" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="created_at" label="注册时间" width="160">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
              {{ row.is_active ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button link type="primary" @click="router.push(`/admin/users/${row.id}`)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { adminApi } from '@/api'

const router = useRouter()
const loading = ref(false)
const stats = ref({})
const recentUsers = ref([])

const statCards = [
  { key: 'total_users', label: '总用户数', icon: 'User', color: '#409EFF' },
  { key: 'total_mistakes', label: '错题总数', icon: 'EditPen', color: '#67C23A' },
  { key: 'total_practices', label: '练习总数', icon: 'Reading', color: '#E6A23C' },
  { key: 'new_users_today', label: '今日新增用户', icon: 'UserFilled', color: '#F56C6C' }
]

const formatTime = (t) => {
  if (!t) return '—'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}

onMounted(async () => {
  loading.value = true
  try {
    const [statsRes, usersRes] = await Promise.all([
      adminApi.getSystemStats(),
      adminApi.listUsers({ page: 1, page_size: 10 })
    ])
    if (statsRes.success) stats.value = statsRes.stats || {}
    if (usersRes.success) {
      recentUsers.value = (usersRes.users || [])
        .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
        .slice(0, 8)
    }
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.admin-dashboard { padding: 4px 0; }
.page-title { margin: 0 0 20px; font-size: 18px; color: #303133; }

.stat-row { margin-bottom: 20px; }
.stat-card { border-radius: 8px; }
.card-content { display: flex; align-items: center; gap: 16px; }
.card-icon { width: 52px; height: 52px; border-radius: 10px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.card-value { font-size: 26px; font-weight: 700; color: #303133; line-height: 1; }
.card-label { font-size: 13px; color: #909399; margin-top: 4px; }

.section-card { border-radius: 8px; }
.section-title { display: flex; align-items: center; gap: 6px; font-weight: 600; }
</style>
